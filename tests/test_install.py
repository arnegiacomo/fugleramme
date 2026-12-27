"""The questions `install.sh` asks: which BirdNET-Go the frame reads, and which one it stops."""

import subprocess
from pathlib import Path

import pytest

from fugleramme.config import REPO_ROOT

OWN = "http://127.0.0.1:8090"
OTHER = "http://10.0.0.5:8080"

# A Pi whose frame and BirdNET-Go are running, so both ports are taken - by themselves.
STAND_INS = """
sudo() { "$@"; }
systemctl() { return 0; }
curl() { return 0; }
ss() { printf 'LISTEN 0 9 *:%s *:* running\\n' 8080 8090; }
"""
RESULT = 'echo "result: $DETECTOR_MODE $DETECTOR_URL $FRAME_PORT $BIRDNET_PORT stop=$DROP_BUNDLED"'


@pytest.fixture
def frame(tmp_path):
    """An installed frame with a BirdNET-Go of its own."""
    (tmp_path / "detector/data").mkdir(parents=True)
    (tmp_path / "detector/.env").touch()
    _frame_env(tmp_path, "bundled", OWN)
    return tmp_path


def _frame_env(frame: Path, mode: str, url: str) -> None:
    (frame / "frame.env").write_text(
        f'FRAME_PORT=8080\nBIRDNET_PORT=8090\nDETECTOR_MODE={mode}\nDETECTOR_URL="{url}"\n'
    )


def _install(frame: Path, *answers: str, yes: bool = False) -> str:
    """What `choose_detector` prints, then what it settled on. The answers come on stdin
    in place of the terminal, one line per question; an empty one takes the default."""
    script = (
        (REPO_ROOT / "install.sh").read_text().replace("</dev/tty", "").removesuffix('main "$@"\n')
    )
    script += f"{STAND_INS}\nASSUME_YES={int(yes)}\nchoose_detector\n{RESULT}\n"
    done = subprocess.run(
        ["bash", "-c", script],
        input="".join(f"{answer}\n" for answer in answers),
        env={"PATH": "/usr/bin:/bin", "HOME": str(frame), "FUGLERAMME_DIR": str(frame)},
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    return done.stdout


def test_a_second_install_keeps_the_ports(frame):
    assert f"result: bundled {OWN} 8080 8090 stop=0" in _install(frame, yes=True)


@pytest.mark.parametrize("answer, stop", [("n", 0), ("y", 1)])
def test_the_install_goes_on_whether_or_not_its_own_birdnet_go_is_stopped(frame, answer, stop):
    out = _install(frame, "3", OTHER, "", answer)
    assert f"result: external {OTHER} 8080 8090 stop={stop}" in out


def test_yes_to_everything_leaves_a_birdnet_go_kept_on_purpose(frame):
    _frame_env(frame, "external", OTHER)
    assert f"result: external {OTHER} 8080 8090 stop=0" in _install(frame, yes=True)


def test_the_birdnet_go_the_frame_reads_is_never_offered_to_be_stopped(frame):
    out = _install(frame, "2", "", "", "y")
    assert f"result: external {OWN} 8080 8090 stop=0" in out


def test_an_address_can_be_typed_without_http(frame):
    assert f"result: external {OTHER} " in _install(frame, "3", "10.0.0.5:8080/", "", "n")


def test_another_machine_is_not_suggested_as_this_pi(frame):
    assert "result: external http://birdnet.local:8080 " in _install(frame, "3", "", "", "n")


@pytest.mark.parametrize("saved, noted", [(OTHER, False), (OWN, True)])
def test_a_detector_saved_on_the_admin_page_is_mentioned_only_when_it_differs(frame, saved, noted):
    (frame / "detector/data/settings.json").write_text(f'{{\n  "detector_url": "{saved}"\n}}\n')
    out = _install(frame, "3", OTHER, "", "n")
    assert ("keeps reading the detector saved" in out) == noted
