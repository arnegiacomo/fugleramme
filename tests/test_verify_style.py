"""What `tools/verify_style.py` says of a style folder, which is the format this repo
promises to artwork packs. Shipped styles are held to it in `test_artwork_names.py`."""

from __future__ import annotations

import json
import sys
from dataclasses import fields
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import verify_style

from fugleramme.names import StyleSpec

BIRD = "birds/turdus-merula.webp"
SECOND = "birds/turdus-merula-3.png"  # a gap in the numbers is fine
PERCH = "perches/oak.webp"

# Every key a pack may use. Packs outside this repo have them: add a new one here, but
# changing or removing one breaks those packs.
STYLE = {"paper_halo": False, "spacing": 14, "terms": "CC BY 4.0", "url": "https://example.org"}
CREDIT = {
    "source": "Kari Nordmann",
    "url": "https://example.org/blackbird",
    "licence": "CC BY 4.0",
    "licence_url": "https://creativecommons.org/licenses/by/4.0/",
    "medium": "a key of the pack's own",
}
MANIFEST = {
    BIRD: {**CREDIT, "pose": "branch"},
    SECOND: {**CREDIT, "pose": "flight"},
    PERCH: {**CREDIT, "region": "europe"},
}
BOX = {"box": [0.1, 0.1, 0.9, 0.9], "cut": [20, 10]}
GEOMETRY = {BIRD: BOX, SECOND: BOX}


