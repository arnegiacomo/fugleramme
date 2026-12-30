"""What the frame reads off BirdNET-Go's API.

The invariant at the top is the one that matters: a detector that will not answer
raises, and only one that answers with nothing reads as no birds. Getting that
wrong empties the page on the first timeout.
"""

from __future__ import annotations

import json
import logging
import socket
import time as systime
from collections import Counter
from datetime import UTC, datetime, time, timedelta, timezone
from types import SimpleNamespace
from urllib.error import URLError
from urllib.request import urlopen

import pytest

from fugleramme import api, fake
from fugleramme.api import ApiSource, Configured
from fugleramme.settings import Settings, SettingsStore
from fugleramme.source import BIRDWEATHER, Unavailable
from fugleramme.taxa import is_bird

WINDOW = 6
_SUMMARY = "/analytics/species/summary"
BLACKBIRD, TIT = "Turdus merula", "Parus major"


def _raw(url: str, route: str):
    with urlopen(url + api.API + route, timeout=10) as response:
        return json.load(response)


def _asked(source: ApiSource) -> list:
    return [
        source.latest,
        source.life_list,
        source.stats,
        lambda: source.recent(5),
        lambda: source.species_since(WINDOW),
        lambda: source.species_since(24),
        lambda: source.species_since(0),
    ]


def test_a_detector_that_will_not_answer_raises(source):
    for call in _asked(source(down=True)):
        with pytest.raises(Unavailable):
            call()


def test_a_detector_that_is_not_there_raises(detector):
    url, httpd = detector()
    httpd.shutdown()
    httpd.server_close()
    for call in _asked(ApiSource(url)):
        with pytest.raises(Unavailable):
            call()


@pytest.mark.parametrize("route", [_SUMMARY, "/detections/recent"])
@pytest.mark.parametrize(
    "body", [{"data": []}, [None], [{"scientific_name": None, "scientificName": None}]]
)
def test_a_detector_answering_in_an_unknown_shape_raises(monkeypatch, route, body):
    """An error body or a null row, read as birds, would surface as a render
    error rather than as a detector that is not answering."""
    detections = ApiSource("http://detector.invalid")
    monkeypatch.setattr(detections, "_get", lambda path, **_: body if path == route else [])
    with pytest.raises(Unavailable):
        detections.species_since(0) if route == _SUMMARY else detections.latest()


def test_a_detector_with_no_birds_reads_as_empty(source):
    quiet = source(count=0)
    assert quiet.species_since(24) == []
    assert quiet.species_since(WINDOW) == []
    assert quiet.life_list() == []
    assert quiet.latest() is None


def test_species_are_ranked_by_count_then_name(source):
    counts = [count for _name, count in source().species_since(0)]
    assert counts == sorted(counts, reverse=True)


def test_a_sub_day_window_is_counted_from_the_feed_without_false_positives(detector):
    url, _httpd = detector(count=300, seed=4)
    since = datetime.now(UTC) - timedelta(hours=WINDOW)
    rows = [
        row
        for row in _raw(url, "/detections/recent?limit=1000")
        if datetime.fromisoformat(f"{row['date']}T{row['time']}").astimezone() >= since
    ]
    assert any(row["verified"] == "false_positive" for row in rows)  # else this proves nothing

    # The station hears non-birds too, and the source drops them.
    heard = Counter(
        row["scientificName"]
        for row in rows
        if row["verified"] != "false_positive" and is_bird(row["scientificName"])
    )
    assert ApiSource(url).species_since(WINDOW) == sorted(
        heard.items(), key=lambda pair: (-pair[1], pair[0])
    )


def test_a_sub_day_window_holds_less_than_the_day_around_it(source):
    detections = source(count=300, seed=4)
    assert sum(n for _, n in detections.species_since(WINDOW)) < sum(
        n for _, n in detections.species_since(24)
    )


def test_the_feed_and_the_summary_agree_on_the_newest_call(detector):
    url, _httpd = detector()
    heard = max(datetime.fromisoformat(row["last_heard"]) for row in _raw(url, _SUMMARY))
    newest = ApiSource(url).latest()
    assert newest is not None and newest.detected_at == heard


