"""Install, update and remove the artwork styles other people make (#463).

The styles on offer are a list in this repo (`assets/styles.json`), read from `main` so
one is added or taken off without a release. Each entry names one commit of the style's
own repo, so a frame gets the version that was looked at.

An installed style is a link in the data folder's `artwork/` to a folder of its version
in `artwork/.installed/`. Turning the link is one step, so the style a frame is drawing
is always whole: the old version until the new one is on the disk, then the new one. A
folder somebody copied in is no such link, and is never changed or removed here.

Everything in a download is taken to be hostile. Only the files a style is made of are
written, under names made here, and none of it is ever run.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import logging
import os
import re
import shutil
import struct
import threading
import time
import urllib.request
import zipfile
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, fields
from http.client import HTTPException, HTTPResponse
from pathlib import Path

from PIL import Image

from .config import DEFAULT_CONFIG_PATH, REPO_ROOT, STYLES_URL
from .names import BIRDS, INSTALLED, MANIFEST, PERCHES, STYLE_SPEC, SUFFIXES, style_name
from .render.sizes import GEOMETRY

log = logging.getLogger(__name__)

STORE = ".installed"  # in artwork/, hidden and with no birds/ of its own, so no style itself
RECORD = "pack.json"  # the list's entry, kept with the version it installed

MB = 1_000_000
MAX_DOWNLOAD = 500 * MB
MAX_UNPACKED = 500 * MB
MAX_TEXT = 2 * MB  # one JSON or licence file
MAX_IMAGE = 20 * MB
MAX_DIRECTORY = 1 * MB  # the zip's list of its files, which is read into memory whole
# A small file can hold a picture too big for a Zero 2 W, which has every bird on the page
# in memory at once. A long, thin one costs more than its pixels say.
MAX_PIXELS = 3_000_000
MAX_SIDE = 4096
SPARE = 1000 * MB  # left free on the disk, which BirdNET-Go's database is on too

_TIMEOUT = 30
_OK_TTL = 3600
_FAIL_TTL = 300
_AUTO_RETRY = 24 * 3600  # a style that will not install is not downloaded again every hour

_JSON = (STYLE_SPEC, MANIFEST, GEOMETRY)
_TEXT = re.compile(r"(attribution|copying|licen[cs]e|notice|readme)(\.(md|txt))?", re.IGNORECASE)
_SHAPES = {
    "id": re.compile(r"[a-z0-9]+(-[a-z0-9]+)*"),  # a folder's name
    "repo": re.compile(r"[\w-][\w.-]*/[\w-][\w.-]*", re.ASCII),
    "commit": re.compile(r"[0-9a-f]{40}"),
    "url": re.compile(r"https://\S+"),
}


BROKEN = "Something is wrong with the style's files."
TAKEN = "You already have a style called {}. Rename or delete its folder to install this one."


Progress = Callable[[str], None]  # what is being done, as the admin shows it


class Failed(Exception):
    """Why a style was not installed, as the admin shows it."""


@dataclass(frozen=True)
class Pack:
    """An entry of the list. Older frames read the same file: a field is only ever added,
    with a default here, never renamed."""

    id: str  # the folder it is installed as
    about: str
    by: str
    description: str
    terms: str
    url: str
    repo: str  # "owner/name" on GitHub
    commit: str

    @property
    def name(self) -> str:
        return style_name(self.id)

    @property
    def version(self) -> str:
        return f"{self.id}-{self.commit}"


def _entry(raw: object) -> Pack | None:
    """One entry of the list or an installed style's record, None if it cannot be used."""
    if not isinstance(raw, dict):
        return None
    values = {field.name: raw.get(field.name, field.default) for field in fields(Pack)}
    if not all(isinstance(value, str) and value.strip() for value in values.values()):
        return None
    if not all(shape.fullmatch(values[name]) for name, shape in _SHAPES.items()):
        return None
    return Pack(**values)


def parse(text: str) -> list[Pack]:
    """The list's usable entries: one this release cannot read costs itself alone."""
    found = [pack for raw in json.loads(text)["styles"] if (pack := _entry(raw)) is not None]
    return list({pack.id: pack for pack in found}.values())


# -- what is on offer ---------------------------------------------------------

_listed: tuple[float, list[Pack] | None] | None = None
_offered = False  # whether the list held any style when it was last read