def _draw(path: Path, alpha: int = 255, margin: int = 4) -> None:
    """A 20 x 10 bird with `margin` empty pixels round it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGBA", (20 + 2 * margin, 10 + 2 * margin))
    image.paste((90, 60, 30, alpha), (margin, margin, margin + 20, margin + 10))
    if margin:
        image.putpixel((margin + 1, margin + 1), (0, 0, 0, 0))
    image.save(path, lossless=True)


def _write(style: Path, name: str, content: object) -> None:
    (style / name).write_text(json.dumps(content), encoding="utf-8")


@pytest.fixture
def pack(tmp_path: Path) -> Path:
    """A style that uses everything the format has."""
    for image in (BIRD, SECOND, PERCH):
        _draw(tmp_path / image)
    _write(tmp_path, "style.json", STYLE)
    _write(tmp_path, "manifest.json", MANIFEST)
    _write(tmp_path, "geometry.json", GEOMETRY)
    return tmp_path


def _said(found: list[tuple[str, str]]) -> str:
    return "\n".join(f"{where}: {message}" for where, message in found)


def test_a_pack_that_uses_the_whole_format_passes(pack):
    report = verify_style.check(pack)
    assert (report.fails, report.warns) == ([], [])
    assert set(STYLE) == set(verify_style.STYLE_KEYS) == {field.name for field in fields(StyleSpec)}


def test_a_folder_with_only_images_passes(tmp_path):
    _draw(tmp_path / BIRD)
    _draw(tmp_path / "birds" / "corvus-monedula.png")  # an older name
    _draw(tmp_path / "birds" / "Parus major 2.webp")
    (tmp_path / "birds" / "._turdus-merula.webp").write_bytes(b"a Mac's hidden file")
    _draw(tmp_path / "birds" / "tetrao-urogallus-x-lagopus-lagopus.webp")
    (tmp_path / "birds" / "notes.txt").touch()
    report = verify_style.check(tmp_path)
    assert (report.fails, report.warns) == ([], [])


@pytest.mark.parametrize(
    ("name", "said"),
    [
        ("turdus-merla.webp", 'Did you mean "turdus-merula"?'),
        ("turdus_merula.webp", 'Did you mean "turdus-merula"?'),
        ("turdus-merula-male.webp", 'Did you mean "turdus-merula"?'),
        ("blackbird.webp", "scientific name"),
        ("parus-major.jpg", "Save it as WebP or PNG"),
        ("parus-major.PNG", "Save it as WebP or PNG"),
        ("europe/parus-major.webp", "a folder inside birds"),
    ],
)
def test_an_image_the_frame_never_draws_fails(pack, name, said):
    (pack / "birds" / "europe").mkdir()
    (pack / "birds" / name).write_bytes((pack / BIRD).read_bytes())
    assert said in _said(verify_style.check(pack).fails)


@pytest.mark.parametrize("name", ["pinguinus-impennis", "columba-oliviae", "parus-merula"])
def test_a_name_no_detector_knows_warns(tmp_path, name):
    """The second is a real bird, spelled much like Columba livia. The third is made up,
    and not close enough to Turdus merula."""
    _draw(tmp_path / "birds" / f"{name}.webp")
    report = verify_style.check(tmp_path)
    assert not report.fails
    assert "No detector knows this name" in _said(report.warns)


def test_images_that_cannot_be_drawn_fail(pack):
    (pack / BIRD).write_bytes(b"version https://git-lfs.github.com/spec/v1")
    _draw(pack / PERCH, alpha=0)
    said = _said(verify_style.check(pack).fails)
    assert f"{BIRD}: This image can't be opened" in said
    assert f"{PERCH}: This image is fully transparent" in said


def test_an_image_a_frame_does_not_install_fails(tmp_path):
    (tmp_path / "birds").mkdir()
    Image.new("RGBA", (2001, 1500), (1, 1, 1, 9)).save(tmp_path / BIRD)
    Image.new("RGBA", (20, 10), (1, 1, 1, 255)).save(tmp_path / "birds/parus-major.webp", "GIF")
    said = _said(verify_style.check(tmp_path).fails)
    assert said.count("A frame doesn't install this image") == 2


def test_an_image_that_may_be_a_mistake_warns(tmp_path):
    _draw(tmp_path / BIRD, margin=0)
    _draw(tmp_path / "birds" / "turdus-merula.png")
    report = verify_style.check(tmp_path)
    assert not report.fails
    assert f"{BIRD}: No transparent background" in _said(report.warns)
    assert "birds/turdus-merula.png: Not used" in _said(report.warns)


@pytest.mark.parametrize("name", ["style.json.txt", "Style.json"])
def test_a_misspelt_file_name_fails(pack, name):
    (pack / "style.json").rename(pack / name)
    assert f'{name}: The frame doesn\'t read this name. Did you mean "style.json"?' in _said(
        verify_style.check(pack).fails
    )


def test_the_wrong_folder_fails(pack):
    assert "No birds here" in _said(verify_style.check(pack / "perches").fails)


def test_a_misspelt_birds_folder_is_told_once(pack):
    for name in ("style.json", "manifest.json", "geometry.json"):
        (pack / name).unlink()
    (pack / "birds").rename(pack / "bird")
    [(where, message)] = verify_style.check(pack).fails
    assert (where, 'Did you mean "birds"?' in message) == ("bird", True)


@pytest.mark.parametrize("name", ["style.json", "manifest.json", "geometry.json"])
@pytest.mark.parametrize("text", ["{", "[]", "\ufeff{}"])
def test_a_json_file_the_frame_cannot_read_fails(pack, name, text):
    (pack / name).write_text(text, encoding="utf-8")
    assert f"{name}: The whole file is ignored" in _said(verify_style.check(pack).fails)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("paper_halo", "false"),
        ("paper_halo", 0),
        ("spacing", 14.0),
        ("spacing", 0.0),
        ("spacing", False),
        ("spacing", 61),
        ("terms", 5),
        ("terms", " "),
        ("url", "example.org"),
    ],
)
def test_a_style_value_the_frame_does_not_use_fails(pack, key, value):
    _write(pack, "style.json", {**STYLE, key: value})
    assert f'"{key}" has to be' in _said(verify_style.check(pack).fails)


def test_style_keys_the_frame_does_not_have(pack):
    _write(pack, "style.json", {"paper-halo": False, "rendering": 1, "spacing": None})
    report = verify_style.check(pack)
    assert 'Write "paper_halo"' in _said(report.fails)
    assert '"rendering" is ignored' in _said(report.warns)
    assert "spacing" not in _said(report.fails)


def test_a_negative_spacing_on_clean_cut_outs_warns(pack):
    _write(pack, "style.json", {**STYLE, "spacing": -2})
    assert "birds can cover each other" in _said(verify_style.check(pack).warns)


@pytest.mark.parametrize(
    ("field", "value", "said"),
    [
        ("licence", False, "text in quotes"),
        ("source", " ", "text in quotes"),
        ("url", "example.org", "https://"),
        ("licence_url", "javascript:alert(1)", "https://"),
        ("pose", "sitting", "one of: branch"),
        ("region", "Europe", "one of: europe"),
        ("license", "CC0", 'Write "licence"'),
    ],
)
def test_a_credit_the_frame_would_not_show_as_meant_fails(pack, field, value, said):
    entry = {"source": "Kari Nordmann", field: value}
    _write(pack, "manifest.json", {**MANIFEST, BIRD: entry})
    assert said in _said(verify_style.check(pack).fails)


def test_an_image_without_credit_warns(pack):
    _write(pack, "style.json", {"paper_halo": False})
    _write(pack, "manifest.json", {BIRD: {"author": "Kari"}, SECOND: CREDIT})
    report = verify_style.check(pack)
    assert not report.fails
    said = _said(report.warns)
    assert f'{BIRD} in manifest.json: No "source"' in said
    assert f'{BIRD} in manifest.json: No "licence"' in said
    assert f"{PERCH}: This image is not in manifest.json" in said
    assert f"{SECOND} in" not in said


def test_one_mistake_is_told_once(pack):
    """A misspelt licence is not also missing, and broken terms are not also absent."""
    _write(pack, "manifest.json", {**MANIFEST, BIRD: {"source": "Kari", "license": "CC0"}})
    (pack / "style.json").unlink()
    report = verify_style.check(pack)
    assert (len(report.fails), report.warns) == (1, [])
    _write(pack, "manifest.json", {**MANIFEST, BIRD: {"source": "Kari"}})
    _write(pack, "style.json", {"terms": ""})
    report = verify_style.check(pack)
    assert (len(report.fails), report.warns) == (1, [])


def test_an_entry_that_is_not_a_record_fails(pack):
    _write(pack, "manifest.json", {**MANIFEST, BIRD: "Gould"})
    assert f"{BIRD} in manifest.json: Write it like" in _said(verify_style.check(pack).fails)


def test_the_terms_of_the_style_are_a_licence_for_every_image(pack):
    _write(pack, "manifest.json", {key: {"source": "Kari Nordmann"} for key in MANIFEST})
    assert not verify_style.check(pack).warns


@pytest.mark.parametrize("name", ["manifest.json", "geometry.json"])
def test_an_entry_for_an_image_that_is_not_there_fails(pack, name):
    content = json.loads((pack / name).read_text(encoding="utf-8"))
    _write(pack, name, {**content, "turdus-merula.webp": content[BIRD]})
    assert f"turdus-merula.webp in {name}: The style has no such image" in _said(
        verify_style.check(pack).fails
    )


@pytest.mark.parametrize(
    "entry", [None, [0, 0, 1, 1], {**BOX, "box": [0.9, 0, 0.1, 1]}, {**BOX, "cut": [28, 18]}]
)
def test_a_box_the_frame_ignores_fails(pack, entry):
    _write(pack, "geometry.json", {**GEOMETRY, BIRD: entry})
    assert f"{BIRD} in geometry.json: The box is ignored" in _said(verify_style.check(pack).fails)


def test_a_bird_without_a_box_warns_once_others_have_one(pack):
    _write(pack, "geometry.json", {BIRD: BOX})
    report = verify_style.check(pack)
    assert not report.fails
    assert report.warns == [(SECOND, "This image is not in geometry.json.")]


@pytest.mark.parametrize(
    ("spacing", "options", "code", "said"),
    [
        (14, ["--strict"], 0, "Bird images: 2. Fails: 0. Warnings: 0."),
        (-2, [], 0, "Warning: "),
        (-2, ["--strict"], 1, "Warning: "),
        (61, [], 1, "Fail: "),
    ],
)
def test_the_exit_code_and_what_is_printed(pack, monkeypatch, capsys, spacing, options, code, said):
    _write(pack, "style.json", {**STYLE, "spacing": spacing})
    monkeypatch.setattr(sys, "argv", ["verify_style.py", str(pack), *options])
    with pytest.raises(SystemExit) as stopped:
        verify_style.main()
    assert stopped.value.code == code
    printed = capsys.readouterr().out
    assert printed.startswith(said)
    assert spacing == 14 or "\n  style.json\n" in printed
