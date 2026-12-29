"""What the frame is showing.

A mode is one page in two halves: how it is drawn, and what it is a function of.
Both outputs go through the same pair, so the panel and the kiosk can never
disagree, and the render loop re-renders only when a mode's own key moves - the
species set for the collage, the run the latest bird is on rather than its last
call. The key is what makes a slow e-ink page bearable: a busy feeder must not
spend the day refreshing.

Only the collage reads the lookback window; the rest look at the whole record,
which is why the admin greys the setting out for them.
"""

from __future__ import annotations

import hashlib
import io
import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from PIL import Image, ImageOps

from . import wifi
from .languages import STATION, Drawable, Namer, english_name, station_locale
from .names import (
    StyleSpec,
    available_borders,
    available_styles,
    borders_dir,
    drawable_keys,
    image_for,
    normalize,
    origin_of,
    perches_for,
    resolve,
    source_of,
    style_spec,
)
from .render import fonts
from .render.border import Border, KeepOut, draw as draw_border, load as load_border
from .render.collage import (
    DEFAULT_MARGIN,
    KEY_LIMIT,
    NO_LIMIT,
    gather_entries,
    render_collage_page,
    selected_species,
)
from .render.page import NEW, NO_MARGIN, Edges, day_ordinal, mended, opens, perch_of
from .render.plate import PLATE_MARGIN, render_plate
from .render.setup import setup_page
from .source import Source, Species, Unavailable

if TYPE_CHECKING:
    from .settings import Settings

log = logging.getLogger(__name__)


class Credit(NamedTuple):
    """Whose work a picture is, and the page it can be seen on."""

    name: str
    url: str | None


class Bird(NamedTuple):
    """A bird on the page."""

    number: int | None  # as drawn beside it, None when the page draws none
    names: tuple[str, ...]
    scientific_name: str
    new: bool
    credit: Credit | None  # None for a picture no manifest records


Birds = tuple[Bird, ...]


class Art(NamedTuple):
    """A perch or a border on the page."""

    credit: Credit | None


class Listing(NamedTuple):
    """What the page shows, for /frame.json and /collage.json."""

    birds: Birds = ()
    perch: Art | None = None  # only on a page with no birds
    border: Art | None = None


# How far back to look for a detection we have artwork for, and for the start of
# the run the holder is on. A species with no plate cannot hold the page, so the
# latest one that can does instead.
_RECENT_SCAN = 500
NEW_HOURS = 24  # how long a bird first heard counts as new


@dataclass(frozen=True)
class Context:
    """Everything a mode draws from, resolved from the settings by `context`."""

    mode: str
    source: Source
    images_dir: Path
    styles: dict[str, Path]  # every style there is, and its folder
    style: str
    perch_regions: tuple[str, ...]  # () for every perch
    day: int  # which variant each bird wears (`image_for`)
    namer: Namer
    resolution: tuple[int, int]
    show_names: bool
    name_key: bool  # only while names are on
    name_key_first: bool  # only while the key's names are listed
    name_key_hidden: bool  # numbers without the names; only while name_key is on
    lookback_hours: float
    font_key: str
    label_size: str
    species_limit: int
    ranking: str
    layout: str
    spotlight: bool
    margin: Edges  # of the short side; the settings are percents
    border: Border | None = None
    # The border drawn inside the margin, so it lines a mat's window instead of going under it.
    border_inside: bool = False
    textured: bool = True
    # The short side of the screen the page is for, when it is drawn at another
    # size (a kiosk locked to the panel): how small a second language may get.
    glass: int | None = None

    @property
    def style_dir(self) -> Path | None:
        """The active style's folder, None when there is no artwork at all."""
        return self.styles.get(self.style)

    @property
    def style_spec(self) -> StyleSpec:
        """What the active style's style.json says of it."""
        return style_spec(self.style_dir) if self.style_dir else StyleSpec()

    def perches(self):
        return perches_for(self.style_dir, self.perch_regions)

    def border_at(self) -> Edges:
        """Where the border's outer edge sits: the page's edge, or inside the margin."""
        return self.margin if self.border and self.border_inside else NO_MARGIN

    def birds_margin(self, floor: float = 0.0, whole: bool = False) -> Edges:
        """The paper between the page's edge and the birds, at least `floor` of it. With a
        border, that paper starts at the border's inner edge: the margin, or the default
        margin where the margin is outside the border. `whole` clears the corner pieces
        too, for a page that cannot pack round them: from the two short edges only, so the
        short way across, which runs out first, keeps its room."""
        if not self.border:
            return Edges(*(max(floor, edge) for edge in self.margin))
        side, deep = self.border.side_share, self.border.share
        if not whole:
            return self._past_border(Edges.even(side), floor)
        if self.resolution[0] >= self.resolution[1]:
            return self._past_border(Edges(side, deep, side, deep), floor)
        return self._past_border(Edges(deep, side, deep, side), floor)

    def keep_out(self, floor: float = 0.0) -> KeepOut | None:
        """The paper the birds keep off in the page's corners: a pieced border's corner
        pieces, and to within a pixel the paper from their ink the birds keep from the
        sides, the wider of the two in a corner whose edges differ. Corners no deeper than
        the sides take nothing more."""
        if not self.border or self.border.wooden:
            return None
        return KeepOut(self.border, self.border_at(), self._paper(floor))

    def perch_margin(self) -> Edges:
        """The paper the empty-page perch keeps inside, the same in every mode. Without a
        border, none: the perch is sized to the page as it always was."""
        return self.birds_margin(PLATE_MARGIN) if self.border else NO_MARGIN

    def _past_border(self, reach: Edges, floor: float) -> Edges:
        """`reach` past where the border sits on each edge, then the paper inside it."""
        at, paper = self.border_at(), self._paper(floor)
        return Edges(*(a + r + p for a, r, p in zip(at, reach, paper, strict=True)))

    def _paper(self, floor: float) -> Edges:
        """The paper between the border and the birds on each edge, at least `floor`."""
        gaps = Edges.even(DEFAULT_MARGIN) if self.border_inside else self.margin
        return Edges(*(max(floor, gap) for gap in gaps))

    def drawable(self):
        """Species keys this style can draw. One listing, not a search per name:
        the plate modes ask it of the whole life list on every poll."""
        return drawable_keys(self.style_dir)


