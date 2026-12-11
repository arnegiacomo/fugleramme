"""Where the birds go: the packers the collage can be laid out with.

The spiral walks candidate positions in order and takes the first that does
not collide. Simple, and the reason its page comes out as a round blob with bare
corners. Voids asks the question the other way round: get every legal position
for a sprite at once, then pick the one on the emptiest paper.

Both halves of that are cross-correlations, which one FFT pass answers for every
offset at once. Legal positions are the offsets where the sprite's mask and the
occupied page share no cell; scoring is the same operation against a field (how
empty the paper is, what the sprite would touch), so an aesthetic rule costs no
more than a collision test.

Voids packs on a grid of K pack-pixels per cell. Max-pooling both the page and
the sprite onto it can only over-report a collision, never miss one: a
fine-pixel overlap always lands in a cell both of them claim.

`settings.layout` picks one; `LAYOUTS` is what the admin offers (#47).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Iterator
from functools import lru_cache, partial
from itertools import chain
from typing import NamedTuple, Protocol

import numpy as np


class Sprite(Protocol):
    """What a packer needs of collage._Sprite: the footprint to keep clear."""

    @property
    def mask(self) -> np.ndarray: ...


Placed = list[tuple[Sprite, int, int]]
# (sprites, width, height, anchor): `anchor` is the point of the first sprite
# pinned to the middle of the page.
Packer = Callable[[Iterable[Sprite], int, int, tuple[int, int] | None], Placed | None]
# Where down the page a sprite's centre belongs, as shares of its height from the top.
Band = tuple[float, float]
WHOLE: Band = (0.0, 1.0)
# (board, pooled mask, the sprite's band)
Cost = Callable[["Board", np.ndarray, Band], np.ndarray]

_STEP = 6  # spiral: pixels between candidate positions
_PROBE_BANDS = 8
K = 6  # voids: pack pixels per cell, matching the spiral's step
_SIGMA = 8.0  # cells the emptiness field is measured over
_PAD = int(3 * _SIGMA) + 1  # solid border the page is blurred inside


def _ring(cx: float, cy: float, max_r: float) -> Iterator[tuple[float, float]]:
    yield cx, cy
    r = _STEP
    while r <= max_r:
        count = max(8, int(2 * math.pi * r / _STEP))
        for i in range(count):
            a = 2 * math.pi * i / count
            yield cx + r * math.cos(a), cy + r * math.sin(a)
        r += _STEP


def _probes(mask: np.ndarray) -> list[tuple[int, np.ndarray]]:
    """One row per horizontal band of a sprite, tested before its whole footprint.
    Most candidate positions on a filling page collide, and a row costs a
    hundredth of the box. Banded rather than simply the densest rows, which all
    land in the body and catch the same collisions as each other."""
    density = mask.sum(axis=1)
    probes = []
    for band in np.array_split(np.arange(len(density)), _PROBE_BANDS):
        if band.size and density[band].max():
            row = int(band[int(np.argmax(density[band]))])
            probes.append((row, mask[row]))
    return probes


def _pinned(
    sprite: Sprite, anchor: tuple[int, int], width: int, height: int
) -> tuple[int, int] | None:
    """Where `anchor` lands on the middle of the page, slid back on if that runs
    the sprite off an edge. None if the sprite is bigger than the page."""
    h, w = sprite.mask.shape
    if w > width or h > height:
        return None
    x = min(max(0, width // 2 - anchor[0]), width - w)
    y = min(max(0, height // 2 - anchor[1]), height - h)
    return x, y


@lru_cache(maxsize=2)
def _centres(width: int, height: int) -> np.ndarray:
    """Every centre the walk tries on a page, x over y, in the order it tries
    them. It ends at the corners: no sprite fits around a centre further out
    than the page's half diagonal."""
    ring = _ring(width / 2, height / 2, math.hypot(width, height) / 2 + _STEP)
    return np.fromiter(chain.from_iterable(ring), dtype=float).reshape(-1, 2).T.copy()


