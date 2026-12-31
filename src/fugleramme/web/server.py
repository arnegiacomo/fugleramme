"""HTTP server for the kiosk and admin views.

The kiosk (`/`) serves one thing: a full-color page of what the frame is
showing, full-screen. It never reloads; instead it polls `/state` and swaps the
image only when the page actually changed, so a new bird appears within one poll
interval with no flash. Presentation settings live at `/admin` and are read per
request from the shared SettingsStore, so a change takes effect without a
restart. The kiosk is open to the LAN; so is the admin until the switch is on
with a password behind it (#52).

Routing and transport only - the admin page itself is built in admin.py, and the
files under static/ are served as they are.

Stdlib http.server only, but threaded with a socket timeout: a serial server is
one silent client away from a dead kiosk, since a connection that never sends a
request blocks the accept loop forever. It shares the render loop's detector
source, so the two halves of a page cost one round trip between them.

A request that cannot reach the detector answers 503 rather than an empty page,
and the kiosk keeps the picture it is holding.
"""

from __future__ import annotations

import base64
import functools
import hashlib
import hmac
import io
import json
import logging
import secrets
import socket
import threading
import time
from dataclasses import replace
from datetime import datetime
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import ip_address
from pathlib import Path
from typing import ClassVar
from urllib.parse import parse_qs, urlencode, urlparse

from .. import __version__, buttons, e6, modes, packs, updates, wifi
from ..clients import Client, Clients, header_text
from ..languages import namer
from ..panel import Panel, external_turn, resolution_of, to_glass
from ..render.fonts import FONTS_DIR, TITLE_CUT
from ..render.page import banded
from ..render.paper import paper_tile
from ..settings import Settings, SettingsStore, merged
from ..source import Source, Unavailable
from ..status import MAT_TEST_SECONDS, Frame, MatTest, Status, under_test
from . import BASE_PATH, LOGIN, LOGOUT, STATIC_DIR, admin, portal

log = logging.getLogger(__name__)

REQUEST_TIMEOUT = 15

HTML = "text/html; charset=utf-8"
JSON = "application/json"

# What a password covers on a GET (#52); on a POST, `do_POST` decides. The kiosk stays
# open whatever is set: it is the product, and the demo page and the container's
# healthcheck read it as strangers.
GATED = frozenset(
    {
        "/admin",
        "/preview.png",
        "/species",
        "/stations",
        "/styles",
        "/update",
        "/detector",
        "/mat-test",
        "/status.json",
        LOGOUT,
    }
)

# The picture endpoints, where a client's report is read.
REPORTED_AT = frozenset({"/collage.png", "/collage.json", "/frame.png", "/frame.e6", "/frame.json"})

# Endings a home network hands out, which an open admin answers to. No website can have a
# name under one: each is reserved, unused on the internet, or belongs to a router maker,
# a provider, Microsoft or Tailscale.
LOCAL_NAMES = (
    ".local",
    ".lan",
    ".home",
    ".internal",
    ".home.arpa",
    ".localdomain",
    ".fritz.box",
    ".speedport.ip",
    ".attlocal.net",
    ".mynetworksettings.com",
    ".myfiosgateway.com",
    ".mshome.net",
    ".ts.net",
)

NOT_HERE = b"""This admin page does not ask for a password, so it does not work at this address.
Open it at the frame's IP address instead, such as http://192.168.1.50:8080/admin
To use this address too, open the Security tab there, tick "Require sign-in for the
admin page", set a password and save."""

COOKIE = "fugleramme_session"
SESSION_SECONDS = 7 * 24 * 60 * 60  # a week, the session BirdNET-Go hands out

# Five tries a quarter hour, as BirdNET-Go's login allows. In memory: a frame that
# restarts under someone guessing has bigger problems than a forgotten counter.
TRIES, WINDOW = 5, 15 * 60

# How many addresses the limiter remembers. Behind a proxy the key is a header a
# stranger writes, so the table needs a ceiling.
TRACKED = 1000

MAX_BODY = 1024 * 1024  # what BirdNET-Go's API takes; a settings form is bytes

# Served verbatim. The admin's link carries ?v=<version>, so an update busts the cache.
FILES = {
    "/": ("kiosk.html", HTML),
    "/index.html": ("kiosk.html", HTML),
    "/plain": ("plain.html", HTML),
    "/admin.css": ("admin.css", "text/css; charset=utf-8"),
    # What a phone or tablet saves to its home screen. iOS asks for the touch icon
    # at the root even on a page that does not link it.
    "/apple-touch-icon.png": ("apple-touch-icon.png", "image/png"),
    "/icon-512.png": ("icon-512.png", "image/png"),
    "/favicon.png": ("favicon.png", "image/png"),
    "/manifest.webmanifest": ("manifest.webmanifest", "application/manifest+json"),
} | {  # the admin's script, a module per section
    f"/admin/{js.name}": (f"admin/{js.name}", "text/javascript; charset=utf-8")
    for js in sorted((STATIC_DIR / "admin").glob("*.js"))
}


