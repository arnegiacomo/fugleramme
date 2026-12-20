"""Panel color reduction.

The Inky Impression (Spectra 6) shows only 6 colors. The kiosk collage is full
color; for the panel it is reduced here rather than in the driver, because
`inky.set_image` re-dithers anything that is not already a 6-color "P" image -
dithering an already-dithered image smears it. Handing it a "P" image with
exactly 6 palette entries makes it skip its own dither and just remap indices,
so this module owns the reduction and the saved frame matches the glass.

Index order below is the driver's (`inky.inky_el133uf1`), which the remap
depends on. Each pixel's index is picked against `INKS`, the colors the glass
actually shows, with the error carried in linear light, so a mix of inks averages
to the plate on the glass. The page carries `PALETTE_6` on those indices, a blend
of the driver's two palettes that the driver remaps 1:1.
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter

from .paper import PANEL_PAPER

# Driver index order: black, white, yellow, red, blue, green.
_DESATURATED = [(0, 0, 0), (255, 255, 255), (255, 255, 0), (255, 0, 0), (0, 0, 255), (0, 255, 0)]
_SATURATED = [(0, 0, 0), (161, 164, 165), (208, 190, 71), (156, 72, 75), (61, 59, 94), (58, 91, 70)]

BLACK = 0  # the index, for painting straight onto a dithered page

# Matches the inky default. The blend must stay nearest-neighbour to _DESATURATED or the
# driver's remap will land on the wrong color.
SATURATION = 0.5

# The six inks of a 13.3" Spectra 6 as photographed by paperlesspaper, in driver order:
# https://docs.paperlesspaper.de/panels/dke-13-3-inch.
INKS = [(33, 42, 57), (192, 192, 197), (207, 191, 33), (163, 33, 44), (7, 87, 173), (78, 107, 88)]

# `_lined` goes through the page this many rows at a time: in float64 a row is eight times its size.
_BAND = 64

# The lines in pale plumage, see `_lined`. Lengths are px on a page `_LINE_PAGE` on its short side.
_LINE_PAGE = 1200
_LINE_GAIN = 3  # times as far under its surroundings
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


def _palette_image() -> Image.Image:
    pal = Image.new("P", (1, 1))
    flat: list[int] = []
    for colour in PALETTE_6:
        flat += list(colour)
    # Pad with index 0's own colour so the palette still reads as 6 unique colors.
    flat += list(PALETTE_6[0]) * (256 - len(PALETTE_6))
    pal.putpalette(flat)
    return pal


def _blurred(grey: np.ndarray, sigma: float) -> np.ndarray:
    return np.asarray(Image.fromarray(grey).filter(ImageFilter.GaussianBlur(sigma)))


def _lined(rgb: np.ndarray, paper: np.ndarray) -> np.ndarray:
    """The page with the faint lines in pale plumage deepened. A white bird is drawn on
    the paper with an outline and feather lines a few levels under it, which dither to
    nothing and leave the bird as bare as the page. A pale pixel darker than what
    surrounds it is taken `_LINE_GAIN` times as far under, in and just round an area
    that is mostly pale. The flat paper and anything already dark are not touched."""
    height, width = rgb.shape[:2]
    scale = min(height, width) / _LINE_PAGE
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
        depth = np.minimum(_LINE_GAIN * np.maximum(around[rows] - tone, 0), _LINE_CAP)
        faint = np.clip((_PALE_END + tone - paper.mean()) / (_PALE_END - _PALE), 0, 1)
        drop = np.rint(depth * np.minimum(near[rows] * (4 / 255), 1) * faint * drawn[rows])
        for c in range(3):
            out[rows, :, c] = np.maximum(rgb[rows, :, c] - drop, 0)
    return out


def _linear(srgb: np.ndarray) -> np.ndarray:
    level = srgb / 255
    return np.where(level <= 0.04045, level / 12.92, ((level + 0.055) / 1.055) ** 2.4)


def _lab(rgb: np.ndarray) -> np.ndarray:
    """CIE Lab of linear RGB in rows of three, white at (1, 1, 1)."""
    xyz = rgb @ _XYZ.T
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack(
        [116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], axis=1
    )


# sRGB to XYZ, each row over D65 white so white lands on (1, 1, 1).
_XYZ = np.array(
    [
        [0.4124 / 0.9505, 0.3576 / 0.9505, 0.1805 / 0.9505],
        [0.2126, 0.7152, 0.0722],
        [0.0193 / 1.0890, 0.1192 / 1.0890, 0.9505 / 1.0890],
    ],
    np.float32,
)
# The inks relative to the white one, as the paper is relative to its own tone.
_INK_LIGHT = (_linear(np.array(INKS)) / _linear(np.array(INKS[1]))).astype(np.float32)
# The most of each channel an ink shows: yellow is redder than the white ink, so clipping a
# pixel to white's level would leave every yellow dot owing its neighbours red.
_REACH = _INK_LIGHT.max(axis=0)
# Lightness counts double in picking an ink: a dark grey just off black then takes a dark
# blue or red dot rather than a white one, which averages the same and reads as less grain.
_PICK = np.array([2, 1, 1], np.float32)
_INK_LAB = _lab(_INK_LIGHT) * _PICK


def _diffuse(light: np.ndarray, black: np.ndarray) -> np.ndarray:
    """Floyd-Steinberg onto `_INK_LIGHT`, the nearest ink picked in Lab weighted by `_PICK`,
    and `black` (a mask) always the black ink. Consumes `light`. A pixel waits only on its
    left neighbour and the three above it, so every pixel on a line `x + 2y` is independent
    of the others on it, and the page goes a line at a time."""
    height, width = light.shape[:2]
    flat = light.reshape(-1, 3)
    held = black.reshape(-1)
    out = np.empty(height * width, np.uint8)
    for line in range(width + 2 * (height - 1)):
        y = np.arange(max(0, (line - width + 2) // 2), min(height - 1, line // 2) + 1)
        x = line - 2 * y
        at = y * width + x
        pixel = np.clip(flat[at], 0, _REACH)
        lab = _lab(pixel) * _PICK
        nearest = np.argmin(((lab[:, None, :] - _INK_LAB[None]) ** 2).sum(axis=2), axis=1)
        ink = np.where(held[at], BLACK, nearest)
        out[at] = ink
        error = pixel - _INK_LIGHT[ink]
        right, below = x + 1 < width, y + 1 < height
        flat[at[right] + 1] += error[right] * (7 / 16)
        left = below & (x > 0)
        flat[at[left] + width - 1] += error[left] * (3 / 16)
        flat[at[below] + width] += error[below] * (5 / 16)
        both = below & right
        flat[at[both] + width + 1] += error[both] * (1 / 16)
    return out.reshape(height, width)


def dither(image: Image.Image) -> Image.Image:
    """Reduce an RGB image to the panel's 6 inks (returns mode "P"). The page's paper
    is the white ink, and the faint lines in pale plumage are deepened first."""
    paper = np.array(PANEL_PAPER, np.float64)
    rgb = _lined(np.asarray(image.convert("RGB")), paper)
    levels = [(_linear(np.arange(256)) / _linear(one)).astype(np.float32) for one in paper]
    light = np.empty(rgb.shape, np.float32)
    for top in range(0, rgb.shape[0], _BAND):
        for c, level in enumerate(levels):
            light[top : top + _BAND, :, c] = level[rgb[top : top + _BAND, :, c]]
    # Exact black is lettering and outlines drawn for the panel, which stay solid.
    page = Image.fromarray(_diffuse(light, ~rgb.any(axis=2)))
    page.putpalette(_palette_image().getpalette() or [])
    return page


def monochrome(image: Image.Image) -> Image.Image:
    """A black and white page onto the panel palette as it is, undithered: the setup screen's
    QR code stops scanning once it is smeared."""
    return image.convert("RGB").quantize(palette=_palette_image(), dither=Image.Dither.NONE)
