"""Settings store invariants (#2): defaults, validation/clamping, atomic
persistence, and reload-on-change so hand edits and admin writes coexist."""

from __future__ import annotations

import json
import logging
import os
import stat
from dataclasses import replace

import pytest
from PIL import Image, ImageDraw

from fugleramme.config import (
    DEFAULT_DETECTOR_URL,
    DEFAULT_PANEL_SIZE,
    PANEL_SIZES,
    SAME_AS_INKY,
    WEB_HEIGHTS,
)
from fugleramme.languages import NONE, SCIENTIFIC
from fugleramme.panel import _TRANSPOSE
from fugleramme.render.fonts import DEFAULT_FONT, DEFAULT_LABEL_SIZE
from fugleramme.render.packing import DEFAULT_LAYOUT
from fugleramme.settings import (
    ALL_TIME,
    LOOKBACK_OPTIONS,
    MARGIN_CEILING,
    ROTATIONS,
    TODAY,
    Settings,
    SettingsStore,
    from_env,
    lookback_order,
)
from fugleramme.source import BIRDNET_GO, BIRDWEATHER


def test_defaults_when_file_absent(tmp_path):
    store = SettingsStore(tmp_path / "settings.json")
    assert store.get() == Settings()


def test_update_persists_and_clamps(tmp_path):
    path = tmp_path / "settings.json"
    store = SettingsStore(path)

    saved = store.update(web_resolution="1440p", rotation="90", lookback_hours="9000")
    assert saved.web_resolution == "1440p"
    assert saved.rotation == 90  # arrives as a form string
    assert saved.lookback_hours == 720  # clamped down to the ceiling

    # Written to disk and reloaded identically by a fresh store.
    assert json.loads(path.read_text())["rotation"] == 90
    assert SettingsStore(path).get() == saved