def _runs(row: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Where each run of set pixels in a mask row starts and ends."""
    edges = np.flatnonzero(np.diff(row, prepend=False, append=False))
    return edges[::2], edges[1::2]


def _first_free(occ: np.ndarray, filled: np.ndarray, mask: np.ndarray) -> tuple[int, int] | None:
    """The first position on an outward walk from the middle where `mask` fits."""
    height, width = occ.shape
    h, w = mask.shape
    px, py = _centres(width, height)
    x, y = (px - w / 2).astype(int), (py - h / 2).astype(int)  # truncates, as int() does
    on_page = (x >= 0) & (y >= 0) & (x + w <= width) & (y + h <= height)
    x, y = x[on_page], y[on_page]
    # A run of a probe row is clear where `filled` does not rise across it. A
    # colliding probe row is a real collision, so this only ever skips the box
    # test for positions it would have rejected anyway. Densest row first: each
    # row is only tested where the ones before it were clear.
    for r, row in sorted(_probes(mask), key=lambda probe: -int(probe[1].sum())):
        for start, end in zip(*_runs(row), strict=True):
            clear = filled[y + r, x + end] == filled[y + r, x + start]
            x, y = x[clear], y[clear]
    for at in zip(x.tolist(), y.tolist(), strict=True):
        if not (occ[at[1] : at[1] + h, at[0] : at[0] + w] & mask).any():
            return at
    return None


def spiral(
    sprites: Iterable[Sprite], width: int, height: int, anchor: tuple[int, int] | None = None
) -> Placed | None:
    """Place every sprite with no opaque overlap and fully on-screen, or return
    None if one does not fit. Sprites should be pre-sorted largest-first."""
    occ = np.zeros((height, width), dtype=bool)
    # Occupied pixels left of each column, row by row. Past 65,535 it wraps,
    # which can only make a colliding run look clear and leave it to the box test.
    filled = np.zeros((height, width + 1), dtype=np.uint16)
    placed: Placed = []
    for n, sprite in enumerate(sprites):
        if anchor and n == 0:
            spot = _pinned(sprite, anchor, width, height)
        else:
            spot = _first_free(occ, filled, sprite.mask)
        if spot is None:
            return None
        x, y = spot
        h, w = sprite.mask.shape
        occ[y : y + h, x : x + w] |= sprite.mask
        np.cumsum(occ[y : y + h], axis=1, dtype=np.uint16, out=filled[y : y + h, 1:])
        placed.append((sprite, x, y))
    return placed


def _pool(mask: np.ndarray) -> np.ndarray:
    ph, pw = -mask.shape[0] % K, -mask.shape[1] % K
    if ph or pw:
        mask = np.pad(mask, ((0, ph), (0, pw)))
    return mask.reshape(mask.shape[0] // K, K, mask.shape[1] // K, K).any(axis=(1, 3))


def _dilate(a: np.ndarray) -> np.ndarray:
    p = np.pad(a, 1, constant_values=False)
    return p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


class Board:
    """The page as a grid of cells, and the fields a cost scores against."""

    def __init__(self, width: int, height: int) -> None:
        self.W, self.H = -(-width // K), -(-height // K)
        self.width, self.height = width, height
        self.occ = np.zeros((self.H, self.W), dtype=bool)
        self.ground = np.zeros((self.H, self.W), dtype=bool)  # the cells ground birds hold
        yy, xx = np.mgrid[0 : self.H, 0 : self.W]
        self.yy, self.xx = yy.astype(float), xx.astype(float)
        self._blur: tuple[np.ndarray, np.ndarray] | None = None

    def against(self, field: np.ndarray, mask: np.ndarray) -> np.ndarray:
        """What the sprite would cover of `field`, for every offset at once."""
        m = np.zeros((self.H, self.W))
        m[: mask.shape[0], : mask.shape[1]] = mask
        spectrum = np.fft.rfft2(field) * np.conj(np.fft.rfft2(m))
        return np.fft.irfft2(spectrum, s=(self.H, self.W))

    def legal(self, mask: np.ndarray, w: int, h: int) -> np.ndarray:
        """The offsets where the sprite neither overlaps nor runs off the page.

        None at all if the sprite is bigger than the page: a name can widen a
        bird past the paper, and the size search reads that as a size to shrink.
        """
        if mask.shape[0] > self.H or mask.shape[1] > self.W:
            return np.zeros((self.H, self.W), dtype=bool)
        ok = self.against(self.occ.astype(float), mask) < 0.5
        ok[(self.height - h) // K + 1 :, :] = False
        ok[:, (self.width - w) // K + 1 :] = False
        return ok

    def take(self, mask: np.ndarray, y: int, x: int, ground: bool = False) -> None:
        self.occ[y : y + mask.shape[0], x : x + mask.shape[1]] |= mask
        if ground:
            self.ground[y : y + mask.shape[0], x : x + mask.shape[1]] |= mask

    def floor(self) -> np.ndarray:
        """How much of the page is ground at each height: the share of a row the
        ground birds hold, carried down to the bottom, since what is under a row
        of ground is ground too. One ground bird claims little of its row, a row
        of them most of it."""
        share = np.maximum.accumulate(self.ground.sum(axis=1) / self.W)
        return np.repeat(share[:, None], self.W, axis=1)

    def centres(self, mask: np.ndarray) -> np.ndarray:
        """Distance from the sprite's centre to the page's, per offset."""
        return np.hypot(
            self.yy + mask.shape[0] / 2 - self.H / 2,
            self.xx + mask.shape[1] / 2 - self.W / 2,
        )

    def halo(self) -> np.ndarray:
        """The free cells touching something solid. The page edge counts too, so
        tucking into a corner scores like nestling against a neighbour."""
        ext = np.pad(self.occ, 1, constant_values=True)
        return (_dilate(ext)[1:-1, 1:-1] & ~self.occ).astype(float)

    def emptiness(self) -> np.ndarray:
        """How empty the paper is around each cell: free cells blurred over a
        neighbourhood, as a fraction of the page inside it.

        Blurred on a padded grid with the outside solid, since a periodic FFT
        would otherwise let the right edge's empty paper make the left edge look
        empty; normalised by the same blur of the page, so a corner does not
        score merely for having less page around it.
        """
        if self._blur is None:
            h, w = self.H + 2 * _PAD, self.W + 2 * _PAD
            yy, xx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
            gauss = np.exp(-2 * (np.pi * _SIGMA) ** 2 * (yy**2 + xx**2))
            page = self._smooth(np.pad(np.ones((self.H, self.W)), _PAD), gauss)
            self._blur = (gauss, np.maximum(page, 1e-6))
        gauss, page_share = self._blur
        return self._smooth(np.pad((~self.occ).astype(float), _PAD), gauss) / page_share

    def _smooth(self, field: np.ndarray, gauss: np.ndarray) -> np.ndarray:
        blurred = np.fft.irfft2(np.fft.rfft2(field) * gauss, s=field.shape)
        return blurred[_PAD : _PAD + self.H, _PAD : _PAD + self.W]


def scored(
    sprites: Iterable[Sprite],
    width: int,
    height: int,
    anchor: tuple[int, int] | None = None,
    *,
    cost: Cost,
) -> Placed | None:
    """Place each sprite at the cheapest legal offset, largest first as `spiral`
    takes them, the first pinned by `anchor` if given. None if one does not fit."""
    board = Board(width, height)
    placed: Placed = []
    for n, sprite in enumerate(sprites):
        h, w = sprite.mask.shape
        mask = _pool(sprite.mask)
        ok = board.legal(mask, w, h)
        if not ok.any():
            return None
        spot = _pinned(sprite, anchor, width, height) if anchor and n == 0 else None
        if spot:
            y, x = spot[1] // K, spot[0] // K
        else:
            scores = cost(board, mask, getattr(sprite, "band", WHOLE))
            best = np.unravel_index(np.argmin(np.where(ok, scores, np.inf)), ok.shape)
            y, x = int(best[0]), int(best[1])
        board.take(mask, y, x, ground=getattr(sprite, "band", WHOLE)[0] >= 1.0)
        placed.append((sprite, x * K, y * K))
    return placed


def _voids(
    board: Board, mask: np.ndarray, band: Band = WHOLE, cling: float = 0.8, pull: float = 0.02
) -> np.ndarray:
    """Put each bird on the emptiest paper it fits on, nestled against what is
    already there. The big birds spread over the whole sheet and the small ones
    fill what is left, corners included. `cling` weighs touching a neighbour,
    `pull` a slight preference for the middle."""
    area = max(1.0, float(mask.sum()))
    empty = board.against(board.emptiness(), mask) / area
    touch = board.against(board.halo(), mask) / area**0.5
    return -empty - cling * touch + pull * board.centres(mask)


def _natural(
    board: Board, mask: np.ndarray, band: Band, lift: float = 6.0, clear: float = 0.0
) -> np.ndarray:
    """Voids, with each sprite charged for how far its centre sits outside its
    band of the page: the ground birds' at the bottom, the flying ones' at the
    top (#437, `collage._bands`). Inside its band a sprite costs nothing, so the
    page fills as voids fills it, and a page of one kind of bird is voids exactly.
    `lift` is what a whole page height outside costs."""
    low, high = band
    centre = (board.yy + mask.shape[0] / 2) / board.H
    outside = np.maximum(low - centre, 0.0) + np.maximum(centre - high, 0.0)
    scores = _voids(board, mask) + lift * outside
    if clear and low < 1.0 and board.ground.any():
        # Keep what is not a ground bird out of the rows the ground birds hold.
        scores += clear * board.against(board.floor(), mask) / max(1.0, float(mask.sum()))
    return scores


class Layout(NamedTuple):
    label: str  # what the admin radio reads
    blurb: str  # its line in the admin hint
    pack: Packer
    # Bisection steps the size search may spend after its first fit. The spiral
    # keeps its first fit: bisecting would move the birds on every spiral page.
    refine: int
    # Whether the ground and the flying birds are placed before the rest and held
    # to their edge of the page, instead of sharing it out in bands.
    anchored: bool = False


LAYOUTS = {
    "spiral": Layout("Spiral", "grows out from the middle", spiral, 0),
    "voids": Layout("Voids", "fills the emptiest spot first", partial(scored, cost=_voids), 3),
    "natural": Layout(
        "Natural (bands)", "ground birds low, flying birds high", partial(scored, cost=_natural), 3
    ),
    "grounded": Layout(
        "Natural (ground first)",
        "ground birds placed first along the bottom",
        partial(scored, cost=_natural),
        3,
        anchored=True,
    ),
    "cleared": Layout(
        "Natural (ground first, bottom kept clear)",
        "ground birds first, and nothing else among them",
        partial(scored, cost=partial(_natural, clear=4.0)),
        3,
        anchored=True,
    ),
}

DEFAULT_LAYOUT = "spiral"


def layout_of(name: str) -> Layout:
    """The named layout, or the default."""
    return LAYOUTS.get(name, LAYOUTS[DEFAULT_LAYOUT])
