"""Route invariants: what the kiosk and the admin actually get over the wire."""

from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import logging
import re
import socket
import struct
import threading
import time
import urllib.parse
import urllib.request
from dataclasses import replace
from datetime import datetime, timedelta
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urljoin

import pytest
from PIL import Image

from fugleramme import api, birdweather, fake
from fugleramme.api import ApiSource
from fugleramme.modes import Art, Bird, Credit, Listing
from fugleramme.settings import Settings, SettingsStore
from fugleramme.status import Status
from fugleramme.web import LOGIN, LOGOUT, STATIC_DIR, admin, base_path, server

SETTINGS = "s.json"
PASSWORD = "wren-house"


def _serve(tmp_path, source, store=None, panel=None, status=None, setup=None):
    """A served frame with artwork for two of the fake's species."""
    style = tmp_path / "images" / "classic"
    (style / "birds").mkdir(parents=True)
    for key in ("turdus-merula", "parus-major"):
        Image.new("RGBA", (120, 90), (40, 40, 40, 255)).save(style / "birds" / f"{key}.png")

    handler = server.make_handler(
        source,
        tmp_path / "images",
        store or SettingsStore(tmp_path / SETTINGS),
        panel,
        status or Status(),
        setup,
    )
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=lambda: httpd.serve_forever(poll_interval=0.01), daemon=True).start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}"
    finally:
        httpd.shutdown()


@pytest.fixture
def frame(tmp_path, source):
    yield from _serve(tmp_path, source(count=40, seed=0))


@pytest.fixture
def stranded(tmp_path, source):
    """The same frame over a detector that will not answer."""
    yield from _serve(tmp_path, source(down=True))


@pytest.fixture
def locked(tmp_path, source):
    """The same frame with a password on the admin (#52)."""
    store = SettingsStore(
        tmp_path / SETTINGS, Settings(admin_password=PASSWORD, require_sign_in=True)
    )
    yield from _serve(tmp_path, source(count=40, seed=0), store=store)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """The 303 is the answer we want: it carries the session cookie."""

    def redirect_request(self, *args, **kwargs):
        return None


def _fetch(
    url: str,
    method: str = "GET",
    headers: dict | None = None,
    data: bytes | None = None,
    follow: bool = True,
):
    request = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    open_it = urllib.request.urlopen if follow else urllib.request.build_opener(_NoRedirect).open
    try:
        with open_it(request, timeout=10) as response:
            return response.status, dict(response.headers), response.read()
    except urllib.error.HTTPError as error:
        return error.status, dict(error.headers), error.read()


def _post(url: str, fields: dict, headers: dict | None = None):
    body = urllib.parse.urlencode(fields).encode()
    return _fetch(url, "POST", headers, data=body, follow=False)


def _signed_in(base: str, password: str = PASSWORD) -> dict:
    """What a browser holds after the login form: the session cookie, as a header."""
    _status, headers, _body = _post(base + LOGIN, {"password": password})
    return {"Cookie": headers["Set-Cookie"].split(";")[0]}


def _attempts(handler) -> dict:
    """The limiter's table, through the closure make_handler keeps it in."""
    cells = handler._throttled.__code__.co_freevars
    return handler._throttled.__closure__[cells.index("attempts")].cell_contents


BROWSER = {"Accept": "text/html,application/xhtml+xml"}


@pytest.mark.parametrize(
    "route,content_type",
    [
        ("/", "text/html; charset=utf-8"),
        ("/index.html", "text/html; charset=utf-8"),
        ("/plain", "text/html; charset=utf-8"),
        ("/admin.css", "text/css; charset=utf-8"),
        ("/admin/main.js", "text/javascript; charset=utf-8"),
        ("/admin", "text/html; charset=utf-8"),
        ("/collage.png", "image/png"),
        ("/preview.png", "image/png"),
        ("/state", "application/json"),
        ("/species", "application/json"),
        ("/update", "application/json"),
        ("/health", "text/plain"),
    ],
)
def test_every_route_answers_with_what_it_promises(frame, route, content_type):
    status, headers, body = _fetch(frame + route)
    assert status == 200
    assert headers["Content-Type"] == content_type
    assert len(body) == int(headers["Content-Length"]) > 0


PACK = server.packs.Pack(
    id="photo",
    about="Photos",
    by="quarrel",
    description="Photos",
    terms="Free",
    url="https://example.com",
    repo="quarrel/artwork-photo",
    commit="a" * 40,
    megabytes=1,
)


def _failing(*_args):
    raise server.packs.Failed("No luck")


def test_styles_are_installed_and_removed_over_the_admin(frame, monkeypatch):
    done = []
    monkeypatch.setattr(server.packs, "listed", lambda max_age=0: [PACK])
    monkeypatch.setattr(server.packs.Installer, "start", lambda _self, pack: done.append(pack))
    monkeypatch.setattr(server.packs.Installer, "remove", lambda _self, name: done.append(name))
    for fields in (
        {"action": "install", "style": "photo"},
        {"action": "install", "style": "https://example.com/evil.zip"},  # not on the list
        {"action": "remove", "style": "photo"},
    ):
        status, _headers, body = _post(frame + "/styles", fields)
        assert status == 200
        assert set(json.loads(body)) == {"rows", "choices", "working"}
    assert done == [PACK, "photo"]


def test_removing_the_style_in_use_does_not_wait_for_it_to_come_back(tmp_path, source, monkeypatch):
    """Left in the settings, it would be on the page again the moment it is installed."""
    monkeypatch.setattr(server.packs.Installer, "remove", lambda _self, name: name == "photo")
    store = SettingsStore(tmp_path / SETTINGS, Settings(style="photo"))
    for frame in _serve(tmp_path, source(count=5), store=store):
        _post(frame + "/styles", {"action": "remove", "style": "other"})
        assert store.get().style == "photo"
        _post(frame + "/styles", {"action": "remove", "style": "photo"})
        assert store.get().style == ""


def test_a_failed_install_is_explained_once_the_window_is_opened(frame, monkeypatch):
    """The window may have been closed when it failed."""
    monkeypatch.setattr(server.packs, "listed", lambda max_age=0: [PACK])
    monkeypatch.setattr(server.packs, "last_listed", lambda: [PACK])
    monkeypatch.setattr(server.packs, "install", _failing)
    _post(frame + "/styles", {"action": "install", "style": "photo"})
    while json.loads(_fetch(frame + "/styles")[2])["working"]:
        pass
    assert b"No luck" in _fetch(frame + "/styles?fresh")[2]
    assert b"No luck" not in _fetch(frame + "/styles?fresh")[2]


def test_only_opening_the_window_asks_for_the_list(frame, monkeypatch):
    asked = []
    monkeypatch.setattr(server.packs, "listed", lambda max_age: asked.append(max_age))
    _fetch(frame + "/styles")
    assert asked == []
    _fetch(frame + "/styles?fresh")
    assert asked == [60]


def test_an_unknown_route_is_a_404(frame):
    assert _fetch(frame + "/nope")[0] == 404


def test_a_page_that_cannot_reach_the_detector_says_so(stranded):
    """A 503 the kiosk retries past, not a blank page it would swap onto the glass."""
    for route in ("/collage.png", "/preview.png", "/state", "/species"):
        status, _headers, body = _fetch(stranded + route)
        assert status == 503
        assert b"detector unavailable" in body


def test_the_admin_still_renders_with_the_detector_gone(stranded):
    status, _headers, body = _fetch(stranded + "/admin")
    assert status == 200
    assert b"detector unreachable" in body


def _raw(url: str, request: str | bytes) -> tuple[str, bytes]:
    """One request down a socket of our own: an HTTP client discards a HEAD body
    for us, so nothing above this level can prove the server withheld it. Bytes
    for a request no str would survive."""
    host, port = url.removeprefix("http://").split(":")
    with socket.create_connection((host, int(port)), timeout=10) as sock:
        sock.sendall(request if isinstance(request, bytes) else request.encode())
        chunks = iter(lambda: sock.recv(4096), b"")  # HTTP/1.0: read to close
        head, _, body = b"".join(chunks).partition(b"\r\n\r\n")
    return head.decode(), body


def test_head_answers_with_the_headers_and_no_body(frame):
    for route in ("/admin.css", "/admin", "/collage.png"):
        head, body = _raw(frame, f"HEAD {route} HTTP/1.0\r\n\r\n")
        assert "200 OK" in head
        assert body == b""
        declared = int(re.search(r"Content-Length: (\d+)", head).group(1))
        assert declared == len(_fetch(frame + route)[2]) > 0


def test_an_unchanged_page_revalidates_to_304(frame):
    """The kiosk re-requests the collage on every swap; only the ETag keeps it
    from re-downloading a megabyte it already holds."""
    for route in ("/collage.png", "/admin.css"):
        etag = _fetch(frame + route)[1]["ETag"]
        status, _, body = _fetch(frame + route, headers={"If-None-Match": etag})
        assert status == 304 and body == b""


def test_the_preview_reads_an_unsaved_form_without_saving_it(frame, tmp_path):
    saved = json.loads(_fetch(frame + "/species")[2])
    edited = json.loads(_fetch(frame + "/species?mode=latest")[2])

    assert saved["count"] > 1  # the collage: every species in the window
    assert edited["count"] == 1  # the latest bird alone

    _fetch(frame + "/preview.png?mode=latest&rotation=90")
    assert not (tmp_path / SETTINGS).exists()  # only a POST may write