def context(
    source: Source,
    images_dir: Path,
    data_dir: Path,
    settings: Settings,
    namer: Namer,
    resolution: tuple[int, int],
    textured: bool = True,
    panel: bool = False,
    glass: int | None = None,
) -> Context:
    """`panel`: the page is the panel's or follows it, and takes its edges.
    `glass`: the short side of the screen it is for, if not `resolution`'s."""
    keyed = settings.show_names and settings.name_key
    listed = keyed and not settings.name_key_hidden
    styles = available_styles(images_dir, data_dir)
    return Context(
        mode=settings.mode,
        source=source,
        images_dir=images_dir,
        styles=styles,
        style=resolve(settings.style, styles),
        day=day_ordinal(),
        namer=namer,
        resolution=resolution,
        show_names=settings.show_names,
        name_key=keyed,
        name_key_first=listed and settings.name_key_first,
        name_key_hidden=keyed and settings.name_key_hidden,
        lookback_hours=settings.window_hours(),
        font_key=settings.label_font,
        label_size=settings.label_size,
        species_limit=_key_limit(settings.species_limit) if listed else settings.species_limit,
        ranking=settings.ranking,
        layout=settings.layout,
        spotlight=settings.spotlight,
        margin=Edges(*(m / 100 for m in settings.margins(panel))),
        # Only a folder the borders list names is read, so the setting cannot point outside it.
        border=load_border(borders_dir(images_dir) / settings.border)
        if settings.border in available_borders(images_dir)
        else None,
        border_inside=settings.border_inside,
        textured=textured,
        glass=glass,
        perch_regions=tuple(settings.perch_regions.replace(",", " ").split()),
    )


def _key_limit(limit: int) -> int:
    return KEY_LIMIT if limit == NO_LIMIT else min(limit, KEY_LIMIT)


@dataclass(frozen=True)
class Mode:
    label: str
    page: Callable[[Context], tuple[Image.Image, Birds]]
    key: Callable[[Context], tuple]
    # The species this page is about, for the admin listing.
    subjects: Callable[[Context], list[str]]
    # Driven by the lookback window: the admin offers the setting.
    windowed: bool = False


def _newcomers(ctx: Context) -> frozenset[str]:
    """Species first heard in the last `NEW_HOURS`. With names off only the JSON lists
    them, and a detector that fails to tell must not hold the page back for that: they
    read as none until the page next changes."""
    since = datetime.now(UTC) - timedelta(hours=NEW_HOURS)
    try:
        return frozenset(s.scientific_name for s in ctx.source.life_list() if s.first_seen >= since)
    except Unavailable:
        if ctx.show_names:
            raise
        return frozenset()