def _fresh(max_age: float) -> bool:
    """Whether the last answer still holds. A failed one is kept for less."""
    if _listed is None:
        return False
    asked, found = _listed
    return time.monotonic() - asked < (max_age if found is not None else min(max_age, _FAIL_TTL))


def listed(max_age: float = _OK_TTL) -> list[Pack] | None:
    """The styles on offer, asked for again once the answer is `max_age` seconds old. None
    when the list could not be read, which is tried again sooner."""
    global _listed, _offered
    if _fresh(max_age):
        return last_listed()
    now = time.monotonic()
    try:
        with urllib.request.urlopen(STYLES_URL, timeout=5) as response:
            found = parse(response.read(MAX_TEXT).decode())
    except (OSError, HTTPException, ValueError, LookupError, TypeError, RecursionError) as exc:
        if _listed is None or _listed[1] is not None:  # not again for every try while offline
            log.info("The list of styles can't be read: %s", exc)
        found = None
    _listed = (now, found)
    if found is not None:
        _offered = bool(found)
    return found


def last_listed() -> list[Pack] | None:
    """What `listed` answered last, without asking again."""
    return _listed[1] if _listed is not None else None


# -- what is installed --------------------------------------------------------


def _artwork(data_dir: Path) -> Path:
    return data_dir / INSTALLED


def _linked(data_dir: Path) -> dict[str, Path]:
    """Each installed style's folder name and the version folder it links to."""
    artwork = _artwork(data_dir)
    try:
        links = [path for path in artwork.iterdir() if path.is_symlink()]
        targets = {link.name: link.readlink() for link in sorted(links)}
    except OSError:
        return {}
    return {
        name: artwork / target
        for name, target in targets.items()
        if target.parent == Path(STORE) and target.name != ".."
    }


def record(folder: Path | None) -> Pack | None:
    """What the list said of the style in a folder when it was installed, None for a style from
    elsewhere."""
    try:
        return _entry(json.loads((folder / RECORD).read_text(encoding="utf-8"))) if folder else None
    except (OSError, ValueError):
        return None


def installed(data_dir: Path) -> dict[str, Pack]:
    """The styles installed from the list, by folder name."""
    found = {name: record(folder) for name, folder in _linked(data_dir).items()}
    return {name: pack for name, pack in found.items() if pack is not None and pack.id == name}


def any_to_show(data_dir: Path) -> bool:
    """Whether the More styles window has anything in it, as far as the frame knows."""
    return _offered or bool(installed(data_dir))


def outdated(data_dir: Path, offered: list[Pack]) -> list[Pack]:
    """The list's entries for the installed styles it names another version of."""
    have = installed(data_dir)
    return [pack for pack in offered if pack.id in have and have[pack.id].commit != pack.commit]


def taken(pack: Pack, images_dir: Path, data_dir: Path) -> bool:
    """Whether a style that is not ours has the pack's folder name already."""
    folder = _artwork(data_dir) / pack.id
    return (images_dir / pack.id).exists() or (
        os.path.lexists(folder) and pack.id not in _linked(data_dir)
    )


# -- installing ---------------------------------------------------------------


@contextmanager
def _alone(data_dir: Path) -> Iterator[Path]:
    """The store, held by one install or removal at a time: the frame and
    `fugleramme-styles` are two programs."""
    store = _artwork(data_dir) / STORE
    try:
        store.mkdir(parents=True, exist_ok=True)
        lock = open(store / ".lock", "w")  # noqa: SIM115 - held to the end of the block
    except OSError as exc:
        raise Failed(f"Can't write to the data folder: {exc.strerror or exc}.") from exc
    with lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise Failed("Another style is being installed. Try again later.") from exc
        try:
            yield store
        except OSError as exc:
            raise Failed(f"Can't write to the data folder: {exc.strerror or exc}.") from exc


def _sweep(data_dir: Path, store: Path) -> None:
    """Deletes what no link points to: a replaced version, or an install cut short."""
    kept = {folder.name for folder in _linked(data_dir).values()} | {".lock"}
    for path in store.iterdir():
        if path.name in kept:
            continue
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path, ignore_errors=True)
        else:
            path.unlink(missing_ok=True)