def _feed_row(stamp: str, **extra) -> dict:
    day, clock = stamp[:19].split("T")
    return {"date": day, "time": clock, "scientificName": BLACKBIRD, **extra}


@pytest.mark.skipif(not hasattr(systime, "tzset"), reason="needs time.tzset")
def test_each_detection_keeps_its_own_offset(monkeypatch):
    """A feed spanning a daylight-saving change holds rows an hour apart in
    offset; one offset for all of them would put the older ones an hour out.
    The frame sits in another zone, so the wall clock alone cannot pass."""
    detections = ApiSource("http://detector.invalid")
    stamps = ["2026-10-25T09:00:00+01:00", "2026-10-24T20:00:00+02:00"]
    monkeypatch.setattr(detections, "_feed", lambda _: [_feed_row(s, timestamp=s) for s in stamps])
    monkeypatch.setattr(detections, "_summary", lambda *_: pytest.fail("the feed needs no summary"))
    monkeypatch.setenv("TZ", "Asia/Bangkok")
    systime.tzset()
    try:
        heard = [d.detected_at for d in detections.recent()]
    finally:
        monkeypatch.undo()
        systime.tzset()
    assert heard == [datetime.fromisoformat(s) for s in stamps]


def test_a_detection_without_a_timestamp_is_read_in_the_frames_zone(monkeypatch):
    """BirdNET-Go before 20260321 sends only the wall clock."""
    detections = ApiSource("http://detector.invalid")
    monkeypatch.setattr(detections, "_feed", lambda _: [_feed_row("2026-07-01T10:00:00")])
    (heard,) = detections.recent()
    assert heard.detected_at == datetime(2026, 7, 1, 10).astimezone()


def test_a_repeated_question_is_answered_without_asking_again(detector):
    url, httpd = detector()
    detections = ApiSource(url)
    first = detections.species_since(0)

    httpd.shutdown()
    httpd.server_close()
    assert detections.species_since(0) == first  # the TTL cache, not a second round trip


@pytest.mark.parametrize("hours", [0, 24])
def test_a_slow_answer_is_held_for_longer(detector, monkeypatch, hours):
    """A station that takes seconds over its all-time summary would otherwise be
    asked for it again on every tick of the render loop. A day's summary is held
    past the newest row, which its dates are read off."""
    url, _httpd = detector()
    now = [0.0]
    monkeypatch.setattr(api, "time", SimpleNamespace(monotonic=lambda: now[0]))
    detections = ApiSource(url)
    get = detections._get

    def slow(*args, **kwargs):
        now[0] += 6
        return get(*args, **kwargs)

    def refuse(*args, **kwargs):
        raise AssertionError("asked the detector again while the slow answer was held")

    monkeypatch.setattr(detections, "_get", slow)
    first = detections.species_since(hours)

    now[0] += 56
    monkeypatch.setattr(detections, "_get", refuse)
    assert detections.species_since(hours) == first

    now[0] += 20
    monkeypatch.setattr(detections, "_get", get)
    assert detections.species_since(hours) == first


def test_an_answer_past_its_time_is_forgotten(monkeypatch):
    """A window's dates move on daily, so a frame left running for months would
    otherwise keep every day's summary."""
    now = [0.0]
    monkeypatch.setattr(api, "time", SimpleNamespace(monotonic=lambda: now[0]))
    detections = ApiSource("http://detector.invalid")
    detections._cached(("summary", "2026-10-18", "2026-10-19"), list, probed=False)
    now[0] += 3600
    detections._cached(("summary", "2026-10-19", "2026-10-20"), list, probed=False)
    assert list(detections._cache) == [("summary", "2026-10-19", "2026-10-20")]


def _clock(monkeypatch) -> list[float]:
    now = [0.0]
    monkeypatch.setattr(api, "time", SimpleNamespace(monotonic=lambda: now[0]))
    return now


def _counted(monkeypatch, detections: ApiSource) -> list[tuple[str, int | None]]:
    """Every request the source sends from here on, as (path, limit)."""
    asked: list[tuple[str, int | None]] = []
    get = detections._get

    def counted(path, **params):
        asked.append((path, params.get("limit")))
        return get(path, **params)

    monkeypatch.setattr(detections, "_get", counted)
    return asked


