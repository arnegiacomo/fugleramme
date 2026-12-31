"""Page furniture shared by every display mode.

Getting an asset and a piece of text onto paper is the same job whether the page
holds forty birds or one, so the collage and the plate draw from here.
"""

from __future__ import annotations

import logging
import math
from collections.abc import Sequence
from datetime import date
from functools import cache
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageDraw, ImageFont

from ..names import spec_of
from . import fonts
from .paper import PAD, PANEL_PAPER, paper_texture, process_sprite

log = logging.getLogger(__name__)

INK = (30, 30, 30)
PANEL_INK = (0, 0, 0)  # exact palette black: the dither leaves it alone

MIN_LABEL_PX = 11
SECOND_LANGUAGE = 0.85  # a second language's line, against the name's size
_LINE_SPACING = 0.1  # extra leading between a label's two lines, em
_PERCH_FILL = 0.7  # of the page's short side
# Ends a label's first line for a bird new to the station. Drawn as the face's
# own asterisk, larger and centred on the capitals rather than raised.
NEW = "\u2605"
_MARK_SCALE = 1.5  # the asterisk, against the text's size
_MARK_GAP = 0.2  # text to asterisk, of the cap height


class Edges(NamedTuple):
    """Bare paper along each edge of the page as it hangs, fractions of the short side."""

    top: float
    right: float
    bottom: float
    left: float

    @classmethod
    def even(cls, margin: float) -> Edges:
        return cls(margin, margin, margin, margin)

    def window(self, size: tuple[int, int]) -> tuple[int, int, int, int]:
        """The box inside the edges, as (x0, y0, x1, y1)."""
        width, height = size
        short = min(size)
        return (
            round(short * self.left),
            round(short * self.top),
            width - round(short * self.right),
            height - round(short * self.bottom),
        )


NO_MARGIN = Edges(0, 0, 0, 0)


def banded(page: Image.Image, margin: Edges, ink: int | tuple[int, int, int]) -> Image.Image:
    """`page` with everything outside `margin` in `ink`: the line a mat's window has to land
    on. A palette page takes an index, so no dither speckles the band."""
    band = Image.new(page.mode, page.size, ink)
    if page.mode == "P":
        band.putpalette(page.getpalette() or [])
    box = margin.window(page.size)
    band.paste(page.crop(box), box[:2])
    return band


def label_px(width: int, height: int, size_key: str) -> int:
    _name, scale = fonts.LABEL_SIZES.get(size_key, fonts.LABEL_SIZES[fonts.DEFAULT_LABEL_SIZE])
    return max(MIN_LABEL_PX, round(min(width, height) * scale))


def second_share(px: float, short: int, glass: int) -> float:
    """How large a second language is set against a name of `px` on a page whose
    short side is `short`: SECOND_LANGUAGE, or more where that would leave it under
    MIN_LABEL_PX on the glass the page is for, whose short side is `glass`. The pack
    and every output of a page agree on it, since it is a share of the page."""
    floor = MIN_LABEL_PX * short / glass
    return min(1.0, max(SECOND_LANGUAGE, floor / px))


# Each image that did not open, and its mtime the first time.
_left_out: dict[Path, int] = {}


def mtime(path: Path) -> int:
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return 0


def opens(path: Path) -> bool:
    """Whether an image can be drawn. One that cannot is left off the page, or a single
    damaged file would cost every bird on it."""
    changed = mtime(path)
    try:
        _decoded(path, changed)
    except Exception as exc:
        if path not in _left_out:
            log.warning("Leaving out %s, which can't be opened: %s", path, exc)
            _left_out[path] = changed
        return False
    return True


def mended() -> tuple[tuple[str, int], ...]:
    """The images left out that have changed since, for the page's key: one may have been
    drawn while it was still being copied, and nothing else about the page changes when
    the copy is done."""
    changed = ((str(path), mtime(path), then) for path, then in list(_left_out.items()))
    return tuple((path, now) for path, now, then in changed if now != then)


