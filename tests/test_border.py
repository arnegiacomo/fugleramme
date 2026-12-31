"""Borders: what ships is whole and credited, a border lands where it should and leaves the
paper inside it alone, its pieces are never stretched to fit, the birds keep clear of it, and
a frame without one keeps its page."""

from __future__ import annotations

import json
import math
import shutil
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from fugleramme import fake, modes
from fugleramme.config import PANEL_SIZES, WEB_ASPECTS, WEB_HEIGHTS
from fugleramme.languages import namer
from fugleramme.names import BORDER_SPEC, available_borders, borders_dir
from fugleramme.render import border, collage, fonts
from fugleramme.render.collage import _Sprite
from fugleramme.render.packing import LAYOUTS
from fugleramme.render.page import NO_MARGIN, Edges
from fugleramme.render.paper import INK_ALPHA, PANEL_PAPER
from fugleramme.render.plate import PLATE_MARGIN, render_plate
from fugleramme.settings import Settings, _coerce
from fugleramme.status import Status
from fugleramme.web import admin

ARTWORK = Path(__file__).resolve().parents[1] / "assets" / "artwork"
BORDERS = borders_dir(ARTWORK)
SHIPPED = available_borders(ARTWORK)
PAGES = [(800, 480), (1600, 1200), (1200, 1600)]
# Every page a frame draws: each panel and each kiosk shape, either way up.
SCREENS = sorted(
    {size for w, h in PANEL_SIZES.values() for size in ((w, h), (h, w))}
    | {
        size
        for height in WEB_HEIGHTS.values()
        for aw, ah in WEB_ASPECTS.values()
        for size in ((round(height * aw / ah), height), (height, round(height * aw / ah)))
    }
)
PAPER = (242, 237, 226)


def _loaded(name: str, folder: Path = BORDERS) -> border.Border:
    found = border.load(folder / name)
    assert found is not None
    return found


@pytest.fixture
def runs(monkeypatch) -> list[tuple[list[str], dict[str, int]]]:
    """Each side's pieces as `draw` picks them, top then side, with their lengths."""
    seen: list[tuple[list[str], dict[str, int]]] = []
    run = border._run

    def noted(layout, body, length):
        picked = run(layout, body, length)
        seen.append((picked, body))
        return picked

    monkeypatch.setattr(border, "_run", noted)
    return seen


PIECED = [name for name in SHIPPED if not _loaded(name).wooden]


# -- what ships ---------------------------------------------------------------


def test_borders_of_both_kinds_are_shipped():
    assert PIECED and len(PIECED) < len(SHIPPED)


@pytest.mark.parametrize("name", SHIPPED)
def test_a_shipped_border_holds_the_files_it_names_and_no_others(name):
    found = _loaded(name)
    files = {path.name for path in (BORDERS / name).iterdir()}
    if found.wooden:
        assert files == {BORDER_SPEC, f"{border.WOOD}{border.SUFFIX}"}
        wood = Image.open(BORDERS / name / f"{border.WOOD}{border.SUFFIX}")
        assert wood.height % 4 == 0, "four strips of one depth, one for each side"
        widest = max(max(size) / min(size) for size in SCREENS)
        assert wood.width / (wood.height / 4) >= widest / found.share, "long enough for any side"
        return
    named = border.pieces(found.layout) | {border.CORNER}
    assert files == {BORDER_SPEC, *(f"{piece}{border.SUFFIX}" for piece in named)}
    over = found.overhang
    for piece in named - {border.CORNER}:
        image = Image.open(BORDERS / name / f"{piece}{border.SUFFIX}")
        assert image.height == found.band and image.width > 2 * over, piece
    corner = Image.open(BORDERS / name / f"{border.CORNER}{border.SUFFIX}")
    assert corner.size == (found.band,) * 2
    # The birds keep clear of the sides by how deep their ink reaches, so it has to be true.
    deepest = max(
        int(np.flatnonzero((np.asarray(image.getchannel("A")) > INK_ALPHA).any(axis=1))[-1]) + 1
        for image in (
            Image.open(BORDERS / name / f"{piece}{border.SUFFIX}")
            for piece in named - {border.CORNER}
        )
    )
    assert deepest == found.ink


# Each screen, and the size its collage is packed at.
_MASKED = sorted(
    set(SCREENS)
    | {
        (round(w * collage._PACK_SHORT / min(w, h)), round(h * collage._PACK_SHORT / min(w, h)))
        for w, h in SCREENS
    }
)
_PAPERS = [
    *(Edges.even(margin) for margin in (0.0, 0.01, 0.04, PLATE_MARGIN, 0.15)),
    Edges(0, 0, 0, 0.05),
    Edges(0.18, 0.1, 0, 0.12),
    Edges(0.25, 0.2, 0, 0.01),
    Edges(0, 0.15, 0, 0.15),
]


@pytest.mark.parametrize("size", _MASKED)
@pytest.mark.parametrize("paper", _PAPERS)
def test_only_corner_pieces_deeper_than_the_sides_take_paper_from_the_birds(size, paper):
    """A corner piece that reaches deeper than the sides takes some of the paper the sides
    leave the birds, and one that reaches no deeper takes none of it, whatever paper each
    edge keeps."""
    taken = {}
    for name in ("holly", "holly-corners"):
        found = _loaded(name)
        x0, y0, x1, y1 = Edges(*(found.side_share + edge for edge in paper)).window(size)
        mask = border.KeepOut(found, NO_MARGIN, paper).mask(size)
        taken[name] = mask[y0:y1, x0:x1].sum()
    assert taken["holly-corners"] and not taken["holly"]


@pytest.mark.parametrize("name", SHIPPED)
def test_a_shipped_border_is_credited(name):
    record = json.loads((BORDERS / "manifest.json").read_text())[name]
    assert record["url"].startswith("https://")
    assert f"\n**{record['source']}** - " in (BORDERS / "ATTRIBUTION.md").read_text()


def test_the_manifest_lists_nothing_that_is_not_shipped():
    assert sorted(json.loads((BORDERS / "manifest.json").read_text())) == SHIPPED


def test_the_info_panel_states_the_terms_the_borders_give_themselves():
    assert f"**{admin.BORDER_TERMS}**" in (BORDERS / "ATTRIBUTION.md").read_text()


