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

    @property
    def pose(self) -> str: ...


Placed = list[tuple[Sprite, int, int]]
# (sprites, width, height, anchor): `anchor` is the point of the first sprite
# pinned to the middle of the page.
Packer = Callable[[Iterable[Sprite], int, int, tuple[int, int] | None], Placed | None]
Cost = Callable[["Board", np.ndarray, str], np.ndarray]

_STEP = 6  # spiral: pixels between candidate positions
_PROBE_BANDS = 8
K = 6  # voids: pack pixels per cell, matching the spiral's step
_SIGMA = 8.0  # cells the emptiness field is measured over
_PAD = int(3 * _SIGMA) + 1  # solid border the page is blurred inside
_SUPPORT_SIGMA = 2.5  # cells for close bird-to-bird contact
_POCKET_SIGMA = 7.0  # cells for interior pocket enclosure
_SUPPORT_PAD = int(3 * _POCKET_SIGMA) + 1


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
        yy, xx = np.mgrid[0 : self.H, 0 : self.W]
        self.yy, self.xx = yy.astype(float), xx.astype(float)
        self._blur: tuple[np.ndarray, np.ndarray] | None = None
        self._support_gauss: tuple[np.ndarray, np.ndarray] | None = None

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

    def take(self, mask: np.ndarray, y: int, x: int) -> None:
        self.occ[y : y + mask.shape[0], x : x + mask.shape[1]] |= mask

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

    def support(self) -> np.ndarray:
        """Bird-only neighbourhood density (close contact + wider pocket enclosure).
        Zero-padded so the page borders never pull sprites outward to the walls."""
        if not self.occ.any():
            return np.zeros((self.H, self.W))
        if self._support_gauss is None:
            h, w = self.H + 2 * _SUPPORT_PAD, self.W + 2 * _SUPPORT_PAD
            r2 = np.fft.fftfreq(h)[:, None] ** 2 + np.fft.rfftfreq(w)[None, :] ** 2
            close = np.exp(-2 * (np.pi * _SUPPORT_SIGMA) ** 2 * r2)
            pocket = np.exp(-2 * (np.pi * _POCKET_SIGMA) ** 2 * r2)
            self._support_gauss = (close, pocket)
        close, pocket = self._support_gauss
        spec = np.fft.rfft2(np.pad(self.occ.astype(float), _SUPPORT_PAD))
        pad_shape = (self.H + 2 * _SUPPORT_PAD, self.W + 2 * _SUPPORT_PAD)
        near = np.fft.irfft2(spec * close, s=pad_shape)
        wide = np.fft.irfft2(spec * pocket, s=pad_shape)
        combined = 0.55 * near + 0.45 * wide
        return combined[_SUPPORT_PAD : _SUPPORT_PAD + self.H, _SUPPORT_PAD : _SUPPORT_PAD + self.W]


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
            best = np.unravel_index(
                np.argmin(np.where(ok, cost(board, mask, sprite.pose), np.inf)), ok.shape
            )
            y, x = int(best[0]), int(best[1])
        board.take(mask, y, x)
        placed.append((sprite, x * K, y * K))
    return placed


def _voids(
    board: Board,
    mask: np.ndarray,
    _pose: str = "branch",
    cling: float = 0.8,
    pull: float = 0.02,
) -> np.ndarray:
    """Put each bird on the emptiest paper it fits on, nestled against what is
    already there. The big birds spread over the whole sheet and the small ones
    fill what is left, corners included. `cling` weighs touching a neighbour,
    `pull` a slight preference for the middle."""
    area = max(1.0, float(mask.sum()))
    empty = board.against(board.emptiness(), mask) / area
    touch = board.against(board.halo(), mask) / area**0.5
    return -empty - cling * touch + pull * board.centres(mask)


def _canopy_top(occ: np.ndarray, radius: int) -> np.ndarray:
    """Smooth upper contour (row index per column) of the occupied cluster, bridging
    narrow gaps between branches so flying birds settle onto the canopy rather than
    plunging into interior pockets."""
    h, w = occ.shape
    has_col = occ.any(axis=0)
    if not has_col.any():
        return np.full(w, h * 0.35)
    raw = np.where(has_col, np.argmax(occ, axis=0).astype(float), float(h))
    shoulder = float(np.percentile(raw[has_col], 75))
    raw = np.where(has_col, raw, shoulder)
    bridged = raw.copy()
    for shift in range(1, radius + 1):
        bridged = np.minimum(bridged, np.pad(raw, (shift, 0), mode="edge")[:w])
        bridged = np.minimum(bridged, np.pad(raw, (0, shift), mode="edge")[shift:])
    kernel = np.ones(2 * radius + 1) / (2 * radius + 1)
    return np.convolve(np.pad(bridged, radius, mode="edge"), kernel, mode="valid")


