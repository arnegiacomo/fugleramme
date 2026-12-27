"""Add a border to `assets/borders/`: write its pieces as WebP, its border.json and its manifest line.

A border comes in one of two kinds (`src/fugleramme/render/border.py` draws both):

    uv run python tools/add_border.py pieces <cut folder> <name> --source "American Type Founders" --url <page>
    uv run python tools/add_border.py wood <image> <name> --strip X0 Y0 X1 Y1 --source Zinger --url <page>

`pieces` takes a folder of cut pieces: RGBA pieces drawn for the top side, each
as deep as the band and as long as its body plus its overhang at each end, a square corner piece, and a
`pieces.json` giving the band, the corner, the pieces, the order they are set in (`layout`, or a
plain `top` list) and, where they apply, `share`, `corners` and `overhang`. `wood` takes a flat
picture of a wood surface and the box of straight-grained wood to use; four strips are cut from
it, one for each side. Everything is read before anything is written, and a re-run replaces the
border's files.
"""

from __future__ import annotations

import argparse
import json
import re
import tempfile
from pathlib import Path

import numpy as np
from add_bird import write_plate
from PIL import Image

from fugleramme import names
from fugleramme.config import REPO_ROOT
from fugleramme.render import border
from fugleramme.render.border import CORNER, SUFFIX, WOOD, pieces
from fugleramme.render.paper import INK_ALPHA

BORDERS = REPO_ROOT / "assets" / names.BORDERS
ATTRIBUTION = "ATTRIBUTION.md"
SHARE = 0.07  # a border's depth, of the page's short side, unless pieces.json says otherwise
_WOOD_LONG = 4320  # a strip's length in the shipped file at most: as deep as a 4K page's 7% border
_WOOD_ASPECT = 28.5  # length to depth: the longest side a 2:1 page asks of a 7% border
_WOOD_LEAST = 34  # a strip's depth at least: the 7.3" panel's 7% border

Files = dict[str, Image.Image]


def _ink_depth(images: list[Image.Image]) -> int:
    """How far from the outer edge the deepest side piece's ink reaches."""
    rows = [np.flatnonzero((np.asarray(p.getchannel("A")) > INK_ALPHA).any(axis=1)) for p in images]
    return max(int(r[-1]) + 1 for r in rows if len(r))


def add_pieces(cut: Path) -> tuple[Files, dict]:
    spec = json.loads((cut / "pieces.json").read_text())
    given = spec.get("layout") or {"repeat": spec["top"]}
    files = {
        name.lower(): Image.open(cut / spec["pieces"][name]["file"]).convert("RGBA")
        for name in pieces(given)
    }
    out: dict = {"band": spec["band"], "share": spec.get("share", SHARE)}
    ink = _ink_depth(list(files.values()))
    if ink < spec["band"]:
        out["ink"] = ink
    for key in ("corners", "overhang"):
        if key in spec:
            out[key] = spec[key]
    out["layout"] = {
        part: [[n.lower() for n in middle] for middle in listed]
        if part == "middle"
        else [n.lower() for n in listed]
        for part, listed in given.items()
    }
    files[CORNER] = Image.open(cut / spec["corner"]).convert("RGBA")
    band, over = spec["band"], spec.get("overhang", 0)
    for name, image in files.items():
        fits = (
            image.size == (band, band)
            if name == CORNER
            else image.height == band and image.width > 2 * over
        )
        if not fits:
            raise SystemExit(
                f"{name} is {image.width}x{image.height}, which does not fit a {band} px band"
            )
    return files, out


