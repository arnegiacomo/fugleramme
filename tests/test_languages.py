"""Species-name languages: what the admin may offer, and what a name reads as.
BirdNET-Go's API is faked - the invariants are the code mapping, the caching and
the fallbacks, none of which need a container."""

from __future__ import annotations

import json
import threading
import time
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from fugleramme import birdweather, fake, languages
from fugleramme.api import ApiSource, Configured
from fugleramme.birdweather import BirdWeatherSource
from fugleramme.languages import (
    NONE,
    SCIENTIFIC,
    STATION,
    STATION_NAME,
    Namer,
    catalog,
    dictionary,
    namer,
    ordered,
)
from fugleramme.settings import Settings, SettingsStore
from fugleramme.source import BIRDNET_GO, BIRDWEATHER
from fugleramme.web.admin import _language_options

NB = "nb"  # the fake's own dictionary code
# Before any detector answers, and after one that only answered, with STATION
# unnamed while birdnet.locale is unknown.
UNHEARD = {SCIENTIFIC: "Scientific"}
BARE = {**UNHEARD, STATION: STATION_NAME}

# A slice of the real /api/v2/settings/locales: region variants, and "no" for
# the dictionary's "nb".
LOCALES = {
    "el": "Greek",
    "en-uk": "English (UK)",
    "en-us": "English (US)",
    "no": "Norwegian",
    "pt": "Portuguese",
    "pt-br": "Brazilian Portuguese",
    "sv": "Swedish",
}

NAMES = {"nb": {"Turdus merula": "svarttrost", "Acanthis hornemanni": "Arctic Redpoll"}}


def _api(monkeypatch, locales=LOCALES, names=NAMES, etag="v1", status=200):
    """Stand in for BirdNET-Go at the transport, so everything above it - the
    JSON, the ETag, the codes - is the frame's own. `locales=None` is a detector
    that cannot be reached; `status` is what it answers for the locale list.
    Returns the list of (path, If-None-Match) asked for."""
    fetched = []

    def request(path, method="GET", headers=None):
        tag = (headers or {}).get("If-None-Match", "")
        fetched.append((path, tag))
        body = b""
        if path.endswith("/settings/locales"):
            if locales is None:
                return None
            return status, {}, json.dumps(locales).encode()
        code = path.rsplit("/", 1)[1]
        if code not in names:
            return 404, {}, body
        if tag == etag:  # keyed lowercase, as api._open normalises what arrives
            return 304, {"etag": etag}, body
        return 200, {"etag": etag}, json.dumps(names[code]).encode()

    monkeypatch.setattr(languages, "_request", request)
    return fetched


def test_only_locales_with_a_dictionary_are_offered(monkeypatch, tmp_path):
    _api(monkeypatch, names={"nb": {}, "sv": {}})

    # Greek and Portuguese are listed by BirdNET-Go but have no dictionary.
    assert catalog(tmp_path) == {**BARE, "nb": "Norwegian", "sv": "Swedish"}


def test_dictionary_codes_are_resolved_from_the_locale_list(monkeypatch, tmp_path):
    _api(monkeypatch, names={"en": {}, "pt": {}})

    # "en-uk"/"en-us" both answer as "en", once, and unqualified; "pt-br" is
    # already covered by "pt".
    assert catalog(tmp_path) == {**BARE, "en": "English", "pt": "Portuguese"}


def test_the_frames_own_languages_are_offered_first(monkeypatch, tmp_path):
    _api(monkeypatch, names={"nb": {}, "sv": {}, "en": {}, "pt": {}})

    assert [code for code, _name in ordered(catalog(tmp_path))] == [
        SCIENTIFIC,
        STATION,
        "en",
        "nb",
        "pt",
        "sv",  # then alphabetical by display name
    ]


def test_unreachable_birdnet_go_leaves_only_the_scientific_name(monkeypatch, tmp_path):
    _api(monkeypatch, locales=None, names={})

    assert catalog(tmp_path) == UNHEARD
    assert namer("nb", SCIENTIFIC, tmp_path).label("Turdus merula") == "Turdus merula"


