"""Draw what the packer saw on the page the frame would render now.

    uv run python tools/hitboxes.py out.png

The page is the one `fugleramme-frame --preview` writes, from the same settings file and the
same detector. Drawn over it: each bird's footprint, the bird and its name as one shape, in a
colour of its own, and in red the paper no bird may use, which is everything outside the
paper the birds were packed into, and a border's corners. With the numbered key on, the strip
the names have is grey. A page with no birds packed on it, a single-bird mode or a collage
with no bird to draw, is refused.

The footprints never leave the packer, so this listens in on three of its private functions.
`tests/test_hitboxes.py` runs it, so a change to any of them shows there.
"""

from __future__ import annotations

import argparse
import colorsys
import inspect
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from fugleramme import modes
from fugleramme.cli import preview_context
from fugleramme.config import DEFAULT_CONFIG_PATH, DEFAULT_HOST, DEFAULT_PORT, REPO_ROOT, Config
from fugleramme.render import collage
from fugleramme.render.border import KeepOut
from fugleramme.render.page import Edges
from fugleramme.source import Unavailable

TAKEN = (225, 60, 60)  # the paper no bird may use
KEY = (70, 80, 100)  # the strip the numbered key has
_OUTLINE = 2  # px, round each shape


@dataclass(frozen=True)
class Pack:
    """One packing as the packer was handed it and as it answered: a `box` of pack pixels
    drawn `scale` times larger at `origin` on the page, the `margin` and corners the birds
    keep off inside it, and each footprint with where it went inside that margin. `key` is
    the numbered key's strip, in pack pixels from the page's own corner, if it has one."""

    origin: tuple[int, int]
    box: tuple[int, int]
    scale: float
    margin: Edges
    keep_out: KeepOut | None
    placed: tuple[tuple[collage._Sprite, int, int], ...]
    key: tuple[int, int, int, int] | None


def render(ctx: modes.Context) -> tuple[Image.Image, Pack | None]:
    """The page, and its packing if it packed any birds."""
    draw, layout, fit_key = collage._draw_birds, collage._layout, collage._fit_key
    seen: dict[str, Any] = {"key": None}

    def noted_draw(*args: Any, **kwargs: Any) -> Any:
        call = inspect.signature(draw).bind(*args, **kwargs)
        call.apply_defaults()
        seen.update(call.arguments)
        return draw(*args, **kwargs)

    def noted_layout(*args: Any, **kwargs: Any) -> Any:
        fit, px = layout(*args, **kwargs)
        if fit is not None:  # a set that fits no names is packed again without them
            seen["placed"] = tuple(fit)
        return fit, px

    def noted_key(*args: Any, **kwargs: Any) -> Any:
        key, birds = fit_key(*args, **kwargs)
        seen["key"] = key.area
        return key, birds

    collage._layouts.clear()  # a packing it remembers never reaches `_layout`
    collage._draw_birds, collage._layout, collage._fit_key = noted_draw, noted_layout, noted_key
    try:
        page = modes.render(ctx)
    finally:
        collage._draw_birds, collage._layout, collage._fit_key = draw, layout, fit_key
    if "placed" not in seen:
        return page, None
    return page, Pack(
        origin=seen["origin"],
        box=seen["pack"],
        scale=seen["scale"],
        margin=seen["margin"],
        keep_out=seen["keep_out"],
        placed=seen["placed"],
        key=seen["key"],
    )


def overlay(page: Image.Image, pack: Pack) -> Image.Image:
    """`page` with the packing drawn over it."""
    pixels = np.asarray(page.convert("RGB")).astype(float)
    size, scale, origin = page.size, pack.scale, pack.origin
    x0, y0, x1, y1 = pack.margin.window(pack.box)
    taken = ~_on_page(size, np.ones((y1 - y0, x1 - x0), dtype=bool), (x0, y0), scale, origin)
    if pack.keep_out:
        taken |= _on_page(size, pack.keep_out.mask(pack.box), (0, 0), scale, origin)
    if pack.key:
        kx0, ky0, kx1, ky1 = pack.key
        key = _on_page(size, np.ones((ky1 - ky0, kx1 - kx0), dtype=bool), (kx0, ky0), scale, (0, 0))
        taken &= ~key
        _tint(pixels, key, KEY, 0.25)
    _tint(pixels, taken, TAKEN, 0.3)
    for n, (sprite, x, y) in enumerate(pack.placed):
        # Golden-ratio steps round the colour wheel, so two birds packed one after the other
        # differ, kept off its red end, which is the taken paper's.
        hue = 0.08 + 0.84 * (n * 0.618 % 1)
        colour = tuple(255 * c for c in colorsys.hsv_to_rgb(hue, 0.85, 0.9))
        _tint(pixels, _on_page(size, sprite.mask, (x0 + x, y0 + y), scale, origin), colour, 0.45)
    return Image.fromarray(pixels.astype(np.uint8))


def _on_page(
    size: tuple[int, int],
    mask: np.ndarray,
    at: tuple[int, int],
    scale: float,
    origin: tuple[int, int],
) -> np.ndarray:
    """`mask`, in pack pixels `at` a place in a box drawn `scale` times larger at `origin` on
    the page, as a mask of the whole page."""
    height, width = mask.shape
    # Both ends are rounded from pack pixels, so two shapes that meet edge to edge there do
    # here. An edge inside a shape can still land a pixel off its neighbour's.
    x0, y0 = (o + round(a * scale) for o, a in zip(origin, at, strict=True))
    x1, y1 = (
        o + round((a + n) * scale) for o, a, n in zip(origin, at, (width, height), strict=True)
    )
    grown = Image.fromarray(mask).resize(
        (max(1, x1 - x0), max(1, y1 - y0)), Image.Resampling.NEAREST
    )
    out = Image.new("1", size, 0)
    out.paste(grown, (x0, y0))
    return np.asarray(out)


def _tint(pixels: np.ndarray, mask: np.ndarray, colour: tuple[float, ...], weight: float) -> None:
    """Wash `mask` with `colour` on `pixels`, and line its edge with a darker one."""
    inside = mask.copy()
    for axis in (0, 1):
        for shift in (-_OUTLINE, _OUTLINE):
            inside &= np.roll(mask, shift, axis)
    tone = np.array(colour)
    pixels[mask] = pixels[mask] * (1 - weight) + tone * weight
    pixels[mask & ~inside] = tone * 0.75


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("out", type=Path, help="where to write the picture")
    parser.add_argument(
        "--images",
        type=Path,
        default=REPO_ROOT / "assets" / "artwork",
        help="bird artwork directory",
    )
    parser.add_argument("--detector", help="BirdNET-Go base URL, if the settings name none")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH, help="settings file")
    args = parser.parse_args(argv)
    config = Config(
        images_dir=args.images,
        detector_url=args.detector,
        output_path=args.out,
        host=DEFAULT_HOST,
        port=DEFAULT_PORT,
        config_path=args.config,
    )
    ctx, source = preview_context(config)
    try:
        page, pack = render(ctx)
    except Unavailable as exc:
        raise SystemExit(f"No page written: {exc}") from exc
    finally:
        source.close()
    if pack is None:
        raise SystemExit(
            f"Nothing packed: the {ctx.mode} page has no collage of birds on it, "
            f"with the artwork in {ctx.style_dir or config.images_dir}"
        )
    overlay(page, pack).save(args.out)
    print(f"hitboxes written to {args.out}")


if __name__ == "__main__":
    main()