def _size(body: bytes) -> tuple[int, int]:
    return Image.open(io.BytesIO(body)).size


def test_the_preview_shows_the_panel_s_page_and_the_kiosk_its_own(tmp_path, source):
    """Unlocked, the two pages differ (#147); the admin previews what is on the
    glass, in the panel's shape at the web height."""
    store = SettingsStore(
        tmp_path / SETTINGS, Settings(web_lock=False, web_aspect="16:9", web_resolution="720p")
    )
    panel = SimpleNamespace(resolution=(800, 480))
    for base in _serve(tmp_path, source(count=40, seed=0), store=store, panel=panel):
        assert _size(_fetch(base + "/collage.png")[2]) == (1280, 720)
        assert _size(_fetch(base + "/preview.png")[2]) == (1200, 720)
        assert _size(_fetch(base + "/preview.png?rotation=90")[2]) == (720, 1200)


def test_with_no_panel_the_preview_is_the_kiosk_s_page(frame):
    assert _size(_fetch(frame + "/preview.png")[2]) == _size(_fetch(frame + "/collage.png")[2])
    assert _size(_fetch(frame + "/preview.png?web_aspect=16:9")[2]) == (1920, 1080)


def _dithered(index: int) -> Image.Image:
    return Image.new("P", (1600, 1200), index)


@pytest.fixture
def ext_eink_panel(tmp_path, source):
    """A frame with no Inky Impression, driving an external e-ink panel over /frame.e6."""
    store = SettingsStore(tmp_path / SETTINGS, Settings(external_panel=True))
    status = Status()
    for base in _serve(tmp_path, source(count=40, seed=0), store=store, status=status):
        yield SimpleNamespace(base=base, store=store, status=status)


def test_the_e6_page_is_not_there_until_it_is_switched_on(frame):
    assert _fetch(frame + "/frame.e6")[0] == 404


def test_the_e6_page_waits_for_the_loop_s_first_render(ext_eink_panel):
    assert _fetch(ext_eink_panel.base + "/frame.e6")[0] == 503


def test_the_e6_page_is_the_loop_s_frame_packed(ext_eink_panel):
    ext_eink_panel.status.frame = (_dithered(1), 0)
    status, headers, body = _fetch(ext_eink_panel.base + "/frame.e6")

    assert status == 200
    assert headers["Content-Type"] == "application/octet-stream"
    assert body[:4] == b"E6F1" and len(body) == 20 + 960_000


def test_a_changed_panel_refresh_reaches_the_e6_header(ext_eink_panel):
    """Panel refresh rides in the packed header, so a change to it alone has to
    repack: the panel sleeps by it and would otherwise never hear the new one."""
    ext_eink_panel.status.frame = (_dithered(1), 0)
    etag = _fetch(ext_eink_panel.base + "/frame.e6")[1]["ETag"]

    ext_eink_panel.store.update(refresh_minutes=30)
    status, headers, body = _fetch(
        ext_eink_panel.base + "/frame.e6", headers={"If-None-Match": etag}
    )

    assert status == 200 and headers["ETag"] != etag
    assert body[7] == 30


def test_an_unchanged_e6_page_revalidates_to_304_and_a_new_one_does_not(ext_eink_panel):
    """The ESP polls on a battery: an unchanged page must cost it no download and
    no refresh."""
    ext_eink_panel.status.frame = (_dithered(1), 0)
    etag = _fetch(ext_eink_panel.base + "/frame.e6")[1]["ETag"]
    assert _fetch(ext_eink_panel.base + "/frame.e6", headers={"If-None-Match": etag})[0] == 304

    ext_eink_panel.status.frame = (_dithered(0), 0)
    status, headers, _body = _fetch(
        ext_eink_panel.base + "/frame.e6", headers={"If-None-Match": etag}
    )
    assert status == 200 and headers["ETag"] != etag


def test_switching_the_e6_page_off_takes_it_away_without_a_restart(ext_eink_panel):
    ext_eink_panel.status.frame = (_dithered(1), 0)
    ext_eink_panel.store.update(external_panel=False)
    assert _fetch(ext_eink_panel.base + "/frame.e6")[0] == 404


def test_the_e6_page_is_open_like_the_kiosk(tmp_path, source):
    store = SettingsStore(
        tmp_path / SETTINGS,
        Settings(external_panel=True, admin_password=PASSWORD, require_sign_in=True),
    )
    status = Status(frame=(_dithered(1), 0))
    for base in _serve(tmp_path, source(count=40, seed=0), store=store, status=status):
        assert _fetch(base + "/frame.e6")[0] == 200


def test_the_png_page_is_the_loop_s_frame_in_the_panel_s_native_orientation(ext_eink_panel):
    """What a panel driven through inky pushes unrotated."""
    ext_eink_panel.status.frame = (Image.new("P", (1200, 1600), 2), 90)
    status, headers, body = _fetch(ext_eink_panel.base + "/frame.png")

    image = Image.open(io.BytesIO(body))
    assert status == 200 and headers["Content-Type"] == "image/png"
    assert (image.mode, image.size) == ("P", (1600, 1200))


def test_a_portrait_pick_gets_the_png_page_as_a_portrait_picture(ext_eink_panel):
    """The portrait page goes out as drawn, and a new pick repacks a frame that has not moved."""
    page = Image.new("P", (1200, 1600), 1)
    page.putpalette([0, 0, 0, 255, 255, 255, 255, 255, 0])  # or the PNG merges the indices
    page.putpixel((0, 0), 2)  # the page's top left
    ext_eink_panel.store.update(rotation=90)
    ext_eink_panel.status.frame = (page, 90)
    assert _size(_fetch(ext_eink_panel.base + "/frame.png")[2]) == (1600, 1200)

    ext_eink_panel.store.update(external_panel_size="13.3-portrait")
    picture = Image.open(io.BytesIO(_fetch(ext_eink_panel.base + "/frame.png")[2]))
    assert picture.size == (1200, 1600) and picture.getpixel((0, 0)) == 2


def test_the_png_page_follows_the_e6_page_s_switch_and_first_render(ext_eink_panel):
    assert _fetch(ext_eink_panel.base + "/frame.png")[0] == 503
    ext_eink_panel.store.update(external_panel=False)
    assert _fetch(ext_eink_panel.base + "/frame.png")[0] == 404


def test_an_unchanged_png_page_revalidates_to_304(ext_eink_panel):
    ext_eink_panel.status.frame = (_dithered(1), 0)
    etag = _fetch(ext_eink_panel.base + "/frame.png")[1]["ETag"]
    ext_eink_panel.store.update(refresh_minutes=30)  # in e6's header, not in a PNG
    assert _fetch(ext_eink_panel.base + "/frame.png", headers={"If-None-Match": etag})[0] == 304


BLACKBIRD = Bird(1, ("Common Blackbird",), "Turdus merula", False, None)


def test_the_frame_json_is_what_the_loop_s_page_shows(ext_eink_panel):
    ext_eink_panel.status.rendered(
        (_dithered(1), 0),
        Listing(
            (
                Bird(
                    1, ("Common Blackbird", "Amsel"), "Turdus merula", True, Credit("Gould", None)
                ),
                Bird(None, ("Great Tit",), "Parus major", False, None),
            ),
            border=Art(Credit("Warby", "https://example.org/oak")),
        ),
    )
    status, headers, body = _fetch(ext_eink_panel.base + "/frame.json")

    assert status == 200
    assert headers["Content-Type"] == "application/json"
    assert json.loads(body) == {
        "birds": [
            {
                "number": 1,
                "names": ["Common Blackbird", "Amsel"],
                "scientific_name": "Turdus merula",
                "new": True,
                "credit": {"name": "Gould", "url": None},
            },
            {
                "number": None,
                "names": ["Great Tit"],
                "scientific_name": "Parus major",
                "new": False,
                "credit": None,
            },
        ],
        "perch": None,
        "border": {"credit": {"name": "Warby", "url": "https://example.org/oak"}},
    }


def test_the_frame_json_revalidates_and_changes_with_the_birds(ext_eink_panel):
    page = (_dithered(1), 0)
    ext_eink_panel.status.rendered(page, Listing((BLACKBIRD,)))
    etag = _fetch(ext_eink_panel.base + "/frame.json")[1]["ETag"]
    status, _headers, body = _fetch(
        ext_eink_panel.base + "/frame.json", headers={"If-None-Match": etag}
    )
    assert status == 304 and body == b""

    ext_eink_panel.status.rendered(
        page, Listing((BLACKBIRD, Bird(2, ("Great Tit",), "Parus major", False, None)))
    )
    status, headers, body = _fetch(
        ext_eink_panel.base + "/frame.json", headers={"If-None-Match": etag}
    )
    assert status == 200 and headers["ETag"] != etag
    assert [bird["number"] for bird in json.loads(body)["birds"]] == [1, 2]


def test_the_frame_json_waits_for_the_loop_s_first_page(ext_eink_panel):
    status, headers, body = _fetch(ext_eink_panel.base + "/frame.json")
    assert (status, body) == (503, b"no page rendered yet")
    assert headers["Fugleramme-Rotation"] == "0"

    ext_eink_panel.status.rendered((_dithered(1), 0), Listing())  # a page with nothing on it
    assert _fetch(ext_eink_panel.base + "/frame.json")[0] == 200


def test_the_frame_json_is_404_without_any_panel(tmp_path, source):
    status = Status()
    for base in _serve(tmp_path, source(count=4, seed=0), status=status):
        status.rendered((_dithered(1), 0), Listing((BLACKBIRD,)))
        code, headers, _body = _fetch(base + "/frame.json")
        assert code == 404
        assert headers["Fugleramme-Rotation"] == "0"