def test_both_caches_survive_a_restart_with_birdnet_go_down(monkeypatch, tmp_path):
    _api(monkeypatch)
    assert "nb" in catalog(tmp_path)
    assert dictionary("nb", tmp_path)[0]["Turdus merula"] == "svarttrost"

    # A fresh process (empty in-memory caches) against a stopped container.
    monkeypatch.setattr(languages, "_catalog", None)
    monkeypatch.setattr(languages, "_dicts", {})
    _api(monkeypatch, locales=None, names={})

    assert "nb" in catalog(tmp_path)
    assert dictionary("nb", tmp_path)[0]["Turdus merula"] == "svarttrost"


def test_an_expired_dictionary_is_revalidated_not_refetched(monkeypatch, tmp_path):
    fetched = _api(monkeypatch)
    names, etag = dictionary("nb", tmp_path)
    languages._dicts["nb"] = (0.0, languages._station(), etag, names)  # deadline passed

    assert dictionary("nb", tmp_path) == (names, etag)
    # Asked again, but with the ETag - so a 304, not the whole dictionary.
    assert fetched[-1] == ("/species/dictionary/nb", "v1")


def test_a_fresh_dictionary_is_served_without_a_request(monkeypatch, tmp_path):
    fetched = _api(monkeypatch)
    dictionary("nb", tmp_path)
    before = len(fetched)

    dictionary("nb", tmp_path)
    assert len(fetched) == before


def test_the_second_language_follows_in_parentheses(monkeypatch, tmp_path):
    _api(monkeypatch)
    name_of = namer("nb", SCIENTIFIC, tmp_path)

    assert name_of.label("Turdus merula") == "Svarttrost\n(Turdus merula)"
    assert name_of.inline("Turdus merula") == "Svarttrost (Turdus merula)"


def test_a_common_name_is_capitalized_for_the_label(monkeypatch, tmp_path):
    _api(monkeypatch)
    # Lowercase in the dictionary, capitalized on the label.
    assert namer("nb", NONE, tmp_path).label("Turdus merula") == "Svarttrost"


def test_a_name_the_dictionary_lacks_falls_back_to_the_scientific_one(monkeypatch, tmp_path):
    _api(monkeypatch)
    name_of = namer("nb", NONE, tmp_path)

    assert name_of.label("Pica pica") == "Pica pica"
    # BirdNET-Go's own English fallback is passed through as it comes.
    assert name_of.label("Acanthis hornemanni") == "Arctic Redpoll"


def test_a_second_language_that_repeats_the_first_is_dropped(monkeypatch, tmp_path):
    _api(monkeypatch)

    assert namer("nb", "nb", tmp_path).label("Turdus merula") == "Svarttrost"
    # Same name for a different reason: nothing in nb, so both read scientific.
    assert namer("nb", SCIENTIFIC, tmp_path).label("Pica pica") == "Pica pica"


def test_no_language_is_a_bare_scientific_name(monkeypatch, tmp_path):
    _api(monkeypatch)
    name_of = namer(SCIENTIFIC, NONE, tmp_path)

    assert name_of.label("Turdus merula") == "Turdus merula"
    assert name_of.key == (SCIENTIFIC, NONE, ())  # nothing to load, nothing to invalidate


def test_the_render_key_changes_when_a_dictionary_does(monkeypatch, tmp_path):
    _api(monkeypatch)
    before = namer("nb", NONE, tmp_path).key

    monkeypatch.setattr(languages, "_dicts", {})
    _api(monkeypatch, names={"nb": {"Turdus merula": "ny svarttrost"}}, etag="v2")

    assert namer("nb", NONE, tmp_path).key != before


def test_a_language_birdnet_go_is_not_serving_stays_selectable():
    # A stopped container must not silently reset the frame's saved language.
    offered = [(SCIENTIFIC, "Scientific")]

    assert ("nb", "nb (unavailable)") in _language_options(offered, "nb")
    assert NONE not in dict(_language_options(offered, SCIENTIFIC))
    assert (NONE, "None") in _language_options(offered, NONE, optional=True)