def tidy(data_dir: Path) -> None:
    """Clears up after an install the power went out on."""
    try:
        if not (_artwork(data_dir) / STORE).is_dir():
            return
        with _alone(data_dir) as store:
            _sweep(data_dir, store)
    except (Failed, OSError) as exc:
        log.warning("Leftovers of an install stay on the disk: %s", exc)


def _size(count: int) -> str:
    """Rounded down, so that too little never reads as enough."""
    return f"{count // (100 * MB) / 10:g} GB" if count >= 1000 * MB else f"{count // MB} MB"


def _check_room(folder: Path) -> None:
    """For the largest style there can be, since GitHub does not say how big a zip will be."""
    needed, free = MAX_DOWNLOAD + MAX_UNPACKED + SPARE, shutil.disk_usage(folder).free
    if free < needed:
        raise Failed(f"Not enough free space. Needs {_size(needed)}, has {_size(free)}.")


def install(images_dir: Path, data_dir: Path, pack: Pack, progress: Progress) -> None:
    """Downloads a style and puts it in place of the version there is, if any. Raises
    `Failed`, and leaves that version as it is, when anything is wrong."""
    if taken(pack, images_dir, data_dir):
        raise Failed(TAKEN.format(pack.name))
    with _alone(data_dir) as store:
        have = installed(data_dir).get(pack.id)
        if have is not None and have.commit == pack.commit:
            return
        try:
            _sweep(data_dir, store)
            _check_room(store)
            archive, folder = store / "download.zip", store / pack.version
            progress("Downloading")
            _download(pack, archive, progress)
            progress("Installing")
            unpack(archive, folder)
            (folder / RECORD).write_text(json.dumps(asdict(pack)), encoding="utf-8")
            _flush(folder)  # or a power cut could leave the link turned to files not yet written
            _link(data_dir, store, pack)
        finally:
            _sweep(data_dir, store)


def _flush(folder: Path) -> None:
    """Waits until a version is on the disk. `os.sync` waits for every disk there is, and a
    network drive may never answer."""
    for path in [*folder.rglob("*"), folder, folder.parent]:
        handle = os.open(path, os.O_RDONLY)
        try:
            os.fsync(handle)
        except OSError:
            if not path.is_dir():  # not every file system can flush a folder
                raise
        finally:
            os.close(handle)


def _link(data_dir: Path, store: Path, pack: Pack) -> None:
    """Turns the style's link to the new version. Renaming a link over another is one step."""
    link = store / "link"
    link.symlink_to(Path(STORE) / pack.version)
    link.replace(_artwork(data_dir) / pack.id)


def remove(data_dir: Path, name: str) -> None:
    """Deletes an installed style. One copied in by hand is not ours to delete."""
    with _alone(data_dir) as store:
        if name not in _linked(data_dir):
            raise Failed("That style isn't installed.")
        (_artwork(data_dir) / name).unlink()
        _sweep(data_dir, store)


def _download(pack: Pack, to: Path, progress: Progress) -> None:
    # GitHub's own zip of the commit, which it makes without the author doing anything.
    url = f"https://github.com/{pack.repo}/archive/{pack.commit}.zip"
    try:
        response = urllib.request.urlopen(url, timeout=_TIMEOUT)
    except (OSError, HTTPException) as exc:
        log.warning("Can't download %s: %s", url, exc)
        raise Failed("Can't download the style right now. Try again later.") from exc
    done = 0
    with response, to.open("wb") as file:
        while chunk := _read(response):
            done += len(chunk)
            if done > MAX_DOWNLOAD:
                raise Failed("The style is too big.")
            file.write(chunk)
            progress(f"Downloading {done // MB} MB")


def _read(response: HTTPResponse) -> bytes:
    try:
        return response.read(256 * 1024)
    except (OSError, HTTPException) as exc:
        log.warning("The download broke off: %s", exc)
        raise Failed("Download interrupted. Try again.") from exc


