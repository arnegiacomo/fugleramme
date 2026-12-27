"""Species-label invariants: every offered font is present and usable, a label
packs as part of its bird rather than on top of the page, and a page too full to
name loses the names rather than the birds."""

from __future__ import annotations

import math
import string
from datetime import UTC, datetime
from unittest.mock import patch

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

from fugleramme import fake
from fugleramme.languages import NONE, Namer
from fugleramme.render import collage, fonts, page
from fugleramme.render.collage import _Sprite, _with_label, render_collage
from fugleramme.render.packing import _probes, spiral
from fugleramme.render.page import (
    _LINE_SPACING,
    INK,
    MIN_LABEL_PX,
    NEW,
    PANEL_INK,
    SECOND_LANGUAGE,
    Edges,
    figures_mask,
    label_px,
    second_share,
    stamp,
    text_mask,
    text_room,
)
from fugleramme.render.paper import PANEL_PAPER
from fugleramme.web import portal


def _ink(font, text="Turdus merula") -> float:
    return float(np.asarray(text_mask(text, font, flat=True)).mean())


@pytest.mark.parametrize("key", sorted(fonts.FONTS))
def test_every_font_is_pinned_to_book_weight(key):
    _name, filename = fonts.FONTS[key]
    raw = ImageFont.truetype(
        str(fonts.FONTS_DIR / filename), 26, layout_engine=ImageFont.Layout.BASIC
    )  # as `load` lays out, so only the weight differs
    variable = True
    try:
        raw.get_variation_axes()
    except OSError:
        variable = False  # static: nothing to pin, the raw face is already book weight

    loaded = _ink(fonts.load(key, 26))
    assert loaded >= _ink(raw)
    if variable:
        # Bitter's fvar default is Thin; without pinning it renders far lighter.
        assert loaded > 30


def test_unknown_font_falls_back_to_the_default_file():
    assert fonts.load("nope", 20).path == fonts.load(fonts.DEFAULT_FONT, 20).path
    assert fonts.load("bitter", 20).path != fonts.load(fonts.DEFAULT_FONT, 20).path


def test_flat_label_has_no_intermediate_alpha():
    font = fonts.load(fonts.DEFAULT_FONT, 26)
    flat = set(np.unique(np.asarray(text_mask("Pica pica", font, flat=True))))
    smooth = set(np.unique(np.asarray(text_mask("Pica pica", font, flat=False))))
    assert flat <= {0, 255}
    assert not smooth <= {0, 255}  # the screen keeps its antialiasing


def _trimmed(mask: Image.Image) -> np.ndarray:
    return np.asarray(mask.crop(mask.getbbox())) > 0


def test_a_flat_label_is_freetype_mono_not_a_cut_of_the_grey_raster():
    """The panel's mask is what FreeType draws for a one-bit target, pixel for
    pixel, not the screen's antialiased raster thresholded to black: the mono
    hinter puts stems and baselines on whole pixels, which no cut of the grey
    can (discussion #76)."""
    font = fonts.load("garamond", 15)  # a hairline italic at the 7.3" medium size
    flat = _trimmed(text_mask("Pica pica", font, flat=True))
    mono = Image.new("1", (200, 40), 0)
    ImageDraw.Draw(mono).text((10, 10), "Pica pica", font=font, fill=255)
    assert np.array_equal(flat, _trimmed(mono.convert("L")))
    grey = text_mask("Pica pica", font, flat=False)
    for cutoff in (64, 110, 128, 192):
        cut = _trimmed(grey.point(lambda v, c=cutoff: 255 if v > c else 0))
        assert cut.shape != flat.shape or not np.array_equal(cut, flat)


def test_a_flat_mark_is_freetype_mono_too():
    """The newcomer's asterisk is drawn for the one-bit target like its name, not
    an antialiased one pasted in, which would ink every pixel it greys."""
    font = fonts.load("garamond", 15)
    flat = _trimmed(text_mask("Pica pica" + NEW, font, flat=True))
    plain = _trimmed(text_mask("Pica pica", font, flat=True))
    mark, _ = page._mark(font, "1")
    assert flat.sum() == plain.sum() + _trimmed(mark.convert("L")).sum()


