"""Render plates as the frame would draw them: one image for the web, one dithered for the panel.

    uv run python tools/preview_plates.py out/ assets/artwork/classic/birds/turdus-merula.webp ...

Birds are packed into a collage; each perch is drawn centered on its own page.
Writes `web.png` and `panel.png` into the folder, at the fallback panel's size.
`panel.png` shows each pixel in the ink it gets, not the dither's target colour.
"""

from __future__ import annotations

import argparse
import math
import re
from pathlib import Path

from PIL import Image

from fugleramme.config import DEFAULT_PANEL_SIZE, PANEL_SIZES
from fugleramme.names import PERCHES
from fugleramme.render.collage import render_collage
from fugleramme.render.dither import dither
from fugleramme.render.page import PANEL_PAPER, blank, draw_perch

# The six inks of a 13.3" Spectra 6 as photographed by paperlesspaper, in the dither's index
# order: https://docs.paperlesspaper.de/panels/dke-13-3-inch. Drawn in the dither's own targets,
# the preview averages back to the plate and hides colours the glass loses, like dark greens.
# Dithered mixes still come out duller on the glass than here, where the screen averages them.
INKS = [(33, 42, 57), (192, 192, 197), (207, 191, 33), (163, 33, 44), (7, 87, 173), (78, 107, 88)]


def species(plate: Path) -> str:
    """ "turdus-merula-2.webp" -> "Turdus merula", the name its mass is looked up by."""
    return re.sub(r"-\d+$", "", plate.stem).replace("-", " ").capitalize()


def _is_perch(plate: Path) -> bool:
    return plate.parent.name == PERCHES


def _perch_page(plate: Path, size: tuple[int, int], textured: bool) -> Image.Image:
    canvas = blank(size, textured)
    draw_perch(canvas, [plate], 0, textured)
    return canvas


def _in_inks(page: Image.Image) -> Image.Image:
    inked = page.copy()
    inked.putpalette([level for colour in INKS for level in colour])
    return inked


def _tile(pages: list[Image.Image], size: tuple[int, int]) -> Image.Image:
    if len(pages) == 1:
        return pages[0]
    w, h = size
    cols = 2
    rows = math.ceil(len(pages) / cols)
    sheet = Image.new("RGB", (w * cols, h * rows), PANEL_PAPER)
    for i, page in enumerate(pages):
        sheet.paste(page, ((i % cols) * w, (i // cols) * h))
    return sheet


def _render_pages(
    birds: list[tuple[str, Path | None]],
    perches: list[Path],
    size: tuple[int, int],
    textured: bool,
) -> list[Image.Image]:
    pages: list[Image.Image] = []
    if birds:
        pages.append(render_collage(birds, size, textured=textured))
    for perch in perches:
        pages.append(_perch_page(perch, size, textured))
    return pages


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="folder for web.png and panel.png")
    parser.add_argument("plates", type=Path, nargs="+")
    args = parser.parse_args()

    birds: list[tuple[str, Path | None]] = [
        (species(p), p) for p in args.plates if not _is_perch(p)
    ]
    perches = [p for p in args.plates if _is_perch(p)]
    args.out.mkdir(parents=True, exist_ok=True)
    size = PANEL_SIZES[DEFAULT_PANEL_SIZE]

    web_pages = _render_pages(birds, perches, size, textured=True)
    _tile(web_pages, size).save(args.out / "web.png")

    panel_pages = [
        _in_inks(dither(page)) for page in _render_pages(birds, perches, size, textured=False)
    ]
    _tile(panel_pages, size).save(args.out / "panel.png")


if __name__ == "__main__":
    main()