def test_names_come_through_the_detectors_own_session(detector, tmp_path):
    """PrivateMode gates the locale list too, so a frame without the session gets
    no names at all - it has to ask through the same source it reads birds from."""
    url, _httpd = detector(password="hunter2")

    languages.use(ApiSource(url))
    assert catalog(tmp_path) == BARE  # a 401 is an answer: /species/all may still serve

    languages._catalog = None
    languages.use(ApiSource(url, "birdnet", "hunter2"))
    assert catalog(tmp_path) == {
        SCIENTIFIC: "Scientific",
        "nb": "Norwegian",
        "en": "English",
        STATION: "Estonian (BirdNET-Go locale)",  # the password names it too
    }
    assert namer("nb", SCIENTIFIC, tmp_path).label("Turdus merula") == "Svarttrost\n(Turdus merula)"


def test_an_unreachable_detector_leaves_the_cached_dictionaries(detector, tmp_path):
    url, httpd = detector()
    languages.use(ApiSource(url))
    assert dictionary("nb", tmp_path)[0]["Turdus merula"] == "svarttrost"

    httpd.shutdown()
    httpd.server_close()
    languages._dicts = {}
    assert dictionary("nb", tmp_path)[0]["Turdus merula"] == "svarttrost"  # off disk


def test_namer_needs_no_dictionaries_at_all():
    # The collage's default: no API, no cache dir, no network.
    assert Namer(SCIENTIFIC, NONE, {}, ()).label("Pica pica") == "Pica pica"


# Local noon, so the date reads 16 August wherever the suite runs.
DATE = datetime(2026, 8, 16, 7, 42).astimezone()


@pytest.mark.parametrize(
    ("code", "date", "moment"),
    [
        ("nb", "16. august 2026", "16. august, 07:42"),
        ("en", "August 16, 2026", "August 16, 7:42 AM"),
        ("es", "16 de agosto de 2026", "16 de agosto, 7:42"),
        # More than the month's name: these put the year first, lv adds "gada",
        # and only some of them join the day and the time with a comma.
        ("hu", "2026. augusztus 16.", "augusztus 16. 7:42"),
        ("lv", "2026. gada 16. augusts", "16. augusts 07:42"),
        # A region is babel's too: only Portugal's Portuguese joins with a comma.
        ("pt-br", "16 de agosto de 2026", "16 de agosto 07:42"),
        ("pt-pt", "16 de agosto de 2026", "16 de agosto, 07:42"),
    ],
)
def test_a_plates_date_reads_in_the_primary_language(code, date, moment):
    namer = Namer(code, NONE, {}, ())
    assert namer.date(DATE) == date
    assert namer.moment(DATE) == moment


@pytest.mark.parametrize("code", [SCIENTIFIC, NONE, "zz"])
def test_a_date_with_no_language_is_numeric(code):
    """A language the frame cannot spell must not take the plate down with it."""
    namer = Namer(code, NONE, {}, ())
    assert namer.date(DATE) == "16.08.2026"
    assert namer.moment(DATE) == "16.08 07:42"


def test_a_missing_babel_falls_back_rather_than_crashing(monkeypatch):
    """The self-update checks out before it syncs, so the new code can run for a
    moment without its new dependency."""
    monkeypatch.setattr(languages, "format_date", None)
    monkeypatch.setattr(languages, "format_skeleton", None)
    assert Namer("nb", NONE, {}, ()).date(DATE) == "16.08.2026"


def test_the_second_language_does_not_reach_the_date():
    assert Namer("nb", "en", {}, ()).date(DATE) == Namer("nb", NONE, {}, ()).date(DATE)


def test_no_date_carries_a_space_the_label_faces_cannot_draw():
    """CLDR really does ask for a narrow no-break space before AM/PM, but five of
    the seven faces have no glyph for one and draw a box: "7:42[]AM"."""
    for code in ("en", "fr", "nb"):
        namer = Namer(code, NONE, {}, ())
        assert not {*namer.date(DATE), *namer.moment(DATE)} & set("\u202f\u00a0")


