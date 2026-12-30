"""`tools/hitboxes.py` listens in on the packer's private functions: this runs it, so a change
to any of them is seen here and not the next time someone needs the picture."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from fugleramme import cli
from fugleramme.config import DEFAULT_HOST, DEFAULT_PORT, Config
from fugleramme.render import collage

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import hitboxes

ARTWORK = Path(__file__).resolve().parents[1] / "assets" / "artwork"
PLAIN: dict[str, object] = {}
CORNERS = {"border": "holly-corners"}
KEYED = {"border": "holly-corners", "name_key": True}


@pytest.fixture(autouse=True)
def _only_these_settings(monkeypatch):
    """The preview asks for the panel itself, and a Pi under test has one. It also seeds its
    settings from this machine's environment, which must not pick the page."""
    monkeypatch.setattr(cli, "init_panel", lambda: None)
    for name in [name for name in os.environ if name.startswith("FUGLERAMME_")]:
        monkeypatch.delenv(name)


def _settings(tmp_path: Path, settings: dict[str, object]) -> Path:
    config = tmp_path / "settings.json"
    config.write_text(json.dumps(settings))
    return config


def _args(tmp_path: Path, url: str, settings: dict[str, object]) -> list[str]:
    return [
        str(tmp_path / "out.png"),
        "--images",
        str(ARTWORK),
        "--detector",
        url,
        "--config",
        str(_settings(tmp_path, settings)),
    ]


def _packed(
    tmp_path: Path, url: str, settings: dict[str, object]
) -> tuple[Image.Image, hitboxes.Pack | None]:
    config = Config(
        images_dir=ARTWORK,
        detector_url=url,
        output_path=tmp_path / "out.png",
        host=DEFAULT_HOST,
        port=DEFAULT_PORT,
        config_path=_settings(tmp_path, settings),
    )
    ctx, source = cli.preview_context(config)
    try:
        return hitboxes.render(ctx)
    finally:
        source.close()


def _red(pixels: np.ndarray) -> np.ndarray:
    return (pixels[..., 0] - pixels[..., 1:].max(axis=2)) > 40


def test_the_preview_draws_a_style_from_the_data_folder(tmp_path, detector):
    url, _httpd = detector(count=5, seed=0)
    birds = tmp_path / "artwork" / "photo" / "birds"  # beside the settings file
    birds.mkdir(parents=True)
    (birds / "turdus-merula.png").write_bytes(b"x")
    config = Config(
        images_dir=ARTWORK,
        detector_url=url,
        output_path=tmp_path / "out.png",
        host=DEFAULT_HOST,
        port=DEFAULT_PORT,
        config_path=_settings(tmp_path, {"style": "photo"}),
    )
    ctx, source = cli.preview_context(config)
    source.close()
    assert ctx.style_dir == birds.parent


