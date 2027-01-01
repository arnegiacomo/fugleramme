"""What this repo asks of its own artwork, on top of the format.

`tools/verify_style.py` holds every style to the format, a pack's too, and the shipped
ones to its warnings. The rest here is for shipped artwork alone: a bird goes by its
current name and has a body mass, a pose and a source that ATTRIBUTION.md describes, a
perch has a region, plates have a size, and the .json files are written one way. The
style spec checks hold each shipped style.json to every key the frame reads, and
classic's to the values it drew with before it had one.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from dataclasses import fields
from pathlib import Path

from PIL import Image

from fugleramme import taxa
from fugleramme.config import REPO_HTTPS_URL
from fugleramme.names import (
    BIRDS,
    MANIFEST,
    PERCHES,
    STYLE_SPEC,
    SUFFIXES,
    StyleSpec,
    available_styles,
    normalize,
    style_spec,
)
from fugleramme.render.sizes import GEOMETRY, SIZES

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import verify_style

REPO = Path(__file__).resolve().parents[1]
IMAGES = REPO / "assets" / "artwork"
ATTRIBUTION = "ATTRIBUTION.md"

# No model has a label for the Great Auk, which is extinct. It is kept for the artwork.
UNHEARD = "birds/pinguinus-impennis.webp: No detector knows this name"


def _base(stem: str) -> str:
    """Drop a trailing -N variant suffix."""
    return re.sub(r"-\d+$", "", stem)


def _artwork(folder: Path) -> list[Path]:
    """Every image under `folder` the frame would draw. Off names.SUFFIXES, so a
    format the frame learns to read is one these guards cover too."""
    return sorted(path for suffix in SUFFIXES for path in folder.rglob(f"*{suffix}"))


def _plates() -> list[tuple[Path, str]]:
    """Every shipped bird plate with its species key, bare branches aside."""
    return [
        (plate, _base(plate.stem))
        for plate in _artwork(IMAGES)
        if plate.parent.name != PERCHES  # perches are named for the plant
    ]


def test_every_shipped_style_passes_the_strict_check():
    styles = available_styles(IMAGES, IMAGES)
    assert "classic" in styles
    for name, folder in styles.items():
        # The check accepts a style without them, and images it keeps elsewhere.
        assert (folder / MANIFEST).exists() and (folder / GEOMETRY).exists(), name
        assert _artwork(folder) == _artwork(folder / BIRDS) + _artwork(folder / PERCHES), name
        report = verify_style.check(folder)
        found = [f"{where}: {message}" for where, message in report.fails + report.warns]
        wrong = [line for line in found if not line.startswith(UNHEARD)]
        assert not wrong, "\n".join(wrong)


def test_every_bird_goes_by_its_current_name():
    """The frame reads an older name too, for a style made by hand. A shipped plate under
    one would let the two namesets drift apart again."""
    old = [plate.name for plate, stem in _plates() if normalize(stem) != stem]
    assert not old, "rename to the species' current name:\n" + "\n".join(old)


def test_the_artwork_json_is_written_the_way_the_tools_write_it():
    """A hand edit or a tool that sorts or escapes differently rewrites every other
    plate's lines, which hides the change and conflicts with every other artwork PR."""
    reformatted = []
    for path in sorted(IMAGES.glob(f"*/{MANIFEST}")) + sorted(IMAGES.glob(f"*/{GEOMETRY}")):
        text = path.read_text(encoding="utf-8")
        indent = 2 if path.name == MANIFEST else 1
        kept = json.dumps(json.loads(text), indent=indent, sort_keys=True, ensure_ascii=False)
        if text != kept + "\n":
            reformatted.append(str(path.relative_to(REPO)))
    assert not reformatted, (
        "sort the keys, indent manifest.json by 2 and geometry.json by 1, write letters like\n"
        "ö as they are, and end with one newline:\n" + "\n".join(reformatted)
    )


def test_every_detectable_plate_has_a_body_mass():
    """A plate the detector can put on the page must have a size to draw it at.

    `sizes.mass_of` falls back to the dataset median rather than raising, so a
    missing row costs no crash and no blank frame - the bird is simply drawn at
    35g whatever it really weighs, which for a large one is half the size it
    should be. Membership of the label set is the test: a hybrid or a species
    no model has a label for can never be detected, so its fallback is unreachable.
    """
    with SIZES.open() as handle:
        masses = {normalize(row["scientific_name"]) for row in csv.DictReader(handle)}
    labels = taxa.labels()
    missing = sorted({stem for _plate, stem in _plates() if stem in labels} - masses)
    assert not missing, f"shipped plates with no body mass in {SIZES.name}:\n" + "\n".join(missing)