def test_every_flat_path_holds_no_grey():
    # Not only the plain label: a newcomer's mark is pasted on afterwards, a
    # fallback line is stacked by hand, and a key's figures are set on their own.
    font = fonts.load(fonts.DEFAULT_FONT, 26)
    masks = (
        text_mask("Pica pica" + NEW, font, flat=True),
        text_mask("Pica pica\n" + SCRIPTS["zh"], font, flat=True),
        figures_mask("12", font, flat=True),
    )
    for mask in masks:
        assert set(np.unique(np.asarray(mask))) <= {0, 255}


def test_panel_names_are_stamped_in_exact_palette_black():
    # Anything but exact black would be re-dithered into colour speckle.
    for textured, expected in ((False, PANEL_INK), (True, INK)):
        canvas = Image.new("RGB", (20, 20), (255, 255, 255))
        stamp(canvas, Image.new("L", (6, 4), 255), (2, 3), textured)
        assert canvas.getpixel((2, 3)) == expected


def test_a_second_language_stacks_centred_under_the_first():
    font = fonts.load(fonts.DEFAULT_FONT, 26)
    one = text_mask("Svarttrost", font, flat=True)
    two = text_mask("Svarttrost\n(Turdus merula)", font, flat=True)

    assert two.height > one.height * 2  # two lines plus the leading between them
    assert two.width > one.width  # the wider line sets the box

    rows = np.asarray(two).any(axis=1)
    inked = rows.nonzero()[0]
    assert not rows[inked.min() : inked.max()].all()  # blank rows separate the lines
    assert np.asarray(two).nonzero()[1].mean() == pytest.approx(two.width / 2, abs=2)


def _lines(mask: Image.Image) -> list[np.ndarray]:
    """A label's lines, split at the blank rows between them."""
    ink = np.asarray(mask) > 0
    rows = ink.any(axis=1)
    inked = rows.nonzero()[0]
    gap = inked.min() + int(np.argmin(rows[inked.min() :]))
    return [ink[:gap], ink[gap:]]


def test_a_second_language_is_set_smaller_than_the_name():
    font = fonts.load(fonts.DEFAULT_FONT, 40)
    text = "Svarttrost\n(Turdus merula)"
    full = text_mask(text, font, flat=True)
    small = text_mask(text, font, flat=True, second=SECOND_LANGUAGE)

    name, under = (line.any(axis=0).sum() for line in _lines(small))
    assert name == _lines(full)[0].any(axis=0).sum()  # the name keeps its size
    assert under == pytest.approx(_lines(full)[1].any(axis=0).sum() * SECOND_LANGUAGE, rel=0.05)
    assert small.height < full.height
    columns = np.asarray(small).nonzero()[1]
    assert columns.mean() == pytest.approx(small.width / 2, abs=3)  # still centred


def test_a_one_line_label_ignores_the_second_language_size():
    font = fonts.load(fonts.DEFAULT_FONT, 26)
    plain = text_mask("Turdus merula", font, flat=False)
    assert text_mask("Turdus merula", font, flat=False, second=0.5).tobytes() == plain.tobytes()


@pytest.mark.parametrize("px", range(4, 60))
def test_a_second_language_stays_readable_on_the_7_3_inch_panel(px):
    share = second_share(px, 480, 480)
    assert SECOND_LANGUAGE <= share <= 1
    assert round(px * share) >= min(px, MIN_LABEL_PX)  # never under the floor, nor over the name
    if px * SECOND_LANGUAGE >= MIN_LABEL_PX:
        assert share == SECOND_LANGUAGE  # raised only where the panel needs it
    assert second_share(px * 2.5, 1200, 480) == pytest.approx(share)  # the pack agrees
    assert second_share(px, 480, 1200) <= share  # a bigger screen reads a smaller line


def test_label_size_scales_with_the_short_side():
    assert label_px(1600, 1200, "small") < label_px(1600, 1200, "xlarge")
    assert label_px(1600, 1200, "medium") == label_px(1200, 1600, "medium")
    assert label_px(400, 300, "nonsense") == label_px(400, 300, fonts.DEFAULT_LABEL_SIZE)


def test_label_reserves_space_in_the_footprint():
    art_mask = np.ones((30, 41), dtype=bool)  # odd width: the centroid is a whole pixel
    sprite = _with_label(0, 41, art_mask, Image.new("L", (90, 12), 255), gap=5)

    assert sprite.mask.shape == (30 + 5 + 12, 90)  # the label is wider than the bird
    assert sprite.art_at == (25, 0)  # bird centred over the label
    assert sprite.label_at == (0, 35)
    assert sprite.mask[35:, :].all()  # the label box is reserved
    assert not sprite.mask[30:35, :].any()  # the gap is not