def _drawable(ctx: Context) -> Drawable:
    """Whether a name or date has a face here. Asked where the label is written,
    so the collage's cache key carries the fallback."""

    def drawable(code: str, text: str) -> bool:
        if fonts.settable(text, ctx.font_key):
            return True
        locale = station_locale() if code == STATION else code
        _cannot_draw(english_name(locale) or locale or code)
        return False

    return drawable


@cache
def _cannot_draw(language: str) -> None:
    """Said once per language: it falls back on every render."""
    log.warning("%s can't be drawn here; showing scientific names and numeric dates", language)


def _labeller(ctx: Context, new: frozenset[str]) -> Callable[[str], str]:
    """Scientific name -> label, the first line of one in `new` ending in its mark."""
    drawable = _drawable(ctx)

    def label(name: str) -> str:
        text = ctx.namer.label(name, drawable)
        if name not in new:
            return text
        first, *rest = text.split("\n")
        return "\n".join([first + NEW, *rest])

    return label


def _plate(
    ctx: Context,
    name: str | None,
    note: str = "",
    new: frozenset[str] = frozenset(),
) -> Image.Image:
    return render_plate(
        image_for(name, ctx.style_dir, ctx.day) if name else None,
        _labeller(ctx, new)(name) if name else "",
        note,
        ctx.resolution,
        ctx.show_names,
        ctx.textured,
        ctx.font_key,
        ctx.label_size,
        ctx.perches(),
        ctx.day,
        margin=ctx.birds_margin(PLATE_MARGIN),
        keep_out=ctx.keep_out(PLATE_MARGIN),
        perch_margin=ctx.perch_margin(),
    )


def _spotlit(ctx: Context) -> str | None:
    """The bird in the collage's middle: the species of the latest call, as
    the Latest bird page has it."""
    if not ctx.spotlight:
        return None
    holder = _holder(ctx)
    return holder[0] if holder else None


def _selected(ctx: Context, keys: set[str] | None = None) -> list[str]:
    """The species on the collage, in name order. This runs on every poll, so a
    caller that already listed the style hands `keys` over."""
    return selected_species(
        ctx.source,
        ctx.style_dir,
        ctx.lookback_hours,
        ctx.species_limit,
        ctx.ranking,
        keys,
        _spotlit(ctx),
    )


def _collage_key(ctx: Context) -> tuple:
    # The page's species, not the window's: under a limit two birds can trade
    # places across it while the set of species heard sits still.
    species = tuple(_selected(ctx))
    spotlit = _spotlit(ctx)
    return (species, spotlit if spotlit in species else None)


def _credit(path: Path | None) -> Credit | None:
    """The credit of an image or a border's folder, None where no manifest records it."""
    if path is None or not source_of(path):
        return None
    return Credit(source_of(path), origin_of(path) or None)


def _birds(ctx: Context, names: tuple[str, ...], numbered: bool, new: frozenset[str]) -> Birds:
    """The page's birds as JSON lists them, with the names its labels use."""
    drawable = _drawable(ctx)
    return tuple(
        Bird(
            n if numbered else None,
            ctx.namer.parts(name, drawable),
            name,
            name in new,
            _credit(image_for(name, ctx.style_dir, ctx.day)),
        )
        for n, name in enumerate(names, 1)
    )


def _collage_page(ctx: Context) -> tuple[Image.Image, Birds]:
    spotlit = _spotlit(ctx)
    entries = gather_entries(
        ctx.source,
        ctx.style_dir,
        ctx.day,
        ctx.lookback_hours,
        ctx.species_limit,
        ctx.ranking,
        spotlit,
    )
    # After the entries, or a slow answer lets in a bird the page's key does not have. Before
    # the drawing, or a detector gone by the end of it costs the page.
    new = _newcomers(ctx)
    listed = ctx.name_key and not ctx.name_key_hidden
    page, names = render_collage_page(
        entries,
        ctx.resolution,
        ctx.show_names,
        ctx.textured,
        ctx.font_key,
        ctx.label_size,
        _labeller(ctx, new),
        ctx.perches(),
        ctx.layout,
        # The key is a strip along one edge, so its page stays clear of the corners whole.
        ctx.birds_margin(whole=listed),
        ctx.name_key,
        spotlit,
        ctx.glass,
        ctx.name_key_first,
        None if listed else ctx.keep_out(),
        ctx.perch_margin(),
        ctx.day,
        ctx.name_key_hidden,
    )
    return page, _birds(ctx, names, ctx.show_names and ctx.name_key, new)