def test_invalid_values_fall_back_to_defaults(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(
        json.dumps({"web_resolution": "9000p", "rotation": 45, "lookback_hours": "abc"})
    )
    settings = SettingsStore(path).get()
    assert settings.web_resolution == "1080p"
    assert settings.rotation == 0  # 45 is not a quarter turn
    assert settings.lookback_hours == 24


def test_a_number_too_large_to_convert_falls_back_to_the_default(tmp_path):
    path = tmp_path / "settings.json"
    whole = ("refresh_minutes", "margin", "margin_top", "species_limit", "rotation")
    path.write_text(json.dumps(dict.fromkeys(whole, float("inf")) | {"lookback_hours": 10**400}))
    assert SettingsStore(path).get() == Settings()


def test_a_broken_hand_edit_is_held_and_said_out_loud(tmp_path, caplog):
    """Silently, this costs every setting on the next restart - the admin's own
    password with it - and the journal is the only place anyone would see why."""
    path = tmp_path / "settings.json"
    store = SettingsStore(path)
    store.update(rotation=90)

    path.write_text('{"rotation": 90,}')  # a trailing comma, as nano leaves it
    with caplog.at_level(logging.WARNING, logger="fugleramme.settings"):
        assert store.get().rotation == 90  # what it was still stands
        for _ in range(5):  # the kiosk polls: one warning per edit, not per request
            store.get()

    assert len(caplog.records) == 1
    assert "not valid JSON" in caplog.text


def test_a_file_saved_in_another_encoding_is_held_the_same_way(tmp_path, caplog):
    path = tmp_path / "settings.json"
    store = SettingsStore(path)
    store.update(rotation=90)

    path.write_bytes('{"admin_password": "blåmeis"}'.encode("latin-1"))
    with caplog.at_level(logging.WARNING, logger="fugleramme.settings"):
        assert store.get().rotation == 90
        for _ in range(5):
            store.get()
    assert len(caplog.records) == 1

    assert SettingsStore(path).get() == Settings()  # and the frame still starts


def test_a_file_that_is_json_but_not_settings_is_held_the_same_way(tmp_path, caplog):
    """Valid JSON of the wrong shape used to reach the coercion as a list and take
    the frame down on startup, where nobody is watching the journal."""
    path = tmp_path / "settings.json"
    store = SettingsStore(path)
    store.update(rotation=90)

    path.write_text("[1, 2]")
    with caplog.at_level(logging.WARNING, logger="fugleramme.settings"):
        assert store.get().rotation == 90  # what it was still stands
        for _ in range(5):
            store.get()

    assert len(caplog.records) == 1
    assert "not a JSON object" in caplog.text


def test_reload_picks_up_external_edit(tmp_path):
    path = tmp_path / "settings.json"
    store = SettingsStore(path)
    store.update(lookback_hours=12)

    # Simulate a hand edit landing on disk after the store loaded.
    path.write_text(json.dumps({"lookback_hours": 48}))
    assert store.get().lookback_hours == 48


def test_reload_picks_up_an_edit_inside_the_same_clock_tick(tmp_path):
    """Two writes inside one tick of the filesystem's clock share an mtime, so the
    mtime alone cannot tell the edit from the save before it."""
    path = tmp_path / "settings.json"
    store = SettingsStore(path)
    store.update(lookback_hours=12)
    saved = path.stat()

    path.write_text(json.dumps({"lookback_hours": 48}))
    os.utime(path, ns=(saved.st_atime_ns, saved.st_mtime_ns))
    assert store.get().lookback_hours == 48


def test_style_default_empty_means_whichever_is_present(tmp_path):
    # Empty is the "unset" sentinel; names.resolve settles it at render time.
    assert SettingsStore(tmp_path / "s.json").get().style == ""


def test_style_persists(tmp_path):
    path = tmp_path / "s.json"
    saved = SettingsStore(path).update(style="classic")
    assert saved.style == "classic"
    assert json.loads(path.read_text())["style"] == "classic"
    assert SettingsStore(path).get() == saved


def test_style_migrates_from_the_old_sources_list(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(json.dumps({"sources": ["gould", "vonwright"]}))
    store = SettingsStore(path)
    assert store.get().style == "gould"
    # The write drops `sources` for good; a stale name is names.resolve's problem.
    store.update(style="classic")
    assert "sources" not in json.loads(path.read_text())


def test_style_invalid_falls_back_to_empty(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(json.dumps({"style": 7}))
    assert SettingsStore(path).get().style == ""


def test_label_font_and_size_fall_back_to_defaults(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(
        json.dumps({"label_font": "comic-sans", "label_size": "huge", "show_names": "off"})
    )
    settings = SettingsStore(path).get()
    assert settings.label_font == DEFAULT_FONT
    assert settings.label_size == DEFAULT_LABEL_SIZE
    assert settings.show_names is False


def test_the_margin_is_clamped_to_the_ceiling(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(json.dumps({"margin": 90}))
    assert SettingsStore(path).get().margin == MARGIN_CEILING
    path.write_text(json.dumps({"margin": "wide"}))
    assert SettingsStore(path).get().margin == Settings().margin


def test_a_frame_with_nothing_saved_keeps_one_margin_on_every_edge():
    settings = Settings(margin=7, margin_top=20)
    assert settings.margin_lock
    assert settings.margins(True) == (7, 7, 7, 7)


def test_a_missing_edge_follows_the_one_margin(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(
        json.dumps({"margin": 9, "margin_lock": False, "margin_top": 20, "margin_left": 90})
    )
    assert SettingsStore(path).get().glass_margins() == (20, 9, 9, MARGIN_CEILING)


def test_the_environment_seeds_the_edges_a_file_does_not_carry(tmp_path, monkeypatch):
    monkeypatch.setenv("FUGLERAMME_MARGIN_LOCK", "false")
    monkeypatch.setenv("FUGLERAMME_MARGIN_BOTTOM", "15")
    path = tmp_path / "s.json"
    path.write_text(json.dumps({"margin": 6}))
    assert SettingsStore(path, from_env()).get().glass_margins() == (6, 6, 15, 6)


def test_only_the_panel_s_page_takes_the_edges():
    settings = Settings(margin=5, margin_lock=False, margin_top=1, margin_right=2)
    assert settings.margins(True) == (1, 2, 5, 5)
    assert settings.margins(False) == (5, 5, 5, 5)


@pytest.mark.parametrize("rotation", ROTATIONS)
def test_the_edges_are_the_glass_s_and_turn_with_the_frame(rotation):
    """Pushed to the panel, each edge lands where it was set on the glass."""
    settings = Settings(
        rotation=rotation,
        margin_lock=False,
        margin_top=1,
        margin_right=2,
        margin_bottom=3,
        margin_left=4,
    )
    w, h = settings.oriented((40, 30))
    page = Image.new("L", (w, h))
    draw = ImageDraw.Draw(page)
    top, right, bottom, left = settings.margins(True)
    draw.line((1, 0, w - 2, 0), fill=top)  # each edge short of the corners
    draw.line((w - 1, 1, w - 1, h - 2), fill=right)
    draw.line((1, h - 1, w - 2, h - 1), fill=bottom)
    draw.line((0, 1, 0, h - 2), fill=left)
    glass = page.transpose(_TRANSPOSE[rotation]) if rotation else page
    assert [glass.getpixel(at) for at in ((20, 0), (39, 15), (20, 29), (0, 15))] == [1, 2, 3, 4]


def test_unknown_layout_falls_back_to_the_default(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(json.dumps({"layout": "hexagons"}))
    assert SettingsStore(path).get().layout == DEFAULT_LAYOUT


def test_language_codes_are_kept_by_shape_not_by_availability(tmp_path):
    path = tmp_path / "s.json"
    # Any locale-code shape is kept: which ones BirdNET-Go serves is a render-time
    # question (like `style`), so a container that is down can't reset the setting.
    path.write_text(json.dumps({"primary_language": "NB", "secondary_language": "pt-br"}))
    settings = SettingsStore(path).get()
    assert settings.primary_language == "nb"
    assert settings.secondary_language == "pt-br"


def test_bad_languages_fall_back_and_a_primary_is_always_set(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(json.dumps({"primary_language": "", "secondary_language": "norwegian"}))
    settings = SettingsStore(path).get()
    assert settings.primary_language == SCIENTIFIC  # required; empty means scientific
    assert settings.secondary_language == NONE


def test_oriented_swaps_only_for_quarter_turns():
    assert Settings(rotation=0).oriented((800, 480)) == (800, 480)
    assert Settings(rotation=180).oriented((800, 480)) == (800, 480)
    assert Settings(rotation=90).oriented((800, 480)) == (480, 800)
    assert Settings(rotation=270).oriented((800, 480)) == (480, 800)
    # Idempotent regardless of input order.
    assert Settings(rotation=0).oriented((480, 800)) == (800, 480)


def test_the_kiosk_takes_its_shape_from_the_panel_and_only_its_height_from_the_setting():
    """The layout is packed into whatever rectangle it is given, so a kiosk of a
    different aspect than the glass is a different page, not a scaled one."""
    for panel in ((1600, 1200), (800, 480)):
        for size in ("720p", "1440p"):
            w, h = Settings(web_resolution=size).web_size(panel)
            assert h == {"720p": 720, "1440p": 1440}[size]
            assert w / h == pytest.approx(panel[0] / panel[1], abs=0.002)

    assert Settings(web_resolution="1080p").web_size((1600, 1200)) == (1440, 1080)


def test_rotation_turns_the_kiosk_render_without_shrinking_it():
    """Sizing after the turn would spend 44% fewer pixels on a portrait frame
    for the same setting."""
    landscape = Settings(web_resolution="1080p").web_size((1600, 1200))
    portrait = Settings(web_resolution="1080p", rotation=90).web_size((1600, 1200))
    assert portrait == landscape[::-1] == (1080, 1440)


def test_unlocked_the_kiosk_packs_its_own_shape_and_ignores_the_rotation():
    """A 16:9 TV beside a 4:3 panel (#147)."""
    tv = Settings(web_lock=False, web_aspect="16:9", web_resolution="4K", rotation=90)
    assert tv.web_size((1600, 1200)) == (3840, 2160)
    assert replace(tv, web_portrait=True).web_size((1600, 1200)) == (2160, 3840)
    wide = replace(tv, web_resolution="720p", web_aspect="16:10")
    assert wide.web_size((800, 480)) == (1152, 720)
    photo = replace(tv, web_resolution="1080p", web_aspect="3:2")
    assert photo.web_size((800, 480)) == (1620, 1080)


def test_with_no_panel_the_lock_has_nothing_to_follow():
    locked = Settings(web_lock=True, web_aspect="16:9", web_resolution="4K")
    assert locked.web_size(None) == (3840, 2160)
    assert locked.web_size((1600, 1200)) == (2880, 2160)


@pytest.mark.parametrize("resolution", WEB_HEIGHTS)
@pytest.mark.parametrize("rotation", ROTATIONS)
def test_a_panel_less_kiosk_defaults_to_the_fallback_panel_s_page(tmp_path, resolution, rotation):
    """An update never re-runs run.sh, so the new defaults must reproduce the
    fallback panel's shape, turned the way the file's rotation says."""
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"web_resolution": resolution, "rotation": rotation}))
    settings = SettingsStore(path).get()
    assert settings.web_size(None) == settings.web_size(PANEL_SIZES[DEFAULT_PANEL_SIZE])


def test_the_kiosk_shape_settings_fall_back_and_arrive_as_form_strings(tmp_path):
    path = tmp_path / "settings.json"
    fresh = Settings()
    assert (fresh.web_lock, fresh.web_aspect, fresh.web_portrait) == (True, "4:3", False)
    saved = SettingsStore(path).update(web_lock="false", web_aspect="16:10", web_portrait="on")
    assert (saved.web_lock, saved.web_aspect, saved.web_portrait) == (False, "16:10", True)
    path.write_text(json.dumps({"web_aspect": "21:9", "web_lock": 3}))
    settings = SettingsStore(path).get()
    assert settings.web_aspect == "4:3"
    assert settings.web_lock is True


def test_all_time_is_a_lookback_the_admin_offers(tmp_path):
    assert (ALL_TIME, "All time") in LOOKBACK_OPTIONS
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"lookback_hours": ALL_TIME}))
    assert SettingsStore(path).get().lookback_hours == ALL_TIME


def test_the_windows_sort_as_the_admin_lists_them():
    hours = [h for h, _ in LOOKBACK_OPTIONS]
    assert sorted(hours, key=lookback_order) == hours
    assert hours[-1] == ALL_TIME
    assert hours.index(TODAY) == hours.index(24) - 1


def test_today_survives_the_form_and_the_file(tmp_path):
    store = SettingsStore(tmp_path / "settings.json")
    assert store.update(lookback_hours=str(TODAY)).lookback_hours == TODAY
    assert json.loads(store.path.read_text())["lookback_hours"] == TODAY


def test_today_looks_back_to_midnight():
    hours = Settings(lookback_hours=TODAY).window_hours()
    assert 0 < hours <= 25  # a day that falls back an hour is 25 long
    assert Settings(lookback_hours=12).window_hours() == 12


def test_a_window_of_minutes_survives_the_form_and_the_file(tmp_path):
    """The window is fractional so the admin can offer minutes (#64) - but a whole
    one stays an int, or settings.json fills up with 24.0."""
    store = SettingsStore(tmp_path / "settings.json")
    assert store.update(lookback_hours="0.25").lookback_hours == 0.25
    assert json.loads(store.path.read_text())["lookback_hours"] == 0.25
    assert isinstance(store.update(lookback_hours="24").lookback_hours, int)


@pytest.mark.parametrize(
    ("start", "end", "quiet", "loud"),
    [
        (7, 7, (), (6, 7, 8)),
        (1, 6, (1, 3, 5), (0, 6, 23)),
        (22, 7, (22, 23, 0, 6), (7, 12, 21)),  # across midnight
    ],
)
def test_quiet_hours_run_from_the_start_up_to_the_end(start, end, quiet, loud):
    settings = Settings(quiet_hours="set", quiet_start=start, quiet_end=end)
    assert all(settings.quiet(hour) for hour in quiet)
    assert not any(settings.quiet(hour) for hour in loud)


def test_quiet_hours_are_off_unless_picked(tmp_path):
    store = SettingsStore(tmp_path / "s.json")
    assert store.get().quiet_hours == "off"
    assert store.update(quiet_hours="set").quiet_hours == "set"
    assert store.update(quiet_hours="always").quiet_hours == "off"


def test_quiet_hours_clamp_to_the_day(tmp_path):
    store = SettingsStore(tmp_path / "s.json")
    assert store.update(quiet_start="22", quiet_end="7").quiet_start == 22
    assert store.update(quiet_start="24").quiet_start == 23
    assert store.update(quiet_end="-1").quiet_end == 0
    assert store.update(quiet_end="soon").quiet_end == 7  # the default


def test_the_refresh_floor_clamps_to_a_day(tmp_path):
    store = SettingsStore(tmp_path / "settings.json")
    assert store.update(refresh_minutes="10").refresh_minutes == 10
    assert store.update(refresh_minutes="100000").refresh_minutes == 24 * 60
    assert store.update(refresh_minutes="-5").refresh_minutes == 0
    assert store.update(poll_seconds="60").poll_seconds == 60
    assert store.update(poll_seconds="1").poll_seconds == 5
    assert store.update(poll_seconds="100000").poll_seconds == 3600


def test_a_negative_lookback_clamps_to_all_time(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"lookback_hours": -5}))
    assert SettingsStore(path).get().lookback_hours == ALL_TIME


