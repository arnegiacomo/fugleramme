"""BirdNET-Go's REST API as the frame's detection source.

The frame reads `/api/v2` rather than the SQLite behind it, so the detector can
be the container beside it or an install elsewhere on the network:

    GET /analytics/species/summary   -> per-species aggregate, false positives dropped
    GET /detections/recent           -> the newest rows, false positives included

Both are filtered to birds on the way in (`taxa.is_bird`), so a station that also
classifies bats or noise offers nothing above this module that it cannot draw.

`Security.PrivateMode` gates the whole API behind a session cookie, so with
credentials configured a 401 triggers one login and one retry.
"""

from __future__ import annotations

import gzip
import json
import logging
import os
import threading
import time
from collections import Counter
from collections.abc import Callable, Iterable
from datetime import UTC, datetime, timedelta, tzinfo
from http.client import HTTPException
from http.cookiejar import CookieJar
from itertools import count
from typing import Any, NamedTuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import HTTPCookieProcessor, HTTPRedirectHandler, Request, build_opener

from .birdweather import BirdWeatherSource
from .names import canonical, normalize
from .settings import SettingsStore
from .source import (
    BIRDNET_GO,
    BIRDWEATHER,
    NEEDS_PASSWORD,
    Detection,
    NoSuchStation,
    Species,
    Unavailable,
)
from .taxa import is_bird

log = logging.getLogger(__name__)

API = "/api/v2"

# BirdNET-Go's basic auth is a password, but its login endpoint rejects an empty
# username and compares the one it is given against `security.basicauth.clientid`.
# This is that setting's default, and what BirdNET-Go's own login page sends.
CLIENT_ID = "birdnet-client"

# One serial per ApiSource. `station` is which detector, as whom: `Configured`
# builds a new source for a changed address or changed credentials alike, so a
# cache keyed on it expires for either - and the password stays out of the key.
_stations = count(1)

# Seconds per socket operation. A station migrated from BirdNET-Pi can take many
# seconds over its all-time summary.
_TIMEOUT = float(os.environ.get("FUGLERAMME_DETECTOR_TIMEOUT", "30"))
_TTL = 3  # seconds: the loop and the server share one page's worth of answers
# A slow answer is held this many times as long as it took, so it is not asked
# for again on every tick of the render loop.
_HOLD = 10
# An answer past its hold is served again while the newest detection stays the
# same: asking for one row costs a few hundred bytes where the feed and the
# summary cost tens of KB. Only for this long, though: marking a detection a false
# positive, or deleting one, leaves the newest alone.
_UNCHANGED_FOR = 300  # seconds
# The feed is asked for at several lengths (`_WINDOW_SCAN`, `_LATEST_SCAN`, a
# mode's own), and a shorter one is the head of a longer. So only the longest
# asked for within this many seconds is fetched, and the rest are cut from it.
_SCANS_FOR = 60
_DAY = "%Y-%m-%d"

# /detections/recent carries false positives, so the newest row is not always
# one the frame may show. Over-fetch and take the first that is.
_LATEST_SCAN = 10

# The summary only takes dates, so a sub-day window is counted by hand from the
# feed - which takes no date filter, leaving the row count as the only lever.
_WINDOW_SCAN = 1000


class _NoRedirect(HTTPRedirectHandler):
    """The login callback's 302 is the response we want: it carries the session
    cookie."""

    def redirect_request(self, *args, **kwargs):
        return None


def _loads(body: bytes, what: str) -> Any:
    try:
        return json.loads(body)
    except ValueError as error:
        raise Unavailable(f"{what} answered no JSON") from error


def _headers(response: Any) -> dict[str, str]:
    """Response headers, keyed lowercase. urllib's own mapping is case-insensitive
    and a plain dict of it is not, so a caller would be at the mercy of the case
    upstream sent - BirdNET-Go spells it "Etag"."""
    return {name.lower(): value for name, value in response.headers.items()}