def test_pointing_at_another_station_expires_the_names_rather_than_reusing_them(detector, tmp_path):
    """A dictionary and its ETag are one detector's answer. Cached in the process
    across a swap, the frame would label the new station's birds off the old."""
    first, one = detector()
    second, _two = detector()
    store = SettingsStore(tmp_path / "s.json", Settings(detector_url=first))
    languages.use(Configured(store))

    assert catalog(tmp_path)[NB] == "Norwegian"
    assert dictionary(NB, tmp_path)[0]["Turdus merula"] == "svarttrost"

    one.shutdown()  # only the first station is gone
    one.server_close()
    store.update(detector_url=second)

    assert languages._catalog is not None
    assert first in languages._catalog[1]  # still the old entry
    assert catalog(tmp_path)[NB] == "Norwegian"  # re-asked, of the second station
    assert second in languages._catalog[1]
    # Lazy, per lookup: the dictionary is only re-asked when a label needs it.
    assert first in languages._dicts[NB][1]
    assert dictionary(NB, tmp_path)[0]["Turdus merula"] == "svarttrost"
    assert second in languages._dicts[NB][1]


def test_a_swap_noticed_from_inside_a_name_lookup_does_not_wedge_the_frame(detector, tmp_path):
    """`catalog` holds the module lock across its probe, and the probe is what
    first asks the wrapper for the new source. Expiring the caches by station
    keeps that one-way: a callback the other way deadlocks both threads."""
    url, _httpd = detector()
    store = SettingsStore(tmp_path / "s.json", Settings(detector_url="http://127.0.0.1:1"))
    source = Configured(store)
    languages.use(source)

    assert catalog(tmp_path) == UNHEARD  # nothing answers there
    store.update(detector_url=url)

    done = threading.Event()
    threading.Thread(target=lambda: (catalog(tmp_path), done.set()), daemon=True).start()
    assert done.wait(20), "the name lookup never returned"
    assert source.source.base_url == url  # and the loop's own call is not stuck behind it


def test_an_empty_probe_is_a_failure_not_a_language_list(monkeypatch, tmp_path):
    """The locale list answers and every dictionary HEAD does not. Cached as an
    answer, that one bad moment would hold the menu empty for a day and write
    itself over the good list on disk."""
    _api(monkeypatch)
    assert NB in catalog(tmp_path)
    cached = languages.cache_path(tmp_path, "languages").read_text()

    monkeypatch.setattr(languages, "_catalog", None)
    _api(monkeypatch, names={})

    assert NB in catalog(tmp_path)
    assert languages.cache_path(tmp_path, "languages").read_text() == cached
    assert languages._catalog[0] - time.monotonic() <= languages._RETRY_TTL


def test_nothing_to_offer_and_nothing_cached_says_why(monkeypatch, tmp_path):
    _api(monkeypatch, names={})

    assert catalog(tmp_path) == BARE
    assert languages.catalog_failure() == "detector serves none"
    cached = json.loads(languages.cache_path(tmp_path, "languages").read_text())
    assert cached == {"languages": {}, "locale": "", "station": True}  # only that it answered


def test_a_gated_locale_list_says_so_rather_than_offering_one_language(monkeypatch, tmp_path):
    _api(monkeypatch, status=401)

    assert catalog(tmp_path) == BARE
    assert languages.catalog_failure() == "needs a password"


def test_a_list_off_the_disk_cache_is_not_a_failure(monkeypatch, tmp_path):
    """The menu works, whatever the probe behind it just did - so there is
    nothing for the admin to complain about."""
    _api(monkeypatch)
    assert NB in catalog(tmp_path)

    monkeypatch.setattr(languages, "_catalog", None)
    _api(monkeypatch, locales=None)

    assert NB in catalog(tmp_path)
    assert languages.catalog_failure() == ""