def test_the_detector_url_is_kept_by_shape(tmp_path):
    path = tmp_path / "settings.json"
    assert SettingsStore(path).update(detector_url="https://pi.local:8090/").detector_url == (
        "https://pi.local:8090"  # the trailing slash goes, so paths join cleanly
    )
    # No scheme is plain HTTP, which a BirdNET-Go on a LAN serves; no port is added.
    for typed in ("pi.local:8090", " pi.local:8090/"):
        assert SettingsStore(path).update(detector_url=typed).detector_url == (
            "http://pi.local:8090"
        )
    assert SettingsStore(path).update(detector_url="pi.local").detector_url == "http://pi.local"
    for bad in ("ftp://pi", "", "pi local", 8090):
        path.write_text(json.dumps({"detector_url": bad}))
        assert SettingsStore(path).get().detector_url == DEFAULT_DETECTOR_URL


def test_a_file_from_before_birdweather_reads_birdnet_go(tmp_path):
    """An update keeps the Pi's settings.json, which names no kind."""
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"detector_url": "http://pi.local:8090"}))
    old = SettingsStore(path).get()
    assert (old.detector_kind, old.detector_station) == (BIRDNET_GO, "")
    assert old.detector_address == "http://pi.local:8090"
    for bad in ("BirdWeather", "", 3, None):
        path.write_text(json.dumps({"detector_kind": bad}))
        assert SettingsStore(path).get().detector_kind == BIRDNET_GO
    assert SettingsStore(path).update(detector_kind=BIRDWEATHER).detector_kind == BIRDWEATHER