# -- drawing ------------------------------------------------------------------


@pytest.mark.parametrize("name", SHIPPED)
@pytest.mark.parametrize("size", PAGES)
def test_a_border_leaves_the_paper_inside_it_alone(name, size):
    found = _loaded(name)
    drawn = border.draw(Image.new("RGB", size, PAPER), found)
    assert drawn.size == size
    deep = border.depth(found, size)
    inside = (deep, deep, size[0] - deep, size[1] - deep)
    assert drawn.crop(inside).getcolors() == [((size[0] - 2 * deep) * (size[1] - 2 * deep), PAPER)]


@pytest.mark.parametrize("name", SHIPPED)
def test_a_border_inside_the_margin_leaves_the_margin_bare(name):
    size, margin = (1600, 1200), Edges(0.05, 0.1, 0.15, 0.2)
    drawn = np.asarray(border.draw(Image.new("RGB", size, PAPER), _loaded(name), margin))
    x0, y0, x1, y1 = margin.window(size)
    bare = np.ones(drawn.shape[:2], dtype=bool)
    bare[y0:y1, x0:x1] = False
    assert (drawn[bare] == PAPER).all()
    assert (drawn[y0:y1, x0:x1] != PAPER).any()
    found = _loaded(name)
    if found.wooden:  # as deep as at the edge: a share of the page, not of the window
        deep, middle = border.depth(found, size), (y0 + y1) // 2
        assert (drawn[middle, x0 + deep - 1] != PAPER).any()
        assert (drawn[middle, x0 + deep] == PAPER).all()


RED, GREEN, BLUE, MAGENTA = (200, 0, 0), (0, 120, 0), (0, 0, 200), (200, 0, 200)


def _near(pixel, colour) -> bool:
    """Within the ringing of a resize of `colour`."""
    return max(abs(int(c) - want) for c, want in zip(pixel, colour, strict=True)) < 40


