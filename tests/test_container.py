"""What the container image ships, read back out of the Dockerfile, and what its page lists.

Nothing else checks the per-letter COPY ranges: a plate outside them is missing
from the image and from nowhere else, and the frame would simply draw fewer
birds. So these hold the globs to the artwork on disk.
"""

from __future__ import annotations

import fnmatch
import re
import string
from dataclasses import fields
from pathlib import Path

import pytest

from fugleramme.names import SUFFIXES
from fugleramme.settings import ENV_PREFIX, Settings

REPO = Path(__file__).resolve().parents[1]
DOCKERFILE = REPO / "Dockerfile"
BIRDS = "assets/artwork/classic/birds/"
EXAMPLE = REPO / "examples" / "docker-compose.yml"
DETECTOR = REPO / "detector" / "docker-compose.yml"


def _pinned(compose: Path) -> str:
    """The BirdNET-Go image the compose file names, tag included."""
    return re.search(r"image:\s*(ghcr\.io/tphakala/birdnet-go:\S+)", compose.read_text()).group(1)


def test_the_example_pins_the_detector_the_pi_ships():
    """The pin only moves after it is tested on the Pi, and two compose files
    name it. One drifting behind hands a new reader a version nobody runs."""
    assert _pinned(EXAMPLE) == _pinned(DETECTOR)


def _sources() -> list[str]:
    """Every context path the image copies in. The last token of a COPY is its
    destination, and a `--from` stage copies out of the build, not the repo."""
    sources = []
    for line in DOCKERFILE.read_text().splitlines():
        if not line.startswith("COPY ") or "--from=" in line:
            continue
        tokens = [t for t in line.split()[1:] if not t.startswith("--")]
        sources += tokens[:-1]
    return sources


def _matched(pattern: str) -> list[Path]:
    """The files a COPY source pulls in, a directory's whole tree included."""
    files = []
    for path in REPO.glob(pattern):
        files += [p for p in path.rglob("*") if p.is_file()] if path.is_dir() else [path]
    return files


def _plates() -> list[Path]:
    """Every image the frame would draw, birds, perches and borders. Off names.SUFFIXES like
    the rest of the artwork guards, so a format the frame learns to read is one the image ships."""
    assets = REPO / "assets"
    return sorted(p for suffix in SUFFIXES for p in assets.rglob(f"*{suffix}"))


def _copied() -> set[Path]:
    """Every repo file some COPY line pulls into the image."""
    return {p for source in _sources() for p in _matched(source)}


def test_every_shipped_plate_lands_in_the_image():
    copied = _copied()
    missing = [p.relative_to(REPO) for p in _plates() if p not in copied]
    assert not missing, f"artwork no COPY line reaches: {missing}"


def test_every_file_classic_keeps_beside_its_plates_lands_in_the_image():
    """The files beside classic's plates are copied by name, so one added to the folder is
    missing from the image and from nowhere else. Hidden files are the machine's, not the
    style's."""
    copied = _copied()
    folder = REPO / "assets/artwork/classic"
    kept = [p for p in folder.iterdir() if p.is_file() and not p.name.startswith(".")]
    missing = [p.relative_to(REPO) for p in kept if p not in copied]
    assert not missing, f"files no COPY line reaches: {missing}"


def test_every_file_directly_under_assets_lands_in_the_image():
    """These are copied by name too. The v2.4 labels are only for the tools and tests, and
    a frame reads the list of styles from GitHub."""
    copied = _copied()
    kept = [p for p in (REPO / "assets").iterdir() if p.is_file() and not p.name.startswith(".")]
    missing = {p.name for p in kept if p not in copied} - {"birdnet_labels_v2.4.txt", "styles.json"}
    assert not missing, f"files no COPY line reaches: {missing}"


# Settings the container page leaves out: the frame makes the first itself, a container cannot
# use the next three, and the rest are set on the admin page, where they are seen together.
UNLISTED = {
    "session_secret",
    "auto_update",
    "wifi_setup",
    "hotspot_password",
    "web_lock",
    "margin_lock",
    "margin_top",
    "margin_right",
    "margin_bottom",
    "margin_left",
}


def test_the_container_page_lists_every_setting():
    page = (REPO / "docs" / "container.md").read_text(encoding="utf-8")
    listed = {name.lower() for name in re.findall(rf"^ +{ENV_PREFIX}(\w+):", page, re.MULTILINE)}
    assert listed == {field.name for field in fields(Settings)} - UNLISTED, (
        f"docs/container.md needs one {ENV_PREFIX}<NAME>: line per setting, or its name in UNLISTED"
    )


@pytest.mark.parametrize("letter", string.ascii_lowercase)
def test_the_letter_ranges_leave_no_gap(letter):
    """No plate starts with k, q, w or y today. A range that skipped them would
    only be noticed the day BirdNET reports one of those species."""
    globs = [source[len(BIRDS) :] for source in _sources() if source.startswith(BIRDS)]
    assert any(fnmatch.fnmatchcase(f"{letter}-species.webp", glob) for glob in globs)


@pytest.mark.parametrize("source", [s for s in _sources() if s.startswith(BIRDS)])
def test_every_range_still_holds_a_plate(source):
    """A COPY whose glob matches nothing fails the build, so an emptied range is
    a broken image rather than a smaller one."""
    assert _matched(source), f"{source} matches nothing"