@pytest.mark.parametrize("label_width", range(60, 70))
def test_reserved_box_always_covers_the_drawn_label(label_width):
    # Rounding the two edges separately used to leave the mask a column short.
    sprite = _with_label(
        0, 57, np.ones((20, 57), dtype=bool), Image.new("L", (label_width, 8), 255), gap=3
    )
    lx, top = sprite.label_at
    assert lx >= 0 and lx + label_width <= sprite.mask.shape[1]
    assert sprite.mask[top : top + 8, lx : lx + label_width].all()


def test_label_tucks_up_under_the_silhouette():
    # A body over one leg: the columns the name sits under end at row 20, so it
    # rises there instead of hanging below the leg.
    art_mask = np.zeros((40, 40), dtype=bool)
    art_mask[:20, :] = True
    art_mask[20:, :6] = True
    sprite = _with_label(0, 40, art_mask, Image.new("L", (20, 8), 255), gap=2)

    _lx, top = sprite.label_at
    assert top == 22  # last opaque row under the label, +1, + the gap
    assert sprite.mask.shape[0] == 40  # and the footprint is no taller than the bird


def test_label_centres_on_the_silhouette_not_the_bounding_box():
    # Body on the left, long tail to the right: the name follows the body.
    art_mask = np.zeros((20, 100), dtype=bool)
    art_mask[:, :20] = True
    art_mask[8:12, 20:] = True
    sprite = _with_label(0, 100, art_mask, Image.new("L", (10, 6), 255), gap=1)

    lx, _top = sprite.label_at
    ax, _ay = sprite.art_at
    centre_of_label = lx + 5 - ax
    assert centre_of_label == pytest.approx(art_mask.nonzero()[1].mean(), abs=1)


def test_packing_never_overlaps_a_label():
    sprites = [
        _with_label(n, 30, np.ones((30, 30), dtype=bool), Image.new("L", (60, 10), 255), gap=4)
        for n in range(6)
    ]
    placed = spiral(sprites, 400, 400)
    assert placed is not None

    occupied = np.zeros((400, 400), dtype=bool)
    for sprite, x, y in placed:
        h, w = sprite.mask.shape
        assert not (occupied[y : y + h, x : x + w] & sprite.mask).any()
        occupied[y : y + h, x : x + w] |= sprite.mask


def test_a_bird_thinner_than_the_erosion_still_reserves_its_body():
    band = Image.new("L", (24, 16), 0)
    band.paste(255, (0, 7, 24, 10))  # three rows: gone under an erosion of two
    assert collage._footprint(band, 2).any()


@pytest.mark.parametrize("tuck", [0, 2, 5])
def test_the_footprint_matches_a_min_filter(tuck):
    solid = np.random.default_rng(0).random((60, 80)) > 0.03
    alpha = Image.fromarray(solid.astype(np.uint8) * 255)
    expected = np.asarray(alpha.filter(ImageFilter.MinFilter(tuck * 2 + 1)))
    assert np.array_equal(collage._footprint(alpha, tuck), expected > 0)


def test_sprite_without_a_label_is_just_the_bird():
    sprite = _Sprite(0, 10, np.ones((10, 10), dtype=bool))
    assert sprite.label_at is None
    assert sprite.art_at == (0, 0)


def test_a_page_too_full_to_name_still_draws_the_birds(tmp_path, caplog, crowded):
    # Names used to be rasterised at a fixed size while only the birds shrank, so
    # a full page could not converge and rendered as blank paper.
    page = render_collage(
        crowded(), (400, 300), show_names=True, label_size="xlarge", textured=False
    )
    assert np.asarray(page).std() > 1  # something was drawn


def test_names_shrink_with_the_birds_rather_than_being_dropped(tmp_path, caplog, crowded):
    page = render_collage(
        crowded(12),
        (700, 500),
        show_names=True,
        label_size="large",
        textured=False,
    )
    assert (np.asarray(page) == PANEL_INK).all(axis=2).any()  # names made it onto the page
    assert "No layout fits" not in caplog.text


