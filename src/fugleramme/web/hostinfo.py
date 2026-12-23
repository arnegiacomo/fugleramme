"""Facts about the machine the frame runs on, for the admin's System panel.

Nothing here renders - the admin decides how a probe reads.
"""

from __future__ import annotations

import json
import shutil
import socket
import time
from http.client import HTTPException
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import urlopen

from ..birdweather import BirdWeatherSource
from ..source import NoSuchStation, Unavailable

_ONLINE_TTL = 60
# The row a user watches while fixing it, so cached only long enough to keep a
# burst of reloads off the probe.
_DETECTOR_TTL = 5
_STATION_TIMEOUT = 5  # BirdWeather takes up to a couple of seconds to answer
_online_cache: tuple[float, bool] | None = None
_detector_cache: tuple[str, float, tuple[str, str]] | None = None
_station: BirdWeatherSource | None = None


def reachable(host: str, port: int) -> bool:
    try:
        socket.create_connection((host, port), timeout=1).close()
        return True
    except OSError:
        return False


def _default_iface() -> str:
    """Interface holding the default route. Linux only; other dev hosts get nothing."""
    try:
        rows = Path("/proc/net/route").read_text().splitlines()[1:]
    except OSError:
        return ""
    # Columns are Iface, Destination (hex, all-zero for the default route).
    return next((f[0] for r in rows if len(f := r.split()) > 1 and f[1] == "00000000"), "")


def online() -> tuple[bool, str]:
    """Whether the internet answers, and the interface it goes out of. Cached,
    so a page load never waits out a dead link twice in a minute."""
    global _online_cache
    now = time.monotonic()
    if _online_cache is None or now - _online_cache[0] >= _ONLINE_TTL:
        # Cloudflare by IP - no name lookup to hang on; 443 since some networks filter 53.
        _online_cache = (now, reachable("1.1.1.1", 443))
    return _online_cache[1], _default_iface()


def detector(url: str) -> tuple[str, str]:
    """How BirdNET-Go answers at `url` - "ok", "auth" or "down" - and the version
    it reports. Cached like `online()`, but briefly."""
    global _detector_cache
    now = time.monotonic()
    cached = _detector_cache if _detector_cache and _detector_cache[0] == url else None
    if cached is None or now - cached[1] >= _DETECTOR_TTL:
        _detector_cache = (url, now, _probe_detector(url))
        return _detector_cache[2]
    return cached[2]


def _probe_detector(url: str) -> tuple[str, str]:
    try:
        with urlopen(f"{url}/api/v2/health", timeout=3) as response:
            return "ok", str(json.load(response).get("version") or "")
    except HTTPError as error:
        # PrivateMode gates /health along with the rest, so a refusal is a
        # detector that is up and will not talk to us - never an absent one.
        return ("auth" if error.code in (401, 403) else "down"), ""
    except (OSError, ValueError, HTTPException):
        return "down", ""


def stations(url: str) -> tuple[str, dict[str, dict[str, Any] | None]]:
    """How BirdWeather answers for the stations `url` lists - "ok", "missing"
    (`url` names none) or "down" - and how it describes each one, None for a
    station it does not have (`BirdWeatherSource.about`). One source is kept
    for the list, so BirdWeather is asked about each at most once a minute
    however often the page loads."""
    global _station
    if _station is None or _station.base_url != url.rstrip("/"):
        _station = BirdWeatherSource(url, timeout=_STATION_TIMEOUT)
    try:
        return "ok", _station.about()
    except NoSuchStation:
        return "missing", {}
    except Unavailable:
        return "down", {}


def lan_address(container: bool = False) -> str:
    host = socket.gethostname()
    if container:
        # Docker's own id, which resolves nowhere: the way in is the host's
        # address and its published port, neither visible from in here.
        host = f"container {host}"
    elif "." not in host:
        host += ".local"  # avahi publishes it; the Pi's bare hostname does not resolve off-box
    try:
        # Connecting a UDP socket sends nothing; it just picks the outbound interface.
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 1))
            return f"{host} · {s.getsockname()[0]}"
    except OSError:
        return host


def disk_free(path: Path) -> str:
    # detector/data is created by whatever writes to it first, so on a fresh
    # checkout it need not exist yet. Report the filesystem it will land on.
    usage = shutil.disk_usage(next(p for p in (path, *path.parents) if p.exists()))
    return f"{usage.free / 1e9:.0f} GB free of {usage.total / 1e9:.0f} GB"