def test_a_station_is_kept_beside_birdnet_go_s_address(tmp_path):
    """Each kind has its own address; the kind picks which one is read."""
    path = tmp_path / "settings.json"
    page = "https://app.birdweather.com/stations/31086"
    store = SettingsStore(path)
    saved = store.update(detector_kind=BIRDWEATHER, detector_station="31086")
    assert (saved.detector_station, saved.detector_address) == (page, page)
    assert saved.detector_url == DEFAULT_DETECTOR_URL
    assert store.update(detector_kind=BIRDNET_GO).detector_address == DEFAULT_DETECTOR_URL
    assert store.update(detector_station=f"{page}/?period=day").detector_station == page
    assert store.update(detector_station="").detector_station == ""  # no station yet
    for bad in ("http://pi.local:8090", "stations/31086", 31086):
        path.write_text(json.dumps({"detector_station": bad}))
        assert SettingsStore(path).get().detector_station == ""


def test_several_stations_are_one_list_and_one_from_before_is_as_it_was(tmp_path):
    """An update keeps settings.json, so a station saved before several could be
    read must come back exactly as it was saved."""
    path = tmp_path / "settings.json"
    one = "https://app.birdweather.com/stations/31086"
    path.write_text(json.dumps({"detector_kind": BIRDWEATHER, "detector_station": one}))
    assert SettingsStore(path).get().detector_address == one

    two = f"{one}, https://app.birdweather.com/stations/15982"
    assert SettingsStore(path).update(detector_station="31086,15982").detector_station == two
    for bad in (
        ",".join(str(n) for n in range(1, 7)),  # more than the frame reads
        "31086, http://127.0.0.1:8090/stations/1",  # asked as one, so on one site
        "31086, http://pi.local:8090",
        "https://[31086",  # urlsplit raises on it, which kept the frame from starting
    ):
        path.write_text(json.dumps({"detector_station": bad}))
        assert SettingsStore(path).get().detector_station == ""


