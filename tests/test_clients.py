"""What a client says about itself, as kept for /status.json."""

from __future__ import annotations

import pytest

from fugleramme import clients
from fugleramme.clients import Clients


def _sent(**values: str) -> list[tuple[str, str]]:
    return [(f"Fugleramme-Client-{name}", value) for name, value in values.items()]


def test_a_client_is_listed_once_with_what_it_said_last():
    heard = Clients()
    heard.note(_sent(Name="kitchen", Battery="3.92", Firmware="a1"), "192.168.1.40")
    lowercase = [("fugleramme-client-name", "kitchen"), ("fugleramme-client-battery", "3.90")]
    heard.note(lowercase, "192.168.1.77")  # a new address, one client

    (kitchen,) = heard.latest()
    assert (kitchen.name, kitchen.address) == ("kitchen", "192.168.1.77")
    assert kitchen.report == {"battery": "3.90"}


def test_clients_without_a_name_are_told_apart_by_address():
    heard = Clients()
    heard.note(_sent(Battery="3.92"), "192.168.1.40")
    heard.note(_sent(Name=" ", Battery="3.71"), "192.168.1.41")
    assert [(c.name, c.address) for c in heard.latest()] == [
        (None, "192.168.1.40"),
        (None, "192.168.1.41"),
    ]


def test_a_home_assistant_template_can_read_every_name():
    """There, "wakes-since-redraw" is two subtractions."""
    heard = Clients()
    heard.note([("Fugleramme-Client-Wakes-Since-Redraw", "4")], "192.168.1.40")
    assert heard.latest()[0].report == {"wakes_since_redraw": "4"}


def test_a_request_that_says_nothing_is_not_a_client():
    heard = Clients()
    heard.note([("Accept", "*/*"), ("Fugleramme-Battery", "3.92")], "192.168.1.40")
    assert heard.latest() == []


def test_the_client_unheard_for_longest_makes_room():
    heard = Clients()
    for n in range(clients.MAX_CLIENTS):
        heard.note(_sent(Name=str(n)), "192.168.1.40")
    heard.note(_sent(Name="0"), "192.168.1.40")
    heard.note(_sent(Name="new"), "192.168.1.40")

    names = [client.name for client in heard.latest()]
    assert len(names) == clients.MAX_CLIENTS
    assert "1" not in names and {"0", "new"} <= set(names)


def test_a_report_has_a_ceiling():
    heard = Clients()
    heard.note(_sent(**{f"{n}" + "x" * 500: "x" * 500 for n in range(50)}), "192.168.1.40")
    (client,) = heard.latest()
    assert len(client.report) == clients.MAX_HEADERS
    assert {len(text) for sent in client.report.items() for text in sent} == {clients.MAX_CHARS}


@pytest.mark.parametrize("encoding", ["utf-8", "latin-1"])
def test_a_name_keeps_its_letters(encoding):
    """http.server hands a header over as Latin-1, whatever the client wrote."""
    heard = Clients()
    heard.note(_sent(Name="Kjøkken".encode(encoding).decode("latin-1")), "192.168.1.40")
    assert heard.latest()[0].name == "Kjøkken"