def test_credentials_the_locale_list_was_waiting_for_expire_the_empty_catalog(detector, tmp_path):
    """Keyed on the address alone, entering the password would leave the menu
    empty until the retry TTL ran out - which reads as the fix not working."""
    url, _httpd = detector(password="hunter2", private=False)
    store = SettingsStore(tmp_path / "s.json", Settings(detector_url=url))
    languages.use(Configured(store))

    assert catalog(tmp_path) == BARE
    assert languages.catalog_failure() == "needs a password"

    store.update(detector_password="hunter2")
    assert NB in catalog(tmp_path)
    assert languages.catalog_failure() == ""


STATION_ROWS = {
    "species": [
        {"scientificName": "Parus major", "commonName": "Rasvatihane"},
        {"scientificName": "Corvus monedula", "commonName": "Hakk"},
        {"scientificName": "Myotis daubentonii", "commonName": "Myotis daubentonii"},
    ]
}


def _station_api(monkeypatch, locale="et", rows=STATION_ROWS, answers=True, gated=False):
    """BirdNET-Go in `locale` with no dictionaries. `answers=False` is unreachable;
    `gated` refuses /settings/birdnet."""

    def request(path, method="GET", headers=None):
        if not answers:
            return None
        if path == "/species/all":
            return 200, {}, json.dumps(rows).encode()
        if path == "/settings/birdnet":
            return (401, {}, b"") if gated else (200, {}, json.dumps({"locale": locale}).encode())
        if path == "/settings/locales":
            return 200, {}, json.dumps({"et": "Estonian", "no": "Norwegian"}).encode()
        if path == f"/species/dictionary/{NB}":
            return 200, {"etag": "v1"}, json.dumps(NAMES[NB]).encode()
        return 404, {}, b""

    monkeypatch.setattr(languages, "_request", request)


def _expire_station():
    languages._dicts[STATION] = (0.0, *languages._dicts[STATION][1:])


def test_station_language_reads_species_all(monkeypatch, tmp_path):
    """Estonian has no dictionary, so only /species/all names its birds."""
    _station_api(monkeypatch)

    offered = catalog(tmp_path)
    assert STATION in offered and "et" not in offered

    names, version = dictionary(STATION, tmp_path)
    assert names["Parus major"] == "Rasvatihane"
    assert "Myotis daubentonii" not in names  # no common name, no entry
    assert version

    n = namer(STATION, SCIENTIFIC, tmp_path)
    assert n.parts("Parus major") == ("Rasvatihane", "Parus major")
    assert n.date(datetime(2026, 10, 6, 12).astimezone()) == "6. oktoober 2026"
    assert catalog(tmp_path)[STATION] == "Estonian (BirdNET-Go locale)"

    from fugleramme.settings import _language

    assert _language("station", SCIENTIFIC) == "station"  # survives a save


def test_the_station_language_is_named_before_its_names_are_loaded(monkeypatch, tmp_path):
    _station_api(monkeypatch)
    assert catalog(tmp_path)[STATION] == "Estonian (BirdNET-Go locale)"

    # The STATION names refresh far sooner than the catalog, so theirs wins.
    _station_api(monkeypatch, locale="no")
    dictionary(STATION, tmp_path)
    assert catalog(tmp_path)[STATION] == "Norwegian (BirdNET-Go locale)"


def test_a_refused_locale_keeps_the_one_held(monkeypatch, tmp_path):
    _station_api(monkeypatch)
    catalog(tmp_path)
    cached = languages.cache_path(tmp_path, "languages").read_text()

    _station_api(monkeypatch, answers=False)
    languages._catalog = (0.0, *languages._catalog[1:])
    assert catalog(tmp_path)[STATION] == "Estonian (BirdNET-Go locale)"
    assert languages.cache_path(tmp_path, "languages").read_text() == cached


def test_a_station_that_answered_once_stays_offered(monkeypatch, tmp_path):
    _api(monkeypatch, status=401)
    assert STATION in catalog(tmp_path)

    _api(monkeypatch, locales=None)
    languages._catalog = (0.0, *languages._catalog[1:])
    assert STATION in catalog(tmp_path)

    monkeypatch.setattr(languages, "_catalog", None)  # a restart, off the disk
    assert STATION in catalog(tmp_path)