@cache
def _decoded(path: Path, _changed: int) -> None:
    """Decodes the whole image, since a file cut short fails only then. Remembered once it
    works, so a good image pays for this once."""
    with Image.open(path) as image:
        image.load()


def trim(path: Path) -> Image.Image:
    try:
        img = Image.open(path).convert("RGBA")
    except Exception as exc:
        exc.add_note(f"while opening {path}")  # Pillow's "image file is truncated" omits it
        raise
    bbox = img.getchannel("A").getbbox()  # trim by alpha, not by RGB
    return img.crop(bbox) if bbox else img


def fit(img: Image.Image, box: tuple[int, int]) -> Image.Image:
    """Scale to fit inside `box`, keeping the aspect."""
    scale = min(box[0] / img.width, box[1] / img.height)
    return img.resize(
        (max(1, round(img.width * scale)), max(1, round(img.height * scale))),
        Image.Resampling.LANCZOS,
    )


def _cap(font: ImageFont.FreeTypeFont) -> float:
    return -font.getbbox("H", anchor="ls")[1]


def _mark(font: ImageFont.FreeTypeFont, mode: str) -> tuple[Image.Image, int]:
    """The face's asterisk at `_MARK_SCALE` in `mode` (`flat_mode`), trimmed to its
    ink, and how far its middle sits past the end of the text."""
    mark = Image.new(mode, (1, 1))
    big = fonts.resized(font, round(font.size * _MARK_SCALE))
    x0, y0, x1, y1 = ImageDraw.Draw(mark).textbbox((0, 0), "*", font=big)
    mark = Image.new(mode, (math.ceil(x1 - x0) + 2, math.ceil(y1 - y0) + 2), 0)
    ImageDraw.Draw(mark).text((1 - x0, 1 - y0), "*", font=big, fill=255)
    ink = mark.crop(mark.getbbox())
    mark = Image.new(mode, (ink.width + 2, ink.height + 2), 0)  # +1px, as the text has
    mark.paste(ink, (1, 1))
    return mark, round(_cap(font) * _MARK_GAP + mark.width / 2)


def _mark_corner(mark: Image.Image, offset: int, x: float, baseline: float, cap: float):
    """Where the mark goes for text ending at `x`: in line, centred on the caps."""
    return round(x + offset - mark.width / 2), round(baseline - cap / 2 - mark.height / 2)


def mark_room(font: ImageFont.FreeTypeFont) -> int:
    """How far past the end of its text a mark reaches."""
    mark, offset = _mark(font, "L")  # never narrower than the panel's mode "1" mark
    return offset + math.ceil(mark.width / 2)


def draw_mark(mask: Image.Image, x: float, baseline: float, font: ImageFont.FreeTypeFont) -> None:
    """A newcomer's mark into `mask`, in line with text that ends at `x`."""
    mark, offset = _mark(font, mask.mode)
    mask.paste(255, _mark_corner(mark, offset, x, baseline, _cap(font)), mark)


def text_mask(
    text: str, font: ImageFont.FreeTypeFont, flat: bool, ink: bool = True, second: float = 1.0
) -> Image.Image:
    """Text as an "L" alpha mask, +1px so the italic's overhang is not shaved.
    Newlines stack centred (a second language) on the text layout's own
    baselines - separately trimmed masks would sit unevenly. Flat draws in
    mode "1" (`flat_mode`), so the mask holds no grey for the dither to speckle
    into colour. A first line ending in NEW gets its mark; whatever it reaches
    past the text on the right is matched on the left, so the name stays centred.
    A label with a line in a fallback face (`fonts.face`), or a second language
    set `second` times the name's size, is stacked by hand.
    Without `ink` the mask is sized and its text left undrawn, which is most of the cost."""
    first, *rest = text.split("\n")
    marked = first.endswith(NEW)
    lines = [first.removesuffix(NEW), *rest]
    under = fonts.resized(font, max(1, round(font.size * second))) if second != 1 else font
    faces = [fonts.face(line, font if k == 0 else under) for k, line in enumerate(lines)]
    mode = flat_mode(flat)
    if all(face is font for face in faces):
        mask, origin = _multiline("\n".join(lines), font, mode, ink)
    else:
        mask, origin = _stacked(lines, faces, font, mode, ink)
    if marked:
        mask = _with_mark(mask, lines, faces, origin)
    return mask.convert("L")


