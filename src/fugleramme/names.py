"""Map a detector's scientific name to a bird artwork file.

The detector emits scientific names capitalized and space-separated
("Turdus merula"); artwork files are lowercase and hyphenated
("turdus-merula.webp"). BirdNET's label taxonomy is frozen at the model's
training set while BirdNET-Go reports the current name, so one bird reaches the
frame as "Corvus monedula" and as "Coloeus monedula" both. `normalize` folds
the pair to the current name through the vendored OpenFauna alias map, and
shipped artwork is filed under that one spelling - the same key the label
table, the body masses and the variant picks all use. Names with no artwork
resolve to None and the collage omits them.

The shipped styles are WebP. It stores alpha losslessly, so a cut-out survives
exactly, and the tree is a sixth of what the same plates cost as PNG. PNG is
read too, and on purpose: a `custom/` folder should draw whatever you drop in
it, and PNG is what an editor exports by default. Ship WebP, read either.

Artwork is grouped by *style* into subfolders of `images_dir` ("classic", a
user's "custom", ...), one active at a time: `available_styles` lists what is
present and `resolve` turns a saved selection into the folder to actually draw
from. A style is curated by hand (`scripts/curate.py`) and may keep more than
one image for a bird, numbered "<key>-2.webp", "<key>-3.webp", and a bird
may wear a different one each day (`image_for`).

Each style folder carries its own ATTRIBUTION.md naming the works it draws on,
and a manifest.json giving each single file the work it was cut from
(`source_of`) and a link to the plate itself (`origin_of`). A style filled by
hand has no manifest and simply has no provenance to show. A style may also
carry a style.json saying what its artwork is (`style_spec`).
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import time
from collections import Counter
from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path

from .config import REPO_ROOT

BIRDS = "birds"
PERCHES = "perches"
# Beside the styles' folder, and no style's own: any border goes round any style.
BORDERS = "borders"
BORDER_SPEC = "border.json"  # what makes a folder under borders/ a border
STYLE_SPEC = "style.json"  # what a style says of its own artwork, beside birds/ and perches/
# A style's "<file>.webp" -> {"source", "url"} plus "pose" or "region"; a border's folder
# name -> {"source", "url"}.
MANIFEST = "manifest.json"
ALIASES = REPO_ROOT / "assets" / "birdnet_aliases.json"

# Where a perch's plant is native, as its manifest "region" names it (#433), in
# the order the admin lists them.
PERCH_REGIONS: dict[str, str] = {
    "europe": "Europe",
    "asia": "Asia",
    "north-america": "North America",
    "central-south-america": "Central & South America",
    "africa": "Africa",
    "oceania": "Oceania",
}

# What a bird's plate has drawn under it, as its manifest "pose" names it (#437):
# the lowest thing on the plate, and what to look for. Recorded for every shipped
# bird and read by nothing in the frame yet.
POSES: dict[str, str] = {
    "branch": "twig, reed, trunk, stump, post",
    "ground": "turf, shore, mud, rock, shallows",
    "flight": "in the air, nothing under it",
    "water": "swimming, body on the water",
}

# Preference order. Anything added must be a format PIL opens and `dither` can quantize.
SUFFIXES = (".webp", ".png")


def _shape(scientific_name: str) -> str:
    """ "Turdus merula" -> "turdus-merula" (the file-key shape), name as given."""
    return scientific_name.strip().lower().replace(" ", "-")


def _aliases() -> dict[str, str]:
    """The vendored legacy -> current map, read once. Valued with the name as
    written, since `canonical` hands it to the dictionary and to a label."""
    try:
        loaded = json.loads(ALIASES.read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(loaded, dict):
        return {}
    aliases: dict[str, str] = {}
    for legacy, current in loaded.items():
        if not isinstance(legacy, str) or not isinstance(current, str):
            continue
        if _shape(legacy) != _shape(current):
            aliases[_shape(legacy)] = current.strip()
    return aliases


_CURRENT_NAME = _aliases()
_CURRENT_KEY = {legacy: _shape(name) for legacy, name in _CURRENT_NAME.items()}
# A current name can have more than one legacy spelling.
_LEGACY_KEYS = {
    current: tuple(legacy for legacy, key in _CURRENT_KEY.items() if key == current)
    for current in set(_CURRENT_KEY.values())
}


def normalize(scientific_name: str) -> str:
    """ "Turdus merula" -> "turdus-merula" (the file-key shape), under the name
    the detector reports today. Artwork keys, body mass and the species on the
    page all compare through here, so folding a reclassified bird's two names to
    one key is what makes them one bird everywhere above."""
    key = _shape(scientific_name)
    return _CURRENT_KEY.get(key, key)


def canonical(scientific_name: str) -> str:
    """The current name for a species, keeping the "Genus species" shape."""
    return _CURRENT_NAME.get(_shape(scientific_name), scientific_name.strip())


def artwork_keys(scientific_name: str) -> tuple[str, ...]:
    """Filename keys to look for a species' artwork under: the current name, then
    each older one, the label BirdNET still uses among them.

    Shipped plates only ever use the first - `tests/test_artwork_names.py`
    rejects the rest, so the two namesets cannot drift apart again. The label's
    spelling is read for the sake of a style curated by hand, which no test of
    ours ever sees: someone who filed a jackdaw as "corvus-monedula.png" should
    not have it silently vanish from the glass on an update.
    """
    key = normalize(scientific_name)
    return (key, *_LEGACY_KEYS.get(key, ()))


_NUMBERED = re.compile(r"-\d+$")
# Seconds. A folder changed more recently can change again inside its timestamp's grain
# (4 ms on the Pi's ext4, 2 s on FAT), so its listing is not kept yet.
_SETTLED = 3
_listings: dict[Path, tuple[int, dict[str, Path], set[str]]] = {}


def _listing(folder: Path) -> tuple[dict[str, Path], set[str]]:
    """A folder's artwork keyed on stem, and the species keys those stems make.
    One entry per stem: a folder holding both formats for a bird would otherwise
    draw it twice and hold it as two variants.

    Kept until the folder's mtime moves, which adding, removing or renaming a
    file does: the loop and every open kiosk ask several times every 5 seconds,
    and a shipped style is 1,400 files. Callers share both, so must not change them."""
    try:
        stat = folder.stat()
    except OSError:
        return {}, set()
    cached = _listings.get(folder)
    if cached is not None and cached[0] == stat.st_mtime_ns:
        return cached[1], cached[2]
    found: dict[str, Path] = {}
    for suffix in reversed(SUFFIXES):  # preferred last: it overwrites the rest
        for path in folder.glob(f"*{suffix}"):
            found[path.stem] = path
    keys = {normalize(_NUMBERED.sub("", stem)) for stem in found}
    if time.time() - stat.st_mtime > _SETTLED:
        _listings[folder] = (stat.st_mtime_ns, found, keys)
    return found, keys


def _artwork(folder: Path, stem: str) -> Path | None:
    """The one file a stem resolves to, in SUFFIXES order."""
    return next((path for s in SUFFIXES if (path := folder / f"{stem}{s}").exists()), None)


def artwork_in(folder: Path) -> list[Path]:
    """Every drawable file in a folder, one per stem, sorted. The curation tools
    list a style through this so they cannot disagree with the frame."""
    return sorted(_listing(folder)[0].values())


def available_styles(images_dir: Path) -> list[str]:
    """Style folders under `images_dir` that actually hold artwork, sorted.

    A folder with no birds in it is not a style you can pick: an empty `custom/`
    waiting to be filled would otherwise sit in the admin radio and blank the
    frame when selected. Perches alone do not count - there would be no birds.
    """
    try:
        return sorted(d.name for d in images_dir.iterdir() if d.is_dir() and _listing(d / BIRDS)[0])
    except OSError:
        return []


def borders_dir(images_dir: Path) -> Path:
    return images_dir.parent / BORDERS


def available_borders(images_dir: Path) -> list[str]:
    """The borders that can be drawn round the page, by folder name, sorted."""
    try:
        folders = sorted(d for d in borders_dir(images_dir).iterdir() if d.is_dir())
    except OSError:
        return []
    return [d.name for d in folders if (d / BORDER_SPEC).exists()]


def resolve(requested: str, images_dir: Path) -> str:
    """The style folder to draw from: the requested one if it still exists, else
    the first available (a mis-click or a renamed folder must never blank the
    frame), or "" when there is no artwork at all."""
    available = available_styles(images_dir)
    if requested in available:
        return requested
    return available[0] if available else ""


def variants_for(scientific_name: str, images_dir: Path, style: str) -> list[Path]:
    """Every image the style keeps for a name: "<key>" plus its "<key>-N", under
    each of `artwork_keys` in turn. Shipped artwork answers to the first; the
    rest only ever find a hand-curated file (see `artwork_keys`), and finding
    one must not hide the plates filed under the current name.

    Numbered-only matching keeps a species key (e.g. tetrao-urogallus) from
    picking up a hybrid file (tetrao-urogallus-x-lagopus-lagopus.webp).
    """
    if not style:
        return []
    folder = images_dir / style / BIRDS
    variants: list[Path] = []
    for key in artwork_keys(scientific_name):
        numbered = re.compile(rf"{re.escape(key)}-(\d+)")
        base = [path] if (path := _artwork(folder, key)) else []
        rest = [
            (m, p) for stem, p in _listing(folder)[0].items() if (m := numbered.fullmatch(stem))
        ]
        variants += base + [p for _m, p in sorted(rest, key=lambda mp: int(mp[0].group(1)))]
    return variants


def drawable_keys(images_dir: Path, style: str) -> set[str]:
    """Every species key the style can draw, from one directory listing.

    The plate modes ask this of the whole life list on every poll, and
    variants_for costs a file lookup and a search of the listing per species - a
    hundred of them several times a minute is real work on an SD card.
    """
    return _listing(images_dir / style / BIRDS)[1] if style else set()


def image_for(scientific_name: str, images_dir: Path, style: str, day: int) -> Path | None:
    """The artwork this species is wearing on `day`, or None if it has none.

    A hash of the name and the date, so the panel and the kiosk agree, a
    restart changes nothing, and a bird in the window all week still varies.
    Hashed together rather than stepped by the day, which would pair two birds'
    variants the same way forever. blake2b, as hash() is salted per process.
    """
    variants = variants_for(scientific_name, images_dir, style)
    if not variants:
        return None
    seed = hashlib.blake2b(f"{scientific_name}/{day}".encode(), digest_size=4).digest()
    return variants[int.from_bytes(seed) % len(variants)]


def perches_for(images_dir: Path, style: str, regions: Collection[str] = ()) -> list[Path]:
    """The style's bare branches, drawn when nothing has been heard. Style-scoped
    like the birds: a perch is drawn in the same hand as the birds it stands in
    for, so a style without any draws none rather than borrowing another's.

    Regions keep the perches native to them. None, or ones with no perch in
    this style, draw them all rather than nothing."""
    perches = artwork_in(images_dir / style / PERCHES) if style else []
    native = [p for p in perches if region_of(p) in regions]
    return native or perches


def perch_regions(images_dir: Path, style: str) -> list[tuple[str, str, int]]:
    """The regions with at least one perch in the style: label and perch count."""
    tagged = Counter(region_of(p) for p in perches_for(images_dir, style))
    return [(r, label, tagged[r]) for r, label in PERCH_REGIONS.items() if r in tagged]


_manifests: dict[Path, tuple[float, dict[str, dict[str, str]]]] = {}


@dataclass(frozen=True)
class Rendering:
    paper_halo: bool = True
    padding: int = 0


def rendering_for(path: Path) -> Rendering:
    """Style hints for a plate in birds/ or perches/. Hand-filled folders need no file."""
    return style_rendering(path.parent.parent)


def style_rendering(folder: Path) -> Rendering:
    """Read optional style settings for the page key and the renderer."""
    descriptor = folder / "artwork.json"
    try:
        return _rendering(descriptor, descriptor.stat().st_mtime_ns)
    except FileNotFoundError:
        return Rendering()
    except OSError as error:
        logging.getLogger(__name__).warning("Cannot read %s: %s", descriptor, error)
        return Rendering()


@lru_cache(maxsize=16)
def _rendering(descriptor: Path, mtime: int) -> Rendering:
    try:
        data = json.loads(descriptor.read_text(encoding="utf-8"))
    except ValueError as error:
        logging.getLogger(__name__).warning("Invalid %s: %s", descriptor, error)
        return Rendering()
    if not isinstance(data, dict):
        return Rendering()
    version = data.get("schema_version", 1)
    if type(version) is not int or version != 1:
        return Rendering()
    hints = data.get("rendering")
    if not isinstance(hints, dict):
        return Rendering()
    # Bound the growth of each packing mask even for an untrusted style.
    padding = hints.get("padding", 0)
    if type(padding) is not int or not 0 <= padding <= 60:
        padding = 0
    return Rendering(paper_halo=hints.get("paper_halo") is not False, padding=padding)


def manifest(folder: Path) -> dict[str, dict[str, str]]:
    """A style's or the borders' provenance record, or {} if it keeps none.

    Cached on the file's mtime: the admin page asks for one line of it per
    subject, and re-reading the whole record that often is pointless work.
    """
    path = folder / MANIFEST
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return {}
    cached = _manifests.get(path)
    if cached is not None and cached[0] == mtime:
        return cached[1]
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(loaded, dict):
        return {}
    record = {
        str(key): {str(field): str(text) for field, text in value.items() if text is not None}
        for key, value in loaded.items()
        if isinstance(value, dict)
    }
    _manifests[path] = (mtime, record)
    return record


def record_of(path: Path) -> dict[str, str]:
    """An image's manifest entry, from the nearest record at or above it.

    A style keeps one manifest, so a file in a subfolder - a perch - is keyed by
    its path relative to the folder the manifest sits in ("perches/oak.webp").
    """
    for folder in (path.parent, path.parent.parent):
        listed = manifest(folder)
        if listed:
            return listed.get(path.relative_to(folder).as_posix(), {})
    return {}


def source_of(path: Path) -> str:
    """The work an image was cut from ("Gould"), or "" if it is unlisted. Shown as it
    is written, and the name ATTRIBUTION.md starts its entry with."""
    return record_of(path).get("source", "")


def origin_of(path: Path) -> str:
    """Where the plate an image was cut from can be seen - a citation URL, or ""
    when the manifest has none. Not every plate has one: a scan with no page to
    point at, or a file added by hand, keeps its work without a link."""
    return record_of(path).get("url", "")


def region_of(path: Path) -> str:
    """The region a perch is native to, or "" when it names none."""
    return record_of(path).get("region", "")


@dataclass(frozen=True)
class StyleSpec:
    """What a style's style.json says of its artwork. With no file it is a style of scans."""

    # False for clean cut-outs: no ring of scan paper round the bird.
    paper_halo: bool = True


_specs: dict[Path, tuple[float, StyleSpec]] = {}


def style_spec(folder: Path) -> StyleSpec:
    """A style folder's spec, or a style of scans if it keeps none.

    Cached on the file's mtime like `manifest`, since `state_key` asks on every poll.
    A file that cannot be read, or is not a JSON object, is not cached: it may be
    half written. An unknown key is ignored.
    """
    path = folder / STYLE_SPEC
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return StyleSpec()
    cached = _specs.get(path)
    if cached is not None and cached[0] == mtime:
        return cached[1]
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return StyleSpec()
    if not isinstance(loaded, dict):
        return StyleSpec()
    # Only a literal false opts out: 0, "false" or null keep the halo.
    spec = StyleSpec(paper_halo=loaded.get("paper_halo") is not False)
    _specs[path] = (mtime, spec)
    return spec


def spec_of(path: Path) -> StyleSpec:
    """The spec of the style a plate in birds/ or perches/ belongs to."""
    return style_spec(path.parent.parent)