_PROBE = ("/detections/recent", 1)


def test_an_answer_past_its_hold_stands_while_nothing_new_is_heard(detector, monkeypatch):
    """One row instead of the feed and the summary: tens of KB saved per tick."""
    url, _httpd = detector()
    now = _clock(monkeypatch)
    detections = ApiSource(url)
    first = detections.species_since(WINDOW)
    asked = _counted(monkeypatch, detections)

    now[0] += api._TTL + 1
    assert detections.species_since(WINDOW) == first
    assert asked == [_PROBE]


def test_a_new_detection_is_asked_for(detector, monkeypatch):
    rows = fake.generate(40, 1)
    url, _httpd = detector(rows)
    now = _clock(monkeypatch)
    detections = ApiSource(url)
    before = dict(detections.species_since(WINDOW)).get(TIT, 0)

    rows.insert(0, _row(rows[0].id + 1, datetime.now().astimezone(), TIT))
    now[0] += api._TTL + 1
    assert dict(detections.species_since(WINDOW))[TIT] == before + 1


def test_an_unchanged_answer_is_asked_for_again_after_a_while(detector, monkeypatch):
    """Marking a detection a false positive, or deleting one, leaves the newest
    alone: without a limit the page would hold it until the next bird."""
    url, _httpd = detector()
    now = _clock(monkeypatch)
    detections = ApiSource(url)
    detections.species_since(WINDOW)
    asked = _counted(monkeypatch, detections)

    now[0] += api._UNCHANGED_FOR
    detections.species_since(WINDOW)
    assert ("/detections/recent", api._WINDOW_SCAN) in asked


def test_the_hold_keeps_answers_without_asking(detector, monkeypatch):
    """`Settings.poll_seconds`: a detector on mobile data is asked nothing at all
    until it runs out, the probe included."""
    url, _httpd = detector()
    now = _clock(monkeypatch)
    detections = ApiSource(url, hold=lambda: 60)
    first = detections.species_since(WINDOW)
    asked = _counted(monkeypatch, detections)

    now[0] += 59
    assert detections.species_since(WINDOW) == first
    assert asked == []

    now[0] += 2
    assert detections.species_since(WINDOW) == first
    assert asked == [_PROBE]


def test_a_hold_past_the_probes_limit_never_probes(detector, monkeypatch):
    url, _httpd = detector()
    now = _clock(monkeypatch)
    detections = ApiSource(url, hold=lambda: api._UNCHANGED_FOR)
    detections.species_since(WINDOW)
    asked = _counted(monkeypatch, detections)

    now[0] += api._UNCHANGED_FOR
    detections.species_since(WINDOW)
    assert asked and _PROBE not in asked


def test_a_failure_is_asked_again_soon_whatever_the_hold(detector, monkeypatch):
    """A detector back from its own update must not wait out the hold."""
    url, _httpd = detector(down=True)
    now = _clock(monkeypatch)
    detections = ApiSource(url, hold=lambda: 900)
    with pytest.raises(Unavailable):
        detections.species_since(WINDOW)
    asked = _counted(monkeypatch, detections)

    now[0] += api._TTL
    with pytest.raises(Unavailable):
        detections.species_since(WINDOW)
    assert asked


_FEED = "/detections/recent"


def test_a_shorter_feed_is_cut_from_a_longer_one(detector, monkeypatch):
    """The window's count and the latest bird read one download, not two."""
    url, _httpd = detector()
    detections = ApiSource(url)
    detections.species_since(WINDOW)
    asked = _counted(monkeypatch, detections)

    alone = ApiSource(url)
    assert detections.recent(500) == alone.recent(500)
    assert detections.latest() == alone.latest()
    assert asked == []


def test_only_the_longest_feed_is_asked_for_once_it_is_known(detector, monkeypatch):
    """Whichever length is asked for first: the kiosk asks the shorter one
    before the window's, the loop after."""
    rows = fake.generate(40, 1)
    url, _httpd = detector(rows)
    now = _clock(monkeypatch)
    detections = ApiSource(url)
    detections.latest(), detections.recent(500), detections.species_since(WINDOW)
    asked = _counted(monkeypatch, detections)

    rows.insert(0, _row(rows[0].id + 1, datetime.now().astimezone(), TIT))
    now[0] += api._TTL + 1
    detections.latest(), detections.recent(500), detections.species_since(WINDOW)
    assert asked == [_PROBE, (_FEED, api._WINDOW_SCAN)]