def unpack(archive: Path, folder: Path) -> None:
    """Writes the files a style is made of from a zip with one folder at its top, as GitHub
    makes them. Anything else in it is left out."""
    _check_directory(archive)
    try:
        with zipfile.ZipFile(archive) as bundle:
            wanted = {name: info for info in bundle.infolist() if (name := _wanted(info))}
            size = sum(info.file_size for info in wanted.values())
            if size > MAX_UNPACKED:
                raise Failed("The style is too big.")
            for part in (BIRDS, PERCHES):
                (folder / part).mkdir(parents=True)
            for name, info in wanted.items():
                with bundle.open(info) as source, (folder / name).open("wb") as target:
                    shutil.copyfileobj(source, target)
    except (Failed, OSError):
        raise
    except Exception as exc:  # zipfile raises half a dozen kinds for a damaged file
        log.warning("Can't unpack the download: %s", exc)
        raise Failed(BROKEN) from exc
    _check_files(folder)


def _check_directory(archive: Path) -> None:
    """Refuses a zip with a huge list of files, before zipfile reads it into memory. The
    list's size is in the record that ends the file, and zipfile takes the last one there."""
    with archive.open("rb") as file:
        file.seek(max(0, archive.stat().st_size - 66_000))
        tail = file.read()
    ends = [match.start() for match in re.finditer(b"PK\x05\x06", tail)]
    sizes = [struct.unpack_from("<L", tail, at + 12)[0] for at in ends if at + 16 <= len(tail)]
    # PK\6\7 is the marker of the format for zips over 4 GB, which keeps its sizes elsewhere.
    if b"PK\x06\x07" in tail or not sizes or max(sizes) > MAX_DIRECTORY:
        log.warning("The download isn't a zip a style could be in")
        raise Failed(BROKEN)


def _wanted(info: zipfile.ZipInfo) -> str:
    """Where in the style's folder a file of the zip goes, "" for one it has no use for."""
    _top, _, name = info.filename.partition("/")
    folder, slash, file = name.rpartition("/")
    if not file or file.startswith(".") or "\\" in file or not file.isprintable():
        return ""
    # The other kinds of compression let the file say how much memory they take.
    if len(file) > 100 or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
        return ""
    if folder in (BIRDS, PERCHES):
        return name if file.endswith(SUFFIXES) and info.file_size <= MAX_IMAGE else ""
    if slash or info.file_size > MAX_TEXT:
        return ""
    return name if name in _JSON or _TEXT.fullmatch(name) else ""


def _check_files(folder: Path) -> None:
    """Deletes the images a frame could not or should not open, and refuses a style with
    nothing left to draw or a JSON file that is not one."""
    for image in [*(folder / BIRDS).iterdir(), *(folder / PERCHES).iterdir()]:
        if not drawable(image):
            log.warning("Leaving out %s", image.name)
            image.unlink()
    if not any((folder / BIRDS).iterdir()):
        raise Failed(BROKEN)
    for name in _JSON:
        path = folder / name
        if not path.exists():
            continue
        try:
            fine = isinstance(json.loads(path.read_text(encoding="utf-8")), dict)
        except (ValueError, RecursionError):  # nested deep enough, it would end a render
            fine = False
        if not fine:
            log.warning("%s isn't a JSON object", name)
            raise Failed(BROKEN)


def drawable(image: Path) -> bool:
    """Whether it is a WebP or a PNG of a size the frame can hold. Reads the header alone;
    a damaged picture is left off the page when it is drawn (`page.opens`)."""
    try:
        with Image.open(image, formats=("WEBP", "PNG")) as opened:
            size = opened.size
    except Exception:
        return False
    return size[0] * size[1] <= MAX_PIXELS and max(size) <= MAX_SIDE


# -- the frame's own ----------------------------------------------------------