def test_a_language_list_cached_before_the_locale_still_loads(monkeypatch, tmp_path):
    path = languages.cache_path(tmp_path, "languages")
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"languages": {NB: "Norwegian"}, "station": True}))
    _api(monkeypatch, locales=None, names={})

    assert catalog(tmp_path) == {**BARE, NB: "Norwegian"}


def test_a_station_that_stops_answering_keeps_its_language(monkeypatch, tmp_path):
    _station_api(monkeypatch)
    dictionary(STATION, tmp_path)
    assert STATION in catalog(tmp_path)

    monkeypatch.setattr(languages, "_catalog", None)
    monkeypatch.setattr(languages, "_dicts", {})
    monkeypatch.setattr(languages, "_station_locale", None)
    _station_api(monkeypatch, answers=False)

    # Off the disk, label and all.
    assert catalog(tmp_path)[STATION] == "Estonian (BirdNET-Go locale)"


def test_without_the_password_the_station_language_has_no_name(monkeypatch, tmp_path):
    _station_api(monkeypatch, gated=True)

    n = namer(STATION, NONE, tmp_path)
    assert n.label("Parus major") == "Rasvatihane"
    assert n.date(datetime(2026, 10, 6, 12).astimezone()) == "6.10.2026"
    assert catalog(tmp_path)[STATION] == STATION_NAME


def test_the_station_language_sits_beside_its_own_dictionary(monkeypatch, tmp_path):
    """Not a duplicate: the station's language follows BirdNET-Go, the dictionary stays."""
    _station_api(monkeypatch, locale="no")
    dictionary(STATION, tmp_path)

    offered = catalog(tmp_path)
    assert offered[NB] == "Norwegian"
    assert offered[STATION] == "Norwegian (BirdNET-Go locale)"


def test_changing_birdnet_go_s_language_reaches_the_page(monkeypatch, tmp_path):
    _station_api(monkeypatch)
    before = namer(STATION, NONE, tmp_path)

    _station_api(
        monkeypatch,
        locale="no",
        rows={"species": [{"scientificName": "Parus major", "commonName": "kjøttmeis"}]},
    )
    assert namer(STATION, NONE, tmp_path).key == before.key  # until the TTL runs out

    _expire_station()
    after = namer(STATION, NONE, tmp_path)
    assert after.key != before.key
    assert after.label("Parus major") == "Kjøttmeis"
    assert after.date(datetime(2026, 10, 6, 12).astimezone()) == "6. oktober 2026"
    assert languages._dicts[STATION][0] - time.monotonic() <= languages._STATION_TTL


def test_an_unchanged_station_language_is_not_rewritten(monkeypatch, tmp_path):
    """A real station lists ~6,500 species: rewriting them every _STATION_TTL
    would wear the SD card for nothing."""
    written = []
    monkeypatch.setattr(languages, "_write", lambda path, payload: written.append(path.name))
    _station_api(monkeypatch)
    dictionary(STATION, tmp_path)

    _expire_station()
    dictionary(STATION, tmp_path)
    assert written == ["station.json"]

    _station_api(monkeypatch, locale="no")
    _expire_station()
    dictionary(STATION, tmp_path)
    assert written == ["station.json", "station.json"]


def _asked(monkeypatch) -> list[str]:
    """Every path asked of the detector from here on."""
    asked: list[str] = []
    request = languages._request

    def counted(path, method="GET", headers=None):
        asked.append(path)
        return request(path, method, headers)

    monkeypatch.setattr(languages, "_request", counted)
    return asked


def _names_asked(seconds_ago: float) -> None:
    station, _when = languages._station_asked
    languages._station_asked = (station, time.monotonic() - seconds_ago)


def test_the_station_names_stand_while_the_language_does(monkeypatch, tmp_path):
    """/species/all is over 100 KB and has no ETag: asked every _STATION_TTL it
    was most of a metered link's traffic, for names that almost never change."""
    _station_api(monkeypatch)
    dictionary(STATION, tmp_path)
    asked = _asked(monkeypatch)

    _expire_station()
    assert dictionary(STATION, tmp_path)[0]["Parus major"] == "Rasvatihane"
    assert asked == ["/settings/birdnet"]


