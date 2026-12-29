"""Mode invariants. The keys matter more than the pixels: a key that moves on
every detection would spend the day refreshing e-ink, and a key that never moves
would freeze the frame."""

from __future__ import annotations

import json
import os
import shutil
import sys
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest
from PIL import Image, ImageDraw, features

from fugleramme import fake, modes
from fugleramme.api import ApiSource
from fugleramme.languages import NONE, STATION, Namer, namer, numeric
from fugleramme.names import borders_dir, image_for, normalize
from fugleramme.render import collage
from fugleramme.render.border import load as load_border
from fugleramme.render.collage import KEY_LIMIT, NO_LIMIT
from fugleramme.render.page import NEW, Edges
from fugleramme.render.paper import PANEL_PAPER
from fugleramme.render.plate import PLATE_MARGIN, render_plate
from fugleramme.settings import MARGIN_CEILING, Settings
from fugleramme.source import Unavailable

BORDERS = borders_dir(Path(__file__).resolve().parents[1] / "assets" / "artwork")
NOW = datetime.now().astimezone()
BLACKBIRD, TIT = "Turdus merula", "Parus major"
ROBIN = "Erithacus rubecula"


def _row(id_: int, name: str, ago_hours: float) -> fake.Detection:
    return fake.Detection(id_, NOW - timedelta(hours=ago_hours), name, 0.9, False)


def _heard(source: ApiSource, rows: list, row: fake.Detection) -> None:
    """A new detection reaches a running fake, and the source is asked again
    rather than answering from its few seconds of memory."""
    rows.insert(0, row)
    source._cache.clear()


_noting: list[list[Path]] = []


def _note_listing(event: str, args: tuple) -> None:
    if event in ("os.scandir", "os.listdir"):
        for listed in _noting:
            listed.append(Path(args[0]))


# An audit hook hears of a listing however it is reached: glob keeps its own hold on
# `os.scandir` on some Pythons, so replacing that would hear nothing. A hook cannot be
# taken off again, so this one notes only while a test asks.
sys.addaudithook(_note_listing)


@pytest.fixture
def listed():
    """Every folder listed while the test runs, in order."""
    _noting.append([])
    yield _noting[-1]
    _noting.clear()


@pytest.fixture
def images(tmp_path):
    """Two species with artwork, in a style of their own."""
    style = tmp_path / "classic"
    (style / "birds").mkdir(parents=True)
    for key in ("turdus-merula", "parus-major"):
        Image.new("RGBA", (120, 90), (40, 40, 40, 255)).save(style / "birds" / f"{key}.png")
    (style / "perches").mkdir()
    Image.new("RGBA", (80, 60), (20, 20, 20, 255)).save(style / "perches" / "twig.png")
    return tmp_path


def _draw(images, name: str) -> None:
    """Give a species a plate, so it can hold a place on the page."""
    Image.new("RGBA", (120, 90), (40, 40, 40, 255)).save(
        images / "classic" / "birds" / f"{normalize(name)}.png"
    )


def _ctx(source, images, tmp_path, mode, panel=False, **overrides):
    settings = Settings(mode=mode, **overrides)
    return modes.context(
        source,
        images,
        tmp_path,
        settings,
        namer("sci", "", tmp_path),
        (400, 300),
        textured=False,
        panel=panel,
    )


def test_every_mode_is_offered_and_the_default_is_the_collage():
    assert modes.DEFAULT_MODE == "collage"
    assert list(modes.MODES) == ["collage", "latest", "arrival"]
    assert [k for k, m in modes.MODES.items() if m.windowed] == ["collage"]
    assert modes.mode_of("gone") is modes.MODES["collage"]


@pytest.mark.parametrize("mode", list(modes.MODES))
def test_every_mode_draws_something(tmp_path, images, source, mode):
    detections = source(rows=[_row(2, TIT, 2), _row(1, BLACKBIRD, 1)])
    page = modes.render(_ctx(detections, images, tmp_path, mode))
    assert np.asarray(page).std() > 1


@pytest.mark.parametrize("mode", list(modes.MODES))
def test_an_empty_record_falls_back_to_the_perch(tmp_path, images, source, mode):
    page = modes.render(_ctx(source(rows=[]), images, tmp_path, mode))
    assert np.asarray(page).std() > 1  # the branch, not bare paper


def _bare(page: Image.Image) -> bool:
    """Nothing on the panel's flat paper."""
    return page.getcolors() == [(page.width * page.height, PANEL_PAPER)]