def test_a_feed_length_no_longer_asked_for_is_forgotten(detector, monkeypatch):
    """A lookback saved back to a day or more must not keep the longer download."""
    url, _httpd = detector()
    now = _clock(monkeypatch)
    detections = ApiSource(url)
    detections.species_since(WINDOW)
    asked = _counted(monkeypatch, detections)

    now[0] += api._SCANS_FOR
    detections.latest()
    assert (_FEED, api._LATEST_SCAN) in asked
    assert (_FEED, api._WINDOW_SCAN) not in asked


def test_a_feed_of_another_length_never_takes_the_page_back(detector, monkeypatch):
    """A shorter feed fetched before a new bird is still inside a long hold when
    the longer one stops being asked for."""
    rows = fake.generate(40, 1)
    url, _httpd = detector(rows)
    now = _clock(monkeypatch)
    detections = ApiSource(url, hold=lambda: 900)
    detections.recent(500)

    new = _row(rows[0].id + 1, datetime.now().astimezone(), TIT)
    rows.insert(0, new)
    detections.species_since(WINDOW)
    assert detections.recent(500)[0].id == new.id

    now[0] += api._SCANS_FOR
    assert detections.recent(500)[0].id == new.id


def test_a_feed_that_ran_out_is_still_spotted_under_a_longer_one(detector, monkeypatch, caplog):
    now = datetime.now().astimezone()
    rows = [_row(4 - i, now - timedelta(minutes=i + 1), BLACKBIRD) for i in range(3)]
    rows.append(_row(1, now - timedelta(minutes=4), TIT))
    url, _httpd = detector(rows=rows)
    monkeypatch.setattr(api, "_WINDOW_SCAN", 3)  # truncated one row short of the tit
    detections = ApiSource(url)
    detections.recent(10)

    with caplog.at_level(logging.WARNING):
        assert detections.species_since(WINDOW) == [(BLACKBIRD, 3), (TIT, 1)]
    assert "do not reach" in caplog.text


def test_a_longest_feed_that_fails_fails_the_shorter_ones_with_it(detector, monkeypatch):
    """One download serves them all, so they share its failure until the longest
    is no longer asked for."""
    url, _httpd = detector()
    now = _clock(monkeypatch)
    detections = ApiSource(url)
    get = detections._get

    def refused(path, **params):
        if params.get("limit") == api._WINDOW_SCAN:
            raise Unavailable("too slow")
        return get(path, **params)

    monkeypatch.setattr(detections, "_get", refused)
    with pytest.raises(Unavailable):
        detections.species_since(WINDOW)
    with pytest.raises(Unavailable):
        detections.latest()

    now[0] += api._SCANS_FOR
    assert detections.latest() is not None


def test_a_station_slow_to_answer_is_not_called_unreachable():
    """It is answering, slowly: "unreachable" would send the reader to check an
    address that is fine."""
    with socket.create_server(("127.0.0.1", 0)) as silent:
        url = f"http://127.0.0.1:{silent.getsockname()[1]}"
        with pytest.raises(Unavailable, match="did not answer within 0.2s") as raised:
            ApiSource(url, timeout=0.2).species_since(0)
    assert "unreachable" not in str(raised.value)


@pytest.mark.parametrize("hold", [0, 900])  # 900 s asks no `_newest` first
def test_a_silent_station_costs_one_timeout_for_every_question(monkeypatch, hold):
    """The admin asks for birds and languages both, and it is where a wrong address
    is corrected."""
    now = _clock(monkeypatch)
    asked = []

    def hang(request, timeout):
        asked.append(request.full_url)
        now[0] += timeout
        raise URLError(TimeoutError())

    detections = ApiSource("http://detector.invalid", timeout=30, hold=lambda: hold)
    monkeypatch.setattr(detections, "_opener", SimpleNamespace(open=hang))
    questions = [
        lambda: detections.species_since(WINDOW),
        detections.life_list,
        lambda: detections.request("/settings/locales"),
    ]
    for ask in questions:
        with pytest.raises(Unavailable, match="did not answer"):
            ask()
        now[0] += api._TTL
    assert len(asked) == 1

    now[0] += 30
    with pytest.raises(Unavailable):
        detections.life_list()
    assert len(asked) == 2