def test_the_same_page_packs_identically_at_every_output_size(tmp_path, crowded):
    """The panel and the kiosk draw the same page at different pixel counts, and
    the packer works in whole pixels, so it runs at one size and the placements
    are scaled. Packing at the output size used to swap birds between the two."""
    packed = []
    real = collage._layout

    def spy(*args, **kwargs):
        placed, px = real(*args, **kwargs)
        packed.append(
            (args[5:8], px, [(s.index, s.dim, s.art_at, s.label_at, x, y) for s, x, y in placed])
        )
        return placed, px

    entries = crowded(8)
    with patch.object(collage, "_layout", spy):
        for size in ((1600, 1200), (1920, 1440), (800, 600), (2880, 2160)):
            collage._layouts.clear()  # the cache would otherwise answer for all four
            render_collage(entries, size, show_names=True, textured=False)

    assert len(packed) == 4
    assert packed.count(packed[0]) == 4


@pytest.mark.parametrize("name_key", [False, True])
def test_the_panel_and_the_kiosk_share_one_pack(tmp_path, crowded, name_key):
    """Packing is the whole cost of a render and both outputs pack the same, so
    whichever draws first pays for both. A key sized in output pixels used to
    leave each output its own box for the birds, and its own layout."""
    entries = crowded(8)
    calls = 0
    real = collage._layout

    def spy(*args, **kwargs):
        nonlocal calls
        calls += 1
        return real(*args, **kwargs)

    with patch.object(collage, "_layout", spy):
        for size, textured in (((1600, 1200), False), ((1920, 1440), True), ((2880, 2160), True)):
            # A kiosk locked to the panel draws it for the panel's glass.
            render_collage(entries, size, textured=textured, name_key=name_key, glass=1200)
    assert calls == 1

    # A different page still packs: the key is the species and their artwork.
    with patch.object(collage, "_layout", spy):
        render_collage(crowded(6), (1600, 1200), textured=False, name_key=name_key)
    assert calls == 2


def test_a_kiosk_locked_to_a_small_panel_shares_its_pack(crowded):
    """How small a second language may get is the panel's to say, so the kiosk
    drawing the panel's page at its own size still packs it once."""
    entries = crowded(8)
    calls = 0
    real = collage._layout

    def spy(*args, **kwargs):
        nonlocal calls
        calls += 1
        return real(*args, **kwargs)

    def label(name: str) -> str:
        return f"{name}\n({name})"

    with patch.object(collage, "_layout", spy):
        render_collage(entries, (800, 480), textured=False, label_text=label)
        render_collage(entries, (1800, 1080), label_text=label, glass=480)
    assert calls == 1


@pytest.mark.parametrize("size", [(700, 500), (500, 700)])
@pytest.mark.parametrize(("name_key", "hidden"), [(False, False), (True, False), (True, True)])
@pytest.mark.parametrize(
    "margin",
    [Edges.even(collage.DEFAULT_MARGIN), Edges.even(0.15), Edges(0.02, 0.2, 0.1, 0.05)],
)
def test_nothing_is_drawn_against_the_page_edge(crowded, margin, name_key, hidden, size):
    page = render_collage(
        crowded(12),
        size,
        show_names=True,
        textured=False,
        margin=margin,
        name_key=name_key,
        name_key_hidden=hidden,
    )
    x0, y0, x1, y1 = margin.window(page.size)
    band = np.asarray(page).copy()
    band[y0:y1, x0:x1] = PANEL_PAPER
    assert (band == PANEL_PAPER).all()


def _perches(tmp_path, count=5):
    """Asymmetric, distinctly-shaded stand-in branches: the shade says which one
    was drawn, the notch says whether it was mirrored."""
    paths = []
    for n in range(count):
        # Kept dark: process_sprite snaps anything pale enough to read as paper
        # to the page tone, which would make two stand-ins indistinguishable.
        shade = 10 + n * 30
        img = Image.new("RGBA", (60, 90), (shade, shade, shade, 255))
        img.paste((255, 255, 255, 0), (0, 0, 20, 20))  # notch one corner only
        path = tmp_path / f"perch{n}.png"
        img.save(path)
        paths.append(path)
    return paths


def _branch(perches, textured):
    """Which branch is on the page, by its shade - tolerant of paper grain."""
    page = np.asarray(
        render_collage([], (300, 220), textured=textured, perches=perches).convert("L")
    )
    return round(float(np.median(page[page < 200])) / 10)