def test_a_launch_default_only_fills_in_what_the_file_does_not_say(tmp_path):
    """The systemd unit passes no flags, so an existing settings.json must keep
    working; --detector is only for a file that names none."""
    path = tmp_path / "settings.json"
    flagged = Settings(detector_url="http://elsewhere:8090")

    assert SettingsStore(path, flagged).get().detector_url == "http://elsewhere:8090"

    path.write_text(json.dumps({"detector_url": "http://saved:8090"}))
    assert SettingsStore(path, flagged).get().detector_url == "http://saved:8090"


def test_detector_connection_round_trips(tmp_path):
    path = tmp_path / "s.json"
    saved = SettingsStore(path).update(
        detector_url="http://birdnet.local:8080/",
        detector_username="birdnet",
        detector_password="hunter2",
    )
    assert saved.detector_url == "http://birdnet.local:8080"  # trailing slash dropped
    assert saved.detector_username == "birdnet"
    assert saved.detector_password == "hunter2"
    assert SettingsStore(path).get() == saved


def test_a_detector_url_that_is_not_one_falls_back(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(json.dumps({"detector_url": "ftp://birdnet.local", "detector_username": 7}))
    settings = SettingsStore(path).get()
    assert settings.detector_url == DEFAULT_DETECTOR_URL
    assert settings.detector_username == ""


def test_the_launch_flag_only_fills_in_a_url_the_file_lacks(tmp_path):
    path = tmp_path / "s.json"
    flagged = Settings(detector_url="http://flag:8090")
    assert SettingsStore(path, flagged).get().detector_url == "http://flag:8090"

    path.write_text(json.dumps({"detector_url": "http://saved:8090"}))
    assert SettingsStore(path, flagged).get().detector_url == "http://saved:8090"


# The environment seeds the same defaults the launch flag does, so the file wins
# the moment it carries the key.


def test_the_environment_seeds_every_field_of_settings(monkeypatch):
    monkeypatch.setenv("FUGLERAMME_STYLE", "classic")
    monkeypatch.setenv("FUGLERAMME_ROTATION", "90")
    monkeypatch.setenv("FUGLERAMME_SHOW_NAMES", "false")
    monkeypatch.setenv("FUGLERAMME_LOOKBACK_HOURS", "0.5")
    monkeypatch.setenv("FUGLERAMME_DETECTOR_URL", "http://birdnet.local:8080/")
    monkeypatch.setenv("FUGLERAMME_WEB_LOCK", "false")
    monkeypatch.setenv("FUGLERAMME_WEB_ASPECT", "16:9")
    monkeypatch.setenv("FUGLERAMME_WEB_PORTRAIT", "true")
    seeded = from_env()
    assert (seeded.web_lock, seeded.web_aspect, seeded.web_portrait) == (False, "16:9", True)
    assert seeded.style == "classic"
    assert seeded.rotation == 90
    assert seeded.show_names is False
    assert seeded.lookback_hours == 0.5
    assert seeded.detector_url == "http://birdnet.local:8080"  # coerced like the file is


def test_the_environment_seeds_a_station_beside_birdnet_go(monkeypatch):
    monkeypatch.setenv("FUGLERAMME_DETECTOR_KIND", "birdweather")
    monkeypatch.setenv("FUGLERAMME_DETECTOR_STATION", "31086")
    seeded = from_env()
    assert seeded.detector_address == "https://app.birdweather.com/stations/31086"
    assert seeded.detector_url == DEFAULT_DETECTOR_URL


def test_an_unset_or_unusable_variable_leaves_the_default(monkeypatch):
    monkeypatch.delenv("FUGLERAMME_ROTATION", raising=False)
    monkeypatch.setenv("FUGLERAMME_MODE", "not-a-mode")
    monkeypatch.setenv("FUGLERAMME_DETECTOR_URL", "ftp://birdnet.local")
    seeded = from_env()
    assert seeded.rotation == Settings().rotation
    assert seeded.mode == Settings().mode
    assert seeded.detector_url == DEFAULT_DETECTOR_URL


def test_the_environment_is_a_seed_and_the_saved_file_still_wins(tmp_path, monkeypatch):
    monkeypatch.setenv("FUGLERAMME_STYLE", "classic")
    path = tmp_path / "s.json"
    assert SettingsStore(path, from_env()).get().style == "classic"

    path.write_text(json.dumps({"style": "custom"}))
    assert SettingsStore(path, from_env()).get().style == "custom"


def test_the_external_panel_is_off_until_seeded_or_saved(tmp_path, monkeypatch):
    """Off by default, so a frame that updates into it serves nothing new."""
    assert Settings().external_panel is False
    monkeypatch.setenv("FUGLERAMME_EXTERNAL_PANEL", "true")
    path = tmp_path / "s.json"
    assert SettingsStore(path, from_env()).get().external_panel is True

    path.write_text(json.dumps({"external_panel": False}))
    assert SettingsStore(path, from_env()).get().external_panel is False
    path.write_text(json.dumps({"external_panel": "nonsense"}))
    assert SettingsStore(path, Settings()).get().external_panel is False


def test_the_panel_size_follows_the_inky_until_another_is_saved(tmp_path):
    """Following the Inky, else the 13.3", is what the external panel got before
    there was a choice."""
    path = tmp_path / "s.json"
    assert SettingsStore(path).get().external_panel_size == SAME_AS_INKY

    path.write_text(json.dumps({"external_panel_size": "7.3"}))
    assert SettingsStore(path).get().external_panel_size == "7.3"
    path.write_text(json.dumps({"external_panel_size": "7.5"}))
    assert SettingsStore(path).get().external_panel_size == "7.5"
    path.write_text(json.dumps({"external_panel_size": "13.3-portrait"}))
    assert SettingsStore(path).get().external_panel_size == "13.3-portrait"
    for nonsense in ("8", "1600x1200", None, ["13.3"]):
        path.write_text(json.dumps({"external_panel_size": nonsense}))
        assert SettingsStore(path).get().external_panel_size == SAME_AS_INKY


def test_a_seeded_rotation_never_turns_a_page_the_file_holds_flat(tmp_path, monkeypatch):
    """A container seeded with FUGLERAMME_ROTATION=90 whose admin later saved 0:
    the file's rotation decides the portrait default, not the seed's."""
    monkeypatch.setenv("FUGLERAMME_ROTATION", "90")
    path = tmp_path / "s.json"
    assert SettingsStore(path, from_env()).get().web_size(None) == (1080, 1440)
    path.write_text(json.dumps({"rotation": 0}))
    assert SettingsStore(path, from_env()).get().web_size(None) == (1440, 1080)
    path.write_text(json.dumps({"rotation": 45}))  # not a quarter turn: the seed's 90 stands
    assert SettingsStore(path, from_env()).get().web_size(None) == (1080, 1440)


def test_the_session_secret_is_not_seeded_from_the_environment(monkeypatch):
    """Every other field is something the admin offers; this one the frame mints at
    the first sign-in, and an image that shipped one would hand every frame built
    from it the same cookie key."""
    monkeypatch.setenv("FUGLERAMME_SESSION_SECRET", "not-a-secret")
    assert from_env().session_secret == ""


def test_the_file_is_readable_only_by_the_frame(tmp_path):
    """It holds the admin's password and the secret its session cookie is
    signed with, in the clear, so nobody else on the machine gets to read it."""
    store = SettingsStore(tmp_path / "s.json")
    store.update(admin_password="wren-house")
    assert stat.S_IMODE(store.path.stat().st_mode) == 0o600


def test_the_file_is_never_written_under_the_umask_first(tmp_path):
    """The mode belongs to the temp file from the moment it exists: created at 0644
    and narrowed after, the password is there for the reading in between."""
    previous = os.umask(0o022)  # what a shell hands the frame
    try:
        store = SettingsStore(tmp_path / "s.json")
        store.update(admin_password="wren-house")
    finally:
        os.umask(previous)

    assert stat.S_IMODE(store.path.stat().st_mode) == 0o600


def test_an_admin_password_is_kept_exactly_as_typed(tmp_path):
    """The login page compares what was typed, so a trailing space stripped on the
    way in would save a password that then signs nobody in."""
    path = tmp_path / "s.json"
    store = SettingsStore(path)

    assert store.update(admin_password=" wren house ").admin_password == " wren house "
    assert SettingsStore(path).get().admin_password == " wren house "
    assert store.update(admin_password=7).admin_password == ""  # still has to be a str


def test_the_public_address_is_kept_by_shape_and_cleared_by_emptying(tmp_path):
    path = tmp_path / "settings.json"
    store = SettingsStore(path)
    assert store.get().detector_public_url == ""
    saved = store.update(detector_public_url="https://example.org/birdnet/")
    assert saved.detector_public_url == "https://example.org/birdnet"
    assert store.update(detector_public_url="").detector_public_url == ""


def test_wifi_setup_is_on_and_the_hotspot_open_unless_set(tmp_path):
    settings = SettingsStore(tmp_path / "settings.json").get()
    assert settings.wifi_setup is True
    assert settings.hotspot_password == ""


@pytest.mark.parametrize(
    ("typed", "kept"), [("", ""), ("eight888", "eight888"), ("short", ""), ("x" * 64, "")]
)
def test_a_hotspot_password_wpa2_would_refuse_is_not_saved(tmp_path, typed, kept):
    store = SettingsStore(tmp_path / "settings.json")
    assert store.update(hotspot_password=typed).hotspot_password == kept


def test_perch_regions_keep_the_known_ones_in_list_order(tmp_path):
    store = SettingsStore(tmp_path / "settings.json")
    saved = store.update(perch_regions="oceania, atlantis,europe, oceania")
    assert saved.perch_regions == "europe, oceania"
    assert store.update(perch_regions=", ").perch_regions == ""