def holding(ctx: Context) -> tuple[str, datetime, int] | None:
    """The species holding the page, when it took it - the oldest detection of
    its unbroken run - and how many detections that run is. A species with no
    artwork cannot hold the page, so it does not break someone else's run either."""
    keys = ctx.drawable()
    name: str | None = None
    since: datetime | None = None
    calls = 0
    for detection in ctx.source.recent(_RECENT_SCAN):  # newest first
        if normalize(detection.scientific_name) not in keys:
            continue
        if name is None:
            name = detection.scientific_name
        elif detection.scientific_name != name:
            break
        since = detection.detected_at
        calls += 1
    return (name, since, calls) if name and since else None


def _holder(ctx: Context) -> tuple[str, datetime] | None:
    held = holding(ctx)
    return held[:2] if held else None


def _latest_key(ctx: Context) -> tuple:
    # When the run began, not when the bird last called: the caption shows a
    # clock time, so a key that moved on every call would re-push the panel all
    # day, and one that ignored the time would let the two outputs disagree.
    return _holder(ctx) or ()


def _bird_page(ctx: Context, name: str, note: str) -> tuple[Image.Image, Birds]:
    art = image_for(name, ctx.style_dir, ctx.day)
    if art is None or not opens(art):
        return _plate(ctx, None), ()
    new = _newcomers(ctx)
    return _plate(ctx, name, note, new), _birds(ctx, (name,), False, new)


def _latest_page(ctx: Context) -> tuple[Image.Image, Birds]:
    holder = _holder(ctx)
    if holder is None:
        return _plate(ctx, None), ()
    name, since = holder
    return _bird_page(ctx, name, ctx.namer.moment(since, _drawable(ctx)))


def _arrival(ctx: Context) -> Species | None:
    """The most recent first-ever species, which may be weeks old - that it has
    been a while is itself worth reading."""
    keys = ctx.drawable()
    return next(
        (s for s in reversed(ctx.source.life_list()) if normalize(s.scientific_name) in keys), None
    )


def arrival_place(ctx: Context) -> int | None:
    """Where the newest arrival stands in the station's life list, counted from 1."""
    species = _arrival(ctx)
    if species is None:
        return None
    return [s.scientific_name for s in ctx.source.life_list()].index(species.scientific_name) + 1


def _arrival_key(ctx: Context) -> tuple:
    species = _arrival(ctx)
    if species is None:
        return ()
    return (species.scientific_name, species.first_seen.astimezone().date())


def _arrival_page(ctx: Context) -> tuple[Image.Image, Birds]:
    species = _arrival(ctx)
    if species is None:
        return _plate(ctx, None), ()
    # The year stands in for "first heard": only names get translated, and this
    # one can be months old.
    note = ctx.namer.date(species.first_seen, _drawable(ctx))
    return _bird_page(ctx, species.scientific_name, note)


def _one(species) -> list[str]:
    return [species.scientific_name] if species else []


def artless(ctx: Context, keys: set[str] | None = None) -> list[str]:
    """Species the window counted that this style cannot draw, in name order.
    The admin marks these as counted but not drawn; the loop logs them."""
    keys = ctx.drawable() if keys is None else keys
    counted = ctx.source.species_since(ctx.lookback_hours)
    return sorted(name for name, _ in counted if normalize(name) not in keys)


def _collage_subjects(ctx: Context) -> list[str]:
    """What is on the page, plus the window's artless species. Ones the limit
    left out are not listed: that is a shorter page, not a missing plate."""
    keys = ctx.drawable()
    return sorted(_selected(ctx, keys) + artless(ctx, keys))


# Insertion order is the order button A walks.
MODES: dict[str, Mode] = {
    "collage": Mode(
        "Collage (default)", _collage_page, _collage_key, _collage_subjects, windowed=True
    ),
    "latest": Mode(
        "Latest bird",
        _latest_page,
        _latest_key,
        lambda ctx: [h[0]] if (h := _holder(ctx)) else [],
    ),
    "arrival": Mode("Newest arrival", _arrival_page, _arrival_key, lambda ctx: _one(_arrival(ctx))),
}

DEFAULT_MODE = "collage"


def mode_of(key: str) -> Mode:
    return MODES.get(key, MODES[DEFAULT_MODE])


