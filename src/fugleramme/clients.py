"""What the programs on other devices say about themselves, e.g. a battery level (#495).

A client adds `Fugleramme-Client-` headers to the requests it already makes for the page,
and `/status.json` passes on the last ones as text. Nothing here acts on one.

In memory only: a restart forgets them until each client asks for its next page.
"""

from __future__ import annotations

import threading
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

PREFIX = "fugleramme-client-"

# Anyone who can reach the frame can send these, so what is kept has a ceiling.
MAX_CLIENTS = 10
MAX_HEADERS = 20
MAX_CHARS = 100


@dataclass(frozen=True)
class Client:
    name: str | None
    address: str
    seen: datetime
    report: dict[str, str]


class Clients:
    """The last report from each client, told apart by name, or by address without one."""

    def __init__(self) -> None:
        self._latest: dict[str, Client] = {}
        self._lock = threading.Lock()

    def note(self, headers: Iterable[tuple[str, str]], address: str) -> None:
        """Keep what a request says about its client, if it says anything."""
        report = _report(headers)
        if not report:
            return
        name = report.pop("name", "") or None
        key = name or address
        with self._lock:
            self._latest.pop(key, None)  # to the end, so the first is the longest unheard
            self._latest[key] = Client(name, address, datetime.now().astimezone(), report)
            if len(self._latest) > MAX_CLIENTS:
                del self._latest[next(iter(self._latest))]

    def latest(self) -> list[Client]:
        with self._lock:
            return list(self._latest.values())


def _report(headers: Iterable[tuple[str, str]]) -> dict[str, str]:
    sent = [
        (_field(header), header_text(value.encode("latin-1")).strip()[:MAX_CHARS])
        for header, value in headers
        if header.lower().startswith(PREFIX)
    ]
    return dict(sent[:MAX_HEADERS])


def _field(header: str) -> str:
    # A "-" would read as a minus in a Home Assistant template.
    return header[len(PREFIX) :].lower().replace("-", "_")[:MAX_CHARS]


def header_text(sent: bytes) -> str:
    """A client's "Kjøkken" is UTF-8 or Latin-1, though http.server reads it as Latin-1."""
    try:
        return sent.decode()
    except UnicodeDecodeError:
        return sent.decode("latin-1")