def _marked(folder: Path, corners: str = "", share: float = 0.1) -> border.Border:
    """A border whose pieces show which way they were drawn. The corner is inked red in its
    top-left quarter and blue in its top-right one. The side piece is inked green across its
    outer half, carries a blue mark near its start on its inner half, and sits between two
    ends of overhang, so a piece drawn out of place leaves a gap. The overhang is magenta on
    its inner half, where the corner is bare, so what the end pieces spill under the corners
    shows."""
    band, over = 20, 3
    corner = Image.new("RGBA", (band, band), (0, 0, 0, 0))
    corner.paste((*RED, 255), (0, 0, band // 2, band // 2))
    corner.paste((*BLUE, 255), (band // 2, 0, band, band // 2))
    corner.save(folder / f"{border.CORNER}{border.SUFFIX}", lossless=True)
    side = Image.new("RGBA", (band + 2 * over, band), (0, 0, 0, 0))
    # Like the holly's stem, the band runs a pixel into the overhang either side, so where
    # two pieces meet they overlap instead of meeting soft edge to soft edge.
    side.paste((*GREEN, 255), (over - 1, 0, over + band + 1, band // 2))
    side.paste((*BLUE, 255), (over + 2, band // 2, over + 10, band))
    for x in (0, over + band):
        side.paste((*MAGENTA, 255), (x, band // 2 + 2, x + over, band))
    side.save(folder / f"s{border.SUFFIX}", lossless=True)
    spec = {"band": band, "share": share, "overhang": over, "layout": {"repeat": ["s"]}}
    if corners:
        spec["corners"] = corners
    (folder / BORDER_SPEC).write_text(json.dumps(spec))
    return _loaded(folder.name, folder.parent)


@pytest.mark.parametrize("size", [(400, 200), (200, 400), (333, 217)])
@pytest.mark.parametrize("share", [0.05, 0.1, 0.15])
def test_every_corner_and_side_is_turned_to_face_out(tmp_path, size, share):
    """Drawn at half, the same and half again its pieces' size."""
    marked = _marked(tmp_path, share=share)
    width, height = size
    page = np.asarray(border.draw(Image.new("RGB", size, PAPER), marked))
    deep = border.depth(marked, size)
    for x, y in ((1, 1), (width - 2, 1), (1, height - 2), (width - 2, height - 2)):
        assert _near(page[y, x], RED), (x, y)
    # The corners' inner quarters are bare, short of where the sides spill under them.
    for x, y in ((deep // 2 + 1, deep // 2 + 1), (width - deep // 2 - 2, height - deep // 2 - 2)):
        assert _near(page[y, x], PAPER), (x, y)
    # Each side's ink is on its outer half, all along it, with no gap at a join.
    along_x, along_y = slice(deep, width - deep), slice(deep, height - deep)
    for outer, inner in (
        (page[1, along_x], page[deep - 2, along_x]),
        (page[height - 2, along_x], page[height - deep + 1, along_x]),
        (page[along_y, 1], page[along_y, deep - 2]),
        (page[along_y, width - 2], page[along_y, width - deep + 1]),
    ):
        # Green to within the ringing of a resize, where a gap would show the paper.
        assert (abs(outer.astype(int) - GREEN).max(axis=-1) < 40).all()
        assert not (inner == GREEN).all(axis=-1).any()
    # Each side is the top turned to face out, so a piece's start mark is at the top's left,
    # the right side's top, the bottom's right and the left side's bottom.
    inner, mark = deep * 3 // 4, deep + round(6 * deep / 20)
    for x, y in (
        (mark, inner),
        (width - inner - 1, mark),
        (width - mark - 1, height - inner - 1),
        (inner, height - mark - 1),
    ):
        assert _near(page[y, x], BLUE), (x, y)
    # The top's first piece spills its overhang under the top-left corner.
    reach = max(1, round(marked.overhang * deep / marked.band / 2))
    red, green, blue = (int(c) for c in page[deep * 3 // 4, deep - reach])
    assert min(red, blue) - green > 60, "magenta, where at half size it is a pixel and a half"


@pytest.mark.parametrize("size", SCREENS)
def test_a_ruled_line_runs_unbroken_between_the_corners(size):
    """Holly Corners' sides are one ruled line drawn piece by piece with no overhang to cover a
    join, so a piece drawn a pixel short would show a gap."""
    found = _loaded("holly-corners")
    page = np.asarray(border.draw(Image.new("RGB", size, PAPER), found))
    deep = border.depth(found, size)
    row = max(1, round(found.ink * deep / found.band) // 2)
    assert (page[row, deep : size[0] - deep] != PAPER).any(axis=1).all()
    assert (page[deep : size[1] - deep, row] != PAPER).any(axis=1).all()


def test_a_piece_with_no_overhang_is_drawn_the_full_length_of_its_place(tmp_path):
    """A side drawn a few percent longer than its pieces still has no gap between them."""
    band = 20
    Image.new("RGBA", (band, band), (0, 0, 0, 0)).save(
        tmp_path / f"{border.CORNER}{border.SUFFIX}", lossless=True
    )
    side = Image.new("RGBA", (100, band), (0, 0, 0, 0))
    side.paste((*GREEN, 255), (0, 0, 100, band // 2))
    side.save(tmp_path / f"s{border.SUFFIX}", lossless=True)
    spec = {"band": band, "share": 0.1, "layout": {"repeat": ["s"]}}
    (tmp_path / BORDER_SPEC).write_text(json.dumps(spec))
    size = (349, 200)  # three pieces stretched 3% fill the top
    page = np.asarray(
        border.draw(Image.new("RGB", size, PAPER), _loaded(tmp_path.name, tmp_path.parent))
    )
    deep = border.depth(_loaded(tmp_path.name, tmp_path.parent), size)
    assert all(_near(pixel, GREEN) for pixel in page[2, deep : size[0] - deep])


@pytest.mark.parametrize("corners", ["", "mirror"])
def test_corners_are_turned_or_mirrored_as_the_border_says(tmp_path, corners):
    found = _marked(tmp_path, corners)
    size = (400, 200)
    page = np.asarray(border.draw(Image.new("RGB", size, PAPER), found))
    deep = border.depth(found, size)
    top_left, top_right = page[:deep, :deep], page[:deep, -deep:]
    bottom_left, bottom_right = page[-deep:, :deep], page[-deep:, -deep:]
    if corners == "mirror":
        assert (top_right == top_left[:, ::-1]).all()
        assert (bottom_left == top_left[::-1]).all()
    else:
        assert (top_right == np.rot90(top_left, -1)).all()
        assert (bottom_left == np.rot90(top_left)).all()
    assert (bottom_right == np.rot90(top_left, 2)).all()


@pytest.mark.parametrize("name", PIECED)
@pytest.mark.parametrize("size", SCREENS)
def test_a_piece_is_never_drawn_far_from_its_true_length(runs, name, size):
    """Whole pieces, then a few percent along the side to close the gap: never a stretch.
    Inside a wide margin the sides are short for the smallest piece, and they may be drawn
    up to a tenth off."""
    found = _loaded(name)
    deep = border.depth(found, size)
    for at, limit in (
        (NO_MARGIN, 0.04),
        (Edges.even(0.2), 0.1),
        (Edges(0.02, 0.2, 0.05, 0.1), 0.1),
    ):
        runs.clear()
        border.draw(Image.new("RGB", size, PAPER), found, at)
        x0, y0, x1, y1 = at.window(size)
        for (chosen, body), length in zip(runs, (x1 - x0, y1 - y0), strict=True):
            drawn = sum(body[piece] for piece in chosen) * deep / found.band
            assert abs((length - 2 * deep) / drawn - 1) <= limit, (at, length, chosen)


@pytest.mark.parametrize("panel", sorted(set(PANEL_SIZES.values())))
@pytest.mark.parametrize("height", sorted(WEB_HEIGHTS.values()))
def test_a_kiosk_locked_to_the_panel_is_set_with_the_panels_pieces(runs, panel, height):
    """The locked kiosk draws the panel's page at its own size: the same holly round it."""
    found = _loaded("holly")
    kiosk = (round(height * panel[0] / panel[1]), height)
    for at in (NO_MARGIN, Edges.even(0.06), Edges(0.1, 0.02, 0.05, 0.15)):
        border.draw(Image.new("RGB", panel, PAPER), found, at)
        on_glass = [chosen for chosen, _ in runs[-2:]]
        border.draw(Image.new("RGB", kiosk, PAPER), found, at)
        assert [chosen for chosen, _ in runs[-2:]] == on_glass, at


def test_a_side_always_keeps_its_middle_in_the_middle():
    body = {"a": 100, "m": 60, "s": 20}
    layout = {"repeat": ["a"], "middle": [["m"], ["m", "s"], []], "repeat2": ["a"]}
    # At 490, two pieces and three (500) would be nearer than two either side of the longest
    # middle (480), and 480 is what is set.
    for length in (460, 480, 490, 600, 660, 680):
        pieces = border._run(layout, body, length)
        factor = length / sum(body[piece] for piece in pieces)
        middle = [i for i, p in enumerate(pieces) if p != "a"]
        left = middle[0] if middle else len(pieces) // 2
        right = len(pieces) - (middle[-1] + 1 if middle else left)
        assert left == right, (length, pieces)
        assert abs(factor - 1) <= 0.04


def test_a_wooden_side_is_the_middle_of_its_own_strip():
    found = _loaded("walnut")
    wide, narrow = (
        np.asarray(border.draw(Image.new("RGB", (w, 480), PAPER), found)) for w in (800, 700)
    )
    deep = border.depth(found, (800, 480))
    row = deep // 2
    assert (wide[row, 300:500] == narrow[row, 250:450]).all()


STRIPS = [(200, 40, 40), (40, 160, 40), (40, 40, 200), (200, 200, 40)]


def test_each_wooden_side_has_its_own_strip_and_the_corners_are_mitred(tmp_path):
    """A wood of four plain strips: top, right, bottom and left are cut from one each, and in
    a corner each side's wood runs to the diagonal."""
    wood = Image.new("RGB", (600, 80))
    for row, colour in enumerate(STRIPS):
        wood.paste(colour, (0, row * 20, 600, (row + 1) * 20))
    wood.save(tmp_path / f"{border.WOOD}{border.SUFFIX}", lossless=True)
    (tmp_path / BORDER_SPEC).write_text(json.dumps({border.WOOD: True, "share": 0.1}))
    size = (400, 300)
    page = np.asarray(
        border.draw(Image.new("RGB", size, PAPER), _loaded(tmp_path.name, tmp_path.parent))
    )
    deep, (width, height) = border.depth(_loaded(tmp_path.name, tmp_path.parent), size), size
    top, right, bottom, left = STRIPS
    mid = deep // 2
    for (x, y), colour in (
        ((width // 2, mid), top),
        ((width - mid - 1, height // 2), right),
        ((width // 2, height - mid - 1), bottom),
        ((mid, height // 2), left),
        ((deep - 6, 4), top),  # top-left corner, above the diagonal
        ((4, deep - 6), left),  # and below it
        ((width - deep + 5, 4), top),
        ((width - 5, deep - 6), right),
    ):
        assert _near(page[y, x], colour), ((x, y), page[y, x], colour)
    # The side planks are a shade darker than the top and bottom, from the same wood.
    for (x, y), colour in (((width - mid - 1, height // 2), right), ((mid, height // 2), left)):
        assert sum(int(c) for c in page[y, x]) < sum(colour) - 10
    # A hairline a little darker than the wood runs along the outside and the inside edge, one
    # pixel each; the joins have none.
    for row in (0, deep - 1):
        assert sum(int(c) for c in page[row, width // 2]) < sum(top) - 40
    assert _near(page[1, width // 2], top) and _near(page[deep - 2, width // 2], top)
    assert any(_near(page[deep // 2, deep // 2], strip) for strip in (top, left))


def test_a_border_that_cannot_be_read_draws_none(tmp_path):
    assert border.load(tmp_path / "gone") is None
    (tmp_path / BORDER_SPEC).write_text("{")
    assert border.load(tmp_path) is None
    (tmp_path / BORDER_SPEC).write_text(json.dumps({"share": 0.1}))
    assert border.load(tmp_path) is None, "a border of pieces names its band and layout"


@pytest.mark.parametrize(
    "spoiled",
    [
        {"corner": None},
        {"repeat": []},
        {"share": 0.6},
        {"share": "wide"},
        {"wood": False},
        {"ink": 0},
        {"ink": "21"},
        {"overhang": -1},
    ],
    ids=[
        "a piece missing",
        "nothing to repeat",
        "too deep",
        "a depth not a number",
        "not wood",
        "no ink",
        "ink not a number",
        "negative overhang",
    ],
)
def test_a_border_that_cannot_be_drawn_is_not_loaded(tmp_path, spoiled):
    """A border someone made by hand that would fail to draw draws nothing instead, so the
    page carries on without it."""
    (tmp_path / "good").mkdir()
    good = _marked(tmp_path / "good")
    spec = {
        "band": good.band,
        "share": good.share,
        "overhang": good.overhang,
        "layout": good.layout,
    }
    if "corner" in spoiled:
        (tmp_path / "good" / f"{border.CORNER}{border.SUFFIX}").unlink()
    if "repeat" in spoiled:
        spec["layout"] = {"repeat": []}
    if "share" in spoiled:
        spec["share"] = spoiled["share"]
    for key in ("ink", "overhang"):
        if key in spoiled:
            spec[key] = spoiled[key]
    if "wood" in spoiled:
        spec = {border.WOOD: False, "share": 0.1}
        Image.new("RGB", (600, 80)).save(tmp_path / "good" / f"{border.WOOD}{border.SUFFIX}")
    (tmp_path / "good" / BORDER_SPEC).write_text(json.dumps(spec))
    assert border.load(tmp_path / "good") is None


# -- settings and the page ----------------------------------------------------


def test_the_settings_keep_a_name_and_an_updated_frame_draws_none():
    assert _coerce({"border": " holly "}, Settings()).border == "holly"
    assert _coerce({"border": 3}, Settings()).border == ""
    assert _coerce({"border_inside": True}, Settings()).border_inside is True
    assert Settings().border == "" and Settings().border_inside is False


@pytest.fixture
def artwork(tmp_path):
    """A style with two birds and a perch, and two of the shipped borders beside it."""
    style = tmp_path / "artwork" / "classic"
    (style / "birds").mkdir(parents=True)
    for key in ("turdus-merula", "parus-major"):
        Image.new("RGBA", (120, 90), (40, 40, 40, 255)).save(style / "birds" / f"{key}.png")
    (style / "perches").mkdir()
    Image.new("RGBA", (300, 300), (20, 20, 20, 255)).save(style / "perches" / "twig.png")
    for name in ("holly-corners", "walnut"):
        shutil.copytree(BORDERS / name, tmp_path / "borders" / name)
    shutil.copy(BORDERS / "manifest.json", tmp_path / "borders")
    return tmp_path / "artwork"


def _ctx(source, artwork, mode="collage", size=(400, 300), **settings):
    return modes.context(
        source,
        artwork,
        artwork,
        Settings(mode=mode, **settings),
        namer("sci", "", artwork),
        size,
        textured=False,
    )


def test_only_a_shipped_border_is_read(source, artwork):
    detections = source(rows=[])
    assert _ctx(detections, artwork, border="walnut").border is not None
    shutil.copytree(artwork.parent / "borders" / "walnut", artwork.parent / "elsewhere")
    for name in ("gone", "../elsewhere", str(artwork.parent / "elsewhere")):
        assert _ctx(detections, artwork, border=name).border is None


@pytest.mark.parametrize("mode", list(modes.MODES))
def test_picking_a_border_repaints_and_no_border_keeps_the_page_key(source, artwork, mode):
    detections = source(rows=[])
    plain = modes.state_key(_ctx(detections, artwork, mode))
    assert modes.state_key(_ctx(detections, artwork, mode, border_inside=True)) == plain
    framed = modes.state_key(_ctx(detections, artwork, mode, border="walnut"))
    assert framed != plain
    inside = _ctx(detections, artwork, mode, border="walnut", border_inside=True)
    assert modes.state_key(inside) != framed


def test_a_border_at_the_margin_repaints_a_plate_when_the_margin_moves(source, artwork):
    """The plate keeps 8% of paper whatever the margin under it, but a border sits at it."""
    detections = source(rows=[])
    keys = {
        modes.state_key(
            _ctx(detections, artwork, "latest", border="walnut", border_inside=True, margin=m)
        )
        for m in (2, 4)
    }
    assert len(keys) == 2


@pytest.mark.parametrize("inside", [False, True])
def test_the_birds_keep_paper_between_them_and_the_border(source, artwork, inside):
    ctx = _ctx(source(rows=[]), artwork, border="walnut", border_inside=inside, margin=6)
    found = ctx.border
    assert found is not None
    paper = collage.DEFAULT_MARGIN if inside else 0.06
    for edge, start in zip(ctx.birds_margin(), ctx.border_at(), strict=True):
        assert edge - (start + found.share) >= paper - 1e-9
    assert ctx.keep_out() is None, "a wooden border has no corner pieces"
    corner = _ctx(source(rows=[]), artwork, border="holly-corners", border_inside=inside, margin=6)
    pieces = corner.border
    assert pieces is not None
    kept = corner.keep_out()
    assert kept is not None and kept.at == corner.border_at()
    assert kept.paper == pytest.approx(Edges.even(paper)), "the same paper from the corners"
    for edge, start in zip(corner.birds_margin(), corner.border_at(), strict=True):
        assert edge < start + pieces.share, "from its sides, only as far as their ink reaches"


def _spread(ink: np.ndarray, rx: int, ry: int) -> np.ndarray:
    """`ink` stamped at every offset within an ellipse reaching `rx` to either side and `ry`
    above and below."""
    height, width = ink.shape
    wide = np.pad(ink, ((ry, ry), (rx, rx)))
    out = np.zeros_like(ink)
    for dy in range(-ry, ry + 1):
        for dx in range(-rx, rx + 1):
            if abs(dx) <= (rx * math.sqrt(1 - (dy / ry) ** 2) if ry else rx):
                out |= wide[ry + dy : ry + dy + height, rx + dx : rx + dx + width]
    return out


def _lopsided(folder: Path, corners: str) -> border.Border:
    """A border with a thin rule for its sides and a corner piece that reaches further in
    along the top than down the side, so a corner set the wrong way round keeps the birds
    off the wrong paper."""
    band, rule = 40, 4
    corner = Image.new("RGBA", (band, band), (0, 0, 0, 0))
    corner.paste((*GREEN, 255), (0, 0, band, rule))
    corner.paste((*GREEN, 255), (0, 0, rule, band))
    corner.paste((*RED, 255), (22, rule, 36, 16))
    corner.paste((*BLUE, 255), (rule, 8, 10, 12))
    corner.save(folder / f"{border.CORNER}{border.SUFFIX}", lossless=True)
    side = Image.new("RGBA", (band, band), (0, 0, 0, 0))
    side.paste((*GREEN, 255), (0, 0, band, rule))
    side.save(folder / f"s{border.SUFFIX}", lossless=True)
    spec = {"band": band, "share": 0.1, "ink": rule, "layout": {"repeat": ["s"]}}
    (folder / BORDER_SPEC).write_text(json.dumps(spec | ({"corners": corners} if corners else {})))
    return _loaded(folder.name, folder.parent)


def _tangent(shape: tuple[int, int], line: tuple[int, int], radius: int) -> np.ndarray:
    """The paper a top-left corner leaves the birds inside the lines they keep to, rounded
    by a quarter circle of `radius` that touches both."""
    ys, xs = np.ogrid[: shape[0], : shape[1]]
    cx, cy = line[0] + radius, line[1] + radius
    rounded = (xs < cx) & (ys < cy) & ((xs - cx) ** 2 + (ys - cy) ** 2 >= radius**2)
    return (xs >= line[0]) & (ys >= line[1]) & ~rounded


@pytest.mark.parametrize("size", [(400, 300), (300, 400), (800, 480)])
@pytest.mark.parametrize("at", [NO_MARGIN, Edges(0.03, 0.06, 0.02, 0.05)])
@pytest.mark.parametrize(
    "paper",
    [
        NO_MARGIN,
        Edges.even(0.06),
        Edges(0.02, 0.05, 0.0, 0.03),
        Edges(0.06, 0.01, 0.03, 0.02),
    ],
)
@pytest.mark.parametrize(
    "corners", [None, "", "mirror"], ids=["holly-corners", "turned", "mirrored"]
)
def test_the_corners_keep_out_their_ink_and_the_paper_round_it(tmp_path, corners, at, paper, size):
    """The birds' rectangle gets a rounded corner where a piece reaches deeper than the
    sides: a quarter circle running on from the lines they keep to along the sides, the
    smallest that keeps them each edge's paper from the ink as it is drawn there, for a
    piece turned into its corner and for a mirrored one."""
    found = _loaded("holly-corners") if corners is None else _lopsided(tmp_path, corners)
    width, height = size
    deep = border.depth(found, size)
    x0, y0, x1, y1 = at.window(size)
    # Pasted through its own alpha, ink just over INK_ALPHA comes out between 2 and 3: the
    # one reading is never more than the ink and the other never less.
    drawn = np.asarray(border.draw(Image.new("RGBA", size, (0, 0, 0, 0)), found, at))[..., 3]
    ink, loose = drawn >= 3, drawn >= 2
    for reading in (ink, loose):
        reading[y0 + deep : y1 - deep] = False  # the sides between the corner pieces
        reading[:, x0 + deep : x1 - deep] = False
    taken = border.KeepOut(found, at, paper).mask(size)
    lines = Edges(*(a + found.side_share + p for a, p in zip(at, paper, strict=True)))
    lx0, ly0, lx1, ly1 = lines.window(size)
    top, right, bottom, left = (round(min(size) * edge) for edge in paper)
    near = (slice(0, height // 2), slice(0, width // 2))
    for mirrored, (line_x, gap_x) in enumerate(((lx0, left), (width - lx1, right))):
        for flipped, (line_y, gap_y) in enumerate(((ly0, top), (height - ly1, bottom))):
            # This corner as the top left one, and its own quarter of the page.
            turn = (
                slice(None, None, -1 if flipped else 1),
                slice(None, None, -1 if mirrored else 1),
            )
            mine, owed = taken[turn], _spread(ink[turn][near], gap_x, gap_y)
            radius = int(np.argmin(mine[line_y, line_x:]))
            assert radius == int(np.argmin(mine[line_y:, line_x])) > 3
            # Clear of the next corner on these pages, so each can be judged alone.
            assert line_x + radius < width // 2 and line_y + radius < height // 2
            free = _tangent(mine.shape, (line_x, line_y), radius)
            assert (mine[near] == ~free[near])[line_y:, line_x:].all(), "one curve"
            assert not (owed & free[near]).any(), "less paper than owed"
            # Ink deeper than both sides' own is kept the wider of the two papers, all round.
            ys, xs = np.ogrid[: height // 2, : width // 2]
            deeper = (xs > line_x - gap_x) & (ys > line_y - gap_y)
            wide = max(gap_x, gap_y)
            wider = _spread(ink[turn][near] & deeper, wide, wide)
            assert not (wider & free[near]).any(), "less than the wider paper"
            # And no more than that takes. The radius is worked out for points and pixels
            # sit a fraction further apart, worth two pixels of it at most.
            tighter = _tangent(mine.shape, (line_x, line_y), radius - 3)
            reach = _spread(loose[turn][near] & deeper, wide, wide)
            assert (reach & tighter[near]).any(), "more than it takes"


@pytest.mark.parametrize("layout", sorted(LAYOUTS))
def test_birds_keep_off_the_corners(layout):
    width, height = 500, 400
    taken = np.zeros((height, width), dtype=bool)
    taken[:110, :110] = taken[:110, -110:] = taken[-110:, :110] = taken[-110:, -110:] = True
    sprites = [_Sprite(n, 80, np.ones((80 - 6 * n, 70 - 5 * n), dtype=bool)) for n in range(9)]
    placed = LAYOUTS[layout].pack(sprites, width, height, None, taken)
    assert placed is not None
    for moved in (placed, collage._center(placed, width, height, taken)):
        for sprite, x, y in moved:
            h, w = sprite.mask.shape
            assert not (taken[y : y + h, x : x + w] & sprite.mask).any()


def test_a_cluster_moves_as_far_towards_the_middle_as_it_can():
    """Centred, the bird would land on taken paper; three quarters of the way it does not."""
    taken = np.zeros((100, 300), dtype=bool)
    taken[:, 150:] = True
    bird = _Sprite(0, 50, np.ones((50, 50), dtype=bool))
    ((_, x, y),) = collage._center([(bird, 0, 25)], 300, 100, taken)
    assert x == round(125 * 0.75) and y == 25
    assert not taken[y : y + 50, x : x + 50].any()


def test_a_collage_keeps_its_birds_off_the_corners_it_is_handed(crowded):
    """Packed to fill the sheet, the birds reach the corners unless told to keep off them:
    corners rounded for far more paper than the margin, so that they do."""
    found, size = _loaded("holly-corners"), (800, 600)
    margin = Edges.even(found.side_share + collage.DEFAULT_MARGIN)
    keep_out = border.KeepOut(found, NO_MARGIN, Edges.even(0.2))
    plain, kept = (
        (
            np.asarray(
                collage.render_collage(
                    crowded(12), size, textured=False, layout="voids", margin=margin, keep_out=k
                )
            )
            != PANEL_PAPER
        ).any(axis=2)
        for k in (None, keep_out)
    )
    taken = keep_out.mask(size)
    assert (plain & taken).any(), "they would reach them"
    assert kept.any() and not (kept & taken).any()


_NEAR = Edges.even(0.03)  # a plate's margin that lets its bird and its name reach the corners


def _keep_out() -> border.KeepOut:
    return border.KeepOut(_loaded("holly-corners"), NO_MARGIN, Edges.even(PLATE_MARGIN))


def test_a_name_that_meets_the_corners_narrows_without_shrinking_the_bird(tmp_path):
    art = tmp_path / "bird.png"
    Image.new("RGBA", (80, 300), (30, 30, 30, 255)).save(art)
    size, name = (800, 600), "A name long enough to run the width of the page"
    plain, kept = (
        np.asarray(
            render_plate(
                art, name, "", size, textured=False, label_size="large", margin=_NEAR, keep_out=k
            )
        )
        for k in (None, _keep_out())
    )
    assert (_keep_out().mask(size) & (plain < 128).all(axis=2)).any(), "it would reach them"
    plain_bird, kept_bird = ((page == (30, 30, 30)).all(axis=2).sum() for page in (plain, kept))
    # The narrower name is shorter too, which leaves the bird a little more height.
    assert kept_bird >= plain_bird


@pytest.mark.parametrize(
    ("shape", "name"),
    [((800, 300), "Turdus merula"), ((80, 600), "A name long enough to run the width of the page")],
)
def test_a_plate_keeps_its_bird_and_its_name_off_the_corners(tmp_path, shape, name):
    """A wide bird reaches the corners itself; a tall one leaves them to its caption."""
    art = tmp_path / "bird.png"
    Image.new("RGBA", shape, (30, 30, 30, 255)).save(art)
    size = (800, 600)
    plain, page = (
        render_plate(
            art, name, "", size, textured=False, label_size="large", margin=_NEAR, keep_out=k
        )
        for k in (None, _keep_out())
    )
    taken = _keep_out().mask(size)
    assert (taken & (np.asarray(plain.convert("L")) < 128)).any(), "it would reach them"
    ink = np.asarray(page.convert("L")) < 128
    assert ink.any()
    assert not (ink & taken).any()
    # And no smaller than clearing them takes: some ink comes within a few percent of a corner.
    reach = round(0.03 * min(size))
    assert (_spread(ink, reach, reach) & taken).any(), "shrunk further than they need"


def test_the_perch_keeps_inside_the_border(artwork):
    perch = artwork / "classic" / "perches" / "twig.png"
    size, room = (400, 300), Edges(0.3, 0.1, 0.05, 0.4)
    page = render_plate(None, resolution=size, textured=False, perches=[perch], perch_margin=room)
    ink = np.asarray(page).min(axis=2) < 128
    x0, y0, x1, y1 = room.window(size)
    assert ink[y0:y1, x0:x1].any()
    ink[y0:y1, x0:x1] = False
    assert not ink.any()


@pytest.mark.parametrize("mode", list(modes.MODES))
@pytest.mark.parametrize("heard", [False, True])
def test_the_info_panel_credits_the_border_and_its_terms(source, artwork, mode, heard):
    now = datetime.now().astimezone()
    rows = (
        [fake.Detection(1, now - timedelta(hours=1), "Turdus merula", 0.9, False)] if heard else []
    )
    detections = source(rows=rows)
    panel = admin.info(_ctx(detections, artwork, mode, border="walnut"), Settings(border="walnut"))
    assert "Border by" in panel and "van Heerden" in panel
    assert f"Borders, {admin.BORDER_TERMS}" in panel and "assets/borders/ATTRIBUTION.md" in panel
    bare = admin.info(_ctx(detections, artwork, mode), Settings())
    assert "Border by" not in bare and "Borders," not in bare


@pytest.mark.parametrize("picked", ["", "walnut", "gone"])
def test_the_artwork_card_offers_the_borders_and_dims_the_placement_without_one(
    source, artwork, tmp_path, picked
):
    settings = Settings(border=picked)
    ctx = _ctx(source(rows=[]), artwork, border=picked)
    page = admin.page(ctx, settings, Status(), (1600, 1200), True, tmp_path, "", "")
    framed = picked == "walnut"  # a border a release removed is offered as none
    assert '<option value="walnut"' in page and '<option value="holly-corners"' in page
    assert ('<option value="walnut" selected>' in page) is framed
    placement = page.split('id="border-inside"')[0].rsplit("<div", 1)[1]
    assert (" off" in placement) is not framed
    box = page.split('id="border-inside"')[1].split("</div>")[0]
    # Dimmed, neither the box nor its declaration posts, so a save keeps what is stored.
    assert box.count(" disabled") == (0 if framed else 2)


@pytest.mark.parametrize(
    ("posted", "saved"),
    [
        (
            {"border": ["walnut"], "border_inside": ["on"], admin.CHECKBOXES: ["border_inside"]},
            True,
        ),
        ({"border": ["walnut"], admin.CHECKBOXES: ["border_inside"]}, False),
        ({"border": [""]}, True),
    ],
)
def test_the_placement_saves_only_while_it_can_be_picked(posted, saved):
    stored = Settings(border="walnut", border_inside=True)
    assert (
        _coerce({**stored.__dict__, **admin.form_changes(posted)}, Settings()).border_inside
        is saved
    )


def test_a_plate_repaints_whenever_its_page_moves(source, artwork):
    """Under the plate's own floor of paper the page does not move, and neither does the key."""
    detections = source(rows=[])
    pages = {}
    for bottom in (0, 3, 7, 12):
        ctx = modes.context(
            detections,
            artwork,
            artwork,
            Settings(mode="latest", border="walnut", margin_lock=False, margin_bottom=bottom),
            namer("sci", "", artwork),
            (400, 300),
            textured=False,
            panel=True,
        )
        pages.setdefault(modes.state_key(ctx), set()).add(modes.render(ctx).tobytes())
    assert all(len(rendered) == 1 for rendered in pages.values())
    assert len(pages) == 2


SPECIES = [
    "Turdus merula",
    "Parus major",
    "Erithacus rubecula",
    "Pica pica",
    "Corvus cornix",
    "Passer domesticus",
    "Fringilla coelebs",
    "Cyanistes caeruleus",
    "Sturnus vulgaris",
    "Columba palumbus",
    "Sitta europaea",
    "Garrulus glandarius",
]


@pytest.mark.parametrize(
    ("mode", "heard", "keyed"),
    [
        ("collage", 12, False),
        ("collage", 12, True),
        ("collage", 12, "first"),
        ("collage", 12, "hidden"),
        ("latest", 1, False),
        ("collage", 0, False),
        ("latest", 0, False),
    ],
    ids=["crowded", "keyed", "keyed first", "numbers", "plate", "empty", "empty plate"],
)
@pytest.mark.parametrize("inside", [False, True])
@pytest.mark.parametrize("size", [(800, 480), (480, 800)])
@pytest.mark.parametrize("margin", [6, 15, 25])
def test_a_whole_page_keeps_its_birds_off_the_border(
    source, artwork, mode, heard, keyed, inside, size, margin
):
    """Every kind of page with Holly Corners round it, at the edge and inside a margin, the
    wider one reaching what the page draws: the margin outside the border stays bare, and
    nothing the page draws lands on the border or in its corners."""
    for name in SPECIES[:heard]:
        key = name.lower().replace(" ", "-")
        Image.new("RGBA", (160, 90), (30, 30, 30, 255)).save(
            artwork / "classic" / "birds" / f"{key}.png"
        )
    now = datetime.now().astimezone()
    rows = [
        fake.Detection(n, now - timedelta(hours=1 + n * 0.1), name, 0.9, False)
        for n, name in enumerate(SPECIES[:heard], 1)
    ]
    settings = Settings(
        mode=mode,
        border="holly-corners",
        border_inside=inside,
        margin=margin,
        name_key=bool(keyed),
        name_key_first=keyed == "first",
        name_key_hidden=keyed == "hidden",
    )
    ctx = modes.context(
        source(rows=rows),
        artwork,
        artwork,
        settings,
        namer("sci", "", artwork),
        size,
        textured=False,
    )
    unframed = np.asarray(modes.mode_of(mode).page(ctx)[0]) != PANEL_PAPER
    framed = np.asarray(modes.render(ctx))
    assert ctx.border is not None
    lined = np.asarray(
        border.draw(Image.new("RGB", size, PANEL_PAPER), ctx.border, ctx.border_at())
    )
    on_border = (lined != PANEL_PAPER).any(axis=2)
    page_ink = unframed.any(axis=2)
    assert page_ink.any()
    assert not (page_ink & on_border).any()
    if heard:  # the empty page's perch is sized to the paper inside the border, not its corners
        floor = PLATE_MARGIN if mode == "latest" else 0.0
        at = margin / 100 if inside else 0.0
        paper = collage.DEFAULT_MARGIN if inside else margin / 100
        kept = border.KeepOut(ctx.border, Edges.even(at), Edges.even(max(floor, paper)))
        assert not (page_ink & kept.mask(size)).any()
        birds = (np.asarray(modes.mode_of(mode).page(ctx)[0]) == (30, 30, 30)).all(axis=2)
        assert birds.sum() > 400, "the birds still have room"
    x0, y0, x1, y1 = ctx.border_at().window(size)
    bare = np.ones(size[::-1], dtype=bool)
    bare[y0:y1, x0:x1] = False
    assert (framed[bare] == PANEL_PAPER).all()


def test_a_page_of_only_numbers_packs_round_the_corners(source, artwork):
    """As a page with names does."""
    for name in SPECIES[:4]:
        path = artwork / "classic" / "birds" / f"{name.lower().replace(' ', '-')}.png"
        Image.new("RGBA", (160, 90), (40, 40, 40, 255)).save(path)
    now = datetime.now().astimezone()
    heard = source(rows=[fake.Detection(n, now, SPECIES[n], 0.9, False) for n in range(4)])

    def inked(**settings) -> int:
        page = modes.render(_ctx(heard, artwork, border="holly-corners", **settings))
        return (np.asarray(page) == (40, 40, 40)).all(axis=2).sum()

    assert inked(name_key=True, name_key_hidden=True) > 0.9 * inked()


@pytest.mark.parametrize("first", [False, True])
@pytest.mark.parametrize("size", [(400, 300), (300, 400)])
def test_a_border_leaves_the_key_on_its_side_of_the_birds(source, artwork, size, first):
    """On a 4:3 page too, where clearing two whole edges would leave room taller than wide."""
    now = datetime.now().astimezone()
    names = ("Turdus merula", "Parus major")
    heard = source(rows=[fake.Detection(n, now, name, 0.9, False) for n, name in enumerate(names)])

    def middle(name: str) -> np.ndarray:
        """Where the birds' middle is, as shares of the page across and down."""
        ctx = _ctx(heard, artwork, size=size, border=name, name_key=True, name_key_first=first)
        ys, xs = (np.asarray(modes.render(ctx)) == (40, 40, 40)).all(axis=2).nonzero()
        return np.array([xs.mean() / size[0], ys.mean() / size[1]])

    assert middle("holly-corners") == pytest.approx(middle(""), abs=0.05)


@pytest.mark.parametrize("first", [False, True])
@pytest.mark.parametrize("stacked", [False, True])
def test_a_key_moves_in_only_as_far_as_the_corners_on_its_edge_ask(stacked, first):
    """200 deep at the start of the page and 300 at its end, and 200 along it."""
    taken = np.zeros((2000, 1200), dtype=bool)
    taken[:200, :200] = taken[:200, -200:] = taken[-300:, :200] = taken[-300:, -200:] = True
    page = taken if stacked else taken.T
    box = (50, 50, page.shape[1] - 50, page.shape[0] - 50)

    def key(count: int, deep: int = 300, px: int = 30) -> collage._Key:
        texts = [["Troglodytes troglodytes"]] * count
        return collage._fit_key(texts, fonts.DEFAULT_FONT, px, box, None, first, page, deep)[0]

    assert key(1).inset == 0, "a short key fits between the corners"
    assert key(28).inset == (150 if first else 250)
    assert key(28, deep=100).inset == 100, "no further than the pieces reach"

    long = key(31 if stacked else 40, px=40)
    lo = 1 if stacked else 0  # the axis the key and the birds share
    taken = long.area[lo + 2] - long.area[lo]
    assert taken <= (1900 - long.inset) * collage._KEY_SHARE, "its share is of what is left"


@pytest.mark.parametrize("first", [False, True])
@pytest.mark.parametrize("size", [(800, 480), (480, 800)])
def test_a_key_moved_in_from_the_corners_stays_clear_of_the_birds(
    source, artwork, monkeypatch, size, first
):
    """It is drawn in the strip the birds left it, with the gutter between them bare."""
    now = datetime.now().astimezone()
    for name in SPECIES:
        path = artwork / "classic" / "birds" / f"{name.lower().replace(' ', '-')}.png"
        Image.new("RGBA", (160, 90), (40, 40, 40, 255)).save(path)
    heard = source(rows=[fake.Detection(n, now, s, 0.9, False) for n, s in enumerate(SPECIES)])
    keys, fit = [], collage._fit_key
    monkeypatch.setattr(collage, "_fit_key", lambda *a, **k: keys.append(fit(*a, **k)) or keys[-1])
    ctx = _ctx(
        heard,
        artwork,
        size=size,
        border="holly-corners",
        name_key=True,
        name_key_first=first,
        label_size="xlarge",
    )
    page = np.asarray(modes.mode_of("collage").page(ctx)[0])
    ((key, birds),) = keys
    assert key.inset > 40, "the corners do move this key"
    lo = 1 if key.stacked else 0  # the axis the key and the birds share
    ink = (page != PANEL_PAPER).any(axis=(1, 2) if key.stacked else (0, 2)).nonzero()[0]
    scale = min(size) / collage._PACK_SHORT
    outer = ink.min() - key.area[lo] * scale if first else ink.max() + 1 - key.area[lo + 2] * scale
    assert abs(outer) <= 2
    gutter = (key.area[lo + 2], birds[lo]) if first else (birds[lo + 2], key.area[lo])
    y0, y1 = (round(at * scale) for at in gutter)
    assert y0 < y1
    assert not ((ink > y0) & (ink < y1 - 1)).any()


@pytest.mark.parametrize("first", [False, True])
def test_a_wide_margin_leaves_the_birds_their_room_beside_the_key(crowded, first):
    """The corners are rounded for the wider of their edges, there far past their pieces."""
    found = _loaded("holly-corners")
    paper = Edges.even(0.03)._replace(**{"top" if first else "bottom": 0.25})
    margin = Edges(*(edge + found.side_share for edge in paper))

    def inked(keep_out: border.KeepOut | None) -> int:
        page = collage.render_collage(
            crowded(12),
            (300, 400),
            textured=False,
            label_size="xlarge",
            margin=margin,
            name_key=True,
            name_key_first=first,
            keep_out=keep_out,
        )
        return (np.asarray(page) == (40, 40, 40)).all(axis=2).sum()

    assert inked(border.KeepOut(found, NO_MARGIN, paper)) > inked(None) / 3