def test_the_frame_json_is_served_with_an_inky_and_the_external_panel_off(tmp_path, source):
    panel = SimpleNamespace(resolution=(800, 480))
    status = Status()
    for base in _serve(tmp_path, source(count=4, seed=0), panel=panel, status=status):
        status.rendered((_dithered(1), 0), Listing((BLACKBIRD,)))
        code, _headers, body = _fetch(base + "/frame.json")
        assert code == 200
        assert [bird["number"] for bird in json.loads(body)["birds"]] == [1]


def test_the_frame_json_is_open_like_the_kiosk(tmp_path, source):
    store = SettingsStore(
        tmp_path / SETTINGS,
        Settings(external_panel=True, admin_password=PASSWORD, require_sign_in=True),
    )
    status = Status()
    for base in _serve(tmp_path, source(count=4, seed=0), store=store, status=status):
        status.rendered((_dithered(1), 0), Listing((BLACKBIRD,)))
        assert _fetch(base + "/frame.json")[0] == 200


def test_the_collage_json_of_an_empty_page_has_its_perch(tmp_path, source):
    perches = tmp_path / "images" / "classic" / "perches"
    perches.mkdir(parents=True)
    Image.new("RGBA", (120, 90), (40, 40, 40, 255)).save(perches / "oak-shoot.png")
    for base in _serve(tmp_path, source(rows=[])):
        listed = json.loads(_fetch(base + "/collage.json")[2])
        assert listed == {"birds": [], "perch": {"credit": None}, "border": None}


def test_the_collage_json_lists_the_web_page_s_birds_without_a_panel(tmp_path, source):
    store = SettingsStore(tmp_path / SETTINGS, Settings(name_key=True))
    for base in _serve(tmp_path, source(count=40, seed=0), store=store):
        code, headers, body = _fetch(base + "/collage.json")
        assert (code, headers["Content-Type"]) == (200, "application/json")
        birds = json.loads(body)["birds"]
        assert [bird["number"] for bird in birds] == list(range(1, len(birds) + 1))
        assert birds and set(birds[0]) == {"number", "names", "scientific_name", "new", "credit"}
        etag = {"If-None-Match": headers["ETag"]}
        assert _fetch(base + "/collage.json", headers=etag)[0] == 304


def test_with_the_e6_page_on_the_frame_is_laid_out_for_a_13_inch_panel(ext_eink_panel):
    """No Inky Impression connected, but a panel all the same: its edges, and a preview
    in its shape."""
    page = _fetch(ext_eink_panel.base + "/admin")[2].decode()
    assert 'name="margin_top"' in page
    assert "not detected" in page  # the Inky row still tells the truth
    assert _size(_fetch(ext_eink_panel.base + "/preview.png")[2]) == (1440, 1080)


def test_the_picked_panel_size_lays_out_the_page_and_its_e6(ext_eink_panel):
    ext_eink_panel.store.update(external_panel_size="7.3")
    assert _size(_fetch(ext_eink_panel.base + "/preview.png")[2]) == (1800, 1080)

    ext_eink_panel.status.frame = (Image.new("P", (480, 800), 1), 90)
    assert _size(_fetch(ext_eink_panel.base + "/frame.png")[2]) == (800, 480)
    status, _headers, body = _fetch(ext_eink_panel.base + "/frame.e6")
    assert status == 200
    assert struct.unpack_from("<HHI", body, 8) == (800, 480, 192_000)


def test_the_7_5_inch_panel_size_lays_out_the_page_and_its_e6(ext_eink_panel):
    ext_eink_panel.store.update(external_panel_size="7.5")
    assert _size(_fetch(ext_eink_panel.base + "/preview.png")[2]) == (1843, 1080)

    ext_eink_panel.status.frame = (Image.new("P", (1024, 600), 1), 0)
    assert _size(_fetch(ext_eink_panel.base + "/frame.png")[2]) == (1024, 600)
    status, _headers, body = _fetch(ext_eink_panel.base + "/frame.e6")
    assert status == 200
    assert struct.unpack_from("<HHI", body, 8) == (1024, 600, 307_200)
    assert len(body) == 20 + 307_200


def test_the_e6_page_is_not_there_for_a_panel_it_cannot_pack(ext_eink_panel):
    ext_eink_panel.store.update(external_panel_size="4")
    ext_eink_panel.status.frame = (Image.new("P", (640, 400), 1), 0)

    status, headers, body = _fetch(ext_eink_panel.base + "/frame.e6")
    assert status == 404 and b'7.3", 7.5" and 13.3"' in body
    assert headers["Fugleramme-Rotation"] == "0"


@pytest.mark.parametrize("route", ["/frame.e6", "/frame.png"])
def test_every_answer_to_an_external_panel_carries_the_rotation_and_time(ext_eink_panel, route):
    url = ext_eink_panel.base + route
    ext_eink_panel.store.update(rotation=90)

    def answer(headers: dict | None = None) -> tuple[int, str]:
        status, sent, _body = _fetch(url, headers=headers)
        sent_at = datetime.fromisoformat(sent["Fugleramme-Time"])
        assert sent_at.utcoffset() == datetime.now().astimezone().utcoffset()
        assert abs((datetime.now().astimezone() - sent_at).total_seconds()) < 5
        return status, sent["Fugleramme-Rotation"]

    assert answer() == (503, "90")

    ext_eink_panel.status.frame = (Image.new("P", (1200, 1600), 1), 90)
    assert answer() == (200, "90")
    etag = _fetch(url)[1]["ETag"]
    assert answer({"If-None-Match": etag}) == (304, "90")

    ext_eink_panel.store.update(external_panel=False, rotation=270)
    assert answer() == (404, "270")


@pytest.mark.parametrize("route", ["/collage.png", "/health"])
def test_the_client_headers_are_only_on_the_external_panel_s_pages(ext_eink_panel, route):
    ext_eink_panel.status.frame = (_dithered(1), 0)
    status, headers, _body = _fetch(ext_eink_panel.base + route)
    assert status == 200 and "Fugleramme-Rotation" not in headers
    assert "Fugleramme-Time" not in headers


def test_the_preview_follows_this_frame_s_inky_whatever_the_external_size(tmp_path, source):
    store = SettingsStore(
        tmp_path / SETTINGS, Settings(external_panel=True, external_panel_size="4")
    )
    panel = SimpleNamespace(resolution=(800, 480))
    for base in _serve(tmp_path, source(count=40, seed=0), store=store, panel=panel):
        assert _size(_fetch(base + "/preview.png")[2]) == (1800, 1080)


def test_the_admin_form_switches_the_e6_page(frame, tmp_path):
    fields = {"checkboxes": "external_panel", "external_panel": "on"}
    _post(frame + "/admin", fields)
    assert json.loads((tmp_path / SETTINGS).read_text())["external_panel"] is True
    _post(frame + "/admin", {"checkboxes": "external_panel"})
    assert json.loads((tmp_path / SETTINGS).read_text())["external_panel"] is False


def test_the_species_listing_marks_what_the_collage_cannot_draw(frame):
    body = json.loads(_fetch(frame + "/species")[2])
    assert 'class="noart"' in body["html"]
    assert body["html"].count("<li") == body["count"]


def test_the_connection_test_answers_over_the_wire(frame):
    body = urllib.parse.urlencode({"detector_url": "http://127.0.0.1:1"}).encode()
    request = urllib.request.Request(frame + "/detector", data=body, method="POST")
    with urllib.request.urlopen(request, timeout=10) as response:
        answer = json.loads(response.read())
    assert answer["state"] == "unreachable"


def test_a_save_to_another_address_leaves_the_stored_password_behind(tmp_path, source):
    saved = Settings(detector_url="http://pi:8090", detector_password="hunter2")
    store = SettingsStore(tmp_path / SETTINGS, saved)
    for base in _serve(tmp_path, source(count=40, seed=0), store=store):
        assert _post(base + "/admin", {"detector_url": "http://elsewhere:8090"})[0] == 303
        assert store.get().detector_url == "http://elsewhere:8090"
        assert store.get().detector_password == ""


def test_the_search_answers_with_stations_or_why_there_are_none(frame, detector, monkeypatch):
    url, _httpd = detector(birdweather=True)
    monkeypatch.setattr(birdweather, "BIRDWEATHER_SITE", url)
    _status, _headers, body = _fetch(frame + "/stations?lat=59.9&lon=10.7")
    assert [station["id"] for station in json.loads(body)["stations"]] == [fake.STATION_ID]
    _status, _headers, body = _fetch(frame + "/stations?lat=0&lon=0")
    assert json.loads(body) == {"stations": [], "text": "No active stations within 400 km."}
    monkeypatch.setattr(birdweather, "BIRDWEATHER_SITE", "http://127.0.0.1:1")
    _status, _headers, body = _fetch(frame + "/stations?lat=0&lon=0")
    assert json.loads(body)["text"].startswith("BirdWeather unreachable")
    assert _fetch(frame + "/stations?lat=north")[0] == 400


