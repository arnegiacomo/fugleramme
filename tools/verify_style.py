"""Verify a style folder: what the frame will not draw, and what may be a mistake.

    uv run python tools/verify_style.py ~/my-style
    uv run python tools/verify_style.py ~/my-style --strict

The frame never complains about a style. It skips what it cannot use, so this is where a
style's author hears about it. It fails on something broken, ignored or misspelt, and warns
about what may be on purpose. `--strict` fails on the warnings too, for a style that is shared.

A pack's own CI runs it from a checkout of this repo, which can leave out `assets/artwork/`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Collection
from concurrent.futures import ThreadPoolExecutor
from difflib import get_close_matches
from pathlib import Path
from typing import NamedTuple

import numpy as np

from fugleramme import taxa
from fugleramme.names import (
    BIRDS,
    MANIFEST,
    PERCH_REGIONS,
    PERCHES,
    POSES,
    SPACING,
    STYLE_SPEC,
    SUFFIXES,
    _shape,
    artwork_in,
    licence_of,
    normalize,
    origin_of,
    style_spec,
)
from fugleramme.packs import MAX_PIXELS, MAX_SIDE, drawable
from fugleramme.render.page import trim
from fugleramme.render.paper import INK_ALPHA
from fugleramme.render.sizes import _MASS, GEOMETRY, geometry_of

FILES = (BIRDS, PERCHES, STYLE_SPEC, MANIFEST, GEOMETRY)
# What a style.json key has to be. The frame's own reading of it decides whether it is.
STYLE_KEYS = {
    "paper_halo": "true or false, without quotes",
    "spacing": f"a whole number from {SPACING[0]} to {SPACING[-1]}, without quotes",
    "terms": 'text in quotes and not empty, like "CC BY-SA 4.0"',
    "url": "a web address in quotes, starting with https://",
}
IMAGE_KEYS = ("source", "url", "licence", "licence_url", "pose", "region")
# Endings of images the frame does not read, and of ones it reads only in lowercase.
IMAGES = (*SUFFIXES, ".jpg", ".jpeg", ".gif", ".avif", ".heic", ".tif", ".tiff", ".bmp")
BIRD_NAME = re.compile(r"[a-z]+(-[a-z]+)+(-\d+)?")
NUMBERS = "More images of the same bird end in -2, -3 and so on."
SHOWN = 10  # files listed under one message


class Report:
    """What is wrong, each as the file it is about and a message to its author."""

    def __init__(self) -> None:
        self.fails: list[tuple[str, str]] = []
        self.warns: list[tuple[str, str]] = []

    def fail(self, where: str, message: str) -> None:
        self.fails.append((where, message))

    def warn(self, where: str, message: str) -> None:
        self.warns.append((where, message))


class Look(NamedTuple):
    size: tuple[int, int]  # without the transparent margins, as a bird box is measured
    faintest: int  # alpha
    strongest: int


def _look(path: Path) -> Look | None:
    try:
        image = trim(path)
    except Exception:
        return None
    alpha = np.asarray(image.getchannel("A"))
    return Look(image.size, int(alpha.min()), int(alpha.max()))


def _misspelt(given: Collection[str], known: Collection[str]) -> dict[str, str]:
    """The names in `given` that look like a known one it does not have, and that one."""
    missing = [name for name in known if name not in given]
    close = {name: get_close_matches(name.lower(), missing, 1, 0.8) for name in given}
    return {name: found[0] for name, found in close.items() if found and name not in known}


def _bird_meant(stem: str) -> str:
    """The bird a file name the frame does not know is most likely for, or ""."""
    words = re.sub(r"[^a-z]+", "-", stem).strip("-").split("-")
    labels = taxa.labels()
    if normalize("-".join(words[:2])) in labels:  # "turdus-merula-male"
        return "-".join(words[:2])
    return next(iter(get_close_matches("-".join(words), labels, 1, 0.9)), "")


def _check_bird_name(path: Path, where: str, report: Report) -> None:
    stem = _shape(path.stem)
    named = BIRD_NAME.fullmatch(stem)
    bird = re.sub(r"-\d+$", "", stem)
    # A hybrid is never detected, and nobody names a file for one by accident.
    if named and ("-x-" in bird or normalize(bird) in taxa.labels()):
        return
    meant = _bird_meant(stem)
    # A real bird off the label list can be spelled much like another one on it.
    if meant and not (named and normalize(bird) in _MASS):
        report.fail(where, f'The frame never draws this name. Did you mean "{meant}"? {NUMBERS}')
    elif not named:
        report.fail(
            where,
            "Name the file after the bird's scientific name, like "
            f'"turdus-merula.webp". {NUMBERS}',
        )
    else:
        hint = f'The closest is "{meant}".' if meant else 'Is it scientific, like "turdus-merula"?'
        report.warn(where, f"No detector knows this name, so the frame never draws it. {hint}")


def _check_images(style: Path, report: Report) -> dict[str, Look | None]:
    """Every image in the style, by its path under it."""
    images = []
    for folder in (style / BIRDS, style / PERCHES):
        for path in sorted(folder.rglob("*")):
            where = path.relative_to(style).as_posix()
            if path.name.startswith("."):
                continue  # as the frame does
            if path.parent != folder:
                if path.suffix.lower() in IMAGES:
                    report.fail(
                        where,
                        f"The frame doesn't look in a folder inside {folder.name}. Move the image "
                        f"to {folder.name} itself, or out of the style.",
                    )
            elif path.suffix in SUFFIXES:
                images.append(path)
                if folder.name == BIRDS:
                    _check_bird_name(path, where, report)
            elif path.suffix.lower() in IMAGES:
                report.fail(
                    where,
                    "The frame doesn't read this file. Save it as WebP or PNG with a "
                    "transparent background, ending in .webp or .png in lowercase.",
                )

    drawn = {*artwork_in(style / BIRDS), *artwork_in(style / PERCHES)}
    with ThreadPoolExecutor(max_workers=8) as pool:  # Pillow drops the GIL to decode
        looks = dict(zip(images, pool.map(_look, images), strict=True))
    for path, look in looks.items():
        where = path.relative_to(style).as_posix()
        if path not in drawn:
            report.warn(where, "Not used, because another image is for the same name.")
        elif look is None:
            report.fail(
                where,
                "This image can't be opened, or is far too large, so the frame leaves it out. "
                "Save it again.",
            )
        elif not drawable(path):
            report.fail(
                where,
                f"A frame doesn't install this image. It has to be a WebP or PNG of at most "
                f"{MAX_SIDE} pixels on the longest side and {MAX_PIXELS:,} in all, like 2000 x 1500.",
            )
        elif look.strongest <= INK_ALPHA:
            report.fail(where, "This image is fully transparent.")
        elif look.faintest == 255:
            report.warn(where, "No transparent background, so it is drawn as a rectangle.")
    return {path.relative_to(style).as_posix(): look for path, look in looks.items()}


def _read(style: Path, name: str, report: Report) -> dict | None:
    """A JSON file of the style, or None when it has none the frame can read."""
    path = style / name
    if not path.exists():
        return None
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        report.fail(name, f"The whole file is ignored. It isn't valid JSON in UTF-8: {error}")
        return None
    if not isinstance(loaded, dict):
        report.fail(name, "The whole file is ignored. It has to start with { and end with }.")
        return None
    return loaded


def _check_style_spec(style: Path, report: Report) -> None:
    given = _read(style, STYLE_SPEC, report) or {}
    misspelt = _misspelt(given, STYLE_KEYS)
    used = style_spec(style)
    for key, value in given.items():
        if key in misspelt:
            report.fail(STYLE_SPEC, f'"{key}" is ignored. Write "{misspelt[key]}".')
        elif key not in STYLE_KEYS:
            report.warn(STYLE_SPEC, f'"{key}" is ignored. The keys are {", ".join(STYLE_KEYS)}.')
        elif value is not None and (
            # The type too: to Python 0.0, 0 and false are equal.
            type(value) is not type(getattr(used, key))
            or value != getattr(used, key)
            or (isinstance(value, str) and not value.strip())
        ):
            report.fail(STYLE_SPEC, f'"{key}" has to be {STYLE_KEYS[key]}. Or leave it out.')
    if used.spacing < 0 and not used.paper_halo:
        report.warn(
            STYLE_SPEC,
            'With "spacing" below 0, birds can cover each other. That is meant for scans with '
            'paper round the bird, not for "paper_halo": false.',
        )


def _check_credit(style: Path, key: str, entry: dict, report: Report) -> None:
    """One image's manifest entry."""
    where = f"{key} in {MANIFEST}"
    misspelt = _misspelt(entry, IMAGE_KEYS)
    for wrong, right in misspelt.items():
        report.fail(where, f'"{wrong}" is ignored. Write "{right}".')
    links = {"url": origin_of(style / key), "licence_url": licence_of(style / key)[1]}
    listed = {"pose": list(POSES), "region": list(PERCH_REGIONS)}
    for name in IMAGE_KEYS:
        value = entry.get(name)
        if value is None:
            continue
        if not isinstance(value, str) or not value.strip():
            report.fail(where, f'"{name}" has to be text in quotes and not empty. Or leave it out.')
        elif name in links and not links[name]:
            report.fail(where, f'"{name}" has to start with https:// to be a link.')
        elif name in listed and value not in listed[name]:
            report.fail(where, f'"{name}" has to be one of: {", ".join(listed[name])}.')
    missing = {name for name in IMAGE_KEYS if entry.get(name) is None} - set(misspelt.values())
    if "source" in missing:
        report.warn(where, 'No "source", so the frame credits the style itself.')
    broken = any(where == STYLE_SPEC for where, _ in report.fails)  # its terms may be there
    if "licence" in missing and not style_spec(style).terms and not broken:
        report.warn(where, f'No "licence" here, and no "terms" in {STYLE_SPEC} for all images.')