def _sync_board(board: Board, fine_occ: np.ndarray, x: int, y: int, w: int, h: int) -> None:
    """Update the pooled cell grid over the rectangle just written into `fine_occ`."""
    cy0, cy1 = y // K, min(board.H, -(-(y + h) // K))
    cx0, cx1 = x // K, min(board.W, -(-(x + w) // K))
    sub = fine_occ[cy0 * K : min(board.height, cy1 * K), cx0 * K : min(board.width, cx1 * K)]
    board.occ[cy0:cy1, cx0:cx1] = _pool(sub)


def _slide_pixel(
    fine_occ: np.ndarray,
    mask: np.ndarray,
    x: int,
    y: int,
    target_x: float,
    min_y: int,
    max_y: int,
    steps: int = 18,
) -> tuple[int, int]:
    """Close the K-cell pooling gap by sliding `mask` pixel-by-pixel downward (up
    to `max_y`) and inward toward `target_x` while clear on `fine_occ`."""
    height, width = fine_occ.shape
    h, w = mask.shape
    for _ in range(steps):
        moved = False
        if (
            min_y <= y + 1 <= min(max_y, height - h)
            and not (fine_occ[y + 1 : y + 1 + h, x : x + w] & mask).any()
        ):
            y += 1
            moved = True
        dx = 1 if x + w / 2 < target_x - 0.5 else (-1 if x + w / 2 > target_x + 0.5 else 0)
        if (
            dx
            and 0 <= x + dx <= width - w
            and not (fine_occ[y : y + h, x + dx : x + dx + w] & mask).any()
        ):
            x += dx
            moved = True
        if not moved:
            break
    return x, y


def _place_settled(
    board: Board,
    fine_occ: np.ndarray,
    sprite: Sprite,
    cost_fn: Callable[[Board, np.ndarray], np.ndarray],
    target_x: float,
    min_y_px: int,
    max_bottom_px: Callable[[int, int], int],
    restrict: Callable[[np.ndarray, np.ndarray], np.ndarray | None] | None = None,
) -> tuple[int, int] | None:
    h, w = sprite.mask.shape
    mask = _pool(sprite.mask)
    ok = board.legal(mask, w, h)
    if not ok.any():
        return None
    if restrict is not None:
        narrowed = restrict(ok, mask)
        if narrowed is None or not narrowed.any():
            return None
        ok = narrowed
    best = np.unravel_index(np.argmin(np.where(ok, cost_fn(board, mask), np.inf)), ok.shape)
    x = min(int(best[1]) * K, board.width - w)
    y = min(int(best[0]) * K, board.height - h)
    if (fine_occ[y : y + h, x : x + w] & sprite.mask).any():
        return None
    x, y = _slide_pixel(
        fine_occ,
        sprite.mask,
        x,
        y,
        target_x,
        max(0, min_y_px),
        min(board.height - h, max_bottom_px(x, w) - h),
    )
    fine_occ[y : y + h, x : x + w] |= sprite.mask
    _sync_board(board, fine_occ, x, y, w, h)
    return x, y