def test_a_question_that_times_out_stops_the_others_only_after_a_silence(detector, monkeypatch):
    """The all-time summary of a large station can take longer than the timeout."""
    url, _httpd = detector()
    now = _clock(monkeypatch)
    detections = ApiSource(url, timeout=30)
    answer = detections._opener.open

    def slow(request, timeout):
        if "summary" in request.full_url:
            now[0] += timeout
            raise URLError(TimeoutError())
        return answer(request, timeout=timeout)

    monkeypatch.setattr(detections, "_opener", SimpleNamespace(open=slow))
    feed, summary = "/detections/recent", "/analytics/species/summary"
    detections.request(feed)
    now[0] += 29
    with pytest.raises(Unavailable):
        detections.request(summary)
    detections.request(feed)

    now[0] += 31
    for path in (summary, feed):
        with pytest.raises(Unavailable):
            detections.request(path)


def test_a_private_detector_needs_credentials(source):
    with pytest.raises(Unavailable):
        source(password="hunter2").species_since(0)


def test_bad_credentials_fail_rather_than_retry_forever(detector):
    url, _httpd = detector(password="hunter2")
    with pytest.raises(Unavailable):
        ApiSource(url, "birdnet", "wrong").species_since(0)


def _sessions(httpd) -> set:
    """The fake holds its sessions in a closure - expiring one is the only way to
    make a live source meet a 401 mid-run."""
    cells = httpd.RequestHandlerClass._authorized.__closure__
    return next(cell.cell_contents for cell in cells if isinstance(cell.cell_contents, set))


def test_a_lapsed_session_is_renewed_once(detector):
    url, httpd = detector(password="hunter2")
    detections = ApiSource(url, "birdnet", "hunter2")
    assert detections.species_since(0)  # 401, log in, ask again

    _sessions(httpd).clear()  # BirdNET-Go restarted under us
    detections._cache.clear()
    assert detections.species_since(0)


def _row(id_: int, at: datetime, name: str) -> fake.Detection:
    return fake.Detection(id_, at, name, 0.9, False)


@pytest.mark.skipif(not hasattr(systime, "tzset"), reason="needs time.tzset")
@pytest.mark.parametrize(
    ("frame", "station", "age"),
    [("Etc/GMT+12", 13, 1), ("Etc/GMT-13", -12, 23)],  # POSIX signs: UTC-12 and UTC+13
    ids=["ahead", "behind"],
)
def test_a_day_window_holds_whatever_day_the_station_is_on(
    detector, monkeypatch, frame, station, age
):
    """The two zones are 25 hours apart, so the bird is dated outside the frame's
    own two days at any time of day."""
    heard = datetime.now(timezone(timedelta(hours=station))) - timedelta(hours=age)
    url, _httpd = detector(rows=[_row(1, heard, BLACKBIRD)])
    monkeypatch.setenv("TZ", frame)
    systime.tzset()
    try:
        assert ApiSource(url).species_since(24) == [(BLACKBIRD, 1)]
        assert ApiSource(url).last_heard(24) == [BLACKBIRD]
    finally:
        monkeypatch.undo()
        systime.tzset()


@pytest.mark.skipif(not hasattr(systime, "tzset"), reason="needs time.tzset")
def test_a_day_window_reaches_back_over_the_hour_the_clocks_skip(detector, monkeypatch):
    """At 00:30 in New York, the night after its clocks went forward, 24 hours
    ago was 23:30 two dates back. The day before that is not asked for."""

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 3, 9, 4, 30, tzinfo=UTC).astimezone(tz)

    heard = [
        ("2026-03-08T23:30:00-04:00", BLACKBIRD),
        ("2026-03-07T23:45:00-05:00", TIT),
        ("2026-03-06T23:00:00-05:00", TIT),
    ]
    rows = [_row(3 - i, datetime.fromisoformat(at), name) for i, (at, name) in enumerate(heard)]
    url, _httpd = detector(rows=rows)
    monkeypatch.setattr(api, "datetime", Clock)
    monkeypatch.setenv("TZ", "America/New_York")
    systime.tzset()
    try:
        assert ApiSource(url).species_since(24) == [(TIT, 1), (BLACKBIRD, 1)]
    finally:
        monkeypatch.undo()
        systime.tzset()