def test_an_image_that_will_not_open_costs_the_page_that_bird_alone(
    tmp_path, images, source, caplog
):
    birds = images / "classic" / "birds"
    whole = (birds / "parus-major.png").read_bytes()
    (birds / "parus-major.png").write_bytes(whole[: len(whole) // 2])
    detections = source(rows=[_row(2, TIT, 1), _row(1, BLACKBIRD, 2)])

    page, listing = modes.page(_ctx(detections, images, tmp_path, "collage"))
    assert [bird.scientific_name for bird in listing.birds] == [BLACKBIRD]
    assert not _bare(page)
    assert "parus-major.png" in caplog.text

    # The tit is the latest bird and the newest, so those pages have none to draw.
    for mode in ("latest", "arrival"):
        page, listing = modes.page(_ctx(detections, images, tmp_path, mode))
        assert listing.birds == ()
        assert not _bare(page)  # the branch

    assert caplog.text.count("Leaving out") == 1


def test_an_image_drawn_while_it_was_copied_comes_back_once_it_is_whole(tmp_path, images, source):
    """And the page settles: a key that kept moving would refresh e-ink all day."""
    tit = images / "classic" / "birds" / "parus-major.png"
    whole = tit.read_bytes()
    tit.write_bytes(whole[: len(whole) // 2])
    os.utime(tit, ns=(1, 1))
    ctx = _ctx(source(rows=[_row(1, TIT, 1)]), images, tmp_path, "latest")
    before = modes.state_key(ctx)
    assert modes.page(ctx)[1].birds == ()
    assert modes.state_key(ctx) == before

    tit.write_bytes(whole[: len(whole) // 2 + 5])  # further along, and still not whole
    os.utime(tit, ns=(2, 2))
    further = modes.state_key(ctx)
    assert modes.page(ctx)[1].birds == ()
    assert modes.state_key(ctx) == further

    tit.write_bytes(whole)
    after = modes.state_key(ctx)
    assert after not in (before, further)
    assert [bird.scientific_name for bird in modes.page(ctx)[1].birds] == [TIT]
    assert modes.state_key(ctx) == after


def test_a_perch_that_will_not_open_leaves_bare_paper(tmp_path, images, source):
    (images / "classic" / "perches" / "twig.png").write_bytes(b"")
    page, listing = modes.page(_ctx(source(rows=[]), images, tmp_path, "collage"))
    assert _bare(page)
    assert listing.perch is None


def test_the_latest_bird_holds_the_page_while_the_same_bird_calls(tmp_path, images, detector):
    rows = [_row(1, BLACKBIRD, 2)]
    url, _httpd = detector(rows=rows)
    detections = ApiSource(url)
    before = modes.state_key(_ctx(detections, images, tmp_path, "latest"))

    _heard(detections, rows, _row(2, BLACKBIRD, 1))
    assert modes.state_key(_ctx(detections, images, tmp_path, "latest")) == before


def test_the_run_holding_the_page_is_counted_past_a_bird_with_no_artwork(tmp_path, images, source):
    detections = source(
        rows=[_row(4, BLACKBIRD, 1), _row(3, ROBIN, 2), _row(2, BLACKBIRD, 3), _row(1, TIT, 4)]
    )
    held = modes.holding(_ctx(detections, images, tmp_path, "latest"))
    assert held is not None and (held[0], held[2]) == (BLACKBIRD, 2)


def test_the_newest_arrival_knows_its_place_in_the_life_list(tmp_path, images, source):
    detections = source(rows=[_row(3, ROBIN, 1), _row(2, TIT, 100), _row(1, BLACKBIRD, 200)])
    assert modes.arrival_place(_ctx(detections, images, tmp_path, "arrival")) == 2


def test_the_latest_bird_changes_the_page_when_the_species_changes(tmp_path, images, detector):
    rows = [_row(1, BLACKBIRD, 2)]
    url, _httpd = detector(rows=rows)
    detections = ApiSource(url)
    before = modes.state_key(_ctx(detections, images, tmp_path, "latest"))

    _heard(detections, rows, _row(2, TIT, 1))
    assert modes.state_key(_ctx(detections, images, tmp_path, "latest")) != before


def test_the_latest_bird_skips_a_species_it_cannot_draw(tmp_path, images, source):
    (images / "classic" / "birds" / "parus-major.png").unlink()
    detections = source(rows=[_row(2, TIT, 1), _row(1, BLACKBIRD, 2)])
    assert modes.state_key(_ctx(detections, images, tmp_path, "latest"))[-1][0] == BLACKBIRD


def test_the_collage_holds_the_page_when_a_bird_already_on_it_calls_again(
    tmp_path, images, detector
):
    """species_since ranks by count, so re-hearing a bird can overtake another
    and reorder the window. The set is the same, so the page must be too."""
    rows = [_row(3, BLACKBIRD, 1), _row(2, TIT, 2), _row(1, TIT, 2)]
    url, _httpd = detector(rows=rows)
    detections = ApiSource(url)
    before = modes.state_key(_ctx(detections, images, tmp_path, "collage"))

    for id_ in (4, 5):
        _heard(detections, rows, _row(id_, BLACKBIRD, 0))

    assert detections.species_since()[0][0] == BLACKBIRD  # the ranking did flip
    assert modes.state_key(_ctx(detections, images, tmp_path, "collage")) == before


def test_a_poll_with_nothing_changed_lists_no_folder(tmp_path, images, source, listed):
    """The loop and every open kiosk ask for the key every few seconds, and a shipped
    style is 1,400 files. A poll finds the styles again, and lists nothing inside one."""
    detections = source(rows=[_row(2, TIT, 2), _row(1, BLACKBIRD, 1)])
    style = images / "classic"
    for folder in (style, *style.iterdir()):
        os.utime(folder, (0, 1))  # long settled, so its listing is kept

    def poll() -> tuple:
        return modes.state_key(_ctx(detections, images, tmp_path, "collage"))

    first = poll()
    assert style / "birds" in listed  # the style's birds were listed, and the listing was noted
    listed.clear()
    assert poll() == first
    assert not [folder for folder in listed if folder.is_relative_to(style)]


def test_a_limit_keeps_the_most_heard_and_the_ranking_takes_the_other_end(tmp_path, images, source):
    detections = source(rows=[_row(3, TIT, 1), _row(2, BLACKBIRD, 1), _row(1, BLACKBIRD, 2)])
    for ranking, expected in (("heard", BLACKBIRD), ("rarest", TIT)):
        ctx = _ctx(detections, images, tmp_path, "collage", species_limit=1, ranking=ranking)
        assert modes._selected(ctx) == [expected]


def test_a_bird_crossing_the_limit_repaints_although_the_window_never_moved(
    tmp_path, images, detector
):
    """Under a limit two birds can trade places across the page while the set of
    species heard sits perfectly still - and the picture changes."""
    rows = [_row(3, TIT, 1), _row(2, BLACKBIRD, 1), _row(1, BLACKBIRD, 2)]
    url, _httpd = detector(rows=rows)
    detections = ApiSource(url)

    def ctx():
        return _ctx(detections, images, tmp_path, "collage", species_limit=1)

    window = {name for name, _ in detections.species_since()}
    before = modes.state_key(ctx())
    assert modes._selected(ctx()) == [BLACKBIRD]

    for id_ in range(4, 9):
        _heard(detections, rows, _row(id_, TIT, 0))

    assert {name for name, _ in detections.species_since()} == window  # same birds heard
    assert modes._selected(ctx()) == [TIT]  # different bird on the page
    assert modes.state_key(ctx()) != before  # so the panel is told about it


def test_the_admin_lists_a_bird_with_no_plate_but_not_one_the_limit_left_out(
    tmp_path, images, source
):
    (images / "classic" / "birds" / "parus-major.png").unlink()  # counted, cannot be drawn
    _draw(images, ROBIN)
    rows = [_row(4, TIT, 1), _row(3, ROBIN, 1), _row(2, BLACKBIRD, 1), _row(1, BLACKBIRD, 2)]
    detections = source(rows=rows)

    every = modes.subjects(_ctx(detections, images, tmp_path, "collage"))
    assert every == sorted([BLACKBIRD, ROBIN, TIT])

    # One place, and the blackbird is the most heard, so the robin loses it.
    limited = modes.subjects(_ctx(detections, images, tmp_path, "collage", species_limit=1))
    assert limited == sorted([BLACKBIRD, TIT])  # the tit for having no plate, not for losing


def test_the_newest_arrival_is_the_latest_first_ever(tmp_path, images, source):
    detections = source(rows=[_row(3, BLACKBIRD, 1), _row(2, TIT, 100), _row(1, BLACKBIRD, 200)])
    assert modes.state_key(_ctx(detections, images, tmp_path, "arrival"))[-1][0] == TIT


def test_only_the_collage_reads_the_lookback_window(tmp_path, images, source):
    detections = source(rows=[_row(2, BLACKBIRD, 1), _row(1, TIT, 400)])
    for mode, sensitive in (("collage", True), ("latest", False), ("arrival", False)):
        short = modes.state_key(_ctx(detections, images, tmp_path, mode, lookback_hours=24))
        long = modes.state_key(_ctx(detections, images, tmp_path, mode, lookback_hours=720))
        assert (short != long) is sensitive


@pytest.mark.parametrize("mode", ["latest", "arrival"])
def test_the_margin_reaches_the_plate_modes(tmp_path, images, source, mode):
    detections = source(rows=[_row(1, BLACKBIRD, 1)])
    tight = modes.render(_ctx(detections, images, tmp_path, mode, margin=0))
    wide = modes.render(_ctx(detections, images, tmp_path, mode, margin=MARGIN_CEILING))
    assert tight.tobytes() != wide.tobytes()


def test_a_margin_under_the_plates_own_does_not_change_its_key(tmp_path, images, source):
    detections = source(rows=[_row(1, BLACKBIRD, 1)])
    keys = [modes.state_key(_ctx(detections, images, tmp_path, "latest", margin=m)) for m in (0, 7)]
    assert keys[0] == keys[1]
    keys = [
        modes.state_key(_ctx(detections, images, tmp_path, "collage", margin=m)) for m in (0, 7)
    ]
    assert keys[0] != keys[1]


def test_a_plate_keeps_to_its_window_and_its_own_floor_on_each_edge(tmp_path, images, source):
    detections = source(rows=[_row(1, BLACKBIRD, 1)])
    edges = {"margin_lock": False, "margin_top": MARGIN_CEILING, "margin_right": 0}
    ctx = _ctx(detections, images, tmp_path, "latest", panel=True, margin=0, **edges)
    page = np.asarray(modes.render(ctx)).copy()
    x0, y0, x1, y1 = ctx.birds_margin(PLATE_MARGIN).window((400, 300))
    assert (x0, y0, x1, y1) == (24, 75, 376, 276)
    page[y0:y1, x0:x1] = PANEL_PAPER
    assert (page == PANEL_PAPER).all()


def test_a_long_plate_caption_shrinks_into_its_window(tmp_path, images):
    """#293: a two-language name at Extra large on a portrait 7.3" page."""
    name = "Northern Rough-winged Swallow\n(Stelgidopteryx serripennis)"
    art = images / "classic" / "birds" / "turdus-merula.png"
    size = (480, 800)
    page = np.asarray(
        render_plate(art, name, "14:05", size, textured=False, label_size="xlarge")
    ).copy()
    x0, _, x1, _ = Edges.even(PLATE_MARGIN).window(size)
    page[:, x0:x1] = PANEL_PAPER
    assert (page == PANEL_PAPER).all()


def test_the_key_carries_what_the_page_is_drawn_from(tmp_path, images, source):
    detections = source(rows=[_row(1, BLACKBIRD, 1)])
    base = _ctx(detections, images, tmp_path, "latest")
    for change in ({"show_names": False}, {"label_font": "bitter"}, {"label_size": "large"}):
        assert modes.state_key(
            _ctx(detections, images, tmp_path, "latest", **change)
        ) != modes.state_key(base)
    # The region picks the perch only, so it repaints an empty page and no other.
    oceania = _ctx(detections, images, tmp_path, "latest", perch_regions="oceania")
    assert modes.state_key(oceania) == modes.state_key(base)
    empty = _ctx(source(rows=[]), images, tmp_path, "latest")
    empty_oceania = _ctx(source(rows=[]), images, tmp_path, "latest", perch_regions="oceania")
    assert modes.state_key(empty_oceania) != modes.state_key(empty)


def test_switching_mode_changes_the_page(tmp_path, images, source):
    detections = source(rows=[_row(2, TIT, 2), _row(1, BLACKBIRD, 1)])
    keys = {modes.state_key(_ctx(detections, images, tmp_path, m)) for m in modes.MODES}
    assert len(keys) == len(modes.MODES)


def test_a_render_is_cached_until_its_key_moves(tmp_path, images, source):
    detections = source(rows=[_row(1, BLACKBIRD, 1)])
    ctx = _ctx(detections, images, tmp_path, "latest")
    assert modes.png_bytes(ctx) is modes.png_bytes(ctx)
    assert modes.png_bytes(_ctx(detections, images, tmp_path, "arrival")) != modes.png_bytes(ctx)


def test_a_numbered_key_caps_the_page(tmp_path, images, source):
    detections = source(rows=[_row(1, BLACKBIRD, 1)])
    limit = lambda **s: _ctx(detections, images, tmp_path, "collage", **s).species_limit
    assert limit(name_key=True, species_limit=NO_LIMIT) == KEY_LIMIT
    assert limit(name_key=True, species_limit=12) == 12
    assert limit(name_key=True, show_names=False, species_limit=NO_LIMIT) == NO_LIMIT
    # The cap is for the list of names, so a page that leaves it out has none.
    assert limit(name_key=True, name_key_hidden=True, species_limit=NO_LIMIT) == NO_LIMIT


def test_the_numbered_key_moves_only_the_collage(tmp_path, images, source):
    detections = source(rows=[_row(1, BLACKBIRD, 1)])

    def key(mode, **settings):
        return modes.state_key(_ctx(detections, images, tmp_path, mode, **settings))

    for mode, moves in (("collage", True), ("latest", False)):
        off, right = key(mode, name_key=False), key(mode, name_key=True)
        left = key(mode, name_key=True, name_key_first=True)
        hidden = key(mode, name_key=True, name_key_hidden=True)
        assert len({off, right, left, hidden}) == (4 if moves else 1)
        # No list, so no side for it, and no key, so nothing to hide.
        assert key(mode, name_key=True, name_key_first=True, name_key_hidden=True) == hidden
        assert key(mode, name_key=False, name_key_first=True, name_key_hidden=True) == off


def test_the_spotlight_puts_the_latest_bird_on_a_limited_page(tmp_path, images, source):
    detections = source(rows=[_row(3, TIT, 0), _row(2, BLACKBIRD, 1), _row(1, BLACKBIRD, 2)])
    for on, expected in ((False, BLACKBIRD), (True, TIT)):
        ctx = _ctx(detections, images, tmp_path, "collage", species_limit=1, spotlight=on)
        assert modes._selected(ctx) == [expected]


def test_the_spotlight_moves_only_when_a_different_species_calls(tmp_path, images, detector):
    rows = [_row(2, TIT, 1), _row(1, BLACKBIRD, 2)]
    url, _httpd = detector(rows=rows)
    detections = ApiSource(url)

    def key():
        return modes.state_key(_ctx(detections, images, tmp_path, "collage", spotlight=True))

    before = key()
    _heard(detections, rows, _row(3, TIT, 0))
    assert key() == before
    _heard(detections, rows, _row(4, BLACKBIRD, 0))
    assert key() != before  # the same two birds, a different one in the middle


def test_a_bird_first_heard_today_is_marked_on_every_page(tmp_path, images, source):
    detections = source(rows=[_row(2, TIT, 1), _row(1, BLACKBIRD, 30)])
    for mode in modes.MODES:
        ctx = _ctx(detections, images, tmp_path, mode)
        label = modes._labeller(ctx, modes._newcomers(ctx))
        assert label(TIT).endswith(NEW) and not label(BLACKBIRD).endswith(NEW)
        assert modes.state_key(ctx) != modes.state_key(
            _ctx(detections, images, tmp_path, mode, show_names=False)
        )


def test_a_new_bird_with_no_artwork_leaves_the_page_alone(tmp_path, images, detector):
    rows = [_row(1, BLACKBIRD, 30)]
    url, _httpd = detector(rows=rows)
    detections = ApiSource(url)
    before = {m: modes.state_key(_ctx(detections, images, tmp_path, m)) for m in modes.MODES}

    _heard(detections, rows, _row(2, ROBIN, 0))

    for mode in modes.MODES:
        assert modes.state_key(_ctx(detections, images, tmp_path, mode)) == before[mode]


def test_no_mark_without_names(tmp_path, images, source):
    detections = source(rows=[_row(1, TIT, 1)])
    ctx = _ctx(detections, images, tmp_path, "collage", show_names=False)
    assert modes._marked(ctx) == ()  # or the page would redraw for a mark it does not show


def test_a_name_no_face_here_can_draw_reads_as_the_scientific_one(
    tmp_path, images, source, monkeypatch, caplog
):
    """Arabic is unreadable without raqm. Decided in the label string, so the
    collage's cache key carries it."""
    check = features.check
    monkeypatch.setattr(features, "check", lambda name: name != "raqm" and check(name))
    monkeypatch.setattr(modes, "station_locale", lambda: "ar")
    modes._cannot_draw.cache_clear()
    arabic = fake.LABELS["ar"][TIT]
    ctx = replace(
        _ctx(source(rows=[]), images, tmp_path, "collage"),
        namer=Namer(STATION, NONE, {STATION: {TIT: arabic}}, (), "ar"),
    )

    assert modes._labeller(ctx, modes._newcomers(ctx))(TIT) == TIT
    assert ctx.namer.date(NOW, modes._drawable(ctx)) == numeric(NOW, clock=False)
    assert "Arabic can't be drawn here" in caplog.text

    monkeypatch.setattr(features, "check", lambda name: name == "raqm" or check(name))
    assert modes._labeller(ctx, modes._newcomers(ctx))(TIT) == arabic


def test_a_style_that_keeps_its_halo_keeps_its_key(tmp_path, images, source):
    ctx = _ctx(source(rows=[]), images, tmp_path, "latest")
    before = modes.state_key(ctx)
    (images / "classic/style.json").write_text('{"paper_halo":true}')
    assert modes.state_key(ctx) == before


def test_a_style_in_the_data_folder_is_drawn_until_it_is_gone(tmp_path, images, source):
    pack = tmp_path / "artwork" / "photo"
    (pack / "birds").mkdir(parents=True)
    Image.new("RGBA", (120, 90), (40, 40, 40, 255)).save(pack / "birds" / "turdus-merula.png")
    (pack / "manifest.json").write_text('{"birds/turdus-merula.png": {"source": "A photographer"}}')

    def ctx(mode="collage"):
        detections = source(rows=[_row(1, BLACKBIRD, 1)])
        return _ctx(detections, images, tmp_path, mode, style="photo")

    with patch.object(modes, "render_plate", wraps=render_plate) as plate:
        modes.render(ctx("latest"))
    assert plate.call_args.args[0] == pack / "birds" / "turdus-merula.png"

    (bird,) = modes.page(ctx())[1].birds
    assert bird.credit == ("A photographer", None)
    before = modes.state_key(ctx())
    (pack / "style.json").write_text('{"spacing": 14}')
    assert modes.state_key(ctx()) != before

    shutil.rmtree(pack)
    assert ctx().style == "classic"


def test_changing_the_spacing_redraws_the_page(tmp_path, images, source):
    ctx = _ctx(source(rows=[_row(1, TIT, 1)]), images, tmp_path, "collage")
    before = modes.state_key(ctx)
    (images / "classic/style.json").write_text('{"spacing":14}')
    assert modes.state_key(ctx) != before


def test_opting_out_of_the_halo_redraws_the_page(tmp_path, images, source):
    perch = Image.new("RGBA", (120, 120))
    ImageDraw.Draw(perch).ellipse((0, 0, 119, 119), fill=(190, 192, 194, 255))
    perch.save(images / "classic/perches/twig.png")
    ctx = _ctx(source(rows=[]), images, tmp_path, "latest")
    before = modes.state_key(ctx)
    png = modes.png_bytes(ctx)
    spec = images / "classic/style.json"
    spec.write_text('{"paper_halo":false}')
    assert modes.state_key(ctx) != before
    assert modes.png_bytes(ctx) != png
    spec.unlink()
    assert modes.state_key(ctx) == before


@pytest.mark.parametrize(
    ("primary", "secondary", "names", "expected"),
    [
        (
            "en",
            "de",
            {"en": {BLACKBIRD: "Common Blackbird"}, "de": {BLACKBIRD: "Amsel"}},
            ("Common Blackbird", "Amsel"),
        ),
        ("en", NONE, {"en": {BLACKBIRD: "Common Blackbird"}}, ("Common Blackbird",)),
        (
            "en",
            "de",
            {"en": {BLACKBIRD: "Common Blackbird"}, "de": {}},
            ("Common Blackbird", BLACKBIRD),
        ),
    ],
)
def test_the_page_s_birds_carry_the_language_names(
    tmp_path, images, source, primary, secondary, names, expected
):
    ctx = replace(
        _ctx(source(rows=[_row(1, BLACKBIRD, 1)]), images, tmp_path, "collage", name_key=True),
        namer=Namer(primary, secondary, names, ()),
    )
    birds = modes.page(ctx)[1].birds
    assert birds == ((1, expected, BLACKBIRD, True, None),)


@pytest.mark.parametrize("hidden", [False, True])
def test_a_numbered_page_takes_its_numbers_from_the_drawn_order(tmp_path, images, source, hidden):
    _draw(images, ROBIN)
    detections = source(rows=[_row(3, BLACKBIRD, 0), _row(2, TIT, 1), _row(1, ROBIN, 2)])
    ctx = _ctx(
        detections,
        images,
        tmp_path,
        "collage",
        name_key=True,
        name_key_hidden=hidden,
        spotlight=True,
    )
    drawn: list[dict[int, str]] = []
    real = collage._stamp_labels

    def spy(canvas, placed, texts, *args, **kwargs):
        drawn.append(dict(texts))
        return real(canvas, placed, texts, *args, **kwargs)

    with patch.object(collage, "_stamp_labels", side_effect=spy):
        birds = modes.page(ctx)[1].birds

    selected = modes._selected(ctx)
    assert selected == sorted((BLACKBIRD, TIT, ROBIN))  # index -> name
    assert len(drawn) == 1
    numbers = {name: int(drawn[0][i]) for i, name in enumerate(selected)}
    assert numbers[BLACKBIRD] == 1  # spotlit first
    ordered = sorted(numbers, key=numbers.get)
    assert ordered != selected  # unlike name order
    assert birds == tuple((numbers[name], (name,), name, True, None) for name in ordered)


@pytest.mark.parametrize("overrides", [{"name_key": False}, {"show_names": False}])
def test_an_unnumbered_page_has_null_numbers_and_name_order(tmp_path, images, source, overrides):
    detections = source(rows=[_row(2, BLACKBIRD, 0), _row(1, TIT, 1)])
    birds = modes.page(_ctx(detections, images, tmp_path, "collage", **overrides))[1].birds
    assert birds == (
        (None, (TIT,), TIT, True, None),
        (None, (BLACKBIRD,), BLACKBIRD, True, None),
    )


@pytest.mark.parametrize("show_names", [True, False])
def test_a_bird_is_new_for_a_day_whether_names_are_on_or_not(tmp_path, images, source, show_names):
    rows = [_row(2, BLACKBIRD, 1), _row(1, TIT, 25)]
    ctx = _ctx(source(rows=rows), images, tmp_path, "collage", show_names=show_names)
    birds = modes.page(replace(ctx, lookback_hours=48))[1].birds
    assert {bird.scientific_name: bird.new for bird in birds} == {BLACKBIRD: True, TIT: False}


def _gone() -> list:
    raise Unavailable("timed out")


def test_a_failing_life_list_does_not_hold_back_a_page_without_names(
    tmp_path, images, source, monkeypatch
):
    detections = source(rows=[_row(1, BLACKBIRD, 1)])
    monkeypatch.setattr(detections, "life_list", _gone)
    birds = modes.page(_ctx(detections, images, tmp_path, "collage", show_names=False))[1].birds
    assert [(bird.scientific_name, bird.new) for bird in birds] == [(BLACKBIRD, False)]


@pytest.mark.parametrize("mode", list(modes.MODES))
def test_a_failing_life_list_holds_back_a_page_with_names(
    tmp_path, images, source, monkeypatch, mode
):
    """Drawn without it, the page would lose its marks."""
    detections = source(rows=[_row(1, BLACKBIRD, 1)])
    monkeypatch.setattr(detections, "life_list", _gone)
    with pytest.raises(Unavailable):
        modes.page(_ctx(detections, images, tmp_path, mode))


@pytest.mark.parametrize(
    ("mode", "drawing"), [("collage", "render_collage_page"), ("latest", "render_plate")]
)
def test_a_detector_gone_during_the_drawing_does_not_cost_the_page(
    tmp_path, images, source, monkeypatch, mode, drawing
):
    detections = source(rows=[_row(1, BLACKBIRD, 1)])
    draw = getattr(modes, drawing)

    def drawn(*args, **kwargs):
        monkeypatch.setattr(detections, "life_list", _gone)
        return draw(*args, **kwargs)

    monkeypatch.setattr(modes, drawing, drawn)
    birds = modes.page(_ctx(detections, images, tmp_path, mode))[1].birds
    assert [bird.new for bird in birds] == [True]


def test_a_bird_heard_during_a_slow_life_list_waits_for_the_next_page(
    tmp_path, images, source, monkeypatch
):
    """The page's key was taken without it, so drawing it now would draw the same page twice."""
    rows = [_row(1, BLACKBIRD, 1)]
    detections = source(rows=rows)
    life_list = detections.life_list

    def slow():
        _heard(detections, rows, _row(2, TIT, 0))
        return life_list()

    monkeypatch.setattr(detections, "life_list", slow)
    birds = modes.page(_ctx(detections, images, tmp_path, "collage", show_names=False))[1].birds
    assert [bird.scientific_name for bird in birds] == [BLACKBIRD]


@pytest.mark.parametrize("mode", list(modes.MODES))
def test_the_mark_reaches_the_picture(tmp_path, images, source, monkeypatch, mode):
    ctx = _ctx(source(rows=[_row(1, BLACKBIRD, 1)]), images, tmp_path, mode)
    marked = modes.render(ctx).tobytes()
    monkeypatch.setattr(modes, "NEW_HOURS", 0)
    assert modes.render(ctx).tobytes() != marked


def test_the_credit_is_for_the_variant_the_page_draws(tmp_path, images, source):
    style = images / "classic"
    Image.new("RGBA", (120, 90), (40, 40, 40, 255)).save(style / "birds" / "turdus-merula-2.png")
    credited = {"turdus-merula.png": "Gould", "turdus-merula-2.png": "Dresser"}
    (style / "manifest.json").write_text(
        json.dumps({f"birds/{file}": {"source": name} for file, name in credited.items()})
    )
    ctx = _ctx(source(rows=[_row(1, BLACKBIRD, 1)]), images, tmp_path, "latest")
    seen = set()
    for day in range(ctx.day, ctx.day + 8):
        drawn = image_for(BLACKBIRD, images / "classic", day)
        (bird,) = modes.page(replace(ctx, day=day))[1].birds
        assert bird.credit == (credited[drawn.name], None)
        seen.add(drawn.name)
    assert seen == set(credited)


def test_a_bird_is_credited_as_its_plate_is_recorded(tmp_path, images, source):
    _draw(images, ROBIN)
    url = "https://example.org/plate"
    (images / "classic" / "manifest.json").write_text(
        json.dumps(
            {
                "birds/turdus-merula.png": {"source": "von Wright", "url": url},
                "birds/parus-major.png": {"source": "Gould"},
            }
        )
    )
    rows = [_row(3, BLACKBIRD, 0), _row(2, TIT, 1), _row(1, ROBIN, 2)]
    birds = modes.page(_ctx(source(rows=rows), images, tmp_path, "collage"))[1].birds
    assert {bird.scientific_name: bird.credit for bird in birds} == {
        BLACKBIRD: ("von Wright", url),
        TIT: ("Gould", None),
        ROBIN: None,
    }


@pytest.mark.parametrize("mode", ["latest", "arrival"])
def test_the_single_bird_pages_have_no_number(tmp_path, images, source, mode):
    birds = modes.page(_ctx(source(rows=[_row(1, BLACKBIRD, 1)]), images, tmp_path, mode))[1].birds
    assert birds == ((None, (BLACKBIRD,), BLACKBIRD, True, None),)


@pytest.mark.parametrize("mode", list(modes.MODES))
def test_an_empty_page_lists_the_perch_it_draws(tmp_path, images, source, mode):
    style = images / "classic"
    Image.new("RGBA", (80, 20), (20, 20, 20, 255)).save(style / "perches" / "oak.png")
    url = "https://example.org/oak"
    (style / "manifest.json").write_text(
        json.dumps({"perches/oak.png": {"source": "Palmstruch", "url": url, "region": "europe"}})
    )
    ctx = _ctx(source(rows=[]), images, tmp_path, mode)
    perches = set()
    for day in (ctx.day, ctx.day + 1):
        picture, listing = modes.page(replace(ctx, day=day))
        oak_picture, oak = modes.page(replace(ctx, day=day, perch_regions=("europe",)))
        assert listing.birds == () and oak.perch == (("Palmstruch", url),)
        assert (picture == oak_picture) == (listing.perch == oak.perch)
        perches.add(listing.perch)
    assert perches == {oak.perch, (None,)}


@pytest.mark.parametrize("mode", list(modes.MODES))
def test_a_page_with_birds_lists_no_perch(tmp_path, images, source, mode):
    _, listing = modes.page(_ctx(source(rows=[_row(1, BLACKBIRD, 1)]), images, tmp_path, mode))
    assert listing.birds and listing.perch is None


def test_an_empty_page_of_a_style_with_no_perches_lists_none(tmp_path, images, source):
    (images / "classic" / "perches" / "twig.png").unlink()
    _, listing = modes.page(_ctx(source(rows=[]), images, tmp_path, "collage"))
    assert listing == modes.Listing()


@pytest.mark.parametrize("rows", [[], [_row(1, BLACKBIRD, 1)]])
def test_the_border_is_listed_with_its_credit_if_one_is_recorded(tmp_path, images, source, rows):
    ctx = _ctx(source(rows=rows), images, tmp_path, "collage")
    assert modes.page(ctx)[1].border is None

    shipped = BORDERS / "holly"
    record = json.loads((BORDERS / "manifest.json").read_text())["holly"]
    _, listing = modes.page(replace(ctx, border=load_border(shipped)))
    assert listing.border == ((record["source"], record["url"]),)

    own = tmp_path / "borders" / "own"
    shutil.copytree(shipped, own)
    _, listing = modes.page(replace(ctx, border=load_border(own)))
    assert listing.border == (None,)