def test_the_empty_page_shows_one_branch_that_both_outputs_agree_on(tmp_path):
    # The perch used to be rolled per render, so the panel froze on whichever it
    # drew and the kiosk showed a different one.
    perches = _perches(tmp_path)
    assert len({_branch(perches, textured=True) for _ in range(4)}) == 1
    assert _branch(perches, textured=True) == _branch(perches, textured=False)


def test_the_branch_turns_over_with_the_day(tmp_path):
    perches = _perches(tmp_path)
    seen = set()
    for day in range(10):
        with patch.object(collage, "day_ordinal", return_value=day):
            page = render_collage([], (300, 220), textured=False, perches=perches)
            seen.add(np.asarray(page).tobytes())
    assert len(seen) == 10  # five branches, each also mirrored


def test_an_empty_page_with_no_perches_is_bare_paper(tmp_path):
    page = render_collage([], (200, 150), textured=False, perches=[])
    assert (np.asarray(page) == PANEL_PAPER).all()


def test_a_probe_is_a_real_row_of_the_sprite():
    """The packer skips the full footprint test whenever a probe row collides.
    That is only sound while a probe is literally a row of the mask at the index
    it claims - anything else would reject positions that were actually free."""
    rng = np.random.default_rng(0)
    for shape in ((40, 25), (3, 90), (120, 7)):
        mask = rng.random(shape) > 0.6
        for row, probe in _probes(mask):
            assert np.array_equal(probe, mask[row])
        # A blank band contributes nothing rather than a row that can never collide.
        assert all(probe.any() for _, probe in _probes(mask))


def test_a_sprite_with_no_opaque_pixels_probes_nothing():
    assert _probes(np.zeros((20, 20), dtype=bool)) == []


@pytest.mark.parametrize("box", [(0, 0, 1600, 1200), (0, 0, 1200, 1600)])
def test_the_key_leaves_most_of_the_page_to_the_birds(box):
    texts = [[f"Genus species{n}"] for n in range(collage.KEY_LIMIT)]
    key, (_, _, x1, y1) = collage._fit_key(texts, fonts.DEFAULT_FONT, 60, box)
    kx0, ky0, kx1, ky1 = key.area
    taken, room = (ky1 - ky0, box[3]) if key.stacked else (kx1 - kx0, box[2])
    assert taken <= room * collage._KEY_SHARE
    assert (y1 < ky0) if key.stacked else (x1 < kx0)  # birds and key never share paper


def test_a_second_language_stacks_rather_than_widening_the_key():
    """Joined onto one line, two names made one column too wide for its page."""
    one = [["Common Blackbird"]] * 6
    two = [["Common Blackbird", "(Turdus merula)"]] * 6
    box = (0, 0, 1200, 1600)
    assert collage._fit_key(two, fonts.DEFAULT_FONT, 30, box)[0].col_w == (
        collage._fit_key(one, fonts.DEFAULT_FONT, 30, box)[0].col_w
    )


def test_the_key_sets_a_second_language_smaller():
    """A long scientific name set the key's column, as it set a label's width."""
    two = [["Blue Jay", "(Cyanocitta cristata)"]] * 6
    box = (0, 0, 1600, 1200)
    full = collage._fit_key(two, fonts.DEFAULT_FONT, 60, box)[0]
    small = collage._fit_key(two, fonts.DEFAULT_FONT, 60, box, glass=1200)[0]
    assert small.col_w < full.col_w


def test_the_birds_are_numbered_in_reading_order():
    at = [(500, 20), (20, 30), (300, 520), (40, 500)]  # two rows, each out of order
    placed = [collage._Placed(i, 10, xy, xy, 10) for i, xy in enumerate(at)]
    assert [p.index for p in collage._reading_order(placed, 600, 600)] == [1, 0, 3, 2]
    assert [p.index for p in collage._numbered(placed, 600, 600, None)] == [1, 0, 3, 2]
    # A spotlit bird is number 1, wherever it sits; the rest keep reading order.
    assert [p.index for p in collage._numbered(placed, 600, 600, 2)] == [2, 1, 0, 3]


@pytest.mark.parametrize("key", sorted(fonts.FONTS))
def test_a_bird_reserves_room_for_any_number(key):
    """Old-style figures rise and hang by the digit: a box sized off "88" let a 7 into the margin."""
    for px in (11, 17, 40):
        font = fonts.load(key, px)
        room = collage._figures_box(collage.KEY_LIMIT)("", font, False)
        for n in range(1, collage.KEY_LIMIT + 1):
            drawn = figures_mask(str(n), font, True)
            assert drawn.width <= room.width and drawn.height == room.height