def add_wood(
    source: Path, box: tuple[int, int, int, int], vertical: bool, tone: tuple[int, int, int] | None
) -> tuple[Files, dict]:
    picture = Image.open(source).convert("RGB")
    x0, y0, x1, y1 = box
    if not (0 <= x0 < x1 <= picture.width and 0 <= y0 < y1 <= picture.height):
        raise SystemExit(
            f"--strip {x0} {y0} {x1} {y1} is not inside the {picture.width}x{picture.height} picture"
        )
    wood = picture.crop(box)
    if vertical:
        wood = wood.rotate(90, expand=True)
    if tone:
        # A photograph's colour cast, taken out by moving the wood's mean tone to `tone`.
        want = np.array(tone, np.float64)
        rgb = np.asarray(wood, np.float64)
        wood = Image.fromarray(
            np.clip(rgb * (want / rgb.mean(axis=(0, 1))), 0, 255).astype(np.uint8)
        )
    deep = round(wood.width / _WOOD_ASPECT)
    if deep < _WOOD_LEAST:
        raise SystemExit(
            f"the strip box must be at least {round(_WOOD_LEAST * _WOOD_ASPECT)} px long"
        )
    if wood.height < deep:
        raise SystemExit(
            f"the strip box is too shallow: {wood.width} px long, it must be {deep} px deep"
        )
    # Four strips spread over the box's depth; they share wood only where the box is shallow.
    tops = [round(i * (wood.height - deep) / 3) for i in range(4)]
    scale = min(1.0, _WOOD_LONG / wood.width)
    size = (round(wood.width * scale), max(1, round(deep * scale)))
    sheet = Image.new("RGB", (size[0], size[1] * 4))
    for row, top in enumerate(tops):
        strip = wood.crop((0, top, wood.width, top + deep)).resize(size, Image.Resampling.LANCZOS)
        # Every other strip turned end for end, so two sides that share wood do not match.
        sheet.paste(
            strip.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if row % 2 else strip,
            (0, row * size[1]),
        )
    return {WOOD: sheet}, {WOOD: True, "share": SHARE}


def _colour(text: str) -> tuple[int, int, int]:
    """A colour given as rrggbb, with or without its #."""
    hexes = text.removeprefix("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", hexes):
        raise argparse.ArgumentTypeError(f"not a colour: {text}")
    return int(hexes[0:2], 16), int(hexes[2:4], 16), int(hexes[4:6], 16)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("kind", choices=["pieces", "wood"])
    parser.add_argument("source_path", type=Path, help="a cut folder, or a picture of wood")
    parser.add_argument("name", help="the border's folder name, for what is drawn: holly, oak")
    parser.add_argument("--source", required=True, help="as its ATTRIBUTION.md entry starts")
    parser.add_argument("--url", required=True, help="the page the artwork can be seen on")
    parser.add_argument(
        "--strip", type=int, nargs=4, metavar=("X0", "Y0", "X1", "Y1"), help="wood: the box to use"
    )
    parser.add_argument(
        "--vertical", action="store_true", help="wood: the grain runs up and down in the box"
    )
    parser.add_argument(
        "--tone", type=_colour, help="wood: the mean colour to bring it to, as #rrggbb"
    )
    args = parser.parse_args()
    if args.kind == "wood" and not args.strip:
        parser.error("wood needs --strip")
    if args.kind == "pieces" and (args.strip or args.vertical or args.tone):
        parser.error("--strip, --vertical and --tone are for wood")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", args.name):
        parser.error(f"name a border in lowercase words joined by hyphens, not {args.name!r}")

    if args.kind == "pieces":
        files, spec = add_pieces(args.source_path)
    else:
        files, spec = add_wood(args.source_path, tuple(args.strip), args.vertical, args.tone)
    manifest = BORDERS / names.MANIFEST
    listed = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {}
    credited = f"**{args.source}** - " in (BORDERS / ATTRIBUTION).read_text(encoding="utf-8")

    # Written whole beside the borders, not among them, then swapped in with the old one moved
    # aside: a run that stops part way leaves the border it was replacing as it was.
    dest = BORDERS / args.name
    with tempfile.TemporaryDirectory(prefix=".border-", dir=BORDERS.parent) as work:
        built, old = Path(work) / args.name, Path(work) / "old"
        built.mkdir()  # with the usual permissions, which the work folder's own are not
        for name, image in files.items():
            write_plate(image, built / f"{name}{SUFFIX}")
        (built / names.BORDER_SPEC).write_text(json.dumps(spec, indent=2) + "\n")
        if border.load(built) is None:
            raise SystemExit(f"{args.name} would not be drawn: the frame refuses its border.json")
        if dest.exists():
            dest.rename(old)
        built.rename(dest)

    listed[args.name] = {"source": args.source, "url": args.url}
    text = json.dumps(dict(sorted(listed.items())), indent=2, ensure_ascii=False)
    manifest.write_text(text + "\n", encoding="utf-8")
    print(f"{args.name}: {json.dumps(spec)}")
    if not credited:
        print(
            f"  ! no entry in borders/{ATTRIBUTION} starts with **{args.source}** - add its terms"
        )


if __name__ == "__main__":
    main()