def test_the_kiosk_holds_its_last_page_when_the_detector_goes_away(tmp_path, detector, monkeypatch):
    """The kiosk mirrors the glass, so a blip must not blank every viewer with a
    broken image."""
    monkeypatch.setattr(api, "_TTL", 0)  # or the cached answer, not the hold, is what passes
    monkeypatch.setattr(api, "_HOLD", 0)
    url, fake = detector(count=40, seed=0)
    for base in _serve(tmp_path, ApiSource(url)):
        status, _headers, page = _fetch(base + "/collage.png")
        assert status == 200
        birds = _fetch(base + "/collage.json")[2]

        fake.shutdown()
        fake.server_close()
        assert _fetch(base + "/species")[0] == 503  # the detector really is gone

        status, _headers, held = _fetch(base + "/collage.png")
        assert (status, held) == (200, page)
        assert _fetch(base + "/collage.json")[::2] == (200, birds)


def test_an_emptied_field_clears_the_setting(frame, tmp_path):
    """ "None" for the second language and a cleared credential both post blank,
    and a dropped blank reads as "field absent, keep what is saved"."""
    store = SettingsStore(tmp_path / SETTINGS)

    def post(**fields):
        body = urllib.parse.urlencode(fields).encode()
        request = urllib.request.Request(frame + "/admin", data=body, method="POST")
        with urllib.request.urlopen(request, timeout=10):
            pass
        return store.get()

    assert post(mode="collage", secondary_language="nb").secondary_language == "nb"
    assert post(mode="collage", secondary_language="").secondary_language == ""

    saved = post(detector_url="http://127.0.0.1:1", detector_username="bird")
    assert saved.detector_username == "bird"
    assert post(detector_url="http://127.0.0.1:1", detector_username="").detector_username == ""


def test_a_station_typed_as_birdnet_go_s_address_is_refused(frame, tmp_path):
    """Refused and said so, rather than saved into a frame that reads nothing."""
    store = SettingsStore(tmp_path / SETTINGS)
    station = "https://app.birdweather.com/stations/31086"
    fields = {"detector_kind": "birdnet-go", "detector_url": station}

    status, headers, _body = _post(frame + "/admin", fields)
    assert (status, headers["Location"]) == (303, "/admin?refused=birdnet-go&stations=")
    assert store.get().detector_url == Settings().detector_url

    _status, _headers, page = _fetch(frame + headers["Location"])
    assert b"Not saved. That is a BirdWeather station." in page


def test_a_refused_station_is_named_on_the_page_it_comes_back_to(frame, tmp_path):
    rows = [("detector_station", "31086"), ("detector_station", "nest box")]
    status, headers, _body = _post(frame + "/admin", [("detector_kind", "birdweather"), *rows])
    assert status == 303 and headers["Location"].startswith("/admin?refused=birdweather&")
    assert SettingsStore(tmp_path / SETTINGS).get().detector_station == ""

    _status, _headers, page = _fetch(frame + headers["Location"])
    assert b"Not saved. &#34;nest box&#34; is not a BirdWeather station." in page


def test_a_station_is_saved_from_its_id(frame, tmp_path):
    store = SettingsStore(tmp_path / SETTINGS)
    status, headers, _body = _post(
        frame + "/admin", {"detector_kind": "birdweather", "detector_station": "31086"}
    )
    assert (status, headers["Location"]) == (303, "/admin")
    saved = store.get()
    assert (saved.detector_kind, saved.detector_station, saved.detector_url) == (
        "birdweather",
        "https://app.birdweather.com/stations/31086",
        Settings().detector_url,  # BirdNET-Go's, kept for a switch back
    )


def test_a_detector_that_stays_away_is_reported_once(stranded, caplog):
    """The kiosk polls every few seconds, so one warning per failed request would
    fill the journal for as long as the detector is gone."""
    with caplog.at_level(logging.WARNING, logger="fugleramme.web.server"):
        for _ in range(8):
            assert _fetch(stranded + "/state")[0] == 503

    assert len(caplog.records) == 1


def test_pointing_at_another_detector_drops_the_held_page(tmp_path, detector, monkeypatch):
    """Holding a page through a blip is the point of it, but after a deliberate
    switch that page is another station's birds, not a stale copy of ours."""
    monkeypatch.setattr(api, "_TTL", 0)
    monkeypatch.setattr(api, "_HOLD", 0)
    url, fake = detector(count=40, seed=0)
    store = SettingsStore(tmp_path / SETTINGS, Settings(detector_url=url))

    for base in _serve(tmp_path, api.Configured(store), store=store):
        assert _fetch(base + "/collage.png")[0] == 200

        store.update(detector_url="http://127.0.0.1:1")
        assert _fetch(base + "/collage.png")[0] == 503

        store.update(detector_url=url)
        assert _fetch(base + "/collage.png")[0] == 200

        fake.shutdown()  # the same detector going quiet still holds
        fake.server_close()
        assert _fetch(base + "/collage.png")[0] == 200


def test_every_route_is_either_the_kiosk_or_behind_the_password(tmp_path, source):
    """The gate is only as good as its list: a route added to the admin and
    forgotten here would serve strangers with the whole suite still green."""
    handler = server.make_handler(
        source(),
        tmp_path,
        SettingsStore(tmp_path / SETTINGS),
        None,
        Status(),
    )
    known = set(server.FILES) | set(handler.ROUTES) | {"/detector", "/mat-test"}  # POST-only
    scripts = {route for route in server.FILES if route.startswith("/admin/")}
    assert scripts and known - server.GATED - scripts == {
        "/",
        "/index.html",
        "/plain",
        "/admin.css",
        "/apple-touch-icon.png",
        "/icon-512.png",
        "/favicon.png",
        "/manifest.webmanifest",
        "/collage.png",
        "/collage.json",
        "/frame.json",
        "/frame.e6",
        "/frame.png",
        "/state",
        "/info",
        "/paper.png",
        "/title.ttf",
        "/health",
    }


def test_a_post_route_nobody_listed_is_behind_the_password(locked):
    """`do_POST` is a chain of ifs, so the test above cannot see a route added to it. An
    unknown one stands in: closed to a stranger, and only then not found."""
    assert _post(locked + "/new-route", {})[0] == 401
    assert _post(locked + "/new-route", {}, _signed_in(locked))[0] == 404


def test_a_password_sends_a_browser_to_the_login_page(locked):
    """The frame's own page, never the browser's credential prompt: the door has
    to look like the product it opens."""
    for route in sorted(server.GATED):
        status, headers, _body = _fetch(locked + route, headers=BROWSER, follow=False)
        assert (status, headers["Location"]) == (303, LOGIN)
        assert "WWW-Authenticate" not in headers

    # The admin's own fetches are not browsing: they get an answer, not a page.
    assert _fetch(locked + "/species")[0] == 401
    assert _fetch(locked + LOGIN, headers=BROWSER)[0] == 200


def test_a_password_leaves_the_kiosk_open(locked):
    """The kiosk is the product: a password must not shut strangers out of the birds."""
    for route in (
        "/",
        "/plain",
        "/collage.png",
        "/state",
        "/info",
        "/paper.png",
        "/admin.css",
        "/health",
        "/manifest.webmanifest",
        "/apple-touch-icon.png",
        "/favicon.png",
    ):
        assert _fetch(locked + route)[0] == 200


def _heard(*names: str) -> list[fake.Detection]:
    """One detection a minute ago per name, newest first."""
    now = datetime.now().astimezone()
    return [
        fake.Detection(len(names) - i, now - timedelta(minutes=i + 1), name, 0.9, False)
        for i, name in enumerate(names)
    ]


def test_the_info_panel_lists_the_birds_on_the_page_most_heard_first(tmp_path, source):
    """Only what the page draws: the crow has no plate here, so it has no row."""
    rows = _heard("Parus major", "Turdus merula", "Corvus cornix", "Turdus merula")
    for base in _serve(tmp_path, source(rows=rows)):
        html = _fetch(base + "/info")[2].decode()
        assert "<h2>2 birds heard in the last 24 hours</h2>" in html
        assert re.findall(r"<tr><td>(.+?)</td><td>.+?</td><td>(\d+)</td></tr>", html) == [
            ("Turdus merula", "2"),
            ("Parus major", "1"),
        ]


def test_the_info_panel_of_an_empty_page_credits_its_perch(tmp_path, source):
    perches = tmp_path / "images" / "classic" / "perches"
    perches.mkdir(parents=True)
    Image.new("RGBA", (120, 90), (40, 40, 40, 255)).save(perches / "oak-shoot.png")
    plate = {"source": "Palmstruch", "url": "https://example.org/oak"}
    (perches.parent / "manifest.json").write_text(json.dumps({"perches/oak-shoot.png": plate}))
    for base in _serve(tmp_path, source(rows=[])):
        html = _fetch(base + "/info")[2].decode()
        assert "<h2>No birds heard in the last 24 hours</h2>" in html
        link = '<a href="https://example.org/oak" target="_blank" rel="noopener">Palmstruch</a>'
        assert f"<p>Artwork by {link}</p>" in html


@pytest.mark.parametrize(
    ("mode", "lines"),
    [
        ("latest", ("The bird heard most recently", "<p>Heard ")),
        ("arrival", ("The newest bird at this station", " species heard here</p>")),
    ],
)
def test_the_info_panel_of_a_single_bird_page_is_about_that_bird(tmp_path, source, mode, lines):
    store = SettingsStore(tmp_path / SETTINGS, Settings(mode=mode))
    for base in _serve(tmp_path, source(count=40, seed=0), store=store):
        html = _fetch(base + "/info")[2].decode()
        assert re.search(r"<h2>(Parus major|Turdus merula)</h2>", html)
        assert all(line in html for line in lines)
        assert "<p>Artwork by Classic</p>" in html and "<table>" not in html


