"""Panel color reduction.

The Inky Impression (Spectra 6) shows only 6 colors. The kiosk collage is full
color; for the panel it is reduced here rather than in the driver, because
`inky.set_image` re-dithers anything that is not already a 6-color "P" image -
dithering an already-dithered image smears it. Handing it a "P" image with
exactly 6 palette entries makes it skip its own dither and just remap indices,
so this module owns the reduction and the saved frame matches the glass.

Index order below is the driver's (`inky.inky_el133uf1`), which the remap
depends on. The palette is a blend of the driver's two: the "desaturated" set is
what it writes, the "saturated" set is nearer what the panel actually shows, so
dithering against the blend measures color distance in roughly panel space.
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter

from .paper import PANEL_PAPER, _reach

# Driver index order: black, white, yellow, red, blue, green.
_DESATURATED = [(0, 0, 0), (255, 255, 255), (255, 255, 0), (255, 0, 0), (0, 0, 255), (0, 255, 0)]
_SATURATED = [(0, 0, 0), (161, 164, 165), (208, 190, 71), (156, 72, 75), (61, 59, 94), (58, 91, 70)]

BLACK = 0  # the index, for painting straight onto a dithered page

# Matches the inky default. Raising it dithers against duller targets, which
# spreads more ink; the blend must stay nearest-neighbour to _DESATURATED or the
# driver's remap will land on the wrong color.
SATURATION = 0.5

_LIFT = np.array([0.887, 0.906, 0.950])
_PIVOT = 182
_CONTRAST = 1.15
_FADE = 4
_HALO = 12
_HALO_REACH = 32
# `_pop` goes through the page this many rows at a time: in float64 a row is eight times its size.
_BAND = 64

# The lines in pale plumage, see `_lined`. Lengths are px on a page `_LINE_PAGE` on its short side.
_LINE_PAGE = 1200
# A line drawn smaller comes out fainter, so a smaller page deepens it more: a gain for each of
# these short sides, and a page in between takes one in between. The cap stays, or the lines of
# a bird drawn large turn black.
_LINE_PAGES = (480, _LINE_PAGE)
_LINE_GAIN = (5, 3)  # times as far under its surroundings
_LINE_CAP = 60  # levels, the most one pixel is darkened
_LINE_ROUND = 6  # sigma of the surroundings a line is measured against
_PALE = 20  # levels under the paper, on its darkest channel, that still count as pale
_PALE_END = 45  # levels under the paper, on average, where a pixel is too dark to be a faint line
_PALE_AREA = 6  # sigma of the neighbourhood that must be mostly pale
_PALE_SHARE = 0.6  # of that neighbourhood
_PALE_EDGE = 8  # sigma of the reach past a pale area's edge, where its outline is

PALETTE_6 = [
    tuple(int(s * SATURATION + d * (1.0 - SATURATION)) for s, d in zip(sat, desat, strict=True))
    for sat, desat in zip(_SATURATED, _DESATURATED, strict=True)
]

# The green ink is far darker than PALETTE_6's green, so against that, green plumage and leaves
# dither brown or grey (#487). Against the ink's own colour everywhere, greys and browns take
# green instead. So only clearly green artwork dithers against it: hue yellow-green to teal,
# on PIL's 0-255 scale, more saturated than the yellow-green cast grey plumage is scanned
# with, and bright enough to be more than a dark shadow. Olive takes only some of it, or it
# comes out as green as a leaf: from the first hue to the full one, a rising share of the pixels.
_GREEN_INK = [*PALETTE_6[:5], _SATURATED[5]]
_GREEN_HUE = (36, 120)
_GREEN_FULL = 48
_GREEN_SAT = 97
_GREEN_VAL = 31


def _palette_image(colours: list[tuple[int, ...]] = PALETTE_6) -> Image.Image:
    pal = Image.new("P", (1, 1))
    flat: list[int] = []
    for colour in colours:
        flat += list(colour)
    # Pad with black, already index 0, so the palette still reads as 6 unique colors.
    flat += [0, 0, 0] * (256 - len(colours))
    pal.putpalette(flat)
    return pal


def _green_from(height: int, width: int) -> np.ndarray:
    """The hue each pixel counts as green from, spread evenly between `_GREEN_HUE`'s first and
    `_GREEN_FULL` by interleaved gradient noise (Jimenez, 2014), the same on every render."""
    x = 0.06711056 * np.arange(width)
    steps = _GREEN_FULL - _GREEN_HUE[0] + 1
    out = np.empty((height, width), np.uint8)
    for top in range(0, height, _BAND):
        y = 0.00583715 * np.arange(top, min(top + _BAND, height))[:, None]
        out[top : top + _BAND] = _GREEN_HUE[0] + steps * (52.9829189 * ((x + y) % 1) % 1)
    return out


def _green(image: Image.Image) -> np.ndarray:
    hue, sat, val = np.moveaxis(np.asarray(image.convert("HSV")), -1, 0)
    first = _green_from(*hue.shape)
    return (hue >= first) & (hue <= _GREEN_HUE[1]) & (sat >= _GREEN_SAT) & (val >= _GREEN_VAL)


def _boost(rgb: np.ndarray, lift: np.ndarray | float = _LIFT) -> np.ndarray:
    return _PIVOT + (rgb * lift - _PIVOT) * _CONTRAST


def _blurred(grey: np.ndarray, sigma: float) -> np.ndarray:
    return np.asarray(Image.fromarray(grey).filter(ImageFilter.GaussianBlur(sigma)))


def _lined(rgb: np.ndarray, paper: np.ndarray) -> np.ndarray:
    """The page with the faint lines in pale plumage deepened. A white bird is drawn on
    the paper with an outline and feather lines a few levels under it, which dither to
    nothing and leave the bird as bare as the page. A pale pixel darker than what
    surrounds it is taken `_LINE_GAIN` times as far under, in and just round an area
    that is mostly pale. The flat paper and anything already dark are not touched."""
    height, width = rgb.shape[:2]
    short = min(height, width)
    scale = short / _LINE_PAGE
    gain = np.interp(short, _LINE_PAGES, _LINE_GAIN)
    bands = [slice(top, top + _BAND) for top in range(0, height, _BAND)]
    grey = np.empty((height, width), np.uint8)
    pale = np.empty((height, width), np.uint8)
    drawn = np.empty((height, width), bool)  # anything but the page and a halo levelled to it
    for rows in bands:
        off = [rgb[rows, :, c] - paper[c] for c in range(3)]
        apart = sum(one**2 for one in off)
        grey[rows] = np.rint(sum(off) / 3 + paper.mean())
        drawn[rows] = apart > 1.5**2
        pale[rows] = 255 * ((apart > 2**2) & (np.minimum.reduce(off) >= -_PALE))
    around = _blurred(grey, _LINE_ROUND * scale)
    mostly = 255 * (_blurred(pale, _PALE_AREA * scale) > _PALE_SHARE * 255).astype(np.uint8)
    near = _blurred(mostly, _PALE_EDGE * scale)
    out = np.empty_like(rgb)
    for rows in bands:
        tone = grey[rows].astype(np.float64)  # uint8 would wrap in the sums below
        depth = np.minimum(gain * np.maximum(around[rows] - tone, 0), _LINE_CAP)
        faint = np.clip((_PALE_END + tone - paper.mean()) / (_PALE_END - _PALE), 0, 1)
        drop = np.rint(depth * np.minimum(near[rows] * (4 / 255), 1) * faint * drawn[rows])
        for c in range(3):
            out[rows, :, c] = np.maximum(rgb[rows, :, c] - drop, 0)
    return out


def _pop(image: Image.Image) -> Image.Image:
    """Darken the birds so pale plumage takes ink. The paper and the halos keep
    their tone, or the halos would ring the birds."""
    paper = np.array(PANEL_PAPER, np.float64)
    rgb = _lined(np.asarray(image.convert("RGB")), paper)
    bands = [slice(top, top + _BAND) for top in range(0, rgb.shape[0], _BAND)]
    # A channel at a time, here and below: across an axis of three numpy works pixel by pixel.
    dist = np.concatenate(
        [np.sqrt(sum((rgb[rows, :, c] - paper[c]) ** 2 for c in range(3))) for rows in bands]
    )
    halo = _reach(dist <= 1, dist <= _HALO, _HALO_REACH) > 0
    out = np.empty_like(rgb)
    back = paper - _boost(paper)
    for rows in bands:
        keep = np.maximum(np.exp(-dist[rows] / _FADE), halo[rows])
        for c in range(3):
            boosted = _boost(rgb[rows, :, c], _LIFT[c])
            out[rows, :, c] = np.clip(np.rint(boosted + keep * back[c]), 0, 255)
    return Image.fromarray(out)


def dither(image: Image.Image) -> Image.Image:
    """Quantize an RGB image to the 6-color panel palette (returns mode "P")."""
    popped = _pop(image)
    page = popped.quantize(palette=_palette_image(), dither=Image.Dither.FLOYDSTEINBERG)
    green = _green(popped)
    if not green.any():
        return page
    greener = popped.quantize(
        palette=_palette_image(_GREEN_INK), dither=Image.Dither.FLOYDSTEINBERG
    )
    # The indices mean the same inks in both, so the page keeps PALETTE_6 for the driver's remap.
    blend = Image.fromarray(np.where(green, np.asarray(greener), np.asarray(page)).astype(np.uint8))
    blend.putpalette(page.getpalette() or [])
    return blend


def monochrome(image: Image.Image) -> Image.Image:
    """A black and white page onto the panel palette as it is, undithered: the setup screen's
    QR code stops scanning once it is smeared."""
    return image.convert("RGB").quantize(palette=_palette_image(), dither=Image.Dither.NONE)
