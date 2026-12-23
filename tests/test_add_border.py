"""Guards on how a border gets into the borders' manifest."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import add_border

from fugleramme.names import MANIFEST


@pytest.mark.usefixtures("windows_encoding")
def test_adding_a_border_keeps_accented_sources_readable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    borders = tmp_path / "borders"
    borders.mkdir()
    manifest = borders / MANIFEST
    manifest.write_text('{"keep": {"source": "Grönvold"}}\n', encoding="utf-8")
    (borders / add_border.ATTRIBUTION).write_text("**Grönvold** - terms\n", encoding="utf-8")
    Image.new("RGB", (1000, 40), "tan").save(tmp_path / "wood.png")
    monkeypatch.setattr(add_border, "BORDERS", borders)
    options = [
        "--strip",
        "0",
        "0",
        "1000",
        "40",
        "--source",
        "Grönvold",
        "--url",
        "https://example.org/oak",
    ]
    argv = ["add_border.py", "wood", str(tmp_path / "wood.png"), "oak", *options]
    monkeypatch.setattr(sys, "argv", argv)
    add_border.main()
    assert manifest.read_text(encoding="utf-8").count('"Grönvold"') == 2
    assert "no entry" not in capsys.readouterr().out