def test_every_species_has_one_body_mass():
    """`sizes` keeps the last row it reads for a key, so two rows that fold to one
    species would make its size depend on the file's order."""
    with SIZES.open() as handle:
        keys = [normalize(row["scientific_name"]) for row in csv.DictReader(handle)]
    assert len(keys) == len(set(keys))


def test_every_shipped_style_spec_names_every_key():
    """Each key the frame reads is on show in a shipped folder, so a key the frame
    learns has to be written here too."""
    known = {field.name for field in fields(StyleSpec)}
    for style in sorted(path for path in IMAGES.iterdir() if _artwork(path)):
        assert set(json.loads((style / STYLE_SPEC).read_text())) == known, style.name


def test_classic_keeps_the_values_it_drew_with_before_it_had_a_style_spec():
    """An updated frame reads these where the frame once had them built in, so a value
    that differs repaints every panel and changes how classic draws."""
    assert style_spec(IMAGES / "classic") == StyleSpec(
        paper_halo=True,
        spacing=-2,
        terms="CC BY-SA 4.0",
        url=f"{REPO_HTTPS_URL.removesuffix('.git')}/blob/main/assets/artwork/classic/ATTRIBUTION.md",
    )


def test_every_shipped_bird_has_a_pose_and_every_perch_a_region():
    """A pose is chosen by somebody looking at the plate, so nothing can fill a missing
    one in. An untagged perch drops out of every region quietly."""
    missing = []
    for style in available_styles(IMAGES, IMAGES).values():
        listed = json.loads((style / MANIFEST).read_text())
        for folder, field in ((BIRDS, "pose"), (PERCHES, "region")):
            keys = [plate.relative_to(style).as_posix() for plate in _artwork(style / folder)]
            missing += [f"{style.name}/{k}: {field}" for k in keys if not listed[k].get(field)]
    assert not missing, (
        "set a pose with `uv run python tools/bird_pose.py --missing`, and a perch's region "
        "in manifest.json:\n" + "\n".join(missing)
    )


def test_every_manifest_source_is_named_in_attribution():
    """A source has to resolve to terms someone wrote down.

    The info panel shows the manifest's source as it is written, so one with no
    ATTRIBUTION.md entry ships artwork whose licence is recorded nowhere. An entry
    starts with its source in bold, spelled the same (``**Gould** - ``).
    """
    orphans = []
    for style in sorted(path for path in IMAGES.iterdir() if path.is_dir()):
        path = style / MANIFEST
        if not path.exists():
            continue
        credits = style / ATTRIBUTION
        text = credits.read_text() if credits.exists() else ""
        named = set(re.findall(r"^\*\*(.+?)\*\* - ", text, re.MULTILINE))
        for entry in json.loads(path.read_text()).values():
            source = entry.get("source") if isinstance(entry, dict) else None
            if isinstance(source, str) and source.strip() and source not in named:
                orphans.append(f"{style.name}: {source}")
    assert not orphans, "manifest sources with no ATTRIBUTION.md entry naming them:\n" + "\n".join(
        sorted(set(orphans))
    )


# Long side of a shipped plate, in px.
MIN_SIDE, MAX_SIDE = 600, 1200

# Current exceptions (plates didn't have higher scans) - consider finding alternatives
SMALL = {
    "classic/birds/periparus-ater-2.webp",
    "classic/birds/poecile-atricapillus.webp",
    "classic/birds/poecile-atricapillus-2.webp",
}


def test_every_bird_is_cut_large_enough(library):
    """The plate modes draw one bird large, so a small cut shows there as a soft,
    upscaled bird. The fix is a larger scan of the same plate, not a resize."""
    small = [
        f"{key}: {max(plate.size)} px"
        for path, plate in library.items()
        if path.parent.name == BIRDS
        and max(plate.size) < MIN_SIDE
        and (key := path.relative_to(IMAGES).as_posix()) not in SMALL
    ]
    assert not small, f"birds under {MIN_SIDE} px on their long side:\n" + "\n".join(small)


def test_no_plate_is_larger_than_the_tools_write_it():
    """A plate copied in past `add_bird` keeps its full size, which every frame then
    downloads and decodes."""
    large = [
        f"{path.relative_to(IMAGES)}: {size} px"
        for path in _artwork(IMAGES)
        if (size := max(Image.open(path).size)) > MAX_SIDE
    ]
    assert not large, f"plates over {MAX_SIDE} px on their long side:\n" + "\n".join(large)