@pytest.mark.parametrize("settings", [PLAIN, CORNERS, KEYED], ids=["plain", "corners", "keyed"])
def test_the_page_is_the_previews_with_every_footprint_and_the_taken_paper_on_it(
    tmp_path, detector, settings
):
    url, _ = detector()
    hooked = (collage._draw_birds, collage._layout, collage._fit_key)
    args = _args(tmp_path, url, settings)
    hitboxes.main(args)
    assert (collage._draw_birds, collage._layout, collage._fit_key) == hooked, "left as it was"

    cli.main(["--preview", str(tmp_path / "plain.png"), *args[1:]])
    plain = np.asarray(Image.open(tmp_path / "plain.png").convert("RGB")).astype(int)
    drawn = np.asarray(Image.open(args[0]).convert("RGB")).astype(int)
    assert drawn.shape == plain.shape
    changed = (drawn != plain).any(axis=2)
    # The margin is taken all the way round, so the page's edge is red.
    red = _red(drawn)
    assert all(edge.mean() > 0.9 for edge in (red[0], red[-1], red[:, 0], red[:, -1]))
    # Every bird and every name lies under a footprint or on the key's strip: of the page's
    # dark ink inside the border, next to none is left as the preview has it.
    height, width = changed.shape
    inside = np.zeros_like(changed)
    inside[height // 4 : -height // 4, width // 4 : -width // 4] = True
    ink = inside & (plain.max(axis=2) < 110)
    assert ink.sum() > 10_000 and (ink & ~changed).sum() < 0.01 * ink.sum()
    # And the footprints are shapes, not a wash: bare paper is left between them. Each has
    # a colour of its own, so most of them are not the taken paper's red.
    assert (inside & ~changed).sum() > 0.05 * inside.sum()
    assert red[changed & inside].mean() < 0.8


def test_two_shapes_that_meet_in_the_packing_meet_on_the_page():
    """Not a pixel over each other, at a scale that rounds their ends apart."""
    shape = np.ones((1, 3), dtype=bool)
    first, second = (hitboxes._on_page((10, 1), shape, (x, 0), 0.9, (0, 0)) for x in (3, 6))
    assert first.any() and second.any() and not (first & second).any()
    assert (first | second)[0, first.argmax() : 8].all(), "nor a gap between them"


def test_a_borders_corners_are_drawn_as_taken(tmp_path, detector):
    """Red, where the packer was told to keep the birds off them. Beside a numbered key the
    birds are handed their own part of the page's corners."""
    url, _ = detector()
    page, pack = _packed(tmp_path, url, CORNERS)
    assert pack is not None and pack.keep_out is not None
    kept = np.asarray(
        Image.fromarray(pack.keep_out.mask(pack.box)).resize(page.size, Image.Resampling.NEAREST)
    )
    x0, y0, x1, y1 = pack.margin.window(page.size)
    rounded = np.zeros_like(kept)
    rounded[y0 + 2 : y1 - 2, x0 + 2 : x1 - 2] = kept[y0 + 2 : y1 - 2, x0 + 2 : x1 - 2]
    assert rounded.sum() > 1000
    assert _red(np.asarray(hitboxes.overlay(page, pack)).astype(int))[rounded].mean() > 0.95
    _, keyed = _packed(tmp_path, url, KEYED)
    assert keyed is not None and keyed.keep_out is not None
    x, y = (round(at / keyed.scale) for at in keyed.origin)
    whole = replace(keyed.keep_out, part=None).mask(
        tuple(round(n / keyed.scale) for n in page.size)
    )
    theirs = whole[y : y + keyed.box[1], x : x + keyed.box[0]]
    assert np.array_equal(keyed.keep_out.mask(keyed.box), theirs)


@pytest.mark.parametrize(("settings", "keyed"), [(PLAIN, False), (KEYED, True)])
def test_the_numbered_key_has_a_strip_of_its_own_beside_the_birds(
    tmp_path, detector, settings, keyed
):
    url, _ = detector()
    page, pack = _packed(tmp_path, url, settings)
    assert pack is not None and (pack.key is not None) == keyed
    if not pack.key:
        return
    # In pack pixels: the birds' box where the packer drew it, and the key's strip beside it.
    ox, oy = (round(o / pack.scale) for o in pack.origin)
    bx0, by0, bx1, by1 = ox, oy, ox + pack.box[0], oy + pack.box[1]
    kx0, ky0, kx1, ky1 = pack.key
    assert kx0 < kx1 and ky0 < ky1
    assert kx1 <= bx0 or kx0 >= bx1 or ky1 <= by0 or ky0 >= by1, "the strip is clear of the birds"
    drawn = np.asarray(hitboxes.overlay(page, pack)).astype(int)
    y, x = (round((a + b) / 2 * pack.scale) for a, b in ((ky0, ky1), (kx0, kx1)))
    assert not _red(drawn[max(0, y - 2) : y + 3, max(0, x - 40) : x + 41]).any(), "not taken"


@pytest.mark.parametrize(
    ("settings", "heard"), [({"mode": "latest"}, True), (PLAIN, False)], ids=["one bird", "none"]
)
def test_a_page_that_is_not_a_collage_of_birds_is_refused(tmp_path, detector, settings, heard):
    url, _ = detector() if heard else detector(rows=[])
    args = _args(tmp_path, url, settings)
    with pytest.raises(SystemExit, match="Nothing packed"):
        hitboxes.main(args)
    assert not Path(args[0]).exists()


def test_a_detector_that_is_down_is_said_in_a_line(tmp_path, detector):
    url, httpd = detector()
    httpd.shutdown()
    httpd.server_close()
    with pytest.raises(SystemExit, match="No page written"):
        hitboxes.main(_args(tmp_path, url, PLAIN))