def _check_box(style: Path, key: str, look: Look | None, report: Report) -> None:
    """One image's geometry entry."""
    where = f"{key} in {GEOMETRY}"
    box = geometry_of(style / key)
    if box is None:
        report.fail(
            where,
            'The box is ignored. It has to be {"box": [left, top, right, bottom], "cut": '
            "[width, height]}: the box from 0 to 1, the cut in pixels.",
        )
    elif look and box.cut != look.size:
        report.fail(
            where,
            f"The box is ignored. It was made for an image of {box.cut[0]} x {box.cut[1]}, and "
            f"without its empty margins this one is {look.size[0]} x {look.size[1]}. "
            'Correct "cut", or make the box again if the image was cropped.',
        )


def _entries(style: Path, name: str, images: Collection[str], report: Report) -> dict:
    """What a file says of the images the style has."""
    given = _read(style, name, report)
    if given is None:
        return {}
    for key in given.keys() - set(images):
        report.fail(
            f"{key} in {name}",
            "The style has no such image. Remove this, or correct its path, like "
            f'"{BIRDS}/turdus-merula.webp".',
        )
    perches = artwork_in(style / PERCHES) if name == MANIFEST else []  # no perch needs a box
    for path in artwork_in(style / BIRDS) + perches:
        if (key := path.relative_to(style).as_posix()) not in given:
            report.warn(key, f"This image is not in {name}.")
    return {key: given[key] for key in given if key in images}