def test_the_station_names_are_asked_for_again_after_a_day(monkeypatch, tmp_path):
    _station_api(monkeypatch)
    dictionary(STATION, tmp_path)
    asked = _asked(monkeypatch)

    _names_asked(languages._STATION_NAMES_TTL)
    _expire_station()
    dictionary(STATION, tmp_path)
    assert "/species/all" in asked


def test_without_the_password_the_station_names_are_asked_for_hourly(monkeypatch, tmp_path):
    """The locale is refused, so a changed one cannot be seen."""
    _station_api(monkeypatch, gated=True)
    dictionary(STATION, tmp_path)
    asked = _asked(monkeypatch)

    _expire_station()
    dictionary(STATION, tmp_path)
    assert "/species/all" not in asked

    _names_asked(languages._STATION_BLIND_TTL)
    _expire_station()
    dictionary(STATION, tmp_path)
    assert "/species/all" in asked


def test_the_fake_serves_its_own_species_language(detector, tmp_path):
    url, _httpd = detector()
    languages.use(ApiSource(url))

    assert namer(STATION, NONE, tmp_path).label("Parus major") == "Rasvatihane"
    assert catalog(tmp_path)[STATION] == "Estonian (BirdNET-Go locale)"


def test_an_unoffered_station_language_keeps_its_name():
    options = _language_options([(SCIENTIFIC, "Scientific")], STATION)
    assert (STATION, f"{STATION_NAME} (unavailable)") in options


# -- BirdWeather ------------------------------------------------------------------

SPARROW, MAGPIE = "Passer domesticus", "Pica pica"


def _heard(*names: str) -> list[fake.Detection]:
    """One detection of each, an hour apart back from now. Live: appending to it
    is the station hearing another."""
    now = datetime.now(UTC)
    return [
        fake.Detection(i, now - timedelta(hours=i), name, 0.9, False)
        for i, name in enumerate(names)
    ]


def _station(detector, rows=None, **kwargs):
    """A fake BirdWeather station, as (its page, which the frame is pointed at, server)."""
    rows = _heard("Turdus merula", SPARROW, MAGPIE) if rows is None else rows
    url, httpd = detector(rows=rows, birdweather=True, **kwargs)
    return f"{url}/stations/{fake.STATION_ID}", httpd


def test_a_birdweather_station_offers_the_languages_its_birds_are_named_in(detector, tmp_path):
    """In the frame's codes. A partial Traditional `zh` and `en-UK` are not
    offered, and nor is STATION, which is BirdNET-Go's."""
    languages.use(BirdWeatherSource(_station(detector)[0]))

    assert catalog(tmp_path) == {
        SCIENTIFIC: "Scientific",
        "en": "English",
        "nb": "Norwegian Bokmål",
        "de": "German",
        "zh": "Chinese",
        "pt-br": "Portuguese (Brazil)",
        "pt-pt": "Portuguese (Portugal)",
    }
    assert languages.catalog_failure() == ""


def test_birdweather_names_come_in_the_frames_codes(detector, tmp_path):
    languages.use(BirdWeatherSource(_station(detector)[0]))

    assert namer("nb", "en", tmp_path).label("Turdus merula") == "Svarttrost\n(Eurasian Blackbird)"
    assert namer("pt-br", "pt-pt", tmp_path).inline(SPARROW) == "Pardal (Pardal-do-telhado)"
    # English is the species' own name, never BirdWeather's British one.
    assert namer("en", NONE, tmp_path).label(MAGPIE) == "Eurasian Magpie"