def test_a_mark_hangs_off_the_name_without_moving_it():
    """As much room on the left as the mark takes on the right, so the name
    stays centred under its bird."""
    font = fonts.load(fonts.DEFAULT_FONT, 40)
    plain = np.asarray(text_mask("Erithacus rubecula", font, False)) > 0
    marked = np.asarray(text_mask("Erithacus rubecula" + NEW, font, False)) > 0
    side = (marked.shape[1] - plain.shape[1]) // 2
    assert side > 0 and marked.shape[1] == plain.shape[1] + 2 * side
    assert not marked[:, :side].any() and marked[:, -side:].any()
    tops = range(marked.shape[0] - plain.shape[0] + 1)
    assert any(
        (marked[t : t + plain.shape[0], side : side + plain.shape[1]] >= plain).all() for t in tops
    )


def test_a_short_first_line_keeps_its_mark_inside_the_label():
    """Centred on the longer second line, the first has paper after it."""
    font = fonts.load(fonts.DEFAULT_FONT, 40)
    text = "Rødstrupe\n(Erithacus rubecula)"
    plain, marked = (
        text_mask(text, font, False),
        text_mask(text.replace("\n", NEW + "\n"), font, False),
    )
    assert marked.width == plain.width
    assert (np.asarray(marked) > 0).sum() > (np.asarray(plain) > 0).sum()


@pytest.mark.parametrize("key", sorted(fonts.FONTS))
@pytest.mark.parametrize("text", ["Turdus", "anser", "Rødstrupe\n(Erithacus rubecula)"])
def test_a_mark_never_runs_off_its_label(key, text):
    """Set larger than the text, it can reach past the lettering: the label holds it."""
    font = fonts.load(key, 24)
    first, *rest = text.split("\n")
    ink = np.asarray(text_mask("\n".join([first + NEW, *rest]), font, False)) > 0
    assert not (ink[0].any() or ink[-1].any() or ink[:, 0].any() or ink[:, -1].any())


# One name per label locale, from BirdNET v2.4's labels by way of the fake.
SCRIPTS = {code: fake.LABELS[code]["Passer domesticus"] for code in sorted(fake.LABELS)}
SHAPED = {"ar", "he", "ml"}  # unreadable unshaped, so set only where raqm is


@pytest.mark.parametrize("flat", [True, False])
@pytest.mark.parametrize(
    "text",
    [
        "Pica pica",
        "Skjære\n(Pica pica)",
        "Pica pica" + NEW + "\n(Skjære)",
        "Pica\n" + SCRIPTS["zh"],
    ],
)
@pytest.mark.parametrize("second", [1.0, SECOND_LANGUAGE])
def test_a_label_packs_at_the_size_it_is_drawn_at(text, flat, second):
    font = fonts.load(fonts.DEFAULT_FONT, 26)
    room = text_room(text, font, flat, second=second)
    assert room.size == text_mask(text, font, flat, second=second).size


def _tofu(text: str) -> str:
    """`text` as characters no face has, so it draws as the face's notdef boxes."""
    return "".join(c if c == " " else "\U0010fffd" for c in text)


@pytest.mark.parametrize("code", sorted(SCRIPTS))
@pytest.mark.parametrize("key", sorted(fonts.FONTS))
def test_every_face_sets_every_script(key, code):
    if code in SHAPED and not features.check("raqm"):
        pytest.skip("no raqm here: libfribidi is not installed")
    font = fonts.load(key, 26)
    name = SCRIPTS[code]
    assert fonts._covers(str(fonts.face(name, font).path), name)
    drawn = np.asarray(text_mask(name, font, False))
    boxes = np.asarray(text_mask(_tofu(name), font, False))
    assert drawn.shape != boxes.shape or (drawn != boxes).any()