def _multiline(
    text: str, font: ImageFont.FreeTypeFont, mode: str, ink: bool
) -> tuple[Image.Image, tuple[float, float]]:
    """Lines in one face, and where the first line's ascender starts."""
    spacing = round(font.size * _LINE_SPACING)
    measure = ImageDraw.Draw(Image.new(mode, (1, 1)))
    x0, y0, x1, y1 = measure.multiline_textbbox(
        (0, 0), text, font=font, spacing=spacing, align="center"
    )
    # Ceil: a multi-line bbox is fractional, and a short box shaves the text.
    mask = Image.new(mode, (math.ceil(x1 - x0) + 2, math.ceil(y1 - y0) + 2), 0)
    origin = (1 - x0, 1 - y0)
    if ink:
        ImageDraw.Draw(mask).multiline_text(
            origin, text, font=font, fill=255, spacing=spacing, align="center"
        )
    return mask, origin


def _stacked(
    lines: list[str],
    faces: list[ImageFont.FreeTypeFont],
    font: ImageFont.FreeTypeFont,
    mode: str,
    ink: bool,
) -> tuple[Image.Image, tuple[float, float]]:
    """`_multiline` for lines in faces of their own: centred on the widest, and
    a line apart by Pillow's own multiline rule (the foot of an "A" plus the
    spacing) in the tallest of the faces, so a fallback keeps the Latin rhythm."""
    widths = [face.getlength(line) for face, line in zip(faces, lines, strict=True)]
    pitch = max(face.getbbox("A")[3] for face in faces) + round(font.size * _LINE_SPACING)
    spots = [((max(widths) - width) / 2, k * pitch) for k, width in enumerate(widths)]
    inks = [face.getbbox(line, anchor="la") for face, line in zip(faces, lines, strict=True)]
    boxes = [
        (x + left, y + top, x + right, y + bottom)
        for (x, y), (left, top, right, bottom) in zip(spots, inks, strict=True)
    ]
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
    mask = Image.new(mode, (math.ceil(x1 - x0) + 2, math.ceil(y1 - y0) + 2), 0)
    origin = (1 - x0, 1 - y0)
    if not ink:
        return mask, origin
    draw = ImageDraw.Draw(mask)
    for (x, y), face, line in zip(spots, faces, lines, strict=True):
        draw.text((origin[0] + x, origin[1] + y), line, font=face, fill=255, anchor="la")
    return mask, origin


def _with_mark(
    mask: Image.Image,
    lines: list[str],
    faces: list[ImageFont.FreeTypeFont],
    origin: tuple[float, float],
) -> Image.Image:
    """`mask` grown to hold the mark after its first line, as much on each side."""
    mark, offset = _mark(faces[0], mask.mode)
    # Lines are centred on the widest, so a short first line ends short of it.
    widths = [face.getlength(line) for face, line in zip(faces, lines, strict=True)]
    end = origin[0] + (max(widths) + widths[0]) / 2
    baseline = origin[1] + faces[0].getmetrics()[0]
    sx, sy = _mark_corner(mark, offset, end, baseline, _cap(faces[0]))
    side = max(0, sx + mark.width - mask.width)
    top, bottom = min(0, sy), max(mask.height, sy + mark.height)
    grown = Image.new(mask.mode, (mask.width + 2 * side, bottom - top), 0)
    grown.paste(mask, (side, -top))
    grown.paste(255, (sx + side, sy - top), mark)
    return grown