def state_key(ctx: Context) -> tuple:
    """Everything the page is a function of: the render cache key, and what the
    kiosk polls to know the picture changed."""
    mode = mode_of(ctx.mode)
    page = mode.key(ctx)
    spec = ctx.style_spec
    return (
        ctx.mode,
        ctx.style,
        # The region only picks the perch, and an empty page is the only one drawing it.
        None if any(page) else ctx.perch_regions,
        ctx.resolution,
        ctx.glass,
        ctx.show_names,
        ctx.font_key,
        ctx.label_size,
        ctx.layout if mode.windowed else None,
        (ctx.name_key, ctx.name_key_first) if mode.windowed else None,
        # The plate keeps its own floor of paper, so a nudge under it must not repaint.
        ctx.margin if mode.windowed else ctx.birds_margin(PLATE_MARGIN),
        spec.spacing,
        ctx.namer.key,
        # Each bird's plate is picked again overnight, so the page redraws then.
        ctx.day,
        _marked(ctx),
        page,
        # Only for a style without a paper halo, so every other frame keeps its key.
        *(() if spec.paper_halo else ("no halo",)),
        # The same for the key's names being left out.
        *(("no key names",) if ctx.name_key_hidden and mode.windowed else ()),
        *mended(),
        # Last, and only with a border, so a frame without one keeps the key it had.
        *((ctx.border.folder.name, ctx.border_inside) if ctx.border else ()),
    )


def _marked(ctx: Context) -> tuple[str, ...]:
    """The page's newcomers: a mark dropping off after a day repaints it. The
    collage's subjects include its artless species, which are never drawn."""
    if not ctx.show_names:
        return ()
    new = _newcomers(ctx)
    if not new:
        return ()
    keys = ctx.drawable()
    return tuple(sorted(n for n in subjects(ctx) if n in new and normalize(n) in keys))


def token(key: tuple) -> str:
    """Short digest of a state key. blake2b, not hash(): hash() is salted per
    process and would fire a spurious swap on every restart."""
    return hashlib.blake2b(repr(key).encode(), digest_size=8).hexdigest()


def page(ctx: Context) -> tuple[Image.Image, Listing]:
    image, birds = mode_of(ctx.mode).page(ctx)
    if ctx.border:
        image = draw_border(image, ctx.border, ctx.border_at())
    perch = None if birds else perch_of(ctx.perches(), ctx.day)
    return image, Listing(
        birds,
        Art(_credit(perch)) if perch else None,
        Art(_credit(ctx.border.folder)) if ctx.border else None,
    )


def render(ctx: Context) -> Image.Image:
    return page(ctx)[0]


def subjects(ctx: Context) -> list[str]:
    """The species the current page is about."""
    return mode_of(ctx.mode).subjects(ctx)


def perch(ctx: Context) -> Path | None:
    """The perch the page draws, or None while it draws birds."""
    if any(mode_of(ctx.mode).key(ctx)):
        return None
    return perch_of(ctx.perches(), ctx.day)


def setup_screen(
    state: wifi.State, settings: Settings, size: tuple[int, int], panel: bool
) -> Image.Image:
    """The Wi-Fi setup screen in place of the page: 1-bit with the panel's margins for the
    panel. For a browser, black ink with the page's margin on nothing, so the kiosk's paper
    shows through."""
    top, right, bottom, left = settings.margins(panel)
    page = setup_page(
        size,
        (top / 100, right / 100, bottom / 100, left / 100),
        state.name,
        state.password,
        f"http://{wifi.ADDRESS}",
        state.error,
        str(fonts.FONTS_DIR / fonts.FONTS["cormorant"][1]),  # the plates' engraved display italic
        "1" if panel else "L",
    )
    if panel:
        return page
    return Image.merge("LA", (Image.new("L", size, 0), ImageOps.invert(page)))


_cache: tuple[tuple, tuple[bytes, Listing]] | None = None
_cache_lock = threading.Lock()


def png_page(ctx: Context) -> tuple[bytes, Listing]:
    """The current page as PNG and what it shows, for the HTTP endpoints. The
    lock is held across the render so concurrent kiosk requests wait for one
    render instead of each doing their own."""
    global _cache
    with _cache_lock:
        key = state_key(ctx)
        if _cache is not None and _cache[0] == key:
            return _cache[1]
        buffer = io.BytesIO()
        # Level 4 of 9: the paper's grain barely compresses, so the levels above it
        # cost a third of the encode for a file a tenth smaller at most.
        image, listing = page(ctx)
        image.save(buffer, format="PNG", compress_level=4)
        _cache = (key, (buffer.getvalue(), listing))
        return _cache[1]


def png_bytes(ctx: Context) -> bytes:
    return png_page(ctx)[0]