def test_a_reclassified_bird_takes_its_current_names(detector, tmp_path):
    """BirdWeather keeps the legacy and the current name as two species, named
    apart: the legacy one has a Traditional name under Simplified's code."""
    page, _httpd = _station(detector, _heard(fake.GOSHAWK_WAS, fake.GOSHAWK_IS))
    languages.use(BirdWeatherSource(page))

    assert namer("zh", "en", tmp_path).parts(fake.GOSHAWK_IS) == ("苍鹰", "Eurasian Goshawk")
    assert namer("nb", NONE, tmp_path).label(fake.GOSHAWK_IS) == "Hønsehauk"  # arrives lowercase

    # Heard only under its old name, it is still named under the current one.
    languages.use(BirdWeatherSource(_station(detector, _heard(fake.GOSHAWK_WAS))[0]))
    assert namer("en", NONE, tmp_path).label(fake.GOSHAWK_IS) == "Northern Goshawk"


def test_a_newly_heard_bird_is_named_with_one_small_question(detector, tmp_path, monkeypatch):
    """BirdWeather has no working ETag and many frames can share a station, so
    a species' names are asked for once, and a quiet minute asks nothing."""
    asked, written = [], []
    answer = fake.graphql

    def spy(rows, query, variables):
        if "allSpecies" in query:
            asked.append(variables["ids"])
        return answer(rows, query, variables)

    monkeypatch.setattr(fake, "graphql", spy)
    monkeypatch.setattr(languages, "_write", lambda path, payload: written.append(path.name))
    now = [0.0]
    monkeypatch.setattr(birdweather, "time", SimpleNamespace(monotonic=lambda: now[0]))
    rows = _heard("Turdus merula")
    languages.use(BirdWeatherSource(_station(detector, rows)[0]))

    def minute_later() -> None:
        now[0] += birdweather._TTL + 1
        languages._translations = (0.0, *languages._translations[1:])

    assert namer("nb", NONE, tmp_path).label(MAGPIE) == MAGPIE  # not heard yet
    rows.append(fake.Detection(len(rows), datetime.now(UTC), MAGPIE, 0.9, False))
    minute_later()

    assert namer("nb", NONE, tmp_path).label(MAGPIE) == "Skjære"
    assert asked == [["35"], ["52"]]  # the newcomer alone

    minute_later()
    namer("nb", NONE, tmp_path)
    assert asked == [["35"], ["52"]]
    assert written == ["birdweather.json"] * 2  # and an unchanged answer is not rewritten


def test_birdweather_names_outlive_the_station_but_never_reach_another(detector, tmp_path):
    page, httpd = _station(detector)
    languages.use(BirdWeatherSource(page))
    assert "nb" in catalog(tmp_path)

    httpd.shutdown()
    httpd.server_close()
    languages._translations = None  # a restart, with BirdWeather gone
    languages.use(BirdWeatherSource(page))
    assert "nb" in catalog(tmp_path)
    assert languages.catalog_failure() == ""  # the menu works

    languages.use(BirdWeatherSource(_station(detector, _heard())[0]))
    assert catalog(tmp_path) == UNHEARD


@pytest.mark.parametrize(
    ("given", "number", "why"),
    [
        ({"down": True}, fake.STATION_ID, "detector unreachable"),
        ({"rows": []}, fake.STATION_ID, "no birds heard yet"),
        ({}, "999", "no such station"),
    ],
)
def test_a_birdweather_station_with_no_names_says_why(detector, tmp_path, given, number, why):
    url, _httpd = detector(birdweather=True, **given)
    languages.use(BirdWeatherSource(f"{url}/stations/{number}"))

    assert catalog(tmp_path) == UNHEARD
    assert languages.catalog_failure() == why


def test_the_names_follow_the_detectors_kind(detector, tmp_path):
    """Both kinds' caches sit side by side, each keyed by its own station."""
    birdnet, _one = detector()
    store = SettingsStore(
        tmp_path / "s.json",
        Settings(detector_kind=BIRDWEATHER, detector_station=_station(detector)[0]),
    )
    languages.use(Configured(store))
    assert namer("nb", NONE, tmp_path).label(MAGPIE) == "Skjære"
    assert STATION not in catalog(tmp_path)

    store.update(detector_kind=BIRDNET_GO, detector_url=birdnet)
    assert catalog(tmp_path)[STATION] == "Estonian (BirdNET-Go locale)"
    assert namer("nb", NONE, tmp_path).label("Turdus merula") == "Svarttrost"
