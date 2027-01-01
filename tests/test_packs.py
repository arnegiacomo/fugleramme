"""Styles installed from the list. What a download holds is anybody's, so most of these
hand it something hostile or broken and look at what is left on the disk."""

from __future__ import annotations

import io
import json
import os
import re
import stat
import urllib.error
import zipfile
from dataclasses import asdict, make_dataclass, replace
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

from fugleramme import modes, packs
from fugleramme.languages import namer
from fugleramme.names import available_styles
from fugleramme.packs import Failed, Pack
from fugleramme.render import collage
from fugleramme.settings import Settings
from fugleramme.status import Status
from fugleramme.web import admin

REPO = Path(__file__).resolve().parents[1]
OLD, NEW = "a" * 40, "b" * 40
PHOTO = Pack(
    id="photo",
    about="Photos of 2 species",
    by="quarrel",
    description="Birds cut out of photos.",
    terms="Non-commercial use only",
    url="https://example.com/photo",
    repo="quarrel/artwork-photo",
    commit=OLD,
)
BIRD = "birds/turdus-merula.webp"


def _image(size=(12, 9), kind="WEBP") -> bytes:
    out = io.BytesIO()
    Image.new("RGBA", size, (40, 40, 40, 255)).save(out, kind)
    return out.getvalue()


def _zip(files: dict[str, bytes], top: str = "artwork-photo-main/") -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as bundle:
        for name, data in files.items():
            bundle.writestr(top + name, data)
    return out.getvalue()


@pytest.fixture
def frame(tmp_path):
    """The shipped styles' folder and the data folder."""
    images, data = tmp_path / "images", tmp_path / "data"
    (images / "classic" / "birds").mkdir(parents=True)
    (images / "classic" / "birds" / "turdus-merula.webp").write_bytes(_image())
    data.mkdir()
    return images, data


@pytest.fixture
def github(monkeypatch):
    """Stands in for GitHub: `.answer` is what a download gets, `.asked` the addresses."""
    state = SimpleNamespace(answer=_zip({BIRD: _image()}), asked=[])

    def urlopen(url, timeout):
        state.asked.append(url)
        if isinstance(state.answer, Exception):
            raise state.answer
        return state.answer if hasattr(state.answer, "read") else io.BytesIO(state.answer)

    monkeypatch.setattr(packs.urllib.request, "urlopen", urlopen)
    return state


def _install(frame, pack=PHOTO) -> list[str]:
    said: list[str] = []
    packs.install(*frame, pack, said.append)
    return said


def _files(folder: Path) -> set[str]:
    return {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}


def _store(data: Path) -> set[str]:
    return {p.name for p in (data / "artwork" / ".installed").iterdir()} - {".lock"}


# -- the list -----------------------------------------------------------------


def test_every_style_in_the_shipped_list_can_be_read():
    text = (REPO / "assets" / "styles.json").read_text(encoding="utf-8")
    assert len(packs.parse(text)) == len(json.loads(text)["styles"])


@pytest.mark.parametrize(
    "change",
    [
        {"id": "../classic"},
        {"id": ".installed"},
        {"id": ""},
        {"repo": "quarrel/artwork-photo/../../evil"},
        {"repo": "../x"},
        {"commit": "main"},
        {"commit": OLD + "\n"},
        {"url": "javascript:alert(1)"},
        {"terms": ""},
        {"by": None},
    ],
)
def test_an_entry_a_frame_cannot_use_costs_itself_alone(change):
    listed = {"styles": [asdict(PHOTO) | change, asdict(PHOTO) | {"id": "other", "later": 1}, 3]}
    assert [pack.id for pack in packs.parse(json.dumps(listed))] == ["other"]


@pytest.mark.parametrize(
    "answer", [OSError("offline"), b"<html>", b"[]", b'{"styles": 3}', b"\xff"]
)
def test_a_list_that_cannot_be_read_is_none(github, answer):
    github.answer = answer
    assert packs.listed() is None
    assert packs.last_listed() is None


def test_an_entry_older_than_a_new_field_can_still_be_read(monkeypatch):
    """The record of an installed style is as old as the install."""
    later = make_dataclass("Pack", [("shape", str, "square")], bases=(Pack,), frozen=True)
    monkeypatch.setattr(packs, "Pack", later)
    assert packs.parse(json.dumps({"styles": [asdict(PHOTO)]}))[0].shape == "square"


