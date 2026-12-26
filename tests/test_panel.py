"""Panel push invariants. The driver is Pi-only, so a fake device stands in for
the two things this side has to get right off-hardware: the buffer handed to
`set_image` is always the panel's native landscape, and the dithered image is
one the driver will pass through instead of dithering a second time."""

from __future__ import annotations

import numpy
import pytest
from PIL import Image

from fugleramme.panel import Panel, external_resolution, external_turn, resolution_of, to_glass
from fugleramme.render.dither import _green, _palette_image, _pop, dither
from fugleramme.render.paper import PANEL_PAPER

# inky.inky_el133uf1.DESATURATED_PALETTE - what the driver quantizes against.
DESATURATED = [
    [0, 0, 0],
    [255, 255, 255],
    [255, 255, 0],
    [255, 0, 0],
    [0, 0, 255],
    [0, 255, 0],
    [255, 255, 255],
]


class FakeInky:
    resolution = (1600, 1200)

    def __init__(self):
        self.image = None
        self.shown = 0

    def set_image(self, image):
        if image.size != self.resolution:
            raise ValueError("wrong size")
        self.image = image

    def show(self):
        self.shown += 1


def _panel() -> tuple[Panel, FakeInky]:
    device = FakeInky()
    return Panel(device), device


def test_unrotated_image_pushes_as_is():
    panel, device = _panel()
    panel.push(Image.new("P", (1600, 1200)))
    assert device.image.size == (1600, 1200)
    assert device.shown == 1


@pytest.mark.parametrize(
    "rotation,size", [(90, (1200, 1600)), (180, (1600, 1200)), (270, (1200, 1600))]
)
def test_every_rotation_lands_in_the_native_buffer(rotation, size):
    panel, device = _panel()
    panel.push(Image.new("RGB", size), rotation)
    assert device.image.size == panel.resolution


def test_rotation_direction_is_counter_clockwise():
    # 90 is the case verified on hardware; the others are derived from it.
    panel, device = _panel()
    source = Image.new("RGB", (1200, 1600))
    source.putpixel((0, 0), (255, 0, 0))  # top-left -> bottom-left when rotated CCW
    panel.push(source, 90)
    assert device.image.getpixel((0, 1199)) == (255, 0, 0)


def test_mismatched_size_raises_rather_than_pushing():
    panel, device = _panel()
    with pytest.raises(ValueError):
        panel.push(Image.new("P", (800, 480)))
    assert device.shown == 0


def test_rotation_that_does_not_fit_the_panel_raises():
    # A portrait render sent without its rotation would otherwise be silently wrong.
    panel, device = _panel()
    with pytest.raises(ValueError):
        panel.push(Image.new("P", (1200, 1600)))
    assert device.shown == 0


def test_dither_survives_the_driver_untouched():
    # The driver re-dithers unless the image is "P" with exactly 6 palette
    # colours, and then remaps by nearest DESATURATED colour - which must be the
    # identity, or the panel shows the wrong ink.
    noise = Image.effect_noise((160, 120), 90).convert("L")
    source = Image.merge("RGB", (noise, noise.rotate(37), noise.rotate(90)))
    image = dither(source)
    assert image.mode == "P"
    assert len(image.palette.colors) == 6

    palette_image = Image.new("P", (1, 1))
    palette_image.putpalette(numpy.array(DESATURATED, dtype=numpy.uint8).flatten().tobytes())
    remapped = image.convert("RGB").quantize(6, palette=palette_image, dither=Image.Dither.NONE)

    assert numpy.array_equal(numpy.array(image), numpy.array(remapped))


def test_only_green_artwork_leaves_the_plain_dither():
    # The grey has the faint yellow-green cast a fieldfare's has in its scan.
    page = Image.new("RGB", (160, 120), PANEL_PAPER)
    page.paste((128, 126, 98), (20, 20, 80, 100))
    greened = page.copy()
    greened.paste((60, 120, 50), (90, 20, 140, 100))
    for image, has_green in ((page, False), (greened, True)):
        popped = _pop(image)
        plain = popped.quantize(palette=_palette_image(), dither=Image.Dither.FLOYDSTEINBERG)
        moved = numpy.array(dither(image)) != numpy.array(plain)
        assert moved.any() == has_green
        assert not moved[~_green(popped)].any()


def test_olive_takes_part_of_the_green_dither_and_a_clear_green_all_of_it():
    page = Image.new("RGB", (160, 120), PANEL_PAPER)
    page.paste((111, 106, 61), (10, 10, 70, 110))  # the back of the Bokmakierie's female
    page.paste((60, 120, 50), (90, 10, 150, 110))
    green = _green(_pop(page))
    assert 0.1 < green[20:100, 20:60].mean() < 0.6
    assert green[20:100, 100:140].all()


def test_the_external_panel_takes_its_pick_else_the_inky_s_size_else_the_13_inch():
    device = FakeInky()
    device.resolution = (800, 480)
    inky = Panel(device)
    assert external_resolution(inky, "") == (800, 480)
    assert external_resolution(inky, "4") == (640, 400)
    assert external_resolution(inky, "7.5") == (1024, 600)
    assert external_resolution(None, "") == (1600, 1200)
    assert resolution_of(inky, "4") == (800, 480)  # this frame's own page stays the Inky's


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_a_portrait_pick_is_the_glass_a_quarter_turn_clockwise(rotation):
    """The same way round as `e6.encode` packs the 13.3", so both endpoints agree."""
    page = Image.frombytes("P", (3, 4) if rotation % 180 else (4, 3), bytes(range(12)))
    picture = to_glass(page, external_turn("13.3-portrait", rotation))

    scanned = to_glass(page, rotation).transpose(Image.Transpose.ROTATE_270)
    assert picture.size == (3, 4) and picture.tobytes() == scanned.tobytes()
    assert external_turn("13.3", rotation) == rotation