def test_a_day_window_drops_a_bird_heard_before_the_cutoff(detector):
    """The summary filters on whole dates, so its range reaches back past the
    cutoff: untrimmed, a bird last heard in the small hours of yesterday would
    sit on a page the frame calls today."""
    now = datetime.now().astimezone()
    stale = datetime.combine(now.date() - timedelta(days=1), time(), now.tzinfo)
    url, _httpd = detector(rows=[_row(2, now - timedelta(hours=1), BLACKBIRD), _row(1, stale, TIT)])

    ranged = _raw(url, f"{_SUMMARY}?start_date={stale:%Y-%m-%d}")
    assert {row["scientific_name"] for row in ranged} == {
        BLACKBIRD,
        TIT,
    }  # the date range holds both

    assert ApiSource(url).species_since(24) == [(BLACKBIRD, 1)]
    assert ApiSource(url).species_since(0) == [(TIT, 1), (BLACKBIRD, 1)]  # all time keeps it


def test_last_heard_orders_the_window_by_its_latest_call(detector):
    now = datetime.now().astimezone()
    stale = datetime.combine(now.date() - timedelta(days=1), time(), now.tzinfo)
    url, _httpd = detector(
        rows=[
            _row(4, now - timedelta(minutes=5), TIT),
            _row(3, now - timedelta(minutes=30), BLACKBIRD),
            _row(2, now - timedelta(minutes=40), BLACKBIRD),
            _row(1, stale, "Erithacus rubecula"),
        ]
    )

    assert ApiSource(url).last_heard(24) == [TIT, BLACKBIRD]


def test_a_summary_stamped_without_an_offset_is_read_in_the_frames_zone(
    detector, monkeypatch, caplog
):
    """BirdNET-Go before 20260712 stamped the summary bare. Compared against an
    aware cutoff that raised, and the service died before its first render."""
    dated, stamped = fake.summary, fake.detections

    def unstamped(rows, limit=10):
        return [
            {key: value for key, value in row.items() if key != "timestamp"}
            for row in stamped(rows, limit)
        ]

    def bare(rows, start="", end="", limit=0):
        return [
            {**row, "first_heard": row["first_heard"][:19], "last_heard": row["last_heard"][:19]}
            for row in dated(rows, start, end, limit)
        ]

    monkeypatch.setattr(fake, "summary", bare)
    monkeypatch.setattr(fake, "detections", unstamped)
    heard = datetime.now().astimezone().replace(microsecond=0) - timedelta(hours=1)
    url, _httpd = detector(rows=[_row(1, heard, BLACKBIRD)])
    source = ApiSource(url)

    with caplog.at_level(logging.WARNING):
        assert source.species_since(24) == [(BLACKBIRD, 1)]
        assert source.life_list()[0].first_seen == heard
        assert source.stats()["last_24h"] == 1
    assert caplog.text.count("without a UTC offset") == 1


@pytest.mark.skipif(not hasattr(systime, "tzset"), reason="needs time.tzset")
def test_a_bare_stamp_takes_its_own_seasons_offset(monkeypatch):
    monkeypatch.setenv("TZ", "Europe/Oslo")
    systime.tzset()
    try:
        summer = api._time("2026-07-01T23:30:00")
        winter = api._time("2026-01-01T23:30:00")
    finally:
        monkeypatch.undo()
        systime.tzset()
    assert summer is not None and summer.utcoffset() == timedelta(hours=2)
    assert winter is not None and winter.utcoffset() == timedelta(hours=1)