def _local() -> tzinfo:
    return datetime.now().astimezone().tzinfo or UTC


def _aware(stamp: datetime) -> datetime:
    """A stamp with no offset is read in the frame's own zone, as the feed's wall
    clock is. BirdNET-Go before 20260712 stamped the summary bare (upstream #3793)."""
    return stamp if stamp.tzinfo else stamp.astimezone()


def _bare(value: str) -> bool:
    try:
        return bool(value) and datetime.fromisoformat(value).tzinfo is None
    except ValueError:
        return False


def _time(value: str) -> datetime | None:
    try:
        return _aware(datetime.fromisoformat(value)) if value else None
    except ValueError:
        return None


def _heard_since(row: dict, since: datetime | None) -> bool:
    """Whether a summary row falls in the window the dates only approximate.
    Upstream aggregates last_heard over the same rounded range, so a row whose
    newest call is before the cutoff was not heard in the window."""
    if since is None:
        return True
    heard = _time(row.get("last_heard") or "")
    return heard is None or heard >= since


def _ranked(counts: Iterable[tuple[str, int]]) -> list[tuple[str, int]]:
    return sorted(counts, key=lambda pair: (-pair[1], pair[0]))


def _detection(row: dict) -> Detection:
    # BirdNET-Go since 20260321 (upstream #2048) stamps each row with its own
    # offset, right across a daylight-saving change; older stations give a bare
    # wall clock.
    at = _time(row.get("timestamp") or "") or _aware(
        datetime.fromisoformat(f"{row['date']}T{row['time']}")
    )
    return Detection(
        id=int(row.get("id") or 0),
        detected_at=at,
        scientific_name=canonical(row["scientificName"]),
        confidence=float(row.get("confidence") or 0.0),
        clip_path=row.get("clipName") or None,
    )


def _at(value: Any) -> datetime:
    """A summary stamp for ordering. An unreadable one sorts oldest, so a parse
    failure can never win `last_heard` nor lose `first_heard`."""
    stamp = _time(value) if isinstance(value, str) else None
    return stamp or datetime.min.replace(tzinfo=UTC)


def _fold(into: dict, row: dict) -> None:
    """Add a legacy-named row's totals to the current-named row it belongs to."""
    into["count"] = into.get("count", 0) + row.get("count", 0)
    if (best := row.get("max_confidence")) is not None:
        held = into.get("max_confidence")
        into["max_confidence"] = best if held is None else max(held, best)
    for field, keep in (("first_heard", min), ("last_heard", max)):
        stamps = [value for value in (into.get(field), row.get(field)) if value]
        if stamps:
            into[field] = keep(stamps, key=_at)


def _merged(rows: Any) -> Any:
    """One row per bird, still most detections first.

    BirdNET-Go canonicalizes a scientific name as it stores a detection but
    leaves what it already stored alone, so a station upgraded across a
    reclassification serves one bird as two species forever.

    A row the merge cannot read passes through untouched rather than dropped:
    the callers' own guards are what turn a malformed summary into Unavailable.
    """
    if not isinstance(rows, list):
        return rows
    merged: dict[str, dict] = {}
    passed: list[Any] = []
    for row in rows:
        name = row.get("scientific_name") if isinstance(row, dict) else None
        if not isinstance(name, str):
            passed.append(row)
            continue
        key = normalize(name)
        held = merged.get(key)
        if held is None:
            merged[key] = {**row, "scientific_name": canonical(name)}
            continue
        _fold(held, row)
    ordered = sorted(merged.values(), key=lambda row: -(row.get("count") or 0))
    return ordered + passed


class _Answer(NamedTuple):
    until: float  # served without asking again until then
    value: Any  # the answer, or the `Unavailable` it raised
    newest: list  # `_newest` when it was asked for
    asked: float