class Installer:
    """Installs in a thread of its own, one style at a time, so the page goes on being
    drawn meanwhile. The admin reads `working` and `errors`."""

    def __init__(self, images_dir: Path, data_dir: Path) -> None:
        self.images_dir = images_dir
        self.data_dir = data_dir
        # The style being installed, and what is being done.
        self.working: tuple[str, str] | None = None
        self.errors: dict[str, str] = {}  # why what somebody pressed failed, by style
        self._failed: dict[str, float] = {}  # when the last try failed, for `keep_up`
        self._starting = threading.Lock()
        self._reading = False

    def start(self, pack: Pack, pressed: bool = True) -> bool:
        """Installs or updates a style, unless another is being installed already."""
        with self._starting:
            if self.working is not None:
                return False
            self.working = (pack.id, "Downloading")
        self.errors.pop(pack.id, None)
        threading.Thread(target=self._run, args=(pack, pressed), daemon=True).start()
        return True

    def _run(self, pack: Pack, pressed: bool) -> None:
        def progress(phase: str) -> None:
            self.working = (pack.id, phase)

        try:
            install(self.images_dir, self.data_dir, pack, progress)
            log.info("Installed the style %s at %s", pack.id, pack.commit)
            self._failed.pop(pack.id, None)
        except Exception as exc:
            log.warning(
                "Can't install the style %s: %s", pack.id, exc, exc_info=not isinstance(exc, Failed)
            )
            if pressed:
                self.errors[pack.id] = (
                    str(exc) if isinstance(exc, Failed) else "Something went wrong."
                )
            self._failed[pack.id] = time.monotonic()
        finally:
            self.working = None

    def remove(self, name: str) -> bool:
        if name not in _linked(self.data_dir):  # nor is any name a request makes up kept
            return False
        self.errors.pop(name, None)
        try:
            remove(self.data_dir, name)
        except Failed as exc:
            self.errors[name] = str(exc)
            return False
        log.info("Removed the style %s", name)
        return True

    def _read_list(self) -> None:
        """In a thread, since GitHub's list has eight addresses and the timeout is for each: a
        network that drops the traffic would stop the page for 20 seconds or more."""
        try:
            listed()
        finally:
            self._reading = False

    def keep_up(self, auto: bool) -> None:
        """Has the list read, for the admin to know if there is anything on it, and installs a
        new version of an installed style if `auto`."""
        if not self._reading and not _fresh(_OK_TTL):
            self._reading = True
            threading.Thread(target=self._read_list, daemon=True).start()
        offered = last_listed()
        if not auto or offered is None or self.working is not None:
            return
        now = time.monotonic()
        for pack in outdated(self.data_dir, offered):
            failed = self._failed.get(pack.id)
            if failed is None or now - failed >= _AUTO_RETRY:
                self.start(pack, pressed=False)
                return


# -- the command --------------------------------------------------------------


def _print_progress(phase: str) -> None:
    print(f"\r{phase + '...':<24}", end="", flush=True)  # wide enough to cover the last one


def _choose(images_dir: Path, data_dir: Path) -> str:
    """Lists the styles, asks for one and what to do with it, and does it. Returns what to
    say at the end."""
    offered, have = listed(), installed(data_dir)
    packs = {**have, **{pack.id: pack for pack in offered or ()}}
    if offered is None:
        print("The list of styles can't be read. Is there an internet connection?\n")
    if not packs:
        return "No styles to show."
    choices = list(packs.values())
    for number, pack in enumerate(choices, 1):
        new = pack.id in have and have[pack.id].commit != pack.commit
        state = " Installed, update available." if new else " Installed."
        print(f"{number}. {pack.name} - {pack.about}, by {pack.by}")
        print(f"   {pack.terms}.{state if pack.id in have else ''}")
        print(f"   {pack.url}")
    answer = input("\nNumber of the style to install, update or remove: ").strip()
    if not answer.isdecimal() or not 1 <= int(answer) <= len(choices):
        return "Nothing changed."
    pack = choices[int(answer) - 1]
    if pack.id in have:
        update = have[pack.id].commit != pack.commit
        asked = f"{pack.name}: (u)pdate or (r)emove? " if update else f"Remove {pack.name}? (y/N) "
        reply = input(asked).strip().lower()
        if reply in (("r", "remove") if update else ("y", "yes")):
            remove(data_dir, pack.id)
            return f"{pack.name} is removed."
        if not update or reply not in ("u", "update"):
            return "Nothing changed."
    install(images_dir, data_dir, pack, _print_progress)
    return f"\n{pack.name} is {'updated' if pack.id in have else 'installed'}."


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="fugleramme-styles", description="Install, update or remove artwork styles."
    )
    parser.add_argument(
        "--config", type=Path, default=DEFAULT_CONFIG_PATH, help="the frame's settings file"
    )
    args = parser.parse_args()
    try:
        print(_choose(REPO_ROOT / "assets" / "artwork", args.config.parent))
    except Failed as exc:
        raise SystemExit(f"\n{exc}") from exc
    except (EOFError, KeyboardInterrupt):
        raise SystemExit("\nNothing changed.") from None