def test_the_list_is_kept_a_while(github):
    github.answer = json.dumps({"styles": [asdict(PHOTO)]}).encode()
    assert packs.listed() == packs.listed() == packs.last_listed() == [PHOTO]
    assert len(github.asked) == 1
    packs.listed(max_age=0)
    assert len(github.asked) == 2


def test_being_offline_is_logged_once(github, caplog):
    caplog.set_level("INFO", logger="fugleramme")
    github.answer = OSError("offline")
    for _ in range(3):
        packs.listed(max_age=0)
    assert len(github.asked) == 3 and len(caplog.records) == 1


# -- installing ---------------------------------------------------------------


def test_an_installed_style_is_offered_and_keeps_its_credits(frame, github):
    images, data = frame
    github.answer = _zip(
        {
            BIRD: _image(),
            "perches/twig.png": _image(kind="PNG"),
            "style.json": b'{"spacing": 14}',
            "manifest.json": b"{}",
            "geometry.json": b"{}",
            "LICENSE.md": b"terms",
            "ATTRIBUTION.md": b"names",
        }
    )
    _install(frame)
    assert github.asked == [f"https://github.com/quarrel/artwork-photo/archive/{OLD}.zip"]
    assert available_styles(images, data) == {
        "classic": images / "classic",
        "photo": data / "artwork" / "photo",
    }
    assert packs.installed(data) == {"photo": PHOTO}
    assert _files(data / "artwork" / "photo") == {
        BIRD,
        "perches/twig.png",
        "style.json",
        "manifest.json",
        "geometry.json",
        "LICENSE.md",
        "ATTRIBUTION.md",
        "pack.json",
    }
    assert _store(data) == {PHOTO.version}


def test_only_the_files_a_style_is_made_of_are_written(frame, github, tmp_path):
    _images, data = frame
    link = zipfile.ZipInfo("top/birds/link.webp")
    link.external_attr = 0o120777 << 16
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as bundle:
        for name in (
            f"top/{BIRD}",
            "top/birds/../../../../escaped.webp",
            "top/../escaped.webp",
            "/escaped.webp",
            "top//escaped.json",
            "top/birds/a\\..\\escaped.webp",
            "top/birds/.hidden.webp",
            "top/birds/deeper/bird.webp",
            "top/birds/" + "x" * 300 + ".webp",
            "top/tools/run.py",
            "top/pack.json",
            "top/gallery/page.webp",
            "top/setup.py",
        ):
            bundle.writestr(name, _image())
        bundle.writestr(link, "/etc/passwd")
        bundle.writestr("top/birds/lzma.webp", _image(), zipfile.ZIP_LZMA)
    github.answer = out.getvalue()
    _install(frame)
    folder = data / "artwork" / "photo"
    assert _files(folder) == {BIRD, "pack.json"}
    assert packs.installed(data) == {"photo": PHOTO}  # the record is ours, not the zip's
    assert not [p for p in folder.rglob("*") if p.is_symlink()]
    assert not list(tmp_path.rglob("*escaped*"))


def test_an_image_a_frame_should_not_open_is_left_out(frame, github):
    big, thin = _image((2000, 2000)), _image((1, 5000), "PNG")
    assert len(big) + len(thin) < 100_000  # nothing about the file's size gives it away
    github.answer = _zip(
        {
            BIRD: _image(),
            "birds/big.webp": big,
            "birds/thin.png": thin,
            "birds/gif.webp": _image(kind="GIF"),
            "birds/text.png": b"#!/bin/sh",
        }
    )
    _install(frame)
    assert _files(frame[1] / "artwork" / "photo" / "birds") == {"turdus-merula.webp"}


BROKEN = "Something is wrong with the style's files."


def _cut_short() -> bytes:
    """A zip whose picture is damaged, though its list of files is whole."""
    whole = _zip({BIRD: _image((200, 200))})
    return whole.replace(b"WEBP", b"XXXX", 1)