def test_a_window_the_feed_cannot_reach_falls_back_to_the_summary(detector, monkeypatch, caplog):
    """A busy feeder can fill the feed inside the window. Counting what came
    back would drop the species below the cut without saying so, and the
    day-shaped summary is over-inclusive at worst."""
    now = datetime.now().astimezone()
    rows = [_row(4 - i, now - timedelta(minutes=i + 1), BLACKBIRD) for i in range(3)]
    rows.append(_row(1, now - timedelta(minutes=4), TIT))
    url, _httpd = detector(rows=rows)

    with caplog.at_level(logging.WARNING):
        monkeypatch.setattr(api, "_WINDOW_SCAN", 3)  # truncated one row short of the tit
        assert ApiSource(url).species_since(WINDOW) == [(BLACKBIRD, 3), (TIT, 1)]
        assert "do not reach" in caplog.text

        caplog.clear()
        monkeypatch.setattr(api, "_WINDOW_SCAN", 10)  # the whole feed fits, so no alarm
        assert ApiSource(url).species_since(WINDOW) == [(BLACKBIRD, 3), (TIT, 1)]
        assert not caplog.text


def test_a_full_feed_of_bats_falls_back_to_the_summary(detector, caplog):
    now = datetime.now().astimezone()
    rows = [
        _row(api._WINDOW_SCAN + 1 - i, now - timedelta(seconds=i), "Pipistrellus pipistrellus")
        for i in range(api._WINDOW_SCAN)
    ]
    rows.append(_row(1, now - timedelta(hours=1), BLACKBIRD))
    url, _httpd = detector(rows=rows)

    with caplog.at_level(logging.WARNING):
        assert ApiSource(url).species_since(WINDOW) == [(BLACKBIRD, 1)]
    assert "do not reach" in caplog.text


@pytest.mark.parametrize("birds", [[], [BLACKBIRD]], ids=["no birds", "one bird"])
def test_a_full_feed_of_bats_that_reaches_the_cutoff_is_counted(
    detector, monkeypatch, caplog, birds
):
    """The feed's oldest row says how far it reaches, not its oldest bird."""
    now = datetime.now().astimezone()
    names = [*birds, *["Pipistrellus pipistrellus"] * 3]
    rows = [_row(9 - i, now - timedelta(hours=1 + 3 * i), name) for i, name in enumerate(names)]
    url, _httpd = detector(rows=rows)
    monkeypatch.setattr(api, "_WINDOW_SCAN", len(rows))

    with caplog.at_level(logging.WARNING):
        assert ApiSource(url).species_since(WINDOW) == [(name, 1) for name in birds]
    assert not caplog.text


def test_a_full_feed_ending_in_an_unreadable_row_raises(monkeypatch):
    detections = ApiSource("http://detector.invalid")
    monkeypatch.setattr(api, "_WINDOW_SCAN", 1)
    monkeypatch.setattr(
        detections, "_feed", lambda _: [{"scientificName": "Pipistrellus pipistrellus"}]
    )
    with pytest.raises(Unavailable, match="unreadable"):
        detections.species_since(WINDOW)


def test_an_unreachable_detector_is_only_asked_once_a_tick(detector, monkeypatch):
    """A hostname that will not resolve costs a DNS timeout per call, and one
    admin page makes five. The TTL has to hold the failure, not just the answer."""
    url, httpd = detector()
    httpd.shutdown()
    httpd.server_close()
    detections = ApiSource(url)

    with pytest.raises(Unavailable):
        detections.species_since(0)

    def refuse():
        raise AssertionError("asked the detector again inside the TTL")

    monkeypatch.setattr(detections, "_get", lambda *a, **k: refuse())
    with pytest.raises(Unavailable):
        detections.species_since(0)


def test_the_login_sends_birdnet_gos_own_client_id_when_none_is_configured(detector, monkeypatch):
    """BirdNET-Go prompts for a password alone but its login rejects an empty
    username, matching what it is given against `security.basicauth.clientid`.
    So the admin asks for no username and the frame sends that id."""
    url, _httpd = detector(password="hunter2")
    sent = []
    opened = api.ApiSource._open

    def record(self, url_, method="GET", headers=None, data=None):
        if data:
            sent.append(json.loads(data))
        return opened(self, url_, method, headers, data)

    monkeypatch.setattr(api.ApiSource, "_open", record)
    source = api.ApiSource(url, "", "hunter2")  # a password, no username

    assert source.species_since(24) is not None  # the fake 400s an empty username
    assert [payload["username"] for payload in sent] == [api.CLIENT_ID]