class ApiSource:
    """A `source.Source` over one BirdNET-Go instance. `hold` is the least time
    an answer is kept, in seconds (`Settings.poll_seconds`)."""

    kind = BIRDNET_GO

    def __init__(
        self,
        base_url: str,
        username: str = "",
        password: str = "",
        timeout: float = _TIMEOUT,
        hold: Callable[[], float] = lambda: 0,
    ):
        self.base_url = base_url.rstrip("/")
        self.station = f"{self.base_url}#{next(_stations)}"
        self._api = self.base_url + API
        self._hold = hold
        self._username, self._password = username, password
        self._timeout = timeout
        self._opener = build_opener(_NoRedirect, HTTPCookieProcessor(CookieJar()))
        self._lock = threading.RLock()
        self._cache: dict[tuple, _Answer] = {}
        self._scans: dict[int, float] = {}  # feed length -> when it was last asked for
        self._down: tuple[float, Unavailable] | None = None  # until when, and why
        self._answered = float("-inf")  # when it last answered anything
        self._not_birds: set[str] = set()
        self._bare_clock = False

    def _is_bird(self, name: str, common: str = "") -> bool:
        """`taxa.is_bird`, naming what it drops the first time it sees it. Once
        per species rather than per poll, and a bird that vanishes because the
        alias map is behind the detector says so here or nowhere. The common name
        is the row's own: another model's label has none here to look up."""
        if is_bird(name):
            return True
        if name not in self._not_birds:
            self._not_birds.add(name)
            named = f"{common} ({name})" if common else name
            log.info("Not a bird, ignoring detections of %s", named)
        return False

    # -- transport ---------------------------------------------------------

    def _url(self, path: str, params: dict[str, Any] | None = None) -> str:
        query = urlencode({k: v for k, v in (params or {}).items() if v not in ("", None)})
        return f"{self._api}{path}" + (f"?{query}" if query else "")

    def _open(
        self,
        url: str,
        method: str = "GET",
        headers: dict[str, str] | None = None,
        data: bytes | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        started = time.monotonic()
        try:
            request = Request(url, data=data, method=method, headers=headers or {})
            request.add_header("Accept-Encoding", "gzip")
            if data is not None:
                request.add_header("Content-Type", "application/json")
            with self._opener.open(request, timeout=self._timeout) as response:
                body = response.read()
                if response.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                answer = response.status, _headers(response), body
        except HTTPError as error:
            answer = error.code, _headers(error), error.read()
        # The last two are what a mistyped address raises: "pi:80x", "[pi".
        except (URLError, OSError, HTTPException, ValueError) as error:
            took = time.monotonic() - started
            log.debug("%s %s failed after %.1fs: %s", method, url, took, error)
            failure = Unavailable(f"{self.base_url} unreachable: {error}")
            # Slow is not unreachable: that would send the reader to check a fine address.
            if isinstance(error.reason if isinstance(error, URLError) else error, TimeoutError):
                failure = Unavailable(f"{url} did not answer within {self._timeout:g}s")
            # One that answered just before is up: it is this question alone that failed.
            if started - self._answered > self._timeout:
                self._down = (time.monotonic() + took, failure)
            raise failure from error
        self._answered, self._down = time.monotonic(), None
        log.debug("%s %s answered %s in %.1fs", method, url, answer[0], self._answered - started)
        return answer

    def _login(self) -> bool:
        """Whether a session was established. Two steps: the login hands out a
        code, and following the callback it names is what sets the cookie.

        A refusal is reported, not raised, so the caller's own 401 stands and
        says what it always meant. The detail goes to the log: a reader wants
        "credentials rejected", not a client id and a status line.
        """
        user = self._username or CLIENT_ID
        credentials = json.dumps({"username": user, "password": self._password})
        status, _head, body = self._open(
            self._url("/auth/login"), "POST", data=credentials.encode()
        )
        redirect = _loads(body, "login").get("redirectUrl") if status == 200 else ""
        if not redirect:
            log.warning("Login to %s as %r answered %s", self.base_url, user, status)
            return False
        status, _head, _body = self._open(urljoin(self.base_url, redirect))
        if status in (200, 302):
            return True
        log.warning("Login callback answered %s", status)
        return False

    def request(
        self,
        path: str,
        method: str = "GET",
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        """One API call. Raises Unavailable when the detector cannot be reached,
        and without asking while it is held as down (`_open`). Any status it does
        answer with is returned as it came. A lapsed session is worth exactly one
        re-login."""
        down = self._down  # read once: an answer to another thread clears it
        if down is not None and time.monotonic() < down[0]:
            raise down[1]
        url = self._url(path, params)
        status, response_headers, body = self._open(url, method, headers)
        if status == 401 and self._password and self._login():
            return self._open(url, method, headers)
        return status, response_headers, body

    def _get(self, path: str, **params: Any) -> Any:
        status, _headers, body = self.request(path, params=params)
        if status != 200:
            raise Unavailable(f"GET {path} answered {status}")
        return _loads(body, f"GET {path}")

    def _cached(self, key: tuple, fetch: Callable[[], Any], probed: bool = True) -> Any:
        """A few seconds of memory: one page render costs one round trip per
        endpoint rather than one per caller. Failures are cached too. Past its hold
        a `probed` answer is kept while `_newest` is unchanged."""
        with self._lock:
            now = time.monotonic()
            entry = self._cache.get(key)
            if entry is not None and now < entry.until:
                if isinstance(entry.value, Unavailable):
                    raise entry.value
                return entry.value
            hold = max(_TTL, self._hold())
            # A hold that long runs past `_UNCHANGED_FOR` anyway, so a probe saves nothing.
            probed = probed and hold < _UNCHANGED_FOR
            newest = self._newest() if probed else []
            if (
                probed
                and entry is not None
                and not isinstance(entry.value, Unavailable)
                and entry.newest == newest
                and now - entry.asked < _UNCHANGED_FOR
            ):
                self._cache[key] = entry._replace(until=now + hold)
                return entry.value
            # A window's dates roll daily, so its old keys are never asked again.
            self._cache = {
                k: v
                for k, v in self._cache.items()
                if v.until > now or now - v.asked < _UNCHANGED_FOR
            }
            started = time.monotonic()
            try:
                value: Any = fetch()
            except Unavailable as error:
                self._cache[key] = _Answer(time.monotonic() + _TTL, error, newest, now)
                raise
            took = time.monotonic() - started
            self._cache[key] = _Answer(
                time.monotonic() + max(hold, _HOLD * took), value, newest, now
            )
            return value

    def _newest(self) -> list:
        """The newest row of the feed, or none: what `_cached` compares to tell
        whether anything was heard since. The whole row rather than its id, so a
        detector that sends no id is never read as unchanged, and an answer that
        is not a list never matches."""
        rows = self._cached(
            ("newest",), lambda: self._get("/detections/recent", limit=1), probed=False
        )
        return rows[:1] if isinstance(rows, list) else [object()]

    def _station_zone(self) -> tzinfo | None:
        """The UTC offset on the station's newest row, or None, which `astimezone`
        reads as the frame's own zone, when it has none to give. An expired row will
        do, since the offset only changes with the clocks: a new one would cost a
        request every few seconds while a slow summary is held."""
        held = self._cache.get(("newest",))
        try:
            rows = held.value if held and isinstance(held.value, list) else self._newest()
            return _aware(datetime.fromisoformat(rows[0]["timestamp"])).tzinfo
        except (Unavailable, IndexError, KeyError, TypeError, ValueError):
            return None

    def _days(self, hours: float) -> list[dict]:
        """The summary of the days a window touches, or of the whole record for 0
        hours. It filters on the station's own dates, which can be a day behind the
        frame's or a day ahead. So the range ends tomorrow, and starts on the earlier
        of the station's date and the frame's. The station's alone will not do: its
        offset is the newest row's, an hour out if the clocks changed since the
        window began."""
        if hours <= 0:
            return self._summary()
        now = datetime.now(UTC)
        start = now - timedelta(hours=hours)
        first = min(start.astimezone().date(), start.astimezone(self._station_zone()).date())
        # Never left open: some BirdNET-Go before 20260321 then answer nothing (upstream #2223).
        tomorrow = now.astimezone() + timedelta(days=1)
        return self._summary(first.strftime(_DAY), tomorrow.strftime(_DAY))

    def _summary(self, start: str = "", end: str = "") -> list[dict]:
        def fetch() -> list[dict]:
            body = self._get("/analytics/species/summary", start_date=start, end_date=end)
            try:
                rows = [
                    row
                    for row in _merged(body)
                    if self._is_bird(row["scientific_name"], row.get("common_name") or "")
                ]
            except (AttributeError, KeyError, TypeError) as error:
                raise Unavailable(f"unreadable species summary: {error}") from error
            if not self._bare_clock and any(_bare(row.get("last_heard") or "") for row in rows):
                self._bare_clock = True
                log.warning(
                    "%s stamps its summary without a UTC offset (BirdNET-Go before "
                    "20260712); reading it as %s",
                    self.base_url,
                    _local(),
                )
            return rows

        return self._cached(("summary", start, end), fetch)

    def _feed(self, limit: int) -> list[dict]:
        with self._lock:
            now = time.monotonic()
            self._scans = {
                length: at for length, at in self._scans.items() if now - at < _SCANS_FOR
            } | {limit: now}
            most = max(self._scans)
            # A feed of another length was fetched before this one: served once
            # `most` changes, it would take the page back to an older bird.
            self._cache = {
                key: answer
                for key, answer in self._cache.items()
                if key[0] != "recent" or key[1] == most
            }
            rows = self._cached(
                ("recent", most), lambda: self._get("/detections/recent", limit=most)
            )
        return rows[:limit]

    # -- source ------------------------------------------------------------

    def latest(self) -> Detection | None:
        rows = self.recent(_LATEST_SCAN)
        return rows[0] if rows else None

    def recent(self, limit: int = 20) -> list[Detection]:
        try:
            # Not in `_feed`: `_counted` reads the raw row count and the last row to
            # spot a feed that ran out before reaching its cutoff.
            return [
                _detection(row)
                for row in self._feed(limit)
                if row.get("verified") != "false_positive"
                and self._is_bird(row["scientificName"], row.get("commonName") or "")
            ]
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            raise Unavailable(f"unreadable detections: {error}") from error

    def _counted(self, hours: float) -> list[tuple[str, int]] | None:
        """A sub-day window counted off the feed, or None when the feed ran out
        before reaching the cutoff and the count would be short. How far it reached
        is read off its last row, bird or not."""
        since = datetime.now(UTC) - timedelta(hours=hours)
        heard = self.recent(_WINDOW_SCAN)
        rows = self._feed(_WINDOW_SCAN)
        try:
            short = len(rows) >= _WINDOW_SCAN and _detection(rows[-1]).detected_at > since
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            raise Unavailable(f"unreadable detections: {error}") from error
        if short:
            log.warning("The %d newest detections do not reach %gh back", _WINDOW_SCAN, hours)
            return None
        return _ranked(Counter(d.scientific_name for d in heard if d.detected_at >= since).items())

    def species_since(self, hours: float = 24) -> list[tuple[str, int]]:
        if 0 < hours < 24 and (counted := self._counted(hours)) is not None:
            return counted
        since = datetime.now(UTC) - timedelta(hours=hours) if hours > 0 else None
        # The dates round outwards, so last_heard settles which species are
        # really in the window. Their counts still cover the rounded range: that
        # shifts the ranking, never which birds reach the page.
        return _ranked(
            (row["scientific_name"], row["count"])
            for row in self._days(hours)
            if _heard_since(row, since)
        )

    def last_heard(self, hours: float = 24) -> list[str]:
        since = datetime.now(UTC) - timedelta(hours=hours) if hours > 0 else None
        rows = [row for row in self._days(hours) if _heard_since(row, since)]
        newest = sorted(
            rows, key=lambda row: (-_at(row.get("last_heard")).timestamp(), row["scientific_name"])
        )
        return [row["scientific_name"] for row in newest]

    def life_list(self) -> list[Species]:
        try:
            species = [
                Species(row["scientific_name"], _aware(datetime.fromisoformat(row["first_heard"])))
                for row in self._summary()
                if row.get("first_heard")
            ]
        except (KeyError, TypeError, ValueError) as error:
            raise Unavailable(f"unreadable species summary: {error}") from error
        return sorted(species, key=lambda s: (s.first_seen, s.scientific_name))

    def stats(self) -> dict:
        rows = self._summary()  # most detections first, as _merged leaves them
        return {
            "total": sum(row["count"] for row in rows),
            "species": len(rows),
            "last_24h": sum(count for _name, count in self.species_since(24)),
            "top": [
                {
                    "scientific_name": row["scientific_name"],
                    "n": row["count"],
                    "best": row.get("max_confidence"),
                }
                for row in rows[:10]
            ],
        }

    def quiet(self) -> bool:
        """Whether any of its audio sources is in BirdNET-Go's quiet hours."""

        def fetch() -> bool:
            path = "/streams/quiet-hours/status"
            status, _headers, body = self.request(path)
            if status >= 500:
                raise Unavailable(f"GET {path} answered {status}")
            if status != 200:
                # An older BirdNET-Go has none (upstream #2066) or asks for a password
                # first (#2775). Raising would hold the page for good.
                return False
            answer = _loads(body, f"GET {path}")
            active = answer.get("anyActive") if isinstance(answer, dict) else None
            if not isinstance(active, bool):
                raise Unavailable(f"unreadable quiet hours: {active!r}")
            return active

        return self._cached(("quiet",), fetch, probed=False)

    def close(self) -> None:
        """No connection to release: every call is its own request."""


class Configured:
    """The detector the settings name, rebuilt when they name another one.

    A source binds its kind, address and credentials at construction, so the
    render loop, the HTTP server and `languages` hold this wrapper instead and a
    swap reaches all three at once. Nothing may be called out to while the lock
    is held: `languages` expires its own caches by station rather than being told.
    """

    def __init__(self, store: SettingsStore, timeout: float = _TIMEOUT):
        self._store = store
        self._timeout = timeout
        self._lock = threading.Lock()
        self._key: tuple[str, str, str, str] | None = None
        self._source: ApiSource | BirdWeatherSource | None = None

    @property
    def source(self) -> ApiSource | BirdWeatherSource:
        settings = self._store.get()
        kind, url = settings.detector_kind, settings.detector_address
        key = (kind, url, settings.detector_username, settings.detector_password)
        with self._lock:
            if key == self._key and self._source is not None:
                return self._source
            if self._key is not None:
                log.info("Detector is now %s", url)
            self._key, self._source = key, self._build(*key)
            return self._source

    def _build(
        self, kind: str, url: str, username: str, password: str
    ) -> ApiSource | BirdWeatherSource:
        # Read on every expiry rather than bound here: the setting is not part of
        # the key, since a new source is a new `station` and drops the names' cache.
        def hold() -> float:
            return self._store.get().poll_seconds

        if kind == BIRDWEATHER:
            return BirdWeatherSource(url, timeout=self._timeout, hold=hold)
        return ApiSource(url, username, password, timeout=self._timeout, hold=hold)

    def latest(self) -> Detection | None:
        return self.source.latest()

    def recent(self, limit: int = 20) -> list[Detection]:
        return self.source.recent(limit)

    def species_since(self, hours: float = 24) -> list[tuple[str, int]]:
        return self.source.species_since(hours)

    def last_heard(self, hours: float = 24) -> list[str]:
        return self.source.last_heard(hours)

    def life_list(self) -> list[Species]:
        return self.source.life_list()

    def stats(self) -> dict:
        return self.source.stats()

    def quiet(self) -> bool:
        """Whether the detector is in quiet hours. A BirdWeather station has none."""
        source = self.source
        return isinstance(source, ApiSource) and source.quiet()

    def request(
        self,
        path: str,
        method: str = "GET",
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        """BirdNET-Go's own API, which `languages` reads a BirdNET-Go's names
        from. A BirdWeather station has none: see `common_names`."""
        source = self.source
        if not isinstance(source, ApiSource):
            raise Unavailable(f"{source.base_url} serves no BirdNET-Go API")
        return source.request(path, method, headers, params)

    def common_names(self) -> dict[str, dict[str, str]]:
        """A BirdWeather station's names, which `languages` reads instead of
        asking `request`."""
        source = self.source
        if not isinstance(source, BirdWeatherSource):
            raise Unavailable(f"{source.base_url} names its birds through `request`")
        return source.common_names()

    @property
    def kind(self) -> str:
        """Which kind of detector this is, out of `source.DETECTOR_KINDS`."""
        return self.source.kind

    @property
    def base_url(self) -> str:
        return self.source.base_url

    @property
    def station(self) -> str:
        return self.source.station

    def close(self) -> None:
        self.source.close()


# Not the summary: that is the slowest question a large station is asked, and
# the probe only needs any answer.
_DETECTIONS = "/detections/recent"
_NAMES = "/settings/locales"


def _reach(source: ApiSource, path: str, **params: Any) -> tuple[int, str]:
    """(status, failure) for a gated endpoint; status 0 when it was not reached."""
    try:
        return source.request(path, params=params)[0], ""
    except Unavailable as error:
        return 0, str(error)


def _probe_station(url: str) -> tuple[str, str]:
    """BirdWeather stations: "ok" with their names, "partial" when BirdWeather
    has only some of them, "missing" when it has none, or "unreachable". A
    detection is read as well as the names, since the detections are what the
    frame reads."""
    source = BirdWeatherSource(url, timeout=_TIMEOUT)
    try:
        about = source.about()
        source.recent(1)
    except NoSuchStation as error:
        return "missing", str(error)
    except Unavailable as error:
        return "unreachable", str(error)
    named = [
        str(row.get("name") or id_) if row else f"{id_}: no such station"
        for id_, row in about.items()
    ]
    return ("ok" if all(about.values()) else "partial"), ", ".join(named)


def probe(
    url: str, username: str = "", password: str = "", kind: str = BIRDNET_GO
) -> tuple[str, str]:
    """The admin's connection test: (state, detail), state one of "ok", "auth",
    "names" or "unreachable" - or for BirdWeather stations, `_probe_station`'s.

    Two endpoints, because BirdNET-Go gates them differently. PrivateMode covers
    the whole API, but `/settings/*` sits behind authentication whenever any
    provider is enabled at all - so a detector can serve every detection
    anonymously and still refuse the locale list the language menu is built
    from. Testing only the detections would call that frame connected and leave
    the reader wondering why the birds have nothing but scientific names.

    One source for both, so the session the first call logs in serves the second.
    """
    if kind == BIRDWEATHER:
        return _probe_station(url)
    refused = "credentials rejected" if password else NEEDS_PASSWORD
    source = ApiSource(url, username, password)
    status, failure = _reach(source, _DETECTIONS, limit=1)
    if status == 0:
        return "unreachable", failure
    if status == 401:
        return "auth", refused
    if status != 200:
        return "unreachable", f"answered {status}"
    status, failure = _reach(source, _NAMES)
    if status == 200:
        return "ok", ""
    if status == 0:  # gone between the two calls, not holding its locale list back
        return "unreachable", failure
    return "names", refused if status == 401 else f"the locale list answered {status}"