@pytest.mark.parametrize(
    "answer, reason",
    [
        (urllib.error.URLError("offline"), "Can't download the style right now. Try again later."),
        (b"", BROKEN),
        (b"<html>", BROKEN),
        (_zip({BIRD: _image()})[:-30], BROKEN),
        (_cut_short(), BROKEN),
        (_zip({"readme.md": b"no birds"}), BROKEN),
        (_zip({"birds/a.webp": b"not an image"}), BROKEN),
        (_zip({BIRD: _image(), "style.json": b"{"}), BROKEN),
        (_zip({BIRD: _image(), "manifest.json": b"[1]"}), BROKEN),
        (_zip({BIRD: _image(), "geometry.json": b"[" * 200_000}), BROKEN),
    ],
)
def test_a_failed_update_leaves_the_version_there_is(frame, github, answer, reason):
    _images, data = frame
    _install(frame)
    before = _files(data)
    github.answer = answer
    with pytest.raises(Failed, match=re.escape(reason)):
        _install(frame, replace(PHOTO, commit=NEW))
    assert packs.installed(data) == {"photo": PHOTO}
    assert _files(data) == before


def test_a_download_that_breaks_off_says_so(frame, github):
    class Broken(io.BytesIO):
        def read(self, size=-1):
            if self.tell():
                raise TimeoutError
            return super().read(10)

    github.answer = Broken(_zip({BIRD: _image()}))
    with pytest.raises(Failed, match=re.escape("Download interrupted. Try again.")):
        _install(frame)
    assert _store(frame[1]) == set()


@pytest.mark.parametrize("limit", ["MAX_DOWNLOAD", "MAX_UNPACKED"])
def test_a_style_that_is_too_big_is_refused(frame, github, monkeypatch, limit):
    monkeypatch.setattr(packs, limit, 10)
    with pytest.raises(Failed, match="too big"):
        _install(frame)
    assert _store(frame[1]) == set()


def test_a_zip_with_a_huge_list_of_files_is_refused_unread(frame, github, monkeypatch):
    monkeypatch.setattr(packs, "MAX_DIRECTORY", 100)
    github.answer = _zip({f"birds/{n}.webp": b"" for n in range(20)})
    monkeypatch.setattr(packs.zipfile, "ZipFile", lambda _path: pytest.fail("read"))
    with pytest.raises(Failed, match=re.escape(BROKEN)):
        _install(frame)


def test_a_full_disk_is_refused_before_the_download(frame, github, monkeypatch):
    free = 850_000_000
    monkeypatch.setattr(packs.shutil, "disk_usage", lambda _path: SimpleNamespace(free=free))
    with pytest.raises(Failed, match="Needs 2 GB, has 850 MB"):
        _install(frame)
    free = 1_999_000_000
    with pytest.raises(Failed, match=r"Needs 2 GB, has 1\.9 GB"):
        _install(frame)
    assert github.asked == []
    free = 2_000_000_000
    _install(frame)


def test_an_update_replaces_the_old_version(frame, github):
    _images, data = frame
    _install(frame)
    newer = replace(PHOTO, commit=NEW)
    assert packs.outdated(data, [newer]) == [newer]
    github.answer = _zip({"birds/parus-major.webp": _image()})
    assert _install(frame, newer) == ["Downloading", "Downloading 0 MB", "Installing"]
    assert packs.outdated(data, [newer]) == []
    assert _files(data / "artwork" / "photo") == {"birds/parus-major.webp", "pack.json"}
    assert _store(data) == {newer.version}


def test_an_installed_version_is_not_downloaded_again(frame, github):
    _install(frame)
    _install(frame, replace(PHOTO, about="Reworded"))
    assert len(github.asked) == 1


def test_the_page_changes_with_the_version(frame, github, source):
    """A new picture of a bird already on the page changes nothing else in its key."""
    images, data = frame

    def key():
        return modes.state_key(
            modes.context(birds, images, data, settings, namer("sci", "", data), (800, 480))
        )

    birds, settings = source(count=5), Settings(style="photo")
    _install(frame)
    before = key()
    assert key() == before
    _install(frame, replace(PHOTO, commit=NEW))
    assert key() != before


def test_a_new_picture_is_placed_by_its_own_shape(tmp_path):
    """The layout goes by the file's name, which an update keeps."""
    bird = tmp_path / "turdus-merula.webp"
    for changed, size in enumerate([(120, 40), (40, 120)], 1):
        bird.write_bytes(_image(size))
        os.utime(bird, (changed, changed))
        collage.render_collage([("Turdus merula", bird)], (800, 480))
    assert len(collage._layouts) == 2