def test_the_info_panel_names_the_ranking_once_the_limit_is_reached(tmp_path, source):
    store = SettingsStore(tmp_path / SETTINGS, Settings(species_limit=1))
    for base in _serve(tmp_path, source(count=40, seed=0), store=store):
        html = _fetch(base + "/info")[2].decode()
        assert "<h2>1 bird heard in the last 24 hours <span>(the most heard)</span></h2>" in html


def test_every_icon_in_the_manifest_has_its_declared_size(locked):
    manifest = json.loads(_fetch(locked + "/manifest.webmanifest")[2])
    for icon in manifest["icons"]:
        width, height = map(int, icon["sizes"].split("x"))
        assert _size(_fetch(urljoin(locked + "/manifest.webmanifest", icon["src"]))[2]) == (
            width,
            height,
        )


def test_signing_in_opens_the_admin_and_signing_out_shuts_it(locked):
    session = _signed_in(locked)
    assert _fetch(locked + "/admin", headers=session)[0] == 200
    assert _fetch(locked + "/preview.png", headers=session)[0] == 200

    # Signing out revokes the session, not just the browser's copy of the cookie.
    assert _post(locked + LOGOUT, {}, session)[0] == 303
    assert _fetch(locked + "/admin", headers=session | BROWSER, follow=False)[0] == 303


def test_the_switch_opens_the_admin_without_losing_the_password(locked, tmp_path):
    """Off is how you open the frame up again for a while; the password is still
    there, and the door shuts again when the switch goes back on."""
    session = _signed_in(locked)
    # What the form posts with the box unticked: the declaration, and no box.
    unticked = {"checkboxes": "require_sign_in", "admin_password": admin.PASSWORD_SET}
    assert _post(locked + "/admin", unticked, session)[0] == 303

    saved = SettingsStore(tmp_path / SETTINGS).get()
    assert saved.require_sign_in is False
    assert saved.admin_password == PASSWORD
    assert _fetch(locked + "/admin")[0] == 200  # no session, and none wanted
    assert _fetch(locked + "/admin", headers={"Host": "evil.com"})[0] == 401
    assert _post(locked + "/admin", {}, {"Origin": "http://evil.com"})[0] == 403

    _post(locked + "/admin", {"require_sign_in": "on", "checkboxes": "require_sign_in"})
    assert _fetch(locked + "/species")[0] == 401


def test_a_switch_with_no_password_behind_it_locks_nobody_out(frame, tmp_path):
    """Half a door is no door: it must read as open rather than shut with no key."""
    _post(frame + "/admin", {"require_sign_in": "on", "checkboxes": "require_sign_in"})
    assert SettingsStore(tmp_path / SETTINGS).get().require_sign_in is True
    assert _fetch(frame + "/admin")[0] == 200
    assert _fetch(frame + "/admin", headers={"Host": "evil.com"})[0] == 401
    assert _post(frame + "/admin", {}, {"Origin": "http://evil.com"})[0] == 403


def test_only_the_saved_password_signs_anyone_in(locked):
    assert _post(locked + LOGIN, {"password": PASSWORD})[0] == 303
    assert _post(locked + LOGIN, {"password": "sparrow"})[0] == 401
    assert _post(locked + LOGIN, {"password": ""})[0] == 401


def test_an_open_frame_hands_out_no_session(frame, tmp_path):
    """The empty password an open frame has saved matches the empty box on the
    login page, which would otherwise mint a session and a secret to sign it."""
    status, headers, _body = _post(frame + LOGIN, {"password": ""})
    assert (status, "Set-Cookie" in headers) == (303, False)
    assert SettingsStore(tmp_path / SETTINGS).get().session_secret == ""


def test_a_password_the_owner_can_type_signs_in(tmp_path, source):
    """Norwegian keyboards exist. compare_digest refuses a str it cannot encode,
    and the login page is the only door: a crash here locks the owner out for good."""
    store = SettingsStore(
        tmp_path / SETTINGS, Settings(admin_password="fugle:rø", require_sign_in=True)
    )
    for base in _serve(tmp_path, source(count=40, seed=0), store=store):
        assert _fetch(base + "/admin", headers=_signed_in(base, "fugle:rø"))[0] == 200
        assert _fetch(base + "/status.json", headers=_basic("fugle:rø"))[0] == 200
        latin = base64.b64encode("me:fugle:rø".encode("latin-1")).decode()  # Python's requests
        assert _fetch(base + "/status.json", headers={"Authorization": f"Basic {latin}"})[0] == 200
        assert _post(base + LOGIN, {"password": "fuglera"})[0] == 401


def test_a_cookie_forged_before_the_first_sign_in_is_refused(locked):
    """With no secret minted yet, an empty signing key would leave the cookie
    derivable from the password - every gated route an oracle, with no login
    page in the way to rate limit it."""
    key = hmac.new(b"", PASSWORD.encode(), hashlib.sha256).digest()
    forged = server._sign(key, int(time.time()) + 600)
    assert _fetch(locked + "/species", headers={"Cookie": f"{server.COOKIE}={forged}"})[0] == 401


def test_a_stranger_cannot_sign_the_owner_out(locked, tmp_path):
    """Signing out rotates the secret, so an unauthenticated one would throw the
    owner out and write to the SD card as often as anyone cared to ask."""
    session = _signed_in(locked)
    secret = SettingsStore(tmp_path / SETTINGS).get().session_secret

    assert _post(locked + LOGOUT, {})[0] == 401
    assert SettingsStore(tmp_path / SETTINGS).get().session_secret == secret
    assert _fetch(locked + "/admin", headers=session)[0] == 200


@pytest.mark.parametrize("served", ["frame", "locked"])
def test_a_hostile_content_length_is_answered_not_crashed(request, served):
    """Read before any gate, so a stranger reaches it on a frame with a password."""
    base = request.getfixturevalue(served)
    head, _body = _raw(base, "POST /admin HTTP/1.0\r\nContent-Length: abc\r\n\r\n")
    assert "400" in head

    head, _body = _raw(base, f"POST /admin HTTP/1.0\r\nContent-Length: {2**30}\r\n\r\n")
    assert "413" in head

    # read(-1) would read to EOF instead, down a socket the sender holds open.
    head, _body = _raw(base, "POST /admin HTTP/1.0\r\nContent-Length: -1\r\n\r\n")
    assert "400" in head


def test_a_body_that_is_not_utf_8_is_answered_not_crashed(locked):
    """Decoded before any gate, so the bytes are a stranger's to choose."""
    head, _body = _raw(locked, b"POST /admin HTTP/1.0\r\nContent-Length: 2\r\n\r\n\xff\xfe")
    assert "400" in head


def test_an_expired_session_is_refused(locked, monkeypatch):
    """A week is the whole point of the cookie, so it has to actually run out."""
    monkeypatch.setattr(server, "SESSION_SECONDS", 0)
    assert _fetch(locked + "/species", headers=_signed_in(locked))[0] == 401


def test_a_forged_or_stale_cookie_is_refused(locked):
    for cookie in (
        f"{server.COOKIE}=99999999999.notasignature",
        f"{server.COOKIE}={server._sign(b'whatever', 99999999999)}",  # wrong key
        f"{server.COOKIE}={'9' * 5000}.sig",  # past the length cap, and past int()'s own
        "nonsense",
        server.COOKIE,
    ):
        assert _fetch(locked + "/species", headers={"Cookie": cookie})[0] == 401


def test_changing_the_password_ends_the_sessions_it_let_in(locked):
    """The reason to change it is usually that someone knew the old one."""
    session = _signed_in(locked)
    assert _post(locked + "/admin", {"admin_password": "new-one"}, session)[0] == 303

    assert _fetch(locked + "/species", headers=session)[0] == 401
    assert _fetch(locked + "/admin", headers=_signed_in(locked, "new-one"))[0] == 200


def test_setting_the_old_password_back_does_not_revive_its_sessions(locked):
    """The key is the secret and the password together, so a pure change of
    password is undone by changing it back."""
    session = _signed_in(locked)
    assert _post(locked + "/admin", {"admin_password": "new-one"}, session)[0] == 303

    back = _signed_in(locked, "new-one")
    assert _post(locked + "/admin", {"admin_password": PASSWORD}, back)[0] == 303
    assert _fetch(locked + "/species", headers=session)[0] == 401


def test_signing_out_of_an_open_frame_writes_nothing(frame, tmp_path):
    """Nothing is signed in and nothing is gated, so a stranger reaches this one:
    rotating a secret nobody uses would be an SD-card write for the asking."""
    status, headers, _body = _post(frame + LOGOUT, {})
    assert (status, headers["Location"]) == (303, LOGIN)
    assert not (tmp_path / SETTINGS).exists()


def test_signing_out_sends_the_browser_back_to_the_door(locked):
    session = _signed_in(locked)
    status, headers, _body = _post(locked + LOGOUT, {}, session)
    assert (status, headers["Location"]) == (303, LOGIN)
    assert headers["Set-Cookie"].startswith(f"{server.COOKIE}=;")


def test_the_login_page_sends_a_signed_in_browser_on(locked):
    """Nothing to do at the door once it is open."""
    status, headers, _body = _fetch(locked + LOGIN, headers=_signed_in(locked), follow=False)
    assert (status, headers["Location"]) == (303, "/admin")


def test_a_signed_out_browser_posting_the_form_lands_on_the_login_page(locked):
    """A Save with an expired session is a browser, not a fetch: it gets the door,
    not a 401 it would render as a broken page."""
    status, headers, _body = _post(locked + "/admin", {"mode": "latest"}, BROWSER)
    assert (status, headers["Location"]) == (303, LOGIN)