@functools.cache
def _title_font() -> bytes:
    """The title face of the portal and the admin: Cormorant Garamond, the plates'
    engraved display italic, cut to the one word it sets."""
    return (FONTS_DIR / TITLE_CUT).read_bytes()


@functools.cache
def paper_png() -> bytes:
    buffer = io.BytesIO()
    paper_tile().save(buffer, format="PNG")
    return buffer.getvalue()


@functools.lru_cache(maxsize=2)
def _etag(body: bytes) -> str:
    """A body's ETag, kept for the last two sent. The page is megabytes and is asked for
    again unchanged, and bytes remember their own hash, so the same object costs no pass
    over it."""
    return f'"{hashlib.md5(body).hexdigest()}"'


def _name(address: str) -> str:
    """The host in a Host or Origin header without its port, empty for none."""
    try:
        return (urlparse(address if "//" in address else f"//{address}").hostname or "").rstrip(".")
    except ValueError:
        return ""


def _is_ip(name: str) -> bool:
    try:
        ip_address(name)
    except ValueError:
        return False
    return True


def _website(name: str) -> bool:
    """Whether a site on the internet could be at this name."""
    try:
        return ip_address(name).is_global
    except ValueError:
        return "." in name and not name.endswith(LOCAL_NAMES)


def _key(settings: Settings) -> bytes:
    """What the session cookie is signed with: the stored secret mixed with the
    password, so changing the password ends every session signed under the old one."""
    return hmac.new(
        settings.session_secret.encode(), settings.admin_password.encode(), hashlib.sha256
    ).digest()


def _sign(key: bytes, expires: int) -> str:
    signature = hmac.new(key, str(expires).encode(), hashlib.sha256).digest()
    return f"{expires}.{base64.urlsafe_b64encode(signature).decode().rstrip('=')}"


def _valid(key: bytes, cookie: str) -> bool:
    expires, _, _signature = cookie.partition(".")
    # A stranger's cookie reaches this. isdigit() is true of "²" and of Arabic-Indic
    # digits that int() then refuses, a long run of them trips int()'s own limit, and
    # compare_digest will not take a str carrying a high byte: all three raise.
    if not cookie.isascii() or not expires.isdigit() or len(expires) > 12:
        return False
    when = int(expires)
    return when > time.time() and hmac.compare_digest(cookie, _sign(key, when))


def _retry_after(status: int) -> dict[str, str] | None:
    # A refusal says when to come back: the window is what the limiter forgives after.
    return {"Retry-After": str(WINDOW)} if status == 429 else None


def _set_cookie(value: str, seconds: int) -> str:
    # No Secure: the frame is http://<pi>:8080 and the flag would drop the cookie
    # on every LAN install. Lax keeps it off another site's cross-site POST.
    return f"{COOKIE}={value}; Max-Age={seconds}; Path={BASE_PATH or '/'}; HttpOnly; SameSite=Lax"


def _banded_page(ctx: modes.Context) -> tuple[bytes, modes.Listing]:
    """The kiosk's page under a margin test, rendered past the page cache so the band
    never lands in it."""
    buffer = io.BytesIO()
    image, listing = modes.page(ctx)
    banded(image.convert("RGB"), ctx.margin, (0, 0, 0)).save(buffer, format="PNG")
    return buffer.getvalue(), listing


def _credit_json(credit: modes.Credit | None) -> dict[str, object] | None:
    return credit and {"name": credit.name, "url": credit.url}


def _art_json(art: modes.Art | None) -> dict[str, object] | None:
    return art and {"credit": _credit_json(art.credit)}


def _listing_json(listing: modes.Listing) -> bytes:
    """Promised to outside programs: a field may be added here, but
    not renamed or removed within a major version."""
    birds = [
        {
            "number": bird.number,
            "names": bird.names,
            "scientific_name": bird.scientific_name,
            "new": bird.new,
            "credit": _credit_json(bird.credit),
        }
        for bird in listing.birds
    ]
    page = {"birds": birds, "perch": _art_json(listing.perch), "border": _art_json(listing.border)}
    return json.dumps(page, ensure_ascii=False).encode()


