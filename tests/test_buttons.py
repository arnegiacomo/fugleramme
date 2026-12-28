"""What each button does. The GPIO side is Pi-only, so what is testable here is
the mapping from a press to a settings write - and that it persists."""

from __future__ import annotations

from fugleramme.buttons import HOLD, Presses, changes_for, pins_for, press
from fugleramme.modes import MODES
from fugleramme.settings import Settings, SettingsStore

STYLES = ["classic", "custom", "modern"]


def test_the_13_3_moves_button_c():
    assert pins_for("inky.inky_el133uf1") == (5, 6, 25, 24)
    assert pins_for("inky.inky_ac073tc1a") == (5, 6, 16, 24)


def test_a_walks_the_modes_and_wraps():
    settings = Settings()
    seen = []
    for _ in range(len(MODES) + 1):
        settings = Settings(mode=changes_for("A", settings, STYLES)["mode"])
        seen.append(settings.mode)
    assert seen == list(MODES)[1:] + list(MODES)[:2]


def test_a_restarts_the_walk_from_an_unknown_mode():
    assert changes_for("A", Settings(mode="gone"), STYLES) == {"mode": next(iter(MODES))}


def test_b_toggles_names():
    assert changes_for("B", Settings(show_names=True), STYLES) == {"show_names": False}
    assert changes_for("B", Settings(show_names=False), STYLES) == {"show_names": True}


def test_c_turns_the_picture_clockwise():
    # Clockwise on the glass counts settings.rotation (counter-clockwise) down.
    settings = Settings()
    seen = []
    for _ in range(4):
        settings = Settings(rotation=changes_for("C", settings, STYLES)["rotation"])
        seen.append(settings.rotation)
    assert seen == [270, 180, 90, 0]


def test_d_walks_the_styles_and_wraps():
    settings = Settings()  # unset, so the first press starts the cycle
    seen = []
    for _ in range(4):
        settings = Settings(style=changes_for("D", settings, STYLES)["style"])
        seen.append(settings.style)
    assert seen == ["classic", "custom", "modern", "classic"]


def test_d_restarts_the_cycle_from_a_stale_style():
    assert changes_for("D", Settings(style="gould"), STYLES) == {"style": "classic"}


def test_d_does_nothing_with_no_artwork():
    assert changes_for("D", Settings(), []) is None


def test_a_press_persists(tmp_path):
    store = SettingsStore(tmp_path / "settings.json")
    press("B", store, tmp_path)
    assert store.get().show_names is False
    assert SettingsStore(tmp_path / "settings.json").get().show_names is False


def test_d_reaches_the_styles_in_the_data_folder(tmp_path):
    for folder in (tmp_path / "images" / "classic", tmp_path / "data" / "artwork" / "photo"):
        (folder / "birds").mkdir(parents=True)
        (folder / "birds" / "turdus-merula.png").write_bytes(b"x")
    store = SettingsStore(tmp_path / "data" / "settings.json", Settings(style="classic"))
    press("D", store, tmp_path / "images")
    assert store.get().style == "photo"


def test_a_button_presses_when_it_is_let_go():
    presses = Presses(hold=True)
    presses.down("B", 0.0)
    assert presses.up("B")
    assert not presses.up("B")  # a release with no press before it


def test_holding_a_fires_once_while_held_and_its_release_does_nothing():
    presses = Presses(hold=True)
    presses.down("A", 10.0)
    assert presses.wait(12.0) == HOLD - 2
    assert not presses.held(14.9)
    assert presses.held(15.0)
    assert not presses.held(16.0)
    assert presses.wait(16.0) is None
    assert not presses.up("A")


def test_a_short_press_on_a_still_changes_the_mode():
    presses = Presses(hold=True)
    presses.down("A", 0.0)
    assert presses.up("A")


def test_without_a_hold_a_long_press_on_a_is_a_press():
    presses = Presses(hold=False)
    presses.down("A", 0.0)
    assert presses.wait(60.0) is None
    assert not presses.held(60.0)
    assert presses.up("A")