def test_the_session_cookie_is_kept_from_script_and_from_other_sites(locked):
    """The frame is plain HTTP on a LAN, so these two flags are the whole defence."""
    _status, headers, _body = _post(locked + LOGIN, {"password": PASSWORD})
    assert "HttpOnly" in headers["Set-Cookie"]
    assert "SameSite=Lax" in headers["Set-Cookie"]


def test_the_login_page_says_what_went_wrong(locked):
    """The door is the only way back in: an unexplained refusal reads as a broken
    frame, and a lockout has to say it is one."""
    status, _headers, body = _post(locked + LOGIN, {"password": "sparrow"})
    assert (status, b"Wrong password." in body) == (401, True)

    for _ in range(server.TRIES):
        _post(locked + LOGIN, {"password": "sparrow"})
    status, headers, body = _post(locked + LOGIN, {"password": "sparrow"})
    assert (status, b"Too many attempts" in body) == (429, True)
    assert headers["Retry-After"] == str(server.WINDOW)


def test_guessing_is_rate_limited(locked):
    """Five tries a quarter hour, as BirdNET-Go allows."""
    for _ in range(server.TRIES):
        assert _post(locked + LOGIN, {"password": "sparrow"})[0] == 401

    assert _post(locked + LOGIN, {"password": "sparrow"})[0] == 429
    assert _post(locked + LOGIN, {"password": PASSWORD})[0] == 429  # the real one waits too


def test_a_cross_site_post_is_refused(frame, tmp_path):
    """An open frame takes a POST from anyone on the network, so the only thing
    standing between it and a drive-by is what the browser says about the sender."""
    elsewhere = {"Sec-Fetch-Site": "cross-site"}

    assert _post(frame + "/admin", {"mode": "latest"}, elsewhere)[0] == 403
    assert _post(frame + "/detector", {"mode": "latest"}, elsewhere)[0] == 403
    assert not (tmp_path / SETTINGS).exists()

    # The admin's own Save, and anything that sends no opinion at all.
    _post(frame + "/admin", {"mode": "latest"}, {"Sec-Fetch-Site": "same-origin"})
    assert SettingsStore(tmp_path / SETTINGS).get().mode == "latest"


@pytest.mark.parametrize(
    "origin",
    [
        "http://evil.com",
        "https://evil.com",
        "http://8.8.8.8",
        "https://evil.tail1234.ts.net",
        "null",
    ],
)
def test_a_websites_post_over_plain_http_is_refused(frame, tmp_path, origin):
    """A browser sends no Sec-Fetch-Site to a plain HTTP address, only Origin."""
    for route in ("/admin", "/detector", "/mat-test", "/press"):
        assert _post(frame + route, {"mode": "latest"}, {"Origin": origin})[0] == 403
    assert not (tmp_path / SETTINGS).exists()


@pytest.mark.parametrize(
    "headers",
    [
        {"Origin": "http://[2001:4860::1]:8080", "Host": "[2001:4860::1]:8080"},
        {"Origin": "http://birds.lan", "Host": "127.0.0.1:8080"},
        {
            "Origin": "http://100.101.102.103",
            "Host": "127.0.0.1:8080",
        },  # a proxy that rewrites Host
        {
            "Origin": "https://birds.example.com",
            "Host": "birds.example.com",
            "Sec-Fetch-Site": "same-origin",
        },
        {
            "Origin": "https://birds.example.com",
            "Host": "127.0.0.1:8080",
            "Sec-Fetch-Site": "same-origin",
        },
    ],
)
def test_the_admins_own_save_is_taken(frame, tmp_path, headers):
    assert _post(frame + "/admin", {"mode": "latest"}, headers)[0] == 303
    assert SettingsStore(tmp_path / SETTINGS).get().mode == "latest"


@pytest.mark.parametrize("name", ["evil.com", "birds.lan.evil.com", "evilts.net", "evilfritz.box"])
def test_an_open_admin_does_not_answer_to_a_websites_name(frame, tmp_path, name):
    """DNS rebinding: the site points its own name at the frame, so to a browser its
    page and the admin are one origin."""
    rebound = {"Host": f"{name}:8080"}

    for route in sorted(server.GATED):
        assert _fetch(frame + route, headers=rebound)[::2] == (401, server.NOT_HERE)
        assert _post(frame + route, {"mode": "latest"}, rebound)[::2] == (401, server.NOT_HERE)
    assert _post(frame + "/new-route", {}, rebound)[0] == 401  # nor for a post nobody listed
    assert not (tmp_path / SETTINGS).exists()
    assert _fetch(frame + "/collage.png", headers=rebound)[0] == 200  # the kiosk is open


@pytest.mark.parametrize(
    "host",
    [
        "192.168.1.50:8080",
        "[2001:4860::1]:8080",
        "localhost:8080",
        "fugleramme:8080",
        "Fugleramme.local.:8080",
        "birds.lan",
        "birds.home",
        "birds.internal",
        "birds.home.arpa",
        "birds.localdomain",
        "fugleramme.fritz.box:8080",
        "fugleramme.speedport.ip:8080",
        "fugleramme.attlocal.net:8080",
        "fugleramme.mynetworksettings.com:8080",
        "fugleramme.myfiosgateway.com:8080",
        "fugleramme.mshome.net:8080",
        "fugleramme.tail1234.ts.net:8080",
    ],
)
def test_an_open_admin_answers_to_a_local_name(frame, host):
    assert _fetch(frame + "/admin", headers={"Host": host})[0] == 200


def test_an_open_admin_answers_to_any_name_over_https(frame):
    headers = {"Host": "birds.example.com", "Sec-Fetch-Site": "none"}
    assert _fetch(frame + "/admin", headers=headers)[0] == 200


def test_a_locked_admin_answers_to_any_name(locked):
    named = {"Host": "frame.example.com", "Origin": "http://birds.example.com"}
    session = _signed_in(locked)

    assert _fetch(locked + "/admin", headers={**named, **session})[0] == 200
    assert _post(locked + "/admin", {"mode": "latest"}, {**named, **session})[0] == 303


def test_an_anonymous_503_keeps_the_detector_address_to_itself(stranded):
    """/state answers strangers, and which detector this frame reads is not theirs."""
    status, _headers, body = _fetch(stranded + "/state")
    assert (status, body) == (503, b"detector unavailable")


def test_behind_a_proxy_one_guesser_does_not_lock_out_the_owner(tmp_path, source):
    """Every request arrives from the proxy, so keying on the socket would hand a
    stranger a fifteen-minute lockout of the frame's owner, over and over."""
    store = SettingsStore(
        tmp_path / SETTINGS,
        Settings(admin_password=PASSWORD, require_sign_in=True, behind_proxy=True),
    )
    for base in _serve(tmp_path, source(count=40, seed=0), store=store):
        guesser = {"X-Forwarded-For": "198.51.100.7"}
        for _ in range(server.TRIES + 1):
            _post(base + LOGIN, {"password": "sparrow"}, guesser)
        assert _post(base + LOGIN, {"password": PASSWORD}, guesser)[0] == 429

        owner = {"X-Forwarded-For": "192.0.2.4"}
        assert _post(base + LOGIN, {"password": PASSWORD}, owner)[0] == 303


def test_a_guesser_cannot_dodge_the_limit_with_a_header_the_proxy_did_not_set(tmp_path, source):
    """Most proxies pass X-Real-IP through untouched, so only the hop they append
    to X-Forwarded-For is their word."""
    store = SettingsStore(
        tmp_path / SETTINGS,
        Settings(admin_password=PASSWORD, require_sign_in=True, behind_proxy=True),
    )
    for base in _serve(tmp_path, source(count=40, seed=0), store=store):
        for n in range(server.TRIES):
            spoofed = {"X-Forwarded-For": "198.51.100.7", "X-Real-IP": f"10.0.0.{n}"}
            _post(base + LOGIN, {"password": "sparrow"}, spoofed)
        guesser = {"X-Forwarded-For": "198.51.100.7"}
        assert _post(base + LOGIN, {"password": PASSWORD}, guesser)[0] == 429


def test_a_forwarded_header_is_ignored_unless_the_frame_is_behind_a_proxy(locked):
    """Any stranger on the LAN can write that header, so honouring it unasked
    would hand a guesser a fresh identity every try."""
    for n in range(server.TRIES):
        forged = {"X-Forwarded-For": f"198.51.100.{n}"}
        assert _post(locked + LOGIN, {"password": "sparrow"}, forged)[0] == 401

    assert _post(locked + LOGIN, {"password": PASSWORD})[0] == 429


def test_x_real_ip_alone_keys_the_limiter(tmp_path, source):
    """A proxy that sets only that one still has to throttle who it reports, and
    only them."""
    store = SettingsStore(
        tmp_path / SETTINGS,
        Settings(admin_password=PASSWORD, require_sign_in=True, behind_proxy=True),
    )
    for base in _serve(tmp_path, source(count=40, seed=0), store=store):
        guesser = {"X-Real-IP": "198.51.100.7"}
        for _ in range(server.TRIES):
            assert _post(base + LOGIN, {"password": "sparrow"}, guesser)[0] == 401
            assert _fetch(base + "/status.json", headers=guesser | _basic("sparrow"))[0] == 401

        assert _post(base + LOGIN, {"password": PASSWORD}, guesser)[0] == 429
        owner = {"X-Real-IP": "192.0.2.4"}
        assert _post(base + LOGIN, {"password": PASSWORD}, owner)[0] == 303
        assert _fetch(base + "/status.json", headers=owner | _basic(PASSWORD))[0] == 200