def _clients_json(clients: list[Client]) -> bytes:
    """Promised like `_listing_json`. What a client sent stays inside `report`, so it
    cannot pass for the frame's own fields."""
    listed = [
        {
            "name": client.name,
            "address": client.address,
            "seen": client.seen.isoformat(timespec="seconds"),
            "report": client.report,
        }
        for client in clients
    ]
    return json.dumps({"clients": listed}, ensure_ascii=False).encode()


def make_handler(
    source: Source,
    images_dir: Path,
    store: SettingsStore,
    panel: Panel | None,
    status: Status,
    setup: wifi.Setup | None = None,
    home: str = "",
    styles: packs.Installer | None = None,
):
    installer = styles or packs.Installer(images_dir, store.path.parent)

    def glass(settings: Settings) -> tuple[int, int] | None:
        """The panel the page is laid out for, or None: nothing for the kiosk to lock to."""
        if panel or settings.external_panel:
            return resolution_of(panel, settings.external_panel_size)
        return None

    # Held across requests: an outage must not blank every viewer at once. Tied
    # to the detector that drew it, since another station's birds are not ours.
    last_page: tuple[bytes, modes.Listing] | None = None
    last_from = ""
    # The panel page last packed for /frame.e6, the poll it carried, and the frame
    # it was packed from.
    packed: tuple[Frame, int, bytes] | None = None
    # The same for /frame.png, with how far it was turned in place of the poll.
    pictured: tuple[Frame, int, bytes] | None = None
    # The kiosk polls every few seconds, so one warning per failed request would
    # never stop. Say it once, and again on recovery.
    unreachable = False
    # Failed sign-ins per client address, newest last, under `guessing`.
    attempts: dict[str, list[float]] = {}
    guessing = threading.Lock()
    clients = Clients()

    def note(message: str, gone: bool) -> None:
        nonlocal unreachable
        if gone and not unreachable:
            log.warning("%s", message)
        elif not gone and unreachable:
            log.info("Detector reachable again")
        else:
            log.debug("%s", message)
        unreachable = gone

    class Handler(BaseHTTPRequestHandler):
        timeout = REQUEST_TIMEOUT
        head = False
        # Set when a route answered from a held copy rather than the detector, so
        # a served page is not mistaken for the detector having come back.
        degraded = False

        def parse_request(self):
            """Takes the base path off the request, so a proxy need not."""
            if not super().parse_request():
                return False
            if not BASE_PATH:
                return True
            if self.path.split("?", 1)[0] == BASE_PATH:
                self.send_response(308)
                self.send_header("Location", BASE_PATH + "/" + self.path[len(BASE_PATH) :])
                self.send_header("Content-Length", "0")
                self.end_headers()
                return False
            if self.path.startswith(BASE_PATH + "/"):
                self.path = self.path[len(BASE_PATH) :]
            return True

        def log_message(self, fmt, *args):
            log.debug("%s %s", self.address_string(), fmt % args)

        def log_error(self, fmt, *args):
            log.warning("%s %s", self.address_string(), fmt % args)

        def _send(
            self, status: int, body: bytes, content_type: str, extra: dict[str, str] | None = None
        ):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            for name, value in (extra or {}).items():
                self.send_header(name, value)
            self.end_headers()
            self._body(body)

        def _send_cached(self, body: bytes, content_type: str, extra: dict[str, str] | None = None):
            # no-cache + ETag lets an unchanged refresh return a bodyless 304.
            etag = _etag(body)
            if self.headers.get("If-None-Match") == etag:
                self.send_response(304)
                self.send_header("ETag", etag)
                for name, value in (extra or {}).items():
                    self.send_header(name, value)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-cache")
            self.send_header("ETag", etag)
            for name, value in (extra or {}).items():
                self.send_header(name, value)
            self.end_headers()
            self._body(body)

        def _body(self, body: bytes):
            if not self.head:
                self.wfile.write(body)

        def _allowed(self) -> bool:
            """Whether this request may reach the admin. No password saved leaves it open."""
            settings = store.get()
            if not settings.admin_locked:
                return True
            # Nothing has been signed until the first sign-in mints a secret, and an
            # empty key would leave the signature derivable from the password alone -
            # every gated route an oracle for it, with no login page to rate limit.
            if not settings.session_secret:
                return False
            return _valid(_key(settings), self._session())

        def _sent_by_website(self) -> bool:
            """Whether a page on another site sent this post to an open admin. Browsers
            leave Sec-Fetch-Site out over plain HTTP, so there only Origin tells. One that
            differs from Host is fine from a local http:// name: a proxy may rewrite Host.
            An https:// one is not, since Tailscale Funnel puts websites on ts.net, nor is
            the null a sandboxed page sends."""
            origin = self.headers.get("Origin")
            if store.get().admin_locked or self.headers.get("Sec-Fetch-Site") or not origin:
                return False
            name = _name(origin)
            if name == _name(self.headers.get("Host", "")):
                return False
            return not origin.startswith("http://") or _website(name)

        def _rebound(self) -> bool:
            """Whether an open admin is asked for by a name a website could have pointed
            at the frame (DNS rebinding), which makes the two one origin to a browser.
            Sec-Fetch-Site means localhost or HTTPS, where the site would need a
            certificate the frame's proxy does not have. A script cannot set it."""
            if store.get().admin_locked or self.headers.get("Sec-Fetch-Site"):
                return False
            name = _name(self.headers.get("Host", ""))
            return not _is_ip(name) and _website(name)

        def _session(self) -> str:
            try:
                jar = SimpleCookie(self.headers.get("Cookie", ""))
            except CookieError:
                return ""  # a stranger's malformed header is not a session
            morsel = jar.get(COOKIE)
            return morsel.value if morsel else ""

        def _ask_to_sign_in(self):
            """A browser is sent to the login page; anything else is told plainly.
            The admin's own fetches land here when a session runs out mid-page."""
            if "text/html" not in self.headers.get("Accept", ""):
                self._send(401, f"sign in at {BASE_PATH}{LOGIN}".encode(), "text/plain")
                return
            self._redirect(LOGIN)

        def _not_here(self):
            # A 401, so an admin page already open reloads onto the text (`signedOut`).
            self._send(401, NOT_HERE, "text/plain")

        def _redirect(self, location: str, cookie: str = ""):
            self.send_response(303)
            self.send_header("Location", BASE_PATH + location)
            if cookie:
                self.send_header("Set-Cookie", cookie)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _basic_password(self) -> str:
            """The password a program sends with a GET, whatever user name is beside it.
            Never asked for with WWW-Authenticate: a browser would open its own dialog."""
            scheme, _, encoded = self.headers.get("Authorization", "").partition(" ")
            if scheme.lower() != "basic":
                return ""
            try:
                return header_text(base64.b64decode(encoded)).partition(":")[2]
            except ValueError:
                return ""

        def _login_page(self, error: str = "", status: int = 200):
            self._send(status, admin.login_page(error).encode(), HTML, _retry_after(status))

        def _sign_in(self, form: dict[str, list[str]]):
            settings = store.get()
            if not settings.admin_locked:
                self._redirect("/admin")  # nothing to sign in to, and no secret to mint
                return
            typed = form.get("password", [""])[0]
            refused, code = self._password_refused(typed, settings, "admin sign-in")
            if refused:
                # Written with `guessing` released: a slow reader would hold every
                # other sign-in behind it.
                self._login_page(refused, code)
                return
            # Minted on the first sign-in rather than at startup, so a frame nobody
            # locked never writes a secret it has no use for.
            if not settings.session_secret:
                settings = store.update(session_secret=secrets.token_urlsafe(32))
            expires = int(time.time()) + SESSION_SECONDS
            cookie = _set_cookie(_sign(_key(settings), expires), SESSION_SECONDS)
            self._redirect("/admin", cookie)

        def _press_refused(self, form: dict[str, list[str]]) -> tuple[str, int]:
            """Whether a press is refused, and with what. A headless client cannot
            hold a session, so a locked frame takes the admin password with each
            press, validated the same way it is during sign in."""
            settings = store.get()
            if not settings.admin_locked:
                return "", 200
            typed = form.get("password", [""])[0]
            if not typed:
                return "Password required.", 401  # not a guess, so not counted
            return self._password_refused(typed, settings, "press")

        def _password_refused(
            self, typed: str, settings: Settings, what: str, polled: bool = False
        ) -> tuple[str, int]:
            """The admin password is checked here and nowhere else: the sign-in and
            /press are held to one limit. A program polling `/status.json` has a count of
            its own, which the right password does not clear: an old one would keep its
            address signed out, and the right one would forgive every guess from there."""
            client = self._client()
            key = f"polling {client}" if polled else client
            # Bytes: compare_digest refuses a str with an "ø" in it, so the owner's own
            # password would take the door off.
            refused, code = self._attempt(key, typed.encode(), settings.admin_password, polled)
            if refused:
                log.warning("Refused %s from %s: %s", what, client, refused)
            return refused, code

        def _attempt(
            self, client: str, typed: bytes, password: str, polled: bool
        ) -> tuple[str, int]:
            """Whether this guess is refused, and with what. The check and the record
            are one step: apart, guesses arriving together all read the same count
            and walk straight past the limit."""
            with guessing:
                if self._throttled(client):
                    return "Too many attempts. Try again in fifteen minutes.", 429
                if not hmac.compare_digest(typed, password.encode()):
                    attempts.setdefault(client, []).append(time.time())
                    return "Wrong password.", 401
                if not polled:
                    attempts.pop(client, None)
                return "", 200

        def _client(self) -> str:
            """Who a failed sign-in is held against, and whose report it is. Behind a
            proxy every request arrives from the proxy, so keying on the socket would let
            one attacker lock the owner out along with themselves."""
            if not store.get().behind_proxy:
                return self.client_address[0]
            # X-Forwarded-For first: a proxy appends to it, so its last hop is always
            # the proxy's word. X-Real-IP passes through untouched from one that
            # does not set it, and a guesser would send a fresh one each try.
            seen_by_proxy = (
                self.headers.get("X-Forwarded-For") or self.headers.get("X-Real-IP") or ""
            )
            # The rightmost hop is the one the nearest proxy saw. Bounded: it is a
            # header a stranger writes, and it ends up as a dict key.
            return seen_by_proxy.rsplit(",", 1)[-1].strip()[:64] or self.client_address[0]

        def _throttled(self, client: str) -> bool:
            now = time.time()
            for address in list(attempts):  # all of them, or a scanner's leavings pile up
                fresh = [at for at in attempts[address] if now - at < WINDOW]
                if fresh:
                    attempts[address] = fresh
                else:
                    del attempts[address]
            # Room for the attempt about to be recorded, so the table stops at TRACKED.
            while len(attempts) >= TRACKED:
                del attempts[next(iter(attempts))]  # insertion order: the oldest first
            return len(attempts.get(client, [])) >= TRIES

        def _on_hotspot(self) -> bool:
            """A phone on the Wi-Fi setup hotspot, which only ever gets the portal (#308).
            The subnet alone is not enough: Kubernetes' default pod CIDR is the same
            10.42.0.0/24, so a reverse proxy there would otherwise get the portal."""
            state = status.wifi
            return state is not None and state.up and wifi.on_hotspot(self.client_address[0])

        def _portal(self, form: dict[str, list[str]] | None = None):
            # Whether a phone's network check reaches the frame is what decides if the portal
            # opens by itself, and nothing else shows it.
            log.info(
                "Portal: %s %s %s%s",
                self.client_address[0],
                self.command,
                self.headers.get("Host", ""),
                urlparse(self.path).path,
            )
            state = status.wifi or wifi.State()
            picked = portal.parse(form) if form is not None else None
            if picked is None or setup is None:
                networks = [(n.ssid, n.secure) for n in state.networks]
                error = state.error or ("Pick a network." if form is not None else "")
                page = portal.choose(state.name, networks, error, _title_font())
                self._send(200, page.encode(), HTML)
                return
            setup.join(*picked)
            self._send(200, portal.joining(picked[0], home, _title_font()).encode(), HTML)

        def _query(self) -> dict[str, list[str]]:
            return parse_qs(urlparse(self.path).query, keep_blank_values=True)

        def _context(self, settings: Settings) -> modes.Context:
            attached = glass(settings)
            locked = settings.web_lock and attached is not None
            return modes.context(
                source,
                images_dir,
                store.path.parent,
                settings,
                namer(settings.primary_language, settings.secondary_language, store.path.parent),
                settings.web_size(attached),
                panel=locked,
                glass=min(attached) if locked and attached else None,
            )

        def _edited(self) -> Settings:
            """Saved settings under the admin's unsaved form state, so the
            preview and its listing show a change before Save."""
            return merged(store.get(), **admin.form_changes(self._query()))

        def _setup_shown(self) -> wifi.State | None:
            """The hotspot's state while the setup screen stands in for the page (#308): only
            on a frame that is offline. Online, the page keeps the birds and the setup screen
            is the panel's alone. Asked afresh each time, since a cable or a join can change
            it while the hotspot is up."""
            state = status.wifi
            if state is None or not state.up or (setup is not None and setup.online()):
                return None
            return state

        def _web_page(self) -> tuple[bytes, modes.Listing]:
            """The web page as PNG, and what it shows."""
            nonlocal last_page, last_from
            shown = self._setup_shown()
            if shown is not None:
                settings = store.get()
                page = modes.setup_screen(
                    shown, settings, settings.web_size(glass(settings)), False
                )
                buffer = io.BytesIO()
                page.save(buffer, format="PNG")
                return buffer.getvalue(), modes.Listing()
            if source.base_url != last_from:
                last_page, last_from = None, source.base_url
            test = status.testing()
            try:
                ctx = self._context(under_test(store.get(), test))
                last_page = modes.png_page(ctx) if test is None else _banded_page(ctx)
            except Unavailable as exc:
                if last_page is None:
                    raise
                self.degraded = True
                note(f"Detector unavailable, serving the last kiosk page ({exc})", True)
            return last_page

        def _page_png(self):
            self._send_cached(self._web_page()[0], "image/png")

        def _page_json(self):
            self._send_cached(_listing_json(self._web_page()[1]), JSON)

        def _preview_png(self):
            # The panel's page where there is one, else the kiosk's.
            settings = replace(self._edited(), web_lock=True)
            self._send_cached(modes.png_bytes(self._context(settings)), "image/png")

        def _client_headers(self) -> dict[str, str]:
            """The Rotation setting and the frame's local time, on every answer to an
            external panel's client. A refusal and a 304 carry them too: the client draws
            its own message then, and may have kept its ETag through a deep sleep but not
            which way it hangs. The time spares a battery client NTP and a timezone."""
            return {
                "Fugleramme-Rotation": str(store.get().rotation),
                "Fugleramme-Time": datetime.now().astimezone().isoformat(timespec="seconds"),
            }

        def _external_frame(self) -> Frame | None:
            """The loop's page for an external panel, or None once refused. Not a
            render of its own: it is already dithered, paced and held through an outage."""
            if not store.get().external_panel:
                self._send(404, b"not found", "text/plain", self._client_headers())
                return None
            frame = status.frame  # once: the loop may hand over a page between two reads
            if frame is None:
                self._send(503, b"no page rendered yet", "text/plain", self._client_headers())
            return frame

        def _e6(self):
            nonlocal packed
            frame = self._external_frame()
            if frame is None:
                return
            if tuple(sorted(frame[0].size, reverse=True)) not in e6.GLASSES:
                refusal = b'/frame.e6 is only for the 7.3", 7.5" and 13.3" panels'
                self._send(404, refusal, "text/plain", self._client_headers())
                return
            poll = store.get().refresh_minutes
            if packed is None or packed[0] is not frame or packed[1] != poll:
                packed = (frame, poll, e6.encode(*frame, poll))
            self._send_cached(packed[2], "application/octet-stream", self._client_headers())

        def _frame_png(self):
            # In the panel's own orientation, so it can be shown without rotating.
            nonlocal pictured
            frame = self._external_frame()
            if frame is None:
                return
            turn = external_turn(store.get().external_panel_size, frame[1])
            if pictured is None or pictured[0] is not frame or pictured[1] != turn:
                buffer = io.BytesIO()
                to_glass(frame[0], turn).save(buffer, format="PNG")
                pictured = (frame, turn, buffer.getvalue())
            self._send_cached(pictured[2], "image/png", self._client_headers())

        def _frame_json(self):
            if glass(store.get()) is None:
                self._send(404, b"not found", "text/plain", self._client_headers())
                return
            listing = status.listing
            if listing is None:
                self._send(503, b"no page rendered yet", "text/plain", self._client_headers())
                return
            self._send_cached(_listing_json(listing), JSON, self._client_headers())

        def _state(self):
            # Cheap enough to poll: one grouped query, no render.
            settings = store.get()
            shown = self._setup_shown()
            if shown is not None:
                key: tuple = (
                    "wifi",
                    shown.name,
                    shown.password,
                    shown.error,
                    settings.web_size(glass(settings)),
                    settings.margin,
                )
            else:
                test = status.testing()
                ctx = self._context(under_test(settings, test))
                key = (
                    modes.state_key(ctx),
                    ctx.margin if test is not None else None,
                )
            token = modes.token(key)
            self._send(200, json.dumps({"token": token}).encode(), JSON)

        def _info(self):
            # Open like the page it describes. The setup screen has no birds to list.
            if self._setup_shown() is not None:
                self._send(200, b"", HTML)
                return
            settings = store.get()
            self._send(200, admin.info(self._context(settings), settings).encode(), HTML)

        def _species(self):
            ctx = self._context(self._edited())
            rows = admin.subjects(ctx)
            html = admin.species_html(rows, ctx.namer, admin.perch_credit(ctx))
            self._send(
                200,
                json.dumps({"count": len(rows), "html": html}).encode(),
                JSON,
            )

        def _stations(self):
            query = self._query()
            try:
                lat, lon = float(query["lat"][0]), float(query["lon"][0])
            except (KeyError, ValueError):
                self._send(400, b"bad place", "text/plain")
                return
            self._send(200, json.dumps(admin.stations_near(lat, lon)).encode(), JSON)

        def _styles(self):
            # Opening the window asks for the list; following an install does not.
            fresh = "fresh" in self._query()
            if fresh:
                packs.listed(max_age=60)
            answer = admin.styles(installer, store.get())
            if fresh:  # what failed while the window was closed is in this answer
                installer.errors.clear()
            self._send(200, json.dumps(answer).encode(), JSON)

        def _admin(self):
            settings = store.get()
            html = admin.page(
                self._context(settings),
                settings,
                status,
                resolution_of(panel, settings.external_panel_size),
                panel is not None,
                store.path.parent,
                self._query().get("refused", [""])[0],
                self._query().get("stations", [""])[0],
            )
            self._send(200, html.encode(), HTML)

        def _update(self):
            self._send(
                200,
                json.dumps(
                    {
                        "updating": bool(status.updating or status.update_requested),
                        "version": __version__,
                        "phase": status.update_phase,
                        "percent": status.update_percent,
                    }
                ).encode(),
                JSON,
            )

        def _status_json(self):
            self._send(200, _clients_json(clients.latest()), JSON)

        def _paper(self):
            self._send_cached(paper_png(), "image/png")

        def _title(self):
            self._send_cached(_title_font(), "font/ttf")

        def _health(self):
            self._send(200, b"ok", "text/plain")

        ROUTES: ClassVar[dict] = {
            "/collage.png": _page_png,
            "/collage.json": _page_json,
            "/frame.json": _frame_json,
            "/frame.e6": _e6,
            "/frame.png": _frame_png,
            "/preview.png": _preview_png,
            "/state": _state,
            "/info": _info,
            "/paper.png": _paper,
            "/title.ttf": _title,
            "/species": _species,
            "/stations": _stations,
            "/styles": _styles,
            "/admin": _admin,
            "/update": _update,
            "/status.json": _status_json,
            "/health": _health,
        }

        def do_GET(self):
            if self._on_hotspot():
                self._portal()
                return
            route = urlparse(self.path).path
            if route == LOGIN:
                if self._allowed():
                    self._redirect("/admin")  # signed in, or nothing to sign in to
                else:
                    self._login_page()
                return
            if route in GATED and self._rebound():
                self._not_here()
                return
            if route in GATED and not self._allowed():
                typed = self._basic_password() if route == "/status.json" else ""
                if not typed:
                    self._ask_to_sign_in()
                    return
                refused, code = self._password_refused(typed, store.get(), "status", polled=True)
                if refused:
                    self._send(code, refused.encode(), "text/plain", _retry_after(code))
                    return
            if route in REPORTED_AT:
                clients.note(self.headers.items(), self._client())
            if route in FILES:
                name, content_type = FILES[route]
                self._send_cached((STATIC_DIR / name).read_bytes(), content_type)
            elif route in self.ROUTES:
                try:
                    self.ROUTES[route](self)
                    note("", self.degraded)
                except Unavailable as exc:
                    # The address stays in the log: /state and /collage.png answer
                    # strangers, and which detector this frame reads is not theirs.
                    note(f"{route}: {exc}", True)
                    self._send(503, b"detector unavailable", "text/plain")
            else:
                self._send(404, b"not found", "text/plain")

        def do_HEAD(self):
            # Full GET, body dropped: a wrong Content-Length is worse than no HEAD.
            self.head = True
            self.do_GET()

        def do_POST(self):
            route = urlparse(self.path).path
            # A browser attaches Basic credentials to a cross-site POST as readily as a
            # cookie, so any page could re-point a frame whose admin is signed in.
            # Anything sending neither Sec-Fetch-Site nor Origin (curl) passes here.
            if self.headers.get("Sec-Fetch-Site") == "cross-site":
                self._send(403, b"cross-site post refused", "text/plain")
                return
            try:
                length = int(self.headers.get("Content-Length", 0))
            except ValueError:
                length = -1
            if length < 0:  # read(-1) reads to EOF, on a socket the sender holds open
                self._send(400, b"bad content-length", "text/plain")
                return
            if length > MAX_BODY:  # this is a form, and it is read before any gate
                self._send(413, b"too large", "text/plain")
                return
            try:
                body = self.rfile.read(length).decode()
            except UnicodeDecodeError:
                self._send(400, b"bad body", "text/plain")
                return
            # keep_blank_values: an emptied field is a change, not an absent one.
            # "None" for the second language and a cleared credential both post blank.
            form = parse_qs(body, keep_blank_values=True)
            if self._on_hotspot():
                self._portal(form)
                return
            # Below the portal, since a phone's sign-in window may send any Origin, and the
            # body, since closing on an unread one can lose the answer.
            if self._sent_by_website():
                self._send(403, NOT_HERE, "text/plain")
                return
            if route == LOGIN:
                self._sign_in(form)
                return
            # Every other post is the admin's, so a new one is closed unless opened here.
            gated = route != "/press"
            # /press too, but only from a browser: a panel's client sends no Origin, and may
            # reach the frame by any name.
            if (gated or self.headers.get("Origin")) and self._rebound():
                self._not_here()
                return
            if gated and not self._allowed():
                self._ask_to_sign_in()
                return
            if route == LOGOUT:
                # A new secret, so the cookie just cleared cannot be handed back: one
                # user, one session. An open frame answers strangers here, and has
                # nothing to revoke.
                if store.get().admin_locked:
                    store.update(session_secret=secrets.token_urlsafe(32))
                self._redirect(LOGIN, _set_cookie("", 0))
                return
            if route == "/press":
                if not store.get().external_panel:
                    self._send(404, b"not found", "text/plain")
                    return
                refused, code = self._press_refused(form)
                if refused:
                    self._send(code, refused.encode(), "text/plain", _retry_after(code))
                    return
                button = form.get("button", [""])[0]
                if button not in buttons.LABELS:
                    self._send(400, b"no such button", "text/plain")
                    return
                buttons.press(button, store, images_dir)
                self._send(204, b"", "text/plain")
                return
            # POST, not a query: the connection test carries a password.
            if route == "/detector":
                answer = admin.connection(form, store.get())
                self._send(200, json.dumps(answer).encode(), JSON)
                return
            if route == "/mat-test":
                edited = merged(store.get(), **admin.form_changes(form))
                until = time.monotonic() + MAT_TEST_SECONDS
                status.mat_test = MatTest(edited.margin, edited.glass_margins(), until)
                self._send(204, b"", "text/plain")
                return
            if route == "/styles":
                name = form.get("style", [""])[0]
                if form.get("action") == ["remove"]:
                    # Or it would be back on the page the moment it is installed again.
                    if installer.remove(name) and store.get().style == name:
                        store.update(style="")
                elif pack := next(
                    (p for p in packs.last_listed() or packs.listed() or () if p.id == name), None
                ):
                    installer.start(pack)
                answer = admin.styles(installer, store.get())
                self._send(200, json.dumps(answer).encode(), JSON)
                return
            if route != "/admin":
                self._send(404, b"not found", "text/plain")
                return
            action = form.get("action", [""])[0]
            if action == "check":
                status.update_error = None
                status.update_available = updates.available(force=True)
            elif action == "update" and status.update_available and not updates.in_container():
                # The loop installs it: exiting mid-render or mid-push is not safe here.
                status.update_requested = status.update_available
            elif action == "reboot" and updates.can_reboot():
                try:
                    updates.reboot()
                except RuntimeError as error:
                    status.reboot_error = str(error)
            else:
                changes = admin.form_changes(form)
                refused = admin.refused(changes)
                if refused:
                    # The stations too, so the note can name the one it was refused for.
                    held = {"refused": refused, "stations": changes.get("detector_station", "")}
                    self._redirect(f"/admin?{urlencode(held)}")
                    return
                password = changes.get("admin_password")
                # Without this the old password, set back, would revive the cookies it signed.
                if password is not None and password != store.get().admin_password:
                    changes["session_secret"] = secrets.token_urlsafe(32)
                store.update(**admin.repointed(changes, store.get()))
                status.mat_test = None
            self._redirect("/admin")

    return Handler


def serve(
    source: Source,
    images_dir: Path,
    host: str,
    port: int,
    store: SettingsStore,
    panel: Panel | None = None,
    status: Status | None = None,
    setup: wifi.Setup | None = None,
    styles: packs.Installer | None = None,
) -> ThreadingHTTPServer:
    """Start the kiosk on a daemon thread. Port 0 asks the OS for one - read it
    back from `server_address[1]`."""
    # Where a phone finds the frame once the setup hotspot has put it on a network.
    home = f"http://{socket.gethostname()}.local:{port}"
    handler = make_handler(
        source, images_dir, store, panel, status or Status(), setup, home, styles
    )
    httpd = ThreadingHTTPServer((host, port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd
