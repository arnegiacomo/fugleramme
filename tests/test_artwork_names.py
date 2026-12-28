"""Consistency guards for shipped artwork filenames and attribution.

The filename check replaces a hand-maintained mapping: every bird must use a
name on the bird label list or be an explicit exception. The manifest check ensures
every shipped bird and perch names the work it came from, and that the work it names
is one ATTRIBUTION.md actually describes - a source is only a name until
something maps it to terms and a licence. It also holds every bird to a pose and
every perch to a region. The bird box checks hold geometry.json
and the plates to each other, both ways: the boxes are hand-made data the collage
scales by, and a wrong one comes out as a bird drawn at the wrong size rather than
as an error. The style spec checks hold each shipped style.json to every key the
frame reads, and classic's to the values it drew with before it had one.
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import fields
from pathlib import Path

from PIL import Image

from fugleramme import taxa
from fugleramme.config import REPO_HTTPS_URL
from fugleramme.names import (
    BIRDS,
    MANIFEST,
    PERCH_REGIONS,
    PERCHES,
    POSES,
    STYLE_SPEC,
    SUFFIXES,
    StyleSpec,
    normalize,
    style_spec,
)
from fugleramme.render.sizes import GEOMETRY, SIZES

REPO = Path(__file__).resolve().parents[1]
IMAGES = REPO / "assets" / "artwork"
ATTRIBUTION = "ATTRIBUTION.md"

# No model has a label for this bird - the artwork is kept but can never be
# triggered, so it is exempt from the label check.
EXCEPTIONS = {
    "pinguinus-impennis",  # Great Auk (extinct)
}


def _labels() -> set[str]:
    """Every name `taxa` lets through as a filename key, under the species'
    current name.

    v2.4's label set is frozen at its training taxonomy, so 236 of its 6522
    labels now name a species the detector reports under a newer name.
    `normalize` folds both spellings to the current one, which is what every
    other table in the frame is keyed on - so that is the one spelling a
    shipped plate may use. `variants_for` still reads the label's spelling for
    the sake of a user's own style folder, which no test ever sees; accepting
    it here too would leave the convention unenforced and shipped assets free
    to drift back into two namesets.
    """
    return set(taxa.labels())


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


def _bird_boxes() -> list[tuple[Path, str, dict]]:
    """Every bird box a shipped style keeps, with its style and the key it is
    filed under. A style with no geometry.json simply contributes none - boxes
    are optional, and `span_ratio` answers a plate without one at 1.0."""
    boxes = []
    for style in sorted(path for path in IMAGES.iterdir() if path.is_dir()):
        path = style / GEOMETRY
        if not path.exists():
            continue
        for key, box in json.loads(path.read_text()).items():
            boxes.append((style, key, box))
    return boxes


def test_every_artwork_name_is_a_birdnet_label_or_exception():
    labels = _labels()
    unknown = []
    for plate, stem in _plates():
        if "-x-" in stem:  # hybrids: BirdNET never emits these
            continue
        if stem in labels or stem in EXCEPTIONS:
            continue
        unknown.append(plate.name)
    assert not unknown, (
        "artwork filenames not naming a BirdNET species under its current name,\n"
        "and not listed as an exception (a superseded spelling belongs in the\n"
        "rename, not here):\n" + "\n".join(unknown)
    )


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
    labels = _labels()
    missing = sorted({stem for _plate, stem in _plates() if stem in labels} - masses)
    assert not missing, f"shipped plates with no body mass in {SIZES.name}:\n" + "\n".join(missing)


def test_every_species_has_one_body_mass():
    """`sizes` keeps the last row it reads for a key, so two rows that fold to one
    species would make its size depend on the file's order."""
    with SIZES.open() as handle:
        keys = [normalize(row["scientific_name"]) for row in csv.DictReader(handle)]
    assert len(keys) == len(set(keys))


def test_every_bird_box_names_a_plate_that_exists():
    """A box is keyed by path, and paths move.

    `add_bird` hands out the first free number, so a key left behind by a deleted
    or renamed plate can meet another plate under the same name. The next
    test holds the reverse.
    """
    dead = [
        f"{style.name}/{key}" for style, key, _box in _bird_boxes() if not (style / key).exists()
    ]
    assert not dead, "bird boxes keyed to artwork that is not there:\n" + "\n".join(dead)


def test_every_shipped_bird_has_a_box():
    """A plate with no box draws as its whole picture.

    That is right for a bird cut tight and wrong for the third of them carrying
    a second bird or a wash of ground, and the two are indistinguishable once
    drawn - a ratio of 1.0 looks the same whether someone judged it or nobody
    looked. Perches are not in this; nothing sizes them by mass.
    """
    missing = []
    for style in sorted(path for path in IMAGES.iterdir() if path.is_dir()):
        path = style / GEOMETRY
        listed = json.loads(path.read_text()) if path.exists() else {}
        for plate in _artwork(style / BIRDS):
            key = plate.relative_to(style).as_posix()
            if key not in listed:
                missing.append(f"{style.name}/{key}")
    assert not missing, "shipped birds with no box in geometry.json:\n" + "\n".join(missing)


def test_every_bird_box_is_well_formed():
    """Four coordinates in 0..1, left of right and above bottom.

    `sizes._box` drops an entry it cannot read, so a bad box never reaches the
    render - the plate just falls back to a ratio of 1.0. That makes
    it silent, which is why it is caught here instead: a box nobody can see being
    ignored is a bird quietly drawn at the wrong size for as long as it takes to
    notice.
    """
    malformed = []
    for style, key, entry in _bird_boxes():
        box = entry.get("box") if isinstance(entry, dict) else None
        cut = entry.get("cut") if isinstance(entry, dict) else None
        if not isinstance(box, list) or len(box) != 4 or not isinstance(cut, list) or len(cut) != 2:
            malformed.append(f"{style.name}/{key}: {entry}")
            continue
        if not all(isinstance(value, (int, float)) for value in [*box, *cut]):
            malformed.append(f"{style.name}/{key}: {entry}")
            continue
        x0, y0, x1, y1 = box
        if not all(0.0 <= value <= 1.0 for value in box) or x0 >= x1 or y0 >= y1:
            malformed.append(f"{style.name}/{key}: {entry}")
    assert not malformed, (
        "bird boxes that are not four ordered coordinates plus a cut:\n" + "\n".join(malformed)
    )


def test_every_bird_box_was_drawn_on_the_plate_it_is_filed_under(library):
    """The recorded cut is the size of the plate as it is now.

    `sizes.span_ratio` ignores a box whose cut has moved, which keeps a stale box
    from mis-scaling a bird and also keeps it from ever being noticed: the plate
    draws at 1.0, smaller than it was boxed to, and nothing says so. `forget_box`
    covers a plate re-added through `add_bird`; this covers every other route -
    a plate retouched by hand, a bulk re-cut, a box merged in beside a newer file.
    A missing plate or a malformed entry is for the tests above to report.
    """
    stale = []
    for style, key, entry in _bird_boxes():
        cut = entry.get("cut") if isinstance(entry, dict) else None
        plate = library.get(style / key)
        if plate is None or not isinstance(cut, list) or len(cut) != 2:
            continue
        if tuple(cut) != plate.size:
            stale.append(f"{style.name}/{key}: boxed at {tuple(cut)}, plate is {plate.size}")
    assert not stale, "bird boxes drawn on a crop that has since moved:\n" + "\n".join(stale)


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


def test_every_artwork_image_has_attribution():
    missing = []
    for style in sorted(path for path in IMAGES.iterdir() if path.is_dir()):
        path = style / MANIFEST
        listed = json.loads(path.read_text()) if path.exists() else {}
        for plate in _artwork(style):
            key = plate.relative_to(style).as_posix()
            entry = listed.get(key)
            source = entry.get("source") if isinstance(entry, dict) else None
            if not isinstance(source, str) or not source.strip():
                missing.append(f"{style.name}/{key}")
    assert not missing, "artwork images without attribution:\n" + "\n".join(missing)


def test_every_shipped_perch_names_a_known_region():
    """An untagged perch, or a misspelt region, drops out of every region quietly."""
    wrong = []
    for style in sorted(path for path in IMAGES.iterdir() if path.is_dir()):
        path = style / MANIFEST
        listed = json.loads(path.read_text()) if path.exists() else {}
        for plate in _artwork(style):
            key = plate.relative_to(style).as_posix()
            if not key.startswith(f"{PERCHES}/"):
                continue
            region = listed.get(key, {}).get("region", "")
            if region not in PERCH_REGIONS:
                wrong.append(f"{style.name}/{key}: {region!r}")
    assert not wrong, "perches without a known region:\n" + "\n".join(wrong)


def test_every_shipped_bird_names_a_known_pose():
    """A pose is chosen by somebody looking at the plate, so nothing can fill a
    missing one in - and a misspelt one would read as none to whatever places by it."""
    wrong = []
    for style in sorted(path for path in IMAGES.iterdir() if path.is_dir()):
        path = style / MANIFEST
        listed = json.loads(path.read_text()) if path.exists() else {}
        for plate in _artwork(style):
            key = plate.relative_to(style).as_posix()
            if not key.startswith(f"{BIRDS}/"):
                continue
            pose = listed.get(key, {}).get("pose", "")
            if pose not in POSES:
                wrong.append(f"{style.name}/{key}: {pose!r}")
    assert not wrong, (
        "birds without a known pose - set them with "
        "`uv run python tools/bird_pose.py --missing`:\n" + "\n".join(wrong)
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