def text_room(
    text: str, font: ImageFont.FreeTypeFont, flat: bool, second: float = 1.0
) -> Image.Image:
    """A mask the size of `text_mask`'s, its text undrawn. The pack reads a label's size alone."""
    return text_mask(text, font, flat, ink=False, second=second)


def figures_mask(text: str, font: ImageFont.FreeTypeFont, flat: bool) -> Image.Image:
    """A number on a line box from the face's highest figure to its lowest, so
    every number is as tall as every other: old-style figures rise and hang."""
    figures = [font.getbbox(c, anchor="ls") for c in "0123456789"]
    top, bottom = min(b[1] for b in figures), max(b[3] for b in figures)
    x0, _, x1, _ = font.getbbox(text, anchor="ls")
    mode = flat_mode(flat)
    mask = Image.new(mode, (math.ceil(x1 - x0) + 2, math.ceil(bottom - top) + 2), 0)
    ImageDraw.Draw(mask).text((1 - x0, 1 - top), text, font=font, fill=255, anchor="ls")
    return mask.convert("L")


def flat_mode(flat: bool) -> str:
    """The image mode text for the panel is drawn in. A mode "1" target makes
    Pillow load glyphs with FT_LOAD_TARGET_MONO, FreeType's hinting for one-bit
    output: stems come out a whole number of pixels wide and baselines and
    x-heights land on pixel rows, which no threshold of antialiased text can do:
    its stems wander between one and two pixels and hairlines break into dots
    (discussion #76). Converted back to "L" it is a 0/255 mask like any other."""
    return "1" if flat else "L"


def stamp(canvas: Image.Image, mask: Image.Image, at: tuple[int, int], textured: bool) -> None:
    canvas.paste(Image.new("RGB", mask.size, INK if textured else PANEL_INK), at, mask)


def day_ordinal() -> int:
    """Today as a number that turns over daily.

    The panel and the kiosk each render their own copy, so a day-varying choice
    rolled at render time would leave them showing different pages - and the
    panel, which only re-renders when its key changes, would then hold its one
    roll for as long as the frame stayed quiet. Deriving it from the date makes
    both agree by construction and gives a silent frame something that moves.
    """
    return date.today().toordinal()


def perch_of(perches: Sequence[Path], day: int) -> Path | None:
    """The perch an empty page draws on `day`, or None when the style has none or that one
    does not open."""
    path = perches[day % len(perches)] if perches else None
    return path if path and opens(path) else None


def draw_perch(
    canvas: Image.Image,
    perches: Sequence[Path],
    day: int,
    textured: bool = True,
    margin: Edges = NO_MARGIN,
) -> None:
    """Nothing to show: a single empty perch, centred on the paper inside `margin` and no
    bigger than that paper."""
    path = perch_of(perches, day)
    if path is None:
        return
    perch = trim(path)
    if (day // len(perches)) % 2:  # mirrored on the second lap, so it cycles twice as far
        perch = perch.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    target = int(min(canvas.width, canvas.height) * _PERCH_FILL)
    x0, y0, x1, y1 = margin.window(canvas.size)
    fitted = fit(perch, (min(target, x1 - x0), min(target, y1 - y0)))
    origin = (x0 + (x1 - x0 - fitted.width) // 2 - PAD, y0 + (y1 - y0 - fitted.height) // 2 - PAD)
    proc = process_sprite(
        fitted,
        origin,
        textured=textured,
        paper_halo=spec_of(path).paper_halo,
        short=min(canvas.size),
    )
    canvas.paste(proc, origin, proc)


def blank(resolution: tuple[int, int], textured: bool) -> Image.Image:
    """An empty sheet: grained for the web, flat for the panel, whose dither
    would otherwise turn the grain into noise."""
    width, height = resolution
    if textured:
        return paper_texture(width, height)
    return Image.new("RGB", (width, height), PANEL_PAPER)
