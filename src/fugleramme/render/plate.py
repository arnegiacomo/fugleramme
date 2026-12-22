"""One bird, large, with its name under it - a single plate from the book.

Three modes draw this page and differ only in which bird they hand it and what
the caption reads: the latest species heard, the bird of the day, the newest
arrival. The bird and its caption are centred as one block, so a tall bird and a
wide one both sit on the page rather than against its top edge.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path

import numpy as np
from PIL import Image

from ..names import spec_of
from . import fonts
from .border import KeepOut
from .page import (
    NO_MARGIN,
    SECOND_LANGUAGE,
    Edges,
    blank,
    day_ordinal,
    draw_perch,
    fit,
    label_px,
    stamp,
    text_mask,
    trim,
)
from .paper import INK_ALPHA, PAD, process_sprite

DEFAULT_RESOLUTION = (1600, 1200)

PLATE_MARGIN = 0.08  # the least paper round the bird and its name, of the short side
_PLATE_EDGES = Edges.even(PLATE_MARGIN)
_NAME_SCALE = 1.8  # the name carries this page, unlike a label lost in a collage
_NOTE_SCALE = 0.5
_NAME_GAP = 0.5  # bird to name, em of the name
_NOTE_GAP = 0.3


# A part of the page and where it is drawn: the bird, or a line of its caption.
_Stamp = tuple[Image.Image, tuple[int, int]]


def render_plate(
    art_path: Path | None,
    name: str = "",
    note: str = "",
    resolution: tuple[int, int] = DEFAULT_RESOLUTION,
    show_names: bool = True,
    textured: bool = True,
    font_key: str = fonts.DEFAULT_FONT,
    label_size: str = fonts.DEFAULT_LABEL_SIZE,
    perches: Sequence[Path] = (),
    day: int | None = None,
    margin: Edges = _PLATE_EDGES,
    keep_out: KeepOut | None = None,
    perch_margin: Edges = NO_MARGIN,
) -> Image.Image:
    """The page for one bird, or the empty perch when there is none to draw. `margin` is
    the paper round the bird and its name, `keep_out` the paper they keep off in the page's
    corners, and `perch_margin` the paper the perch keeps inside. The two margins are
    fractions of the short side."""
    width, height = resolution
    canvas = blank(resolution, textured)
    if art_path is None:
        draw_perch(canvas, perches, day_ordinal() if day is None else day, textured, perch_margin)
        return canvas

    window = margin.window(resolution)
    name_px = round(label_px(width, height, label_size) * _NAME_SCALE)
    trimmed = trim(art_path)

    def place(bird_cap: float = 1.0, name_cap: float = 1.0) -> tuple[_Stamp, list[_Stamp]]:
        """The bird fitted in `bird_cap` of the window and each line of its caption in
        `name_cap` of its width, centred in it as one block, with where each goes."""
        x0, y0, x1, y1 = window
        lines = (
            _fitted(
                name, note, name_px, font_key, not textured, max(1, round((x1 - x0) * name_cap))
            )
            if show_names and name
            else []
        )
        caption = sum(mask.height + gap for mask, gap in lines)
        box = (max(1, round((x1 - x0) * bird_cap)), max(1, round((y1 - y0 - caption) * bird_cap)))
        art = fit(trimmed, box)
        y = y0 + (y1 - y0 - art.height - caption) // 2
        bird = (art, (x0 + (x1 - x0 - art.width) // 2, y))
        y += art.height
        placed = []
        for mask, gap in lines:
            y += gap
            placed.append((mask, (x0 + (x1 - x0 - mask.width) // 2, y)))
            y += mask.height
        return bird, placed

    bird, lines = place()
    taken = keep_out.mask(resolution) if keep_out else None
    if taken is not None and _on_corners(taken, [bird, *lines]):
        # Kept clear of the corners where it stands, giving up as little as it can: the name
        # narrowed first, on its own, then the bird shrunk only if it is itself in the way,
        # and the name widened again as far as where the smaller bird leaves it allows.
        name_cap = _largest(lambda cap: not _on_corners(taken, place(1.0, cap)[1]))
        bird_cap = _largest(lambda cap: not _on_corners(taken, _stamps(place(cap, name_cap))))
        name_cap = _largest(
            lambda cap: not _on_corners(taken, _stamps(place(bird_cap, cap))), least=name_cap
        )
        bird, lines = place(bird_cap, name_cap)
    art, (x, y) = bird
    origin = (x - PAD, y - PAD)
    proc = process_sprite(
        art,
        origin,
        textured=textured,
        paper_halo=spec_of(art_path).paper_halo,
        short=min(resolution),
    )
    canvas.paste(proc, origin, proc)
    for mask, at in lines:
        stamp(canvas, mask, at, textured)
    return canvas


def _largest(clears: Callable[[float], bool], least: float = 0.0) -> float:
    """The largest share of its size, to a 256th of what lies above `least` (a share known to
    clear), at which something `clears`; 1.0 if it clears whole, and the smallest tried if
    nothing does."""
    if clears(1.0):
        return 1.0
    cleared, over = least, 1.0
    for _ in range(8):
        cap = (cleared + over) / 2
        if clears(cap):
            cleared = cap
        else:
            over = cap
    return cleared or over


def _stamps(placed: tuple[_Stamp, list[_Stamp]]) -> list[_Stamp]:
    bird, lines = placed
    return [bird, *lines]


def _on_corners(taken: np.ndarray, stamps: list[_Stamp]) -> bool:
    """Whether any of the bird or the lines of its caption, where they are placed, has ink on
    the paper `taken` marks."""
    ink = Image.new("L", (taken.shape[1], taken.shape[0]), 0)
    for image, at in stamps:
        ink.paste(image.getchannel("A") if image.mode == "RGBA" else image, at)
    return bool((taken & (np.asarray(ink) > INK_ALPHA)).any())


def _caption(
    name: str, note: str, name_px: int, font_key: str, flat: bool
) -> list[tuple[Image.Image, int]]:
    """The name and the note under it, each mask with the gap above it."""
    font = fonts.load(font_key, name_px)
    lines = [(text_mask(name, font, flat, second=SECOND_LANGUAGE), round(name_px * _NAME_GAP))]
    if not note:
        return lines
    note_mask = text_mask(note, fonts.load(font_key, round(name_px * _NOTE_SCALE)), flat)
    return [*lines, (note_mask, round(name_px * _NOTE_GAP))]


def _fitted(
    name: str, note: str, name_px: int, font_key: str, flat: bool, width: int
) -> list[tuple[Image.Image, int]]:
    """The caption at `name_px`, or shrunk as one until its widest line fits
    `width`. A face's advance is not exactly proportional to its size, so the
    scaled guess is stepped down until it fits."""
    lines = _caption(name, note, name_px, font_key, flat)
    widest = max(mask.width for mask, _ in lines)
    px = name_px * width // widest
    while widest > width and px > 1:
        lines = _caption(name, note, px, font_key, flat)
        widest = max(mask.width for mask, _ in lines)
        px -= 1
    return lines