# -- what is not ours ---------------------------------------------------------


@pytest.mark.parametrize("where", ["data", "images", "link"])
def test_a_folder_somebody_made_is_never_replaced_or_removed(frame, github, tmp_path, where):
    images, data = frame
    own = {"data": data / "artwork", "images": images, "link": tmp_path / "own"}[where] / "photo"
    (own / "birds").mkdir(parents=True)
    (own / "birds" / "mine.webp").write_bytes(b"mine")
    if where == "link":
        (data / "artwork").mkdir()
        (data / "artwork" / "photo").symlink_to(own)
    with pytest.raises(Failed, match="You already have a style called Photo"):
        _install(frame)
    with pytest.raises(Failed):
        packs.remove(data, "photo")
    assert (own / "birds" / "mine.webp").read_bytes() == b"mine"
    assert packs.installed(data) == {}
    assert github.asked == []


@pytest.mark.parametrize("name", ["", ".", "..", ".installed", "../data", "own"])
def test_only_an_installed_style_can_be_removed(frame, github, name):
    _images, data = frame
    _install(frame)
    (data / "artwork" / "own" / "birds").mkdir(parents=True)
    (data / "birdnet.db").write_bytes(b"detections")
    before = _files(data)
    with pytest.raises(Failed):
        packs.remove(data, name)
    assert _files(data) == before


def test_removing_a_style_takes_its_files(frame, github):
    images, data = frame
    _install(frame)
    packs.remove(data, "photo")
    assert list(available_styles(images, data)) == ["classic"]
    assert _store(data) == set()


def test_leftovers_of_an_install_cut_short_are_cleared(frame, github):
    _images, data = frame
    packs.tidy(data)
    assert not (data / "artwork").exists()  # a frame with no style installed gets no folder
    _install(frame)
    store = data / "artwork" / ".installed"
    (store / "download.zip").write_bytes(b"half")
    (store / "photo-half" / "birds").mkdir(parents=True)
    packs.tidy(data)
    assert _store(data) == {PHOTO.version}


def test_a_style_is_on_the_disk_before_its_link_turns(frame, github, monkeypatch):
    """Without waiting for the computer's other disks, which `os.sync` does."""
    flushed: set[int] = set()
    linked: list[set[int]] = []
    link = packs._link
    monkeypatch.setattr(os, "sync", lambda: pytest.fail("waits for every disk"))
    monkeypatch.setattr(os, "fsync", lambda handle: flushed.add(os.fstat(handle).st_ino))
    monkeypatch.setattr(packs, "_link", lambda *args: (linked.append(set(flushed)), link(*args)))
    _install(frame)
    store = frame[1] / "artwork" / ".installed"
    version = store / PHOTO.version
    written = {path.stat().st_ino for path in [*version.rglob("*"), version, store]}
    assert len(linked) == 1 and written <= linked[0]


@pytest.mark.parametrize(("on_folders", "installs"), [(True, True), (False, False)])
def test_only_a_file_that_cannot_be_flushed_stops_an_install(
    frame, github, monkeypatch, on_folders, installs
):
    def fsync(handle):
        if stat.S_ISDIR(os.fstat(handle).st_mode) == on_folders:
            raise OSError("no")

    monkeypatch.setattr(os, "fsync", fsync)
    if installs:
        _install(frame)
    else:
        with pytest.raises(Failed, match="Can't write"):
            _install(frame)
    assert ("photo" in available_styles(*frame)) == installs


def test_two_installs_take_turns(frame, github):
    with packs._alone(frame[1]), pytest.raises(Failed, match="Another style is being installed"):
        _install(frame)


# -- in the frame -------------------------------------------------------------


@pytest.fixture
def installer(frame, monkeypatch):
    """Installs at once rather than in a thread, so a test has nothing to wait for."""

    class Now:
        def __init__(self, target, daemon, args=()):
            self.start = lambda: target(*args)

    monkeypatch.setattr(packs.threading, "Thread", Now)
    return packs.Installer(*frame)


def _offer(monkeypatch, *offered):
    monkeypatch.setattr(packs, "_listed", (packs.time.monotonic(), list(offered)))


