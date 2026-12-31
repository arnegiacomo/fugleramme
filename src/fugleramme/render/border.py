"""The border drawn round the page, outside the birds.

A border is never one picture scaled to the page, which would stretch it at every shape but its
own. It is a folder of pieces and the page is set with them the way a printer set a page with
type: a corner piece in each corner and a whole number of side pieces between them, each then
drawn a little narrower or wider along its side to close the gap. A wooden border has no pieces:
each side is a strip of the wood cut to length and the four are joined at 45 degrees.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

from ..names import BORDER_SPEC
from .page import NO_MARGIN, Edges
from .paper import INK_ALPHA

CORNER = "corner"  # the corner piece's name, drawn for the top-left corner
WOOD = "wood"  # a wooden border's picture: four strips of the wood, one above the other
SUFFIX = ".webp"
_SIDE_SHADE = 0.93  # the side planks' tone, of the top and bottom's
_HAIRLINE = 0.72  # the hairline along a wooden border's edges, of the wood's own tone
_MOST = 0.25  # the deepest a border is drawn, of the short side, so a page keeps its middle

Layout = dict[str, list[Any]]


@dataclass(frozen=True)
class Border:
    """A border as its folder's border.json describes it. `share` is how deep it is drawn, a
    fraction of the page's short side. A pieced border's pieces are `band` pixels deep, its
    sides' ink reaches `ink` of them in, each side piece carries `overhang` past its body at
    either end, its corners are a `mirror`ed twin or turned, and `layout` sets a side. A
    wooden border has one picture of four strips instead."""

    folder: Path
    share: float
    wooden: bool = False
    band: int = 1
    ink: int = 1
    overhang: int = 0
    mirror: bool = False
    # A dict cannot be hashed, and a border is part of the packing's cache key.
    layout: Layout = field(default_factory=dict, hash=False)

    @property
    def side_share(self) -> float:
        """How far the sides' ink reaches in from the edge, of the page's short side."""
        return self.share * self.ink / self.band


@dataclass(frozen=True)
class KeepOut:
    """The paper the birds keep off in the page's corners. `border`'s corner pieces sit `at`
    in from the page's edges, and the birds keep `paper` from their ink on each edge's side,
    all fractions of the short side. `part` is for birds that have only part of the
    page, beside a numbered key: the page's size, and where on it their part starts."""

    border: Border
    at: Edges
    paper: Edges
    part: tuple[tuple[int, int], tuple[int, int]] | None = None

    def mask(self, size: tuple[int, int]) -> np.ndarray:
        """That paper on a page of `size`: each corner out to a quarter circle that runs on
        from the lines the birds keep to along its two sides, so with the sides' margin the
        paper they are left is one rectangle with rounded corners. A corner whose two edges
        keep different paper is rounded for the wider of them. With a `part`, `size` is
        that part's, and so is the mask."""
        page, (part_x, part_y) = self.part or (size, (0, 0))
        width, height = page
        short = min(page)
        x0, y0, x1, y1 = self.at.window(page)
        side = self.border.side_share
        # Where the birds stop along each side, as `Context.birds_margin` has it.
        lines = Edges(*(a + side + p for a, p in zip(self.at, self.paper, strict=True)))
        lx0, ly0, lx1, ly1 = lines.window(page)
        top, right, bottom, left = (round(short * edge) for edge in self.paper)
        piece = _corner(self.border, depth(self.border, page))
        iy, ix = np.nonzero(np.asarray(piece.getchannel("A")) > INK_ALPHA)
        taken = np.zeros((height, width), dtype=bool)
        # Each corner from its own corner of the page, where it is the top left one again:
        # how far in the border sits, the line the birds keep to, and the paper between.
        for mirrored, (at_x, line_x, gap_x) in enumerate(
            ((x0, lx0, left), (width - x1, width - lx1, right))
        ):
            for flipped, (at_y, line_y, gap_y) in enumerate(
                ((y0, ly0, top), (height - y1, height - ly1, bottom))
            ):
                # A piece turned a quarter into this corner has its ink the other way round.
                turned = not self.border.mirror and mirrored != flipped
                ink_x, ink_y = (iy, ix) if turned else (ix, iy)
                # How far each inked pixel is past where the side's own ink may reach.
                past_x, past_y = ink_x + at_x + gap_x - line_x, ink_y + at_y + gap_y - line_y
                radius = _radius(past_x, past_y, gap_x, gap_y)
                cx, cy = line_x + radius, line_y + radius
                x, y = np.arange(min(width, cx))[None, :], np.arange(min(height, cy))[:, None]
                view = taken[:: -1 if flipped else 1, :: -1 if mirrored else 1]
                view[: y.size, : x.size] |= (x - cx) ** 2 + (y - cy) ** 2 >= radius**2
        return taken[part_y : part_y + size[1], part_x : part_x + size[0]]