@pytest.mark.parametrize("key", sorted(fonts.FONTS))
def test_a_latin_label_is_drawn_as_it_always_was(key):
    font = fonts.load(key, 26)
    text = "Rødstrupe\n(Erithacus rubecula)"
    spacing = round(font.size * _LINE_SPACING)
    x0, y0, x1, y1 = ImageDraw.Draw(Image.new("L", (1, 1))).multiline_textbbox(
        (0, 0), text, font=font, spacing=spacing, align="center"
    )
    expected = Image.new("L", (math.ceil(x1 - x0) + 2, math.ceil(y1 - y0) + 2), 0)
    ImageDraw.Draw(expected).multiline_text(
        (1 - x0, 1 - y0), text, font=font, fill=255, spacing=spacing, align="center"
    )
    assert text_mask(text, font, False).tobytes() == expected.tobytes()


def test_a_label_in_two_scripts_stacks_centred():
    font = fonts.load(fonts.DEFAULT_FONT, 40)
    ink = np.asarray(text_mask("カラス\n(Corvus corone)", font, True)) > 0
    rows = ink.any(axis=1)
    inked = rows.nonzero()[0]
    gap = inked.min() + int(np.argmin(rows[inked.min() :]))  # the first blank row
    assert rows[gap:].any()  # a second line below the blank band
    for line in (ink[:gap], ink[gap:]):
        columns = line.any(axis=0).nonzero()[0]
        assert (columns.min() + columns.max()) / 2 == pytest.approx(ink.shape[1] / 2, abs=3)


@pytest.mark.parametrize("fallback", fonts.FALLBACKS, ids=lambda f: f.file)
def test_every_fallback_sets_figures_and_punctuation(fallback):
    """Dates and a second language's parentheses run into the script's line."""
    assert fonts._covers(
        str(fonts.FONTS_DIR / fallback.file), string.digits + string.punctuation + " "
    )


@pytest.mark.parametrize("code", ["ja", "zh", "ko"])
def test_the_cjk_subset_sets_every_date(code):
    cjk = next(str(fonts.FONTS_DIR / f.file) for f in fonts.FALLBACKS if "CJK" in f.file)
    namer = Namer(code, NONE, {}, ())
    for month in range(1, 13):
        for hour in (0, 11, 12, 23):
            when = datetime(2026, month, 28, hour, tzinfo=UTC)
            assert fonts._covers(cjk, namer.date(when) + namer.moment(when))


def test_the_title_cut_sets_the_title():
    """A new title needs tools/vendor_fonts.py run again, or a browser sets the
    letters the cut lacks in another face."""
    assert fonts._covers(str(fonts.FONTS_DIR / fonts.TITLE_CUT), portal.TITLE)


@pytest.mark.parametrize("size", [(700, 500), (500, 700)])
@pytest.mark.parametrize("first", [False, True])
def test_the_key_sits_on_the_side_it_is_given(crowded, size, first):
    margin = Edges.even(0.1)
    page = render_collage(
        crowded(4),
        size,
        show_names=True,
        textured=False,
        margin=margin,
        name_key=True,
        name_key_first=first,
    )
    x0, y0, x1, y1 = margin.window(page.size)
    arr = np.asarray(page)
    band = arr.copy()
    band[y0:y1, x0:x1] = PANEL_PAPER
    assert (band == PANEL_PAPER).all()

    ink = (arr != PANEL_PAPER).any(axis=2)
    ys, xs = ink.nonzero()
    if size[0] > size[1]:
        assert (xs.min() == x0) if first else (xs.max() == x1 - 1)
    else:
        assert (ys.min() == y0) if first else (ys.max() == y1 - 1)


@pytest.mark.parametrize("size", [(700, 500), (500, 700)])
def test_a_hidden_key_draws_nothing_but_the_numbers(crowded, size):
    """The page is the one of birds labelled with figures: no name reaches it."""
    pages = [
        render_collage(
            crowded(12),
            size,
            textured=False,
            name_key=True,
            name_key_hidden=True,
            label_text=label,
        ).tobytes()
        for label in (str, lambda name: f"Another {name}")
    ]
    assert pages[0] == pages[1]


@pytest.mark.parametrize("name", ["Erithacus rubecula", SCRIPTS["zh"]])
def test_a_mark_is_drawn_in_the_face_its_line_is_set_in(name):
    font = fonts.load(fonts.DEFAULT_FONT, 30)
    face = fonts.face(name, font)
    with patch.object(page, "_mark", wraps=page._mark) as mark:
        text_mask(name + NEW, font, False)
    drawn_in = mark.call_args.args[0]
    assert (drawn_in.path, drawn_in.size) == (face.path, face.size)
    assert collage._line_width(name + NEW, font) == face.getlength(name) + page.mark_room(face)