def test_a_new_version_installs_itself_only_with_the_switch_on(
    frame, github, installer, monkeypatch
):
    _offer(monkeypatch, PHOTO)
    installer.keep_up(auto=True)
    assert packs.installed(frame[1]) == {} and github.asked == []  # nobody asked for it

    installer.start(PHOTO)
    newer = replace(PHOTO, commit=NEW)
    _offer(monkeypatch, newer)
    installer.keep_up(auto=False)
    assert packs.installed(frame[1]) == {"photo": PHOTO}
    installer.keep_up(auto=True)
    assert packs.installed(frame[1]) == {"photo": newer}


def test_an_update_that_fails_by_itself_is_not_tried_again_at_once(
    frame, github, installer, monkeypatch
):
    installer.start(PHOTO)
    _offer(monkeypatch, replace(PHOTO, commit=NEW))
    github.answer = b"broken"
    installer.keep_up(auto=True)
    installer.keep_up(auto=True)
    assert len(github.asked) == 2  # the install and one failed update
    assert installer.errors == {}  # red is for what somebody pressed
    installer.start(replace(PHOTO, commit=NEW))
    assert installer.errors == {"photo": BROKEN}
    assert installer.working is None


def test_one_style_is_installed_at_a_time(frame, github, installer):
    installer.working = ("other", "Downloading")
    assert not installer.start(PHOTO)
    assert github.asked == []


def test_removing_a_name_that_is_not_installed_leaves_no_trace(installer):
    """Or anybody could fill the frame's memory with names."""
    assert not installer.remove("x" * 1000)
    assert installer.errors == {}


def _raising(error: Exception):
    def fail(*_args, **_kwargs):
        raise error

    return fail


def test_a_disk_that_cannot_be_written_to_is_a_reason(frame, github, monkeypatch):
    _install(frame)
    monkeypatch.setattr(Path, "unlink", _raising(OSError(30, "Read-only")))
    with pytest.raises(Failed, match="Can't write to the data folder: Read-only"):
        packs.remove(frame[1], "photo")


def test_a_data_folder_that_cannot_be_read_does_not_stop_the_start(frame, monkeypatch, caplog):
    """`service.run` tidies before its first update, so an error here would never end."""
    monkeypatch.setattr(Path, "is_dir", _raising(PermissionError(13, "no")))
    packs.tidy(frame[1])
    assert "Leftovers" in caplog.text


def _window(installer, **settings) -> str:
    return re.sub(r"\s+", " ", admin.styles(installer, Settings(**settings))["rows"])


def test_the_window_offers_what_can_be_done(frame, github, installer, monkeypatch):
    _offer(monkeypatch, PHOTO)
    window = _window(installer)
    assert "Install</button>" in window and "Remove</button>" not in window
    assert "Photos of 2 species, by quarrel" in window
    assert "Non-commercial use only" in window

    installer.start(PHOTO)
    window = _window(installer)
    assert "Install</button>" not in window and "Remove</button>" in window

    _offer(monkeypatch, replace(PHOTO, commit=NEW))
    assert "Update</button>" in _window(installer)
    assert "update available" in admin.styles(installer, Settings())["choices"]

    installer.working = ("photo", "Downloading 42 MB")
    window = _window(installer)
    assert "Downloading 42 MB" in window and "<button" not in window.split("Photo</a>")[1]


def test_an_installed_style_says_who_made_it(frame, github, source):
    """Off the record of the install, so offline and before the style names its own terms."""
    images, data = frame
    _install(frame)
    settings = Settings(style="photo")
    choices = admin.styles(packs.Installer(*frame), settings)["choices"]
    assert choices.count("<small>by quarrel</small>") == 1  # and Classic has nobody's name

    def ctx() -> modes.Context:
        return modes.context(birds, images, data, settings, namer("sci", "", data), (800, 480))

    def footer() -> str:
        return admin.info(ctx(), settings).split("<footer>")[1]

    birds = source(count=5)
    assert "Photo artwork by quarrel, Non-commercial use only" in footer()
    assert 'href="https://example.com/photo"' in footer()
    assert admin.missing_link(ctx(), []) == ("Photo artwork page", "https://example.com/photo")
    spec = data / "artwork" / "photo" / "style.json"
    spec.write_text('{"terms": "CC0", "url": "https://example.com/own"}')
    assert "Photo artwork by quarrel, CC0" in footer()
    assert 'href="https://example.com/own"' in footer()