def _radius(past_x: np.ndarray, past_y: np.ndarray, gap_x: int, gap_y: int) -> int:
    """The smallest quarter circle that touches both lines the birds keep to in a corner and
    stays the wider of the two edges' paper from the corner piece's ink: more than `gap`
    pixels, centre to centre, which is within a pixel of what the sides keep. `past_x` and
    `past_y` count each inked pixel from the first one the two sides' own ink leaves bare,
    and only ink past that on both asks anything. Ink on it is the sides' own rule carried
    into the piece and smeared a pixel deeper by the resize, and the lines already keep the
    birds its edge's paper from the rest. A circle touching both lines, each moved `gap`
    towards the corner, clears a point (a, b) past them once its radius is
    a + b + sqrt(2ab), and the circle the birds get is `gap` smaller."""
    deeper = (past_x > 0) & (past_y > 0)
    if not deeper.any():
        return 0
    gap = max(gap_x, gap_y)
    a, b = past_x[deeper] + gap - gap_x, past_y[deeper] + gap - gap_y
    return max(0, math.ceil((a + b + np.sqrt(2 * a * b)).max()) - gap)


def load(folder: Path) -> Border | None:
    """The border in `folder`, or None unless its border.json reads, its numbers are in range
    and every file it names is there."""
    try:
        spec = json.loads((folder / BORDER_SPEC).read_text())
    except (OSError, ValueError):
        return None
    share = spec.get("share")
    if not isinstance(share, float | int) or not 0 < share <= _MOST:
        return None
    if spec.get(WOOD) is True:
        return Border(folder, share, wooden=True) if _named(folder, {WOOD}) else None
    layout, band = spec.get("layout"), spec.get("band")
    if not isinstance(layout, dict) or not layout.get("repeat") or not isinstance(band, int):
        return None
    if not _named(folder, {CORNER, *pieces(layout)}):
        return None
    ink, overhang = spec.get("ink", band), spec.get("overhang", 0)
    if not all(isinstance(n, int) for n in (ink, overhang)) or not 0 < ink <= band or overhang < 0:
        return None
    return Border(
        folder, share, False, band, ink, overhang, spec.get("corners") == "mirror", layout
    )


def _named(folder: Path, names: set[str]) -> bool:
    return all((folder / f"{name}{SUFFIX}").is_file() for name in names)


def pieces(layout: Layout) -> set[str]:
    """Every piece a side's layout names."""
    middles = [piece for middle in layout.get("middle", []) for piece in middle]
    return {
        *layout.get("start", []),
        *layout["repeat"],
        *middles,
        *layout.get("repeat2", []),
        *layout.get("end", []),
    }


def depth(border: Border, size: tuple[int, int]) -> int:
    """How deep the border is drawn on a page of `size`, in pixels."""
    return max(1, round(min(size) * border.share))