def test_a_forged_address_cannot_grow_the_limiter_without_end(tmp_path, source, monkeypatch):
    """Behind a proxy the key is a header a stranger writes, so an uncapped table
    is a way to fill the Pi's memory one request at a time."""
    monkeypatch.setattr(server, "TRACKED", 4)
    store = SettingsStore(
        tmp_path / SETTINGS,
        Settings(admin_password=PASSWORD, require_sign_in=True, behind_proxy=True),
    )
    handler = server.make_handler(source(), tmp_path, store, None, Status())
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=lambda: httpd.serve_forever(poll_interval=0.01), daemon=True).start()
    try:
        base = f"http://127.0.0.1:{httpd.server_address[1]}"
        for n in range(server.TRACKED * 5):
            _post(base + LOGIN, {"password": "sparrow"}, {"X-Forwarded-For": f"198.51.100.{n}"})
        assert len(_attempts(handler)) == server.TRACKED
    finally:
        httpd.shutdown()


def test_the_window_runs_out_and_the_owner_gets_back_in(locked, monkeypatch):
    """A quarter of an hour, not a lockout that has to be ended from the Pi."""
    for _ in range(server.TRIES):
        _post(locked + LOGIN, {"password": "sparrow"})
    assert _post(locked + LOGIN, {"password": PASSWORD})[0] == 429

    monkeypatch.setattr(server, "WINDOW", 0)  # the quarter hour, elapsed
    assert _post(locked + LOGIN, {"password": PASSWORD})[0] == 303


def test_getting_in_clears_what_was_counted(locked):
    """Four fumbles and then the right password must not leave the owner one
    mistake from a lockout for the rest of the quarter hour."""
    for _ in range(2):
        for _ in range(server.TRIES - 1):
            assert _post(locked + LOGIN, {"password": "sparrow"})[0] == 401
        assert _post(locked + LOGIN, {"password": PASSWORD})[0] == 303


def test_a_cookie_carrying_a_high_byte_is_refused(locked):
    """compare_digest raises on a str it cannot encode, and this one arrives from
    a stranger: a 500 here is a crash for the asking. Quoted, because that is the
    one shape the cookie parser hands such a value on rather than dropping it."""
    cookie = f'{server.COOKIE}="9999999999.sig\xff"'.encode("latin-1")
    head, _body = _raw(locked, b"GET /species HTTP/1.0\r\nCookie: " + cookie + b"\r\n\r\n")
    assert "401" in head


def test_a_signed_out_post_saves_nothing(locked, tmp_path):
    """A refusal that wrote anyway would be the whole feature undone."""
    assert _post(locked + "/admin", {"mode": "latest"})[0] == 401
    assert not (tmp_path / SETTINGS).exists()

    _post(locked + "/admin", {"mode": "latest"}, _signed_in(locked))
    assert SettingsStore(tmp_path / SETTINGS).get().mode == "latest"


def test_the_admin_offers_the_styles_in_the_data_folder(frame, tmp_path):
    birds = tmp_path / "artwork" / "photo" / "birds"  # beside the settings file
    birds.mkdir(parents=True)
    (birds / "turdus-merula.png").write_bytes(b"x")
    assert b'name="style" value="photo"' in _fetch(frame + "/admin")[2]


def test_a_press_from_another_machine_is_the_button_s_settings_write(ext_eink_panel):
    assert _post(ext_eink_panel.base + "/press", {"button": "B"})[0] == 204
    assert ext_eink_panel.store.get().show_names is False


def test_a_press_names_a_button_the_panel_has(ext_eink_panel):
    assert _post(ext_eink_panel.base + "/press", {"button": "E"})[0] == 400


def test_a_websites_name_cannot_press_but_a_panels_own_name_can(ext_eink_panel):
    """A browser on a rebound name sends an Origin, a panel's client does not."""
    named = {"Host": "birds.example.com"}
    website = {**named, "Origin": "http://birds.example.com"}

    assert _post(ext_eink_panel.base + "/press", {"button": "B"}, website)[0] == 401
    assert _post(ext_eink_panel.base + "/press", {"button": "B"}, named)[0] == 204


def test_a_press_is_not_there_until_the_external_panel_is_switched_on(frame):
    assert _post(frame + "/press", {"button": "B"})[0] == 404


@pytest.fixture
def locked_panel(tmp_path, source):
    store = SettingsStore(
        tmp_path / SETTINGS,
        Settings(admin_password=PASSWORD, require_sign_in=True, external_panel=True),
    )
    yield from _serve(tmp_path, source(count=40, seed=0), store=store)


def test_a_press_on_a_locked_frame_takes_the_admin_password(locked_panel):
    """A headless client cannot hold a browser session, so it sends the password."""
    assert _post(locked_panel + "/press", {"button": "B"})[0] == 401
    assert _post(locked_panel + "/press", {"button": "B", "password": "sparrow"})[0] == 401
    assert _post(locked_panel + "/press", {"button": "B", "password": PASSWORD})[0] == 204


def test_wrong_press_passwords_are_held_to_the_sign_in_limit(locked_panel):
    """Otherwise /press would be a way to guess the admin password unthrottled."""
    for _ in range(server.TRIES):
        assert _post(locked_panel + "/press", {"button": "B", "password": "sparrow"})[0] == 401
    status, headers, _body = _post(locked_panel + "/press", {"button": "B", "password": PASSWORD})
    assert status == 429
    assert headers["Retry-After"] == str(server.WINDOW)
    assert _post(locked_panel + LOGIN, {"password": PASSWORD})[0] == 429


def test_a_press_without_a_password_is_not_a_guess(locked_panel):
    """A client nobody has given the password must not lock the owner out."""
    for _ in range(server.TRIES):
        assert _post(locked_panel + "/press", {"button": "B"})[0] == 401
    assert _post(locked_panel + "/press", {"button": "B", "password": PASSWORD})[0] == 204


def test_a_phone_on_the_setup_hotspot_only_ever_gets_the_portal(tmp_path, source, monkeypatch):
    """#308: the hotspot serves the portal, never the admin or the kiosk, and the portal's
    post hands the network to the Wi-Fi setup."""
    from fugleramme import wifi

    joined = []
    status = Status(wifi=wifi.State(available=True, up=True, name="Fugleramme-A215"))
    handler = server.make_handler(
        source(count=5, seed=0),
        tmp_path / "images",
        SettingsStore(tmp_path / SETTINGS),
        None,
        status,
        SimpleNamespace(join=lambda *picked: joined.append(picked)),
        "http://crow.local:8080",
    )
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=lambda: httpd.serve_forever(poll_interval=0.01), daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    try:
        monkeypatch.setattr(wifi, "on_hotspot", lambda address: True)
        for path in ("/admin", "/", "/hotspot-detect.html", "/frame.png"):
            code, _headers, body = _fetch(base + path)
            assert code == 200
            assert b"Connect the frame to Wi-Fi" in body
        for origin in ("http://captive.apple.com", "null"):
            window = {"Host": "captive.apple.com", "Origin": origin}
            code, _headers, body = _post(base + "/join", {"ssid": "Home", "password": "pw"}, window)
            assert code == 200
            assert b"http://crow.local:8080" in body
            assert joined.pop() == ("Home", "pw", False)

        # Kubernetes' default pod CIDR is 10.42.0.0/24: a reverse proxy there is not a phone.
        status.wifi = None
        code, _headers, body = _fetch(base + "/admin")
        assert code == 200
        assert b"Connect the frame to Wi-Fi" not in body

        monkeypatch.setattr(wifi, "on_hotspot", lambda address: False)
        code, _headers, body = _fetch(base + "/admin")
        assert b"Connect the frame to Wi-Fi" not in body
    finally:
        httpd.shutdown()


def test_the_kiosk_shows_the_setup_screen_while_the_hotspot_is_up(tmp_path, source):
    """#308: an HDMI screen on the Pi reads the kiosk from localhost, which is not the hotspot."""
    from fugleramme import wifi

    borders = Path(__file__).resolve().parents[1] / "assets" / "borders"
    (tmp_path / "borders").symlink_to(borders)
    store = SettingsStore(tmp_path / SETTINGS, Settings(border="holly"))
    status = Status()
    for base in _serve(tmp_path, source(count=40, seed=0), store=store, status=status):
        birds = json.loads(_fetch(base + "/state")[2])["token"]
        listed = json.loads(_fetch(base + "/collage.json")[2])
        assert listed["birds"] and listed["border"]
        status.wifi = wifi.State(available=True, up=True, name="Fugleramme-A215")
        assert json.loads(_fetch(base + "/state")[2])["token"] != birds
        code, _headers, body = _fetch(base + "/collage.png")
        assert code == 200
        assert Image.open(io.BytesIO(body)).mode == "LA"  # ink over the kiosk's paper
        assert json.loads(_fetch(base + "/collage.json")[2]) == {
            "birds": [],
            "perch": None,
            "border": None,
        }

        status.wifi = replace(status.wifi, up=False)
        assert json.loads(_fetch(base + "/state")[2])["token"] == birds