def test_the_loop_has_the_list_read_without_waiting_for_it(frame, github, monkeypatch):
    """With nothing installed too, or the first style on the list would never be offered."""
    reads = []

    class Later:
        def __init__(self, target, daemon):
            self.start = lambda: reads.append(target)

    monkeypatch.setattr(packs.threading, "Thread", Later)
    github.answer = json.dumps({"styles": [asdict(PHOTO)]}).encode()
    installer = packs.Installer(*frame)
    installer.keep_up(auto=False)
    installer.keep_up(auto=False)
    assert len(reads) == 1 and github.asked == []
    reads[0]()
    assert packs.any_to_show(frame[1])
    installer.keep_up(auto=False)
    assert len(reads) == 1  # it is fresh
    monkeypatch.setattr(packs, "_listed", (packs.time.monotonic() - 4000, [PHOTO]))
    installer.keep_up(auto=False)
    assert len(reads) == 2


def test_more_styles_is_there_only_when_it_has_something_in_it(frame, github, source):
    images, data = frame
    ctx = modes.context(source(), images, data, Settings(), namer("sci", "", data), (800, 480))

    def reads(*offered) -> bool:
        github.answer = json.dumps({"styles": [asdict(pack) for pack in offered]}).encode()
        packs.listed(max_age=0)
        page = str(admin.page(ctx, Settings(), Status(), (800, 480), True, data))
        assert ('id="more-styles"' in page) == packs.any_to_show(data)
        return packs.any_to_show(data)

    assert not packs.any_to_show(data)  # not read yet
    assert not reads()
    assert reads(PHOTO)
    github.answer = OSError("offline")
    packs.listed(max_age=0)
    assert packs.any_to_show(data)  # it says there why it is empty
    github.answer = _zip({BIRD: _image()})
    _install(frame)
    assert reads()  # taken off the list, but still here to remove
    packs.remove(data, "photo")
    assert not reads()
    assert "No styles to install right now." in _window(packs.Installer(*frame))


def test_the_window_works_offline(frame, github, installer, monkeypatch):
    installer.start(PHOTO)
    monkeypatch.setattr(packs, "_listed", (packs.time.monotonic(), None))
    monkeypatch.setattr(admin.hostinfo, "online", lambda: (False, ""))
    window = _window(installer)
    assert "Connect the frame to the internet to see more styles." in window
    assert "Remove</button>" in window and "Update</button>" not in window
    monkeypatch.setattr(admin.hostinfo, "online", lambda: (True, ""))
    assert "Can&#39;t load more styles right now. Try again later." in _window(installer)


def test_the_window_says_a_name_is_taken(frame, installer, monkeypatch):
    (frame[1] / "artwork" / "photo" / "birds").mkdir(parents=True)
    _offer(monkeypatch, PHOTO)
    window = _window(installer)
    assert "You already have a style called Photo. Rename or delete its folder" in window
    assert "<button" not in window


# -- the command --------------------------------------------------------------


def _command(monkeypatch, frame, *answers) -> str:
    images, data = frame
    waiting = iter(answers)
    monkeypatch.setattr("builtins.input", lambda _question: next(waiting))
    return packs._choose(images, data).strip()


def test_the_command_installs_updates_and_removes(frame, github, monkeypatch, capsys):
    _offer(monkeypatch, PHOTO)
    assert _command(monkeypatch, frame, "") == "Nothing changed."
    assert _command(monkeypatch, frame, "2") == "Nothing changed."
    assert "1. Photo - Photos of 2 species, by quarrel" in capsys.readouterr().out
    assert _command(monkeypatch, frame, "1") == "Photo is installed."

    newer = replace(PHOTO, commit=NEW)
    _offer(monkeypatch, newer)
    assert _command(monkeypatch, frame, "1", "u") == "Photo is updated."
    assert packs.installed(frame[1]) == {"photo": newer}
    assert _command(monkeypatch, frame, "1", "") == "Nothing changed."
    assert _command(monkeypatch, frame, "1", "y") == "Photo is removed."
    assert packs.installed(frame[1]) == {}
