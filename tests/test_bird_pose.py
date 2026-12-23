"""Guards on how a pose gets into a style's manifest.

A pose is one of four words and every one of them looks valid, so nothing
downstream can tell a wrong one from a right one. The two ways to get one wrong
without anybody choosing it are a tool that fills one in and a save that takes
something else in the entry with it.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import add_bird
import bird_pose

LISTED = {
    "birds/crow.webp": {"source": "gould", "url": "https://example.org/crow"},
    "birds/duck.webp": {"source": "audubon", "pose": "water"},
    "birds/wren.webp": {"source": "audubon", "pose": "swiming"},
}


def _style(tmp_path: Path) -> Path:
    style = tmp_path / "scratch"
    (style / bird_pose.BIRDS).mkdir(parents=True)
    for key in LISTED:
        Image.new("RGBA", (4, 4)).save(style / key)
    (style / bird_pose.MANIFEST).write_text(json.dumps(LISTED, indent=2, sort_keys=True) + "\n")
    return style


def _manifest(style: Path) -> dict[str, dict[str, str]]:
    return json.loads((style / bird_pose.MANIFEST).read_text())


def test_saving_a_pose_keeps_the_rest_of_the_entry(tmp_path: Path) -> None:
    style = _style(tmp_path)
    bird_pose.save_pose(style, "crow.webp", "ground")
    assert _manifest(style) == {
        **LISTED,
        "birds/crow.webp": {**LISTED["birds/crow.webp"], "pose": "ground"},
    }


def test_saving_no_pose_puts_the_manifest_back_byte_for_byte(tmp_path: Path) -> None:
    style = _style(tmp_path)
    before = (style / bird_pose.MANIFEST).read_bytes()
    bird_pose.save_pose(style, "crow.webp", "flight")
    bird_pose.save_pose(style, "crow.webp", "")
    assert (style / bird_pose.MANIFEST).read_bytes() == before


@pytest.mark.usefixtures("windows_encoding")
def test_saving_a_pose_keeps_accented_sources_readable(tmp_path: Path) -> None:
    path = tmp_path / bird_pose.MANIFEST
    path.write_text('{"birds/crow.webp": {"source": "Grönvold"}}\n', encoding="utf-8")
    bird_pose.save_pose(tmp_path, "crow.webp", "ground")
    assert '"Grönvold"' in path.read_text(encoding="utf-8")


def test_missing_queues_the_plates_with_no_pose_and_the_misspelt_ones(tmp_path: Path) -> None:
    style = _style(tmp_path)
    queued = bird_pose.queue(style, [], None, missing=True)
    assert [path.name for path in queued] == ["wren.webp", "crow.webp"]


def test_the_whole_style_is_queued_artist_by_artist(tmp_path: Path) -> None:
    style = _style(tmp_path)
    queued = bird_pose.queue(style, [], None, missing=False)
    assert [path.name for path in queued] == ["duck.webp", "wren.webp", "crow.webp"]


def test_an_add_with_nobody_to_ask_stops_before_it_guesses_a_pose(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cut = tmp_path / "cut.png"
    Image.new("RGBA", (4, 4), (0, 0, 0, 255)).save(cut)
    monkeypatch.setattr(sys, "argv", ["add_bird", str(cut), "--key", "x", "--source", "gould"])
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    monkeypatch.setattr(add_bird, "write_plate", lambda *_: pytest.fail("the plate was written"))
    with pytest.raises(SystemExit, match="--pose"):
        add_bird.main()