def draw(page: Image.Image, border: Border, at: Edges = NO_MARGIN) -> Image.Image:
    """`page` with the border round it, its outer edge `at` that much paper in from the
    page's edges. It is as deep wherever it sits: a share of the page's short side."""
    width, height = page.size
    short = min(page.size)
    x0, y0, x1, y1 = at.window(page.size)
    size, deep = (x1 - x0, y1 - y0), depth(border, page.size)
    # The sides' lengths as the page's shape gives them, in shares of its short side, so
    # the same page drawn at another size is set with the same pieces.
    span = (width / short - at.left - at.right, height / short - at.top - at.bottom)
    layer = _wood(border, size, deep) if border.wooden else _set(border, size, deep, span)
    out = page.copy()
    out.paste(layer, (x0, y0), layer)
    return out


def _open(border: Border, name: str) -> Image.Image:
    return Image.open(border.folder / f"{name}{SUFFIX}").convert("RGBA")


def _run(layout: Layout, body: dict[str, int], length: float) -> list[str]:
    """The pieces that fill a side `length` long, set from both corners towards the middle -
    start, `repeat` as often as fits, one of the `middle` arrangements, `repeat2` as often,
    end - nearest to filling it at their own length. Both halves always take
    the same number of repeats, so the middle stays in the middle. `body` is each piece's
    length along the side, in the units `length` is in. At the page's edge the shipped
    pieces come within 4% of their length; inside a wide margin a side can be too short for
    the smallest piece to get that close."""
    best: tuple[float, list[str]] | None = None
    half = sum(body[p] for p in [*layout["repeat"], *layout.get("repeat2", [])])
    for n in range(int(length // half) + 2):
        for middle in layout.get("middle") or [[]]:
            chosen = [
                *layout.get("start", []),
                *layout["repeat"] * n,
                *middle,
                *layout.get("repeat2", []) * n,
                *layout.get("end", []),
            ]
            drawn = sum(body[p] for p in chosen)
            if not drawn:
                continue
            off = abs(length / drawn - 1)
            if best is None or off < best[0]:
                best = (off, chosen)
    assert best
    return best[1]


def _strip(
    border: Border, images: dict[str, Image.Image], length: int, deep: int, span: float
) -> Image.Image:
    """One side, drawn for the top of the page: `length` long and `deep` deep, with room at
    both ends for what the end pieces spill past it, under the corner pieces. `span` is the
    side's length in shares of the page's short side, which picks the pieces."""
    band, over = border.band, border.overhang
    scale = deep / band
    body = {name: image.width - 2 * over for name, image in images.items()}
    chosen = _run(border.layout, body, (span - 2 * border.share) * band / border.share)
    factor = length / (sum(body[name] for name in chosen) * scale)
    # Room for the end pieces' overhang: pieces with overhang stay within a tenth of their length.
    spill = round(over * scale * 1.1) + 1
    out = Image.new("RGBA", (length + 2 * spill, deep), (0, 0, 0, 0))
    # Each piece starts where the one before ended, rounded from a running position, so the
    # rounding never adds up along the side.
    pos = 0.0
    for name in chosen:
        start = round(pos)
        pos += body[name] * scale * factor
        along = max(1, round(pos) - start) / body[name]
        piece = images[name]
        tile = piece.resize((max(1, round(piece.width * along)), deep), Image.Resampling.LANCZOS)
        out.alpha_composite(tile, (spill + start - round(over * along), 0))
    return out


def _set(
    border: Border, size: tuple[int, int], deep: int, span: tuple[float, float]
) -> Image.Image:
    """The border set from its pieces, as a layer of `size`."""
    width, height = size
    images = {name: _open(border, name) for name in pieces(border.layout)}
    top = _strip(border, images, width - 2 * deep, deep, span[0])
    side = _strip(border, images, height - 2 * deep, deep, span[1])
    # The strips' spill reaches under the corners, never past them.
    spill = (top.width - (width - 2 * deep)) // 2
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    layer.alpha_composite(top, (deep - spill, 0))
    layer.alpha_composite(top.rotate(180), (deep - spill, height - deep))
    layer.alpha_composite(side.rotate(-90, expand=True), (width - deep, deep - spill))
    layer.alpha_composite(side.rotate(90, expand=True), (0, deep - spill))
    tl = _corner(border, deep)
    # A font may carry a mirrored twin of its corner for the corners to its right and below.
    tr = tl.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if border.mirror else tl.rotate(-90)
    bl = tl.transpose(Image.Transpose.FLIP_TOP_BOTTOM) if border.mirror else tl.rotate(90)
    layer.alpha_composite(tl, (0, 0))
    layer.alpha_composite(tr, (width - deep, 0))
    layer.alpha_composite(bl, (0, height - deep))
    layer.alpha_composite(tl.rotate(180), (width - deep, height - deep))
    return layer


def _corner(border: Border, deep: int) -> Image.Image:
    """The corner piece as it is drawn in the top left corner, `deep` square."""
    return _open(border, CORNER).resize((deep, deep), Image.Resampling.LANCZOS)


def _plank(wood: Image.Image, row: int, length: int, deep: int) -> Image.Image:
    """One of the wood's four strips, `deep` deep and cut to `length` from its middle. A strip
    is long enough for the long side of a 2:1 page; a longer side stretches it along the
    grain."""
    high = wood.height // 4
    strip = wood.crop((0, row * high, wood.width, (row + 1) * high))
    long = max(length, round(strip.width * deep / high))
    strip = strip.resize((long, deep), Image.Resampling.LANCZOS)
    left = (long - length) // 2
    return strip.crop((left, 0, left + length, deep))


def _shade(plank: Image.Image) -> Image.Image:
    return ImageEnhance.Brightness(plank).enhance(_SIDE_SHADE)


def _wood(border: Border, size: tuple[int, int], deep: int) -> Image.Image:
    """A wooden border: each side cut from its own strip, so no two sides repeat."""
    wood = _open(border, WOOD)
    width, height = size
    top, bottom = _plank(wood, 0, width, deep), _plank(wood, 2, width, deep)
    # Grain running up and down catches the light differently from grain running across, so
    # the side planks are a shade darker, as on a real frame; no light comes from one side.
    right = _shade(_plank(wood, 1, height, deep)).rotate(-90, expand=True)
    left = _shade(_plank(wood, 3, height, deep)).rotate(90, expand=True)
    # The last pixels of the wood on each side: the paper inside begins one past them.
    x0, y0, x1, y1 = deep - 1, deep - 1, width - deep, height - deep
    right_edge, foot = width - 1, height - 1
    sides = [
        (top, (0, 0), [(0, 0), (right_edge, 0), (x1, y0), (x0, y0)]),
        (bottom, (0, height - deep), [(0, foot), (right_edge, foot), (x1, y1), (x0, y1)]),
        (left, (0, 0), [(0, 0), (x0, y0), (x0, y1), (0, foot)]),
        (right, (width - deep, 0), [(right_edge, 0), (x1, y0), (x1, y1), (right_edge, foot)]),
    ]
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    for plank, (px, py), shape in sides:
        # Each plank keeps only its side of the 45-degree joins.
        mask = Image.new("L", plank.size, 0)
        ImageDraw.Draw(mask).polygon([(x - px, y - py) for x, y in shape], fill=255)
        layer.paste(plank, (px, py), mask)
    # A hairline at the outside and the inside edge, a little darker than the wood; the grain
    # turning a right angle shows each join on its own.
    tone = wood.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
    assert isinstance(tone, tuple)
    line = (*(round(c * _HAIRLINE) for c in tone[:3]), 255)
    pen = ImageDraw.Draw(layer)
    pen.rectangle((0, 0, right_edge, foot), outline=line)
    pen.rectangle((x0, y0, x1, y1), outline=line)
    return layer