def test_a_rejected_login_leaves_the_401_that_provoked_it(detector, caplog):
    """The connection test reads that 401 as "credentials rejected". The login's
    own words would name a client id the reader never entered, so they go to the
    log instead."""
    url, _httpd = detector(password="hunter2")
    source = api.ApiSource(url, "", "wrong")

    with caplog.at_level(logging.WARNING):
        assert source.request(_SUMMARY)[0] == 401
    assert "401" in caplog.text


def test_a_response_header_is_found_whatever_case_it_arrived_in(detector):
    """BirdNET-Go spells it "Etag". Read off a plain dict keyed as it came, the
    frame would never send If-None-Match and would re-fetch every dictionary."""
    url, _httpd = detector()
    _status, headers, _body = api.ApiSource(url).request("/species/dictionary/nb")
    assert headers["etag"]


# -- a reclassified species ---------------------------------------------------
#
# BirdNET-Go rewrites a scientific name to its current form as it stores a
# detection but leaves rows it already stored alone, so a station upgraded
# across a reclassification serves one bird as two species, forever.

JACKDAW_WAS, JACKDAW_IS = "Corvus monedula", "Coloeus monedula"


def _split_station(old: int, new: int) -> list[fake.Detection]:
    """`old` detections filed before the detector was upgraded, `new` after."""
    now = datetime.now().astimezone()
    rows = [
        fake.Detection(
            id=i,
            at=now - timedelta(days=180 if name == JACKDAW_WAS else 0, minutes=i),
            scientific_name=name,
            confidence=0.8,
            false_positive=False,
        )
        for i, name in enumerate([JACKDAW_WAS] * old + [JACKDAW_IS] * new, start=1)
    ]
    return sorted(rows, key=lambda row: row.at, reverse=True)


def test_a_reclassified_species_is_one_bird(source):
    heard = source(rows=_split_station(old=12, new=3))
    assert heard.species_since(0) == [(JACKDAW_IS, 15)]
    assert [s.scientific_name for s in heard.life_list()] == [JACKDAW_IS]
    assert heard.stats()["species"] == 1


def test_a_reclassified_species_keeps_its_first_ever_date(source):
    """The plate would otherwise date the bird to the day the detector was
    upgraded and call a resident the newest arrival."""
    heard = source(rows=_split_station(old=12, new=3))
    first = heard.life_list()[0].first_seen
    assert (datetime.now().astimezone() - first) > timedelta(days=90)


def test_the_feed_reports_a_reclassified_species_under_its_current_name(source):
    heard = source(rows=_split_station(old=12, new=3))
    assert {d.scientific_name for d in heard.recent(50)} == {JACKDAW_IS}


def _answering(source, monkeypatch, status: int, body: bytes) -> ApiSource:
    monkeypatch.setattr(source, "request", lambda _path: (status, {}, body))
    return source


@pytest.mark.parametrize(
    ("status", "body", "quiet"),
    [
        (200, b'{"anyActive": true}', True),
        (200, b'{"anyActive": false}', False),
        (404, b'{"message": "Not Found"}', False),  # from before it had quiet hours
        (401, b"{}", False),  # or before it told them without a password
    ],
)
def test_quiet_hours_are_what_the_detector_says(source, monkeypatch, status, body, quiet):
    assert _answering(source(), monkeypatch, status, body).quiet() is quiet


@pytest.mark.parametrize(
    ("status", "body"),
    [
        (200, b"{}"),
        (200, b"[]"),
        (200, b"null"),
        (200, b'{"anyActive": null}'),
        (200, b'{"anyActive": "false"}'),
        (200, b"<html>"),
        (502, b"<html>"),
    ],
)
def test_quiet_hours_that_cannot_be_read_raise(source, monkeypatch, status, body):
    with pytest.raises(Unavailable):
        _answering(source(), monkeypatch, status, body).quiet()


def test_only_a_birdnet_go_has_quiet_hours(source, tmp_path):
    assert source().quiet() is False  # the real answer's shape
    store = SettingsStore(tmp_path / "s.json", Settings(detector_kind=BIRDWEATHER))
    assert Configured(store).quiet() is False