def check(style: Path) -> Report:
    report = Report()
    names = [path.name for path in style.iterdir()]
    for wrong, right in _misspelt(names, FILES).items():
        report.fail(wrong, f'The frame doesn\'t read this name. Did you mean "{right}"?')
    images = _check_images(style, report)
    if not report.fails and not artwork_in(style / BIRDS):
        report.fail(
            str(style),
            'No birds here. A style is a folder with a "birds" folder inside it, and images '
            "like turdus-merula.webp in that.",
        )
    _check_style_spec(style, report)
    for key, entry in _entries(style, MANIFEST, images, report).items():
        if isinstance(entry, dict):
            _check_credit(style, key, entry, report)
        else:
            report.fail(f"{key} in {MANIFEST}", 'Write it like {"source": "Gould"}.')
    for key in _entries(style, GEOMETRY, images, report):
        _check_box(style, key, images[key], report)
    return report


def _print(heading: str, found: list[tuple[str, str]]) -> None:
    """Each message once, with the files it is about."""
    for message in dict.fromkeys(message for _, message in found):
        places = sorted(where for where, said in found if said == message)
        print(f"{heading}: {message}")
        for where in places[:SHOWN]:
            print(f"  {where}")
        if len(places) > SHOWN:
            print(f"  and {len(places) - SHOWN} more")


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify a style folder.")
    parser.add_argument("style", type=Path, help="the folder that has birds/ in it")
    parser.add_argument("--strict", action="store_true", help="fail on warnings too")
    args = parser.parse_args()
    if not args.style.is_dir():
        parser.error(f"no folder at {args.style}")
    report = check(args.style)
    _print("Fail", report.fails)
    _print("Warning", report.warns)
    birds = len(artwork_in(args.style / BIRDS))
    print(f"Bird images: {birds}. Fails: {len(report.fails)}. Warnings: {len(report.warns)}.")
    sys.exit(1 if report.fails or (args.strict and report.warns) else 0)


if __name__ == "__main__":
    main()