def _natural_pack(
    sprites: Iterable[Sprite],
    width: int,
    height: int,
    anchor: tuple[int, int] | None = None,
) -> Placed | None:
    """Build one cohesive flat-bottomed, rounded-top column from the ground up:
    a single horizontal layer of ground birds sets the base, perched birds pack
    upward and inward inside a domed ceiling, and flyers crown the dome."""
    items = list(sprites)
    if not items:
        return []
    board = Board(width, height)
    fine_occ = np.zeros((height, width), dtype=bool)
    placed: Placed = []

    if anchor:
        first = items[0]
        spot = _pinned(first, anchor, width, height)
        if spot is None:
            return None
        fh, fw = first.mask.shape
        fine_occ[spot[1] : spot[1] + fh, spot[0] : spot[0] + fw] |= first.mask
        _sync_board(board, fine_occ, spot[0], spot[1], fw, fh)
        placed.append((first, spot[0], spot[1]))
        items = items[1:]

    ground = [s for s in items if s.pose in ("ground", "water")]
    # Solid opaque area first so dense bodies form the core and slender twigs fill pockets.
    branch = sorted(
        (s for s in items if s.pose not in ("ground", "water", "flight")),
        key=lambda s: -int(s.mask.sum()),
    )
    flight = [s for s in items if s.pose == "flight"]

    shrink_floor = 64
    single_ground = max((s.mask.shape[0] for s in ground), default=0) > shrink_floor
    shrinkable = max((s.mask.shape[0] for s in items), default=0) > shrink_floor

    # Keep the silhouette a vertical-sided column with a domed top even on wide
    # landscape pages, widening smoothly when many ground birds share the horizon.
    max_aspect = 0.84 + 0.13 * max(0, len(ground) - 5)
    col_cap_w = min(float(board.W), board.H * max_aspect)
    ground_rx = col_cap_w / 2

    def ground_band(ok: np.ndarray, mask: np.ndarray) -> np.ndarray | None:
        if not single_ground:
            return ok
        mh, mw = mask.shape
        slack = max(3, min(6, mh // 4))
        min_y = max(0, board.H - mh - slack)
        out = ok.copy()
        out[:min_y, :] = False
        min_x = max(0, math.floor(board.W / 2 - ground_rx))
        max_x = min(board.W, math.ceil(board.W / 2 + ground_rx - mw) + 1)
        if min_x > 0:
            out[:, :min_x] = False
        if max_x < board.W:
            out[:, max_x:] = False
        return out

    def ground_cost(b: Board, mask: np.ndarray) -> np.ndarray:
        area = max(1.0, float(mask.sum()))
        mh, mw = mask.shape
        y_bottom = (b.yy + mh) / max(1, b.H)
        cx_off = np.abs(b.xx + mw / 2 - b.W / 2) / max(1.0, b.W / 2)
        sup = b.against(b.support(), mask) / area
        return 1.8 * (1.0 - y_bottom) + 3.2 * cx_off - 0.6 * sup

    placed_ground: Placed = []
    for sprite in ground:
        at = _place_settled(
            board,
            fine_occ,
            sprite,
            ground_cost,
            width / 2,
            0,
            lambda _x, _w: height,
            ground_band,
        )
        if at is None:
            return None
        placed.append((sprite, at[0], at[1]))
        placed_ground.append((sprite, at[0], at[1]))

    if placed_ground:
        gx0 = min(x for _, x, _ in placed_ground) / K
        gx1 = max((x + s.mask.shape[1]) for s, x, _ in placed_ground) / K
        cx_mid = (gx0 + gx1) / 2
        ground_w = gx1 - gx0
        med_gh = float(np.median([_pool(s.mask).shape[0] for s in ground]))
        floor_y = board.H - max(2, round(med_gh * 0.65))
    else:
        cx_mid = board.W / 2
        ground_w = 0.0
        floor_y = board.H

    total_cells = sum(float(_pool(s.mask).sum()) for s in items)
    min_w = total_cells / max(1.0, 0.54 * board.H)
    rect_w = min(col_cap_w, max(ground_w, min_w, 0.46 * min(board.W, board.H)))
    rx = max(1.0, rect_w / 2)
    cx_px = cx_mid * K
    floor_px = floor_y * K

    # Reserve a domed sky crown at the top when flying birds are present so perched
    # birds cannot poke spikes up into the flight arc.
    flight_cells = sum(float(_pool(s.mask).sum()) for s in flight)
    sky_apex = (
        min(board.H * 0.36, max(board.H * 0.18, flight_cells / max(1.0, 0.44 * rect_w)))
        if (flight and branch)
        else 0.0
    )
    dome_drop = 0.18 * board.H

    def branch_ceil_row(x_mid_arr: np.ndarray) -> np.ndarray:
        dx_n = (x_mid_arr - cx_mid) / rx
        return sky_apex + dome_drop * dx_n**2

    def branch_band(ok: np.ndarray, mask: np.ndarray) -> np.ndarray | None:
        mh, mw = mask.shape
        out = ok.copy()
        if placed_ground:
            max_y = floor_y - mh
            if max_y >= 0 and out[: max_y + 1, :].any():
                out[max_y + 1 :, :] = False
        if flight and shrinkable:
            ceil_y = branch_ceil_row(board.xx + mw / 2)
            under_dome = (board.yy >= ceil_y - 1.0) & out
            if not under_dome.any():
                return None
            out = under_dome
        return out

    def branch_cost(b: Board, mask: np.ndarray) -> np.ndarray:
        area = max(1.0, float(mask.sum()))
        mh, mw = mask.shape
        y_level = (b.yy + 0.65 * mh) / max(1, b.H)
        cy = (b.yy + mh / 2) / max(1, b.H)
        t = np.clip((0.45 - cy) / 0.45, 0.0, 1.0)
        arch_rx = rx * np.sqrt(np.maximum(0.20, 1.0 - 0.80 * t**2))
        dx = np.abs(b.xx + mw / 2 - cx_mid)
        dx_norm = dx / rx
        out_x = np.maximum(0.0, (dx + mw / 2 - arch_rx) / rx)
        ceil_pen = np.maximum(0.0, (branch_ceil_row(b.xx + mw / 2) - b.yy) / max(1.0, b.H))
        sup = b.against(b.support(), mask) / area
        return (
            4.2 * (1.0 - y_level) + 1.15 * dx_norm**1.4 + 6.5 * out_x + 6.0 * ceil_pen - 0.75 * sup
        )

    branch_floor_px = floor_px if placed_ground else height
    for sprite in branch:
        at = _place_settled(
            board,
            fine_occ,
            sprite,
            branch_cost,
            cx_px,
            0,
            lambda _x, _w: branch_floor_px,
            branch_band,
        )
        if at is None:
            return None
        placed.append((sprite, at[0], at[1]))

    has_body = bool(placed_ground or branch) and board.occ.any()
    raw_canopy = _canopy_top(board.occ, 5) if has_body else np.full(board.W, board.H * 0.35)
    top_occ_y = float(np.flatnonzero(board.occ.any(axis=1))[0]) if has_body else board.H * 0.35
    # Smooth convex dome floor: bridges side notches so flyers never dip down the
    # left/right sides into the perched section.
    xs = np.arange(board.W, dtype=float)
    dome_floor = top_occ_y + 0.12 * board.H * ((xs - cx_mid) / rx) ** 2
    canopy = np.minimum(raw_canopy, dome_floor) if has_body else raw_canopy

    def flight_band(ok: np.ndarray, mask: np.ndarray) -> np.ndarray | None:
        if not has_body:
            return ok
        mh, mw = mask.shape
        x_idx = np.clip(np.round(board.xx + mw / 2).astype(int), 0, board.W - 1)
        cap_y = canopy[x_idx]
        tuck = min(2, max(1, mh // 5))
        above_dome = (board.yy + mh <= cap_y + tuck) & ok
        if above_dome.any():
            return above_dome
        if shrinkable:
            return None
        return ok

    def flight_cost(b: Board, mask: np.ndarray) -> np.ndarray:
        area = max(1.0, float(mask.sum()))
        mh, mw = mask.shape
        x_idx = np.clip(np.round(b.xx + mw / 2).astype(int), 0, b.W - 1)
        cap_y = canopy[x_idx]
        tuck = min(2, max(1, mh // 5))
        y_bot = b.yy + mh
        below = np.maximum(0.0, (y_bot - (cap_y + tuck)) / max(1.0, b.H))
        dx_norm = (b.xx + mw / 2 - cx_mid) / rx
        arch_rx = rx * 0.94
        out_x = np.maximum(0.0, (np.abs(b.xx + mw / 2 - cx_mid) + mw / 2 - arch_rx) / rx)
        above = np.maximum(0.0, (cap_y - y_bot) / max(1.0, b.H))
        sup = b.against(b.support(), mask) / area
        return 14.0 * below + 3.4 * above + 0.55 * dx_norm**2 + 6.0 * out_x - 0.65 * sup

    def flight_max_bottom(x_px: int, w_px: int) -> int:
        if not has_body:
            return height
        col = min(board.W - 1, max(0, round((x_px + w_px / 2) / K)))
        return min(height, round((canopy[col] + 1.5) * K))

    for sprite in flight:
        at = _place_settled(
            board,
            fine_occ,
            sprite,
            flight_cost,
            cx_px,
            0,
            flight_max_bottom,
            flight_band,
        )
        if at is None:
            return None
        placed.append((sprite, at[0], at[1]))

    if not anchor and (branch or (ground and flight)):
        ys0 = min(y for _, _, y in placed)
        ys1 = max(y + s.mask.shape[0] for s, _, y in placed)
        spare = height - (ys1 - ys0)
        if spare > 0:
            dy = round(spare * 0.58) - ys0
            placed = [(s, x, y + dy) for s, x, y in placed]

    return placed


class Layout(NamedTuple):
    label: str  # what the admin radio reads
    blurb: str  # its line in the admin hint
    pack: Packer
    # Bisection steps the size search may spend after its first fit. The spiral
    # keeps its first fit: bisecting would move the birds on every spiral page.
    refine: int
    center_y: bool = True


LAYOUTS = {
    "spiral": Layout("Spiral", "grows out from the middle", spiral, 0),
    "voids": Layout("Voids", "fills the emptiest spot first", partial(scored, cost=_voids), 3),
    "natural": Layout(
        "Natural",
        "ground birds low, perched in the middle, flyers high",
        _natural_pack,
        3,
        center_y=False,
    ),
}

DEFAULT_LAYOUT = "spiral"


def layout_of(name: str) -> Layout:
    """The named layout, or the default."""
    return LAYOUTS.get(name, LAYOUTS[DEFAULT_LAYOUT])