def test_the_kiosk_keeps_the_birds_while_the_hotspot_is_up_and_the_frame_is_online(
    tmp_path, source
):
    from fugleramme import wifi

    status = Status()
    online = [True]
    setup = SimpleNamespace(online=lambda: online[0])
    for base in _serve(tmp_path, source(count=40, seed=0), status=status, setup=setup):
        routes = ("/state", "/collage.png", "/collage.json", "/info")
        birds = [_fetch(base + route)[2] for route in routes]
        status.wifi = wifi.State(available=True, up=True, name="Fugleramme-A215")
        assert [_fetch(base + route)[2] for route in routes] == birds

        online[0] = False
        setup_screen = [_fetch(base + route)[2] for route in routes]
        assert all(now != then for now, then in zip(setup_screen, birds, strict=True))


@pytest.fixture
def inky(tmp_path, source):
    """A frame with an Inky attached."""
    store = SettingsStore(tmp_path / SETTINGS)
    status = Status()
    panel = SimpleNamespace(resolution=(800, 480))
    for base in _serve(tmp_path, source(count=40, seed=0), store, panel, status):
        yield SimpleNamespace(base=base, store=store, status=status)


def test_a_margin_test_takes_the_form_s_edges_without_saving_them(inky):
    form = {admin.CHECKBOXES: "margin_lock", "margin_top": "12"}  # Uniform unticked
    assert _post(inky.base + "/mat-test", form)[0] == 204
    assert inky.status.mat_test is not None
    assert inky.status.mat_test.edges == (12, 4, 4, 4)
    assert inky.store.get().margin_lock


def test_a_save_ends_the_margin_test(inky):
    _post(inky.base + "/mat-test", {"margin": "10"})
    _post(inky.base + "/admin", {"margin": "10"})
    assert inky.status.mat_test is None
    assert inky.store.get().margin == 10


def test_a_margin_test_paints_the_kiosk_and_moves_its_token(frame):
    """A frame with no Inky tests on its web view; the kiosk reloads on the token."""
    token = json.loads(_fetch(frame + "/state")[2])["token"]
    assert _post(frame + "/mat-test", {"margin": "20"})[0] == 204
    assert json.loads(_fetch(frame + "/state")[2])["token"] != token
    page = Image.open(io.BytesIO(_fetch(frame + "/collage.png")[2])).convert("RGB")
    assert page.getpixel((5, 5)) == (0, 0, 0)
    assert page.getpixel((page.width // 2, page.height // 2)) != (0, 0, 0)
    assert json.loads(_fetch(frame + "/collage.json")[2])["birds"]


@pytest.mark.parametrize("mode", ["latest", "arrival"])
def test_a_margin_test_under_the_plate_floor_moves_the_kiosk_token(frame, mode):
    """Adjusting a mat test within 0-8% in plate modes must still move /state."""
    assert _post(frame + "/admin", {"mode": mode})[0] == 303
    assert _post(frame + "/mat-test", {"margin": "2"})[0] == 204
    t2 = json.loads(_fetch(frame + "/state")[2])["token"]
    assert _post(frame + "/mat-test", {"margin": "6"})[0] == 204
    t6 = json.loads(_fetch(frame + "/state")[2])["token"]
    assert t6 != t2


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("", ""), ("/", ""), ("frame", "/frame"), ("/frame/", "/frame"), ("//a//b/", "/a/b")],
)
def test_a_base_path_has_one_spelling(raw, expected):
    assert base_path(raw) == expected


@pytest.fixture
def prefixed(locked, monkeypatch):
    monkeypatch.setattr(server, "BASE_PATH", "/frame")
    return locked


def test_the_base_path_is_taken_off_the_request_and_a_proxy_may_do_it_instead(prefixed):
    assert _fetch(prefixed + "/frame/state")[0] == 200
    assert _fetch(prefixed + "/state")[0] == 200


def test_the_bare_base_path_asks_for_its_slash(prefixed):
    status, headers, _body = _fetch(prefixed + "/frame", follow=False)
    assert (status, headers["Location"]) == (308, "/frame/")
    status, headers, _body = _fetch(prefixed + "/frame?v=1", follow=False)
    assert (status, headers["Location"]) == (308, "/frame/?v=1")


def test_redirects_and_the_session_cookie_keep_to_the_base_path(prefixed):
    status, headers, _body = _post(prefixed + "/frame" + LOGIN, {"password": PASSWORD})
    assert (status, headers["Location"]) == (303, "/frame/admin")
    assert "Path=/frame;" in headers["Set-Cookie"]
    status, headers, _body = _fetch(prefixed + "/frame/admin", headers=BROWSER, follow=False)
    assert (status, headers["Location"]) == (303, "/frame" + LOGIN)


def test_without_a_base_path_the_cookie_covers_the_site(locked):
    _status, headers, _body = _post(locked + LOGIN, {"password": PASSWORD})
    assert "Path=/;" in headers["Set-Cookie"]


def test_no_page_script_or_manifest_names_a_path_from_the_root():
    # Any quoted path, however the script uses it. One joined onto an address
    # (`birdnet + "/ui/..."`) is the detector's path, not the frame's.
    absolute = re.compile(
        r"""(?:href|src|action)\s*=\s*["'`]/(?!/)|url\(/|(?<!\+ )["'`]/[a-z]|start_url"\s*:\s*"/"""
    )
    shipped = {".html", ".js", ".css", ".webmanifest"}
    files = [f for f in STATIC_DIR.parent.rglob("*") if f.suffix in shipped]
    assert files
    assert [f.name for f in files if absolute.search(f.read_text())] == []


KITCHEN = {"Fugleramme-Client-Name": "kitchen", "Fugleramme-Client-Address": "10.0.0.1"}


def _basic(password: str) -> dict:
    return {"Authorization": "Basic " + base64.b64encode(f"me:{password}".encode()).decode()}


@pytest.mark.parametrize(
    "route", ["/collage.png", "/collage.json", "/frame.png", "/frame.e6", "/frame.json"]
)
def test_a_client_reports_with_the_request_it_already_makes(frame, route):
    """The panel's routes are a 404 here, and the client is told of all the same."""
    plain, reporting = _fetch(frame + route), _fetch(frame + route, headers=KITCHEN)
    assert (plain[0], plain[2]) == (reporting[0], reporting[2])

    status, headers, body = _fetch(frame + "/status.json")
    assert (status, headers["Content-Type"]) == (200, "application/json")
    (client,) = json.loads(body)["clients"]
    seen = datetime.fromisoformat(client.pop("seen"))
    assert abs(datetime.now().astimezone() - seen) < timedelta(seconds=5)
    # What it sent stays inside `report`, never over the frame's own fields.
    assert client == {"name": "kitchen", "address": "127.0.0.1", "report": {"address": "10.0.0.1"}}


def test_behind_a_proxy_a_report_has_the_clients_own_address(tmp_path, source):
    store = SettingsStore(tmp_path / SETTINGS, Settings(behind_proxy=True))
    for base in _serve(tmp_path, source(count=40, seed=0), store=store):
        _fetch(base + "/collage.json", headers={**KITCHEN, "X-Forwarded-For": "192.168.1.40"})
        (client,) = json.loads(_fetch(base + "/status.json")[2])["clients"]
        assert client["address"] == "192.168.1.40"


def test_nothing_is_reported_elsewhere(frame):
    _fetch(frame + "/health", headers=KITCHEN)
    _fetch(frame + "/collage.png?battery=3.92")
    assert json.loads(_fetch(frame + "/status.json")[2]) == {"clients": []}


def test_the_status_of_a_locked_frame_takes_the_admin_password(locked):
    """A program cannot hold a browser session, so it sends the password as Basic auth."""
    url = locked + "/status.json"
    wrong = f"Authorization: {_basic('sparrow')['Authorization']}\r\n"
    for sent, answer in (("", b"sign in at /admin/login"), (wrong, b"Wrong password.")):
        head, body = _raw(locked, f"GET /status.json HTTP/1.0\r\n{sent}\r\n")
        assert "401" in head and body == answer
        assert "WWW-Authenticate" not in head  # or a browser opens a dialog of its own
    assert _fetch(url, headers=_basic(PASSWORD))[0] == 200
    assert _fetch(url, headers=_signed_in(locked))[0] == 200
    assert _fetch(locked + "/admin", headers=_basic(PASSWORD))[0] == 401  # nothing but this


@pytest.mark.parametrize("sent", ["Basic", "Basic x", "Basic bWU6", "Bearer bWU6eA=="])
def test_a_status_request_without_a_password_is_not_a_guess(locked, sent):
    for _ in range(server.TRIES):
        assert _fetch(locked + "/status.json", headers={"Authorization": sent})[0] == 401
    assert _fetch(locked + "/status.json", headers=_basic(PASSWORD))[0] == 200


def test_status_passwords_have_a_limit_of_their_own(locked):
    """A program left with an old password must not keep the owner signed out, nor one
    with the right password forgive the guesses."""
    for _ in range(server.TRIES):
        assert _fetch(locked + "/status.json", headers=_basic(PASSWORD))[0] == 200
        assert _fetch(locked + "/status.json", headers=_basic("sparrow"))[0] == 401
    status, headers, _body = _fetch(locked + "/status.json", headers=_basic(PASSWORD))
    assert (status, headers["Retry-After"]) == (429, str(server.WINDOW))
    assert _fetch(locked + "/admin", headers=_signed_in(locked))[0] == 200


def test_a_client_is_heard_through_an_outage(stranded):
    assert _fetch(stranded + "/collage.png", headers=KITCHEN)[0] == 503
    assert len(json.loads(_fetch(stranded + "/status.json")[2])["clients"]) == 1
