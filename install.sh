#!/usr/bin/env bash
# One-command bootstrap for a fresh Pi:
#   curl -fsSL https://raw.githubusercontent.com/arnegiacomo/fugleramme/main/install.sh | bash
# Clones the repo, installs missing dependencies, optionally enables USB gadget
# mode, then hands off to run.sh. The split is the reboot: what only takes effect
# on boot lives here, what is safe to re-run against a live frame lives in run.sh.
# Idempotent. Pass options through the pipe with `bash -s -- -y`.
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"

REPO_URL="https://github.com/arnegiacomo/fugleramme.git"
REPO_DIR="${FUGLERAMME_DIR:-$HOME/fugleramme}"
# Empty means the latest release: main can carry work that has not shipped.
REPO_REF="${FUGLERAMME_REF:-}"
ASSUME_YES=0
DROP_BUNDLED=0
NEEDS_REBOOT=0
APT_UPDATED=0
RUN_ARGS=()

# Per-Pi install choices, written to frame.env for run.sh. The defaults are what
# every frame installed before the ports were a question already runs on.
FRAME_PORT=8080
BIRDNET_PORT=8090
DETECTOR_MODE=bundled
DETECTOR_URL=""
# A demo frame makes its birds up (#358) and has no detector at all. A blank
# location is anywhere.
DEMO=0
DEMO_LATITUDE=""
DEMO_LONGITUDE=""
# The detector_kind of the answer: birdnet-go, birdweather or demo. Only
# write_demo_settings reads it, and only this run sets it.
DETECTOR_KIND=birdnet-go

have() { command -v "$1" >/dev/null 2>&1; }

# curl|bash leaves stdin on the script itself, so prompts must read the terminal.
# The node can exist and still be unopenable, so probe it rather than test -r.
has_tty() { (exec </dev/tty) 2>/dev/null; }

# Nothing to ask with -y or without a terminal: take the default and move on.
unattended() { [[ $ASSUME_YES == 1 ]] || ! has_tty; }

# $2 = "yes" to make Enter mean yes, for a step that is all but required.
confirm() {
  [[ $ASSUME_YES == 1 ]] && return 0
  local yes="${2:-}"
  # No terminal means nobody to stop it, so a missing answer is still no.
  if ! has_tty; then
    echo "   no terminal to ask '$1' - assuming no (re-run with -y to auto-accept)"
    return 1
  fi
  local ans=""
  read -rp "$1 [$([[ $yes == yes ]] && echo Y/n || echo y/N)] " ans </dev/tty || return 1
  [[ -z "$ans" ]] && { [[ $yes == yes ]]; return; }
  [[ "$ans" == [yY] || "$ans" == [yY][eE][sS] ]]
}

# Answer on stdout; read's prompt and every diagnostic go to stderr, so the
# caller's command substitution captures the value alone.
ask() {  # $1 = prompt, $2 = default
  local ans=""
  if unattended; then
    echo "$2"
    return 0
  fi
  read -rp "   $1${2:+ [$2]} " ans </dev/tty || ans=""
  echo "${ans:-$2}"
}

# Where a demo's birds come from, as one "latitude, longitude", the shape a map
# copies. Asked again until it reads as one; blank is anywhere.
ask_location() {
  local typed="" current=""
  [[ -n $DEMO_LATITUDE ]] && current="$DEMO_LATITUDE, $DEMO_LONGITUDE"
  echo "   where should the birds come from? blank for anywhere"
  while :; do
    typed="$(ask "latitude, longitude" "$current")"
    if [[ -z $typed ]]; then
      DEMO_LATITUDE="" DEMO_LONGITUDE=""
      return 0
    fi
    if [[ $typed =~ ^[[:space:]]*(-?[0-9]+(\.[0-9]+)?)[[:space:]]*,[[:space:]]*(-?[0-9]+(\.[0-9]+)?)[[:space:]]*$ ]] &&
      awk -v a="${BASH_REMATCH[1]}" -v b="${BASH_REMATCH[3]}" \
        'BEGIN { exit !(a >= -90 && a <= 90 && b >= -180 && b <= 180) }'; then
      DEMO_LATITUDE="${BASH_REMATCH[1]}" DEMO_LONGITUDE="${BASH_REMATCH[3]}"
      return 0
    fi
    echo "   not a place: use degrees, latitude first, e.g. 43.665, -116.180"
    # Nothing to ask again without a terminal: anywhere beats a loop.
    unattended && { DEMO_LATITUDE="" DEMO_LONGITUDE=""; return 0; }
  done
}

listener() {  # $1 = port; prints what holds it, non-zero when free
  have ss || return 1
  local row
  # Columns are State Recv-Q Send-Q Local Peer, plus Process when sudo can see it.
  row="$(sudo ss -ltnp 2>/dev/null | awk -v p=":$1\$" '$4 ~ p {print (NF >= 6 ? $NF : "another process"); exit}')"
  [[ -n "$row" ]] || return 1
  echo "$row"
}

# Unattended, so there is nobody to re-ask: take the next port nothing holds
# rather than one that is bound, which would leave the frame unable to start.
next_free() {  # $1 = first to try
  local port=$1
  while ((port < $1 + 20)); do
    if ! listener "$port" >/dev/null; then
      [[ $port == "$1" ]] || echo "   using $port instead" >&2
      echo "$port"
      return 0
    fi
    port=$((port + 1))
  done
  echo "$1"  # nothing free nearby, so fail loudly on the one that was asked for
}

ask_port() {  # $1 = prompt, $2 = default
  local port held
  while true; do
    port="$(ask "$1" "$2")"
    if [[ ! "$port" =~ ^[0-9]+$ ]] || ((port < 1 || port > 65535)); then
      echo "   not a port number: $port" >&2
      unattended && { next_free "$2"; return 0; }
      continue
    fi
    held="$(listener "$port")" || { echo "$port"; return 0; }
    echo "   port $port is already in use by $held" >&2
    unattended && { next_free "$port"; return 0; }
  done
}

probe_detector() {  # $1 = base URL
  if ! have curl; then
    echo "   no curl to check $1 with - trusting it"
    return 0
  fi
  if curl -fsS -m 5 -o /dev/null "$1/api/v2/health" 2>/dev/null; then
    echo "   $1 answered"
    return 0
  fi
  echo "   $1 did not answer. Installing anyway - point the frame somewhere else"
  echo "   later from http://<this pi>:$FRAME_PORT/admin"
}

# Asked before anything is installed: option 1 needs docker and a mic, the
# others need neither.
choose_detector() {
  echo "==> detector"
  # A re-run offers what this machine already runs on, so -y cannot quietly move
  # an external install back onto a container of its own.
  if [[ -f "$REPO_DIR/frame.env" ]]; then
    # shellcheck source=/dev/null
    source "$REPO_DIR/frame.env"
  fi
  local default=1 choice=""
  [[ $DETECTOR_MODE == external ]] && default=3
  [[ $DEMO == 1 ]] && default=5
  if unattended; then
    choice=$default
  else
    cat <<'EOF'
   Do you have BirdNET-Go installed?
     1) no - install it here, alongside the frame
     2) yes - it already runs on this machine
     3) yes - it runs on another machine
     4) no - I'll use a BirdWeather station instead
     5) no - just show the artwork (a demo of local birds)
EOF
    read -rp "   choice [$default] " choice </dev/tty || choice=$default
  fi
  DEMO=0 DETECTOR_KIND=birdnet-go
  case "${choice:-$default}" in
    2) DETECTOR_MODE=external
       DETECTOR_URL="$(ask "its address" "${DETECTOR_URL:-http://127.0.0.1:8080}")" ;;
    3) DETECTOR_MODE=external
       DETECTOR_URL="$(ask "its address" "${DETECTOR_URL:-http://birdnet.local:8080}")" ;;
    # The frame still wants an address; it is kept for a switch back to BirdNET-Go.
    4) DETECTOR_MODE=external DETECTOR_KIND=birdweather
       DETECTOR_URL="${DETECTOR_URL:-http://birdnet.local:8080}" ;;
    5) DETECTOR_MODE=external DEMO=1 DETECTOR_KIND=demo
       DETECTOR_URL="${DETECTOR_URL:-http://birdnet.local:8080}"
       ask_location ;;
    *) DETECTOR_MODE=bundled ;;
  esac

  FRAME_PORT="$(ask_port "port for the frame's web interface" "$FRAME_PORT")"
  if [[ $DETECTOR_MODE == bundled ]]; then
    BIRDNET_PORT="$(ask_port "port to run BirdNET-Go on" "$BIRDNET_PORT")"
    DETECTOR_URL="http://127.0.0.1:$BIRDNET_PORT"
  else
    DETECTOR_URL="${DETECTOR_URL%/}"
    if [[ $DEMO == 1 ]]; then
      :  # nothing to reach
    elif [[ $DETECTOR_KIND == birdweather ]]; then
      echo "   pick the station on http://<this pi>:$FRAME_PORT/admin, Detector tab"
    else
      probe_detector "$DETECTOR_URL"
    fi
    # A container from a previous bundled install keeps running on its own and
    # keeps detector/.env, which is what makes the self-update converge it.
    if [[ -f "$REPO_DIR/detector/.env" ]]; then
      echo "   this Pi still runs a BirdNET-Go of its own on port $BIRDNET_PORT"
      confirm "   stop it and leave the frame reading $DETECTOR_URL?" && DROP_BUNDLED=1
    fi
  fi
}

# docker or sudo docker, depending on whether the group change has taken effect.
compose_down() {
  local args=(compose --env-file "$REPO_DIR/detector/.env"
              -f "$REPO_DIR/detector/docker-compose.yml" down)
  if docker info >/dev/null 2>&1; then
    docker "${args[@]}"
  else
    sudo docker "${args[@]}"
  fi
}

# The detections stay in detector/data - only the container and the marker go.
drop_bundled_detector() {
  [[ $DROP_BUNDLED == 1 ]] || return 0
  echo "==> stopping this Pi's own BirdNET-Go"
  if have docker; then
    compose_down || echo "   could not stop it - 'docker compose down' in detector/ by hand"
  fi
  rm -f "$REPO_DIR/detector/.env"
  echo "   detections kept in detector/data"
}

# run.sh reads this back on every converge; the self-update never re-runs it, so
# the values here outlive every release.
write_frame_env() {
  cat > "$REPO_DIR/frame.env" <<EOF
FRAME_PORT=$FRAME_PORT
BIRDNET_PORT=$BIRDNET_PORT
DETECTOR_MODE=$DETECTOR_MODE
DETECTOR_URL="$DETECTOR_URL"
DEMO=$DEMO
DEMO_LATITUDE="$DEMO_LATITUDE"
DEMO_LONGITUDE="$DEMO_LONGITUDE"
EOF
}

# Demo is chosen here only, so settings.json is written here: it wins over every
# seed. Leaving demo sets the detector chosen in this run. Other saved settings
# are kept.
write_demo_settings() {
  local file="$REPO_DIR/detector/data/settings.json"
  # Only a demo, or a frame that leaves one, has anything to write. This keeps a
  # normal re-run from touching settings.json at all.
  if [[ $DEMO != 1 ]] && ! grep -qs '"detector_kind": *"demo"' "$file"; then
    return 0
  fi
  mkdir -p "$(dirname "$file")"
  python3 - "$file" "$DETECTOR_KIND" "$DEMO_LATITUDE" "$DEMO_LONGITUDE" <<'PY'
import json
import os
import sys
from pathlib import Path

path, kind, lat, lon = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]


def degrees(text):
    try:
        return float(text)
    except ValueError:
        return None


def saved_settings():
    """The saved settings, or {} when the file is missing or is not a JSON object."""
    try:
        saved = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    return saved if isinstance(saved, dict) else {}


saved = saved_settings()
if kind == "demo":
    saved.update(detector_kind="demo", demo_latitude=degrees(lat), demo_longitude=degrees(lon))
elif saved.get("detector_kind") == "demo":
    saved["detector_kind"] = kind
else:
    sys.exit(0)
# Write a temp file and replace, like SettingsStore._write, so a failed write
# never leaves half a file. 0600: the file can hold passwords.
tmp = path.with_name(path.name + ".tmp")
fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as handle:
    handle.write(json.dumps(saved, indent=2) + "\n")
os.replace(tmp, path)
PY
}

# This script comes from main, but the checkout is the latest release. A release
# before demo mode does not know "demo" and would read BirdNET-Go instead.
require_demo_support() {
  [[ $DEMO == 1 ]] || return 0
  [[ -f "$REPO_DIR/src/fugleramme/demo.py" ]] && return 0
  echo "   $REPO_REF has no demo mode yet. Run the installer again and pick another" >&2
  echo "   answer, or wait for a release with demo mode." >&2
  exit 1
}

need() {
  echo "cannot continue without $1" >&2
  exit 1
}

require_pi() {
  if [[ "$(uname -s)" != "Linux" ]]; then
    echo "install.sh provisions the Pi (Linux). For local development, clone the repo and use 'uv run'." >&2
    exit 1
  fi
  if [[ $EUID -eq 0 ]]; then
    echo "run as your normal user, not root - the checkout and the service unit belong to \$USER." >&2
    exit 1
  fi
  sudo -v
}

require_network() {
  getent hosts deb.debian.org >/dev/null 2>&1 && return 0
  echo "no route out - apt, docker and the BirdNET-Go image all need one." >&2
  echo "Over USB, share your computer's connection with the gadget interface." >&2
  exit 1
}

apt_update() {
  [[ $APT_UPDATED == 1 ]] && return 0
  sudo apt-get update
  APT_UPDATED=1
}

ensure_apt_pkg() {  # $1 = command to probe, $2 = apt package
  have "$1" && return 0
  echo "missing: $1"
  confirm "install $2 via apt?" || need "$1"
  apt_update
  sudo apt-get install -y "$2"
}

ensure_uv() {
  have uv && return 0
  echo "missing: uv"
  confirm "install uv (astral.sh installer)?" || need uv
  curl -fsSL https://astral.sh/uv/install.sh | sh
}

ensure_docker() {
  if have docker && docker compose version >/dev/null 2>&1; then return 0; fi
  echo "missing: docker + compose plugin"
  confirm "install docker (get.docker.com)?" || need docker
  curl -fsSL https://get.docker.com | sudo sh
}

latest_release() {
  git ls-remote --tags --refs "$REPO_URL" 'v*' | sed 's|.*refs/tags/||' | sort -V | tail -n 1
}

ensure_repo() {
  [[ -n $REPO_REF ]] || REPO_REF=$(latest_release)
  [[ -n $REPO_REF ]] || need "a release to install"
  echo "   installing $REPO_REF"
  if [[ -d "$REPO_DIR/.git" ]]; then
    git -C "$REPO_DIR" fetch --depth 1 origin "$REPO_REF"
    # Detached, like the self-update leaves it. --force: uv sync rewrites uv.lock,
    # which a plain checkout refuses to cross. Only tracked files are discarded,
    # and everything the Pi owns is gitignored.
    git -C "$REPO_DIR" checkout --force --detach FETCH_HEAD
    return 0
  fi
  if [[ -e "$REPO_DIR" ]]; then
    echo "$REPO_DIR exists but is not a git checkout - move it aside or set FUGLERAMME_DIR" >&2
    exit 1
  fi
  # Shallow: the Pi only needs the current tree, not every past version of the artwork.
  git -c advice.detachedHead=false clone --depth 1 --branch "$REPO_REF" "$REPO_URL" "$REPO_DIR"
}

ensure_mic() {
  "$REPO_DIR/detector/preflight.sh" >/dev/null 2>&1 && return 0
  echo "==> microphone"
  echo "   no ALSA capture device found"
  confirm "continue installation without a USB mic?" || need "an ALSA capture device"
  RUN_ARGS+=(--skip-mic-check)
}

# Panel access needs spi/i2c/gpio; docker saves a sudo. New groups only reach new logins.
ensure_groups() {
  local g
  for g in docker spi i2c gpio; do
    getent group "$g" >/dev/null 2>&1 || continue
    id -nG "$USER" | grep -qw "$g" && continue
    sudo usermod -aG "$g" "$USER"
    echo "   added $USER to $g"
    NEEDS_REBOOT=1
  done
}

# Raspberry Pi OS images from 2026-04-13 give the first user no passwordless sudo,
# so the frame gets exactly what it runs as root: the admin's Reboot and the Wi-Fi
# setup's network changes (wifi.py). A frame installed before has its own rule and
# keeps it. An update cannot write this; re-running the install can.
ensure_sudoers() {
  local file=/etc/sudoers.d/fugleramme tmp
  tmp="$(mktemp)"
  cat >"$tmp" <<EOF
$USER ALL=(root) NOPASSWD: /usr/bin/systemctl reboot, /usr/bin/nmcli, /usr/sbin/nft -f -, /usr/sbin/nft delete table ip fugleramme, /usr/bin/tee /etc/NetworkManager/dnsmasq-shared.d/fugleramme.conf
EOF
  if sudo cmp -s "$tmp" "$file"; then
    rm -f "$tmp"
    echo "   already set"
    return 0
  fi
  # A broken file in sudoers.d breaks sudo itself, so it is checked before it goes in.
  if ! sudo visudo -cqf "$tmp"; then
    rm -f "$tmp"
    echo "   could not write the sudo rule; Reboot and Wi-Fi setup stay unavailable"
    return 0
  fi
  sudo install -m 0440 -o root -g root "$tmp" "$file"
  rm -f "$tmp"
  echo "   $file written"
}

# SPI for the pixels, I2C for the EEPROM inky.auto() identifies the board from.
# Overlays and raspi-config calls mirror pimoroni/inky's own installer.
ensure_panel_bus() {
  local boot_config="/boot/firmware/config.txt" line
  [[ -f "$boot_config" ]] || boot_config="/boot/config.txt"
  [[ -f "$boot_config" ]] || return 0

  # Not fatal: without the buses the frame still serves the kiosk.
  if have raspi-config; then
    sudo raspi-config nonint do_i2c 0 || echo "   could not enable I2C"
    sudo raspi-config nonint do_spi 0 || echo "   could not enable SPI"
  fi

  for line in dtoverlay=i2c1 dtoverlay=i2c1-pi5 dtoverlay=spi0-0cs; do
    grep -qxF "$line" "$boot_config" && continue
    echo "$line" | sudo tee -a "$boot_config" >/dev/null
    echo "   $line added to $boot_config"
    NEEDS_REBOOT=1
  done
  return 0
}

ensure_gadget() {
  # Trixie images ship the package with gadget mode off, so being installed says nothing about being on.
  # `status` exits 0 either way; only its text tells. Not grep -q: it stops reading at the match, and under
  # pipefail the SIGPIPE it leaves `status` with fails the check.
  if have rpi-usb-gadget && sudo rpi-usb-gadget status 2>/dev/null | grep 'mode is on' >/dev/null; then
    echo "   already on"
    return 0
  fi
  local model force=()
  model=$(tr -d '\0' </proc/device-tree/model 2>/dev/null || true)
  # rpi-usb-gadget lists this board as "Model A+", but it calls itself "Model A Plus", so the exact match
  # misses it and the board is asked about as if unsupported.
  if [[ $model == "Raspberry Pi 3 Model A Plus"* ]]; then
    echo "   the 3A+ has no USB-C port: gadget mode needs a USB-A to USB-A cable with its 5V wire cut"
    force=(--force)
  fi
  confirm "enable USB gadget mode (SSH over a USB cable)?" || { echo "   skipped"; return 0; }
  if ! have rpi-usb-gadget; then
    apt_update
    sudo apt-get install -y rpi-usb-gadget
  fi
  # On a board it does not know, `on` asks whether to go ahead on stdin, which under curl|bash is this
  # script, and asks again forever once that runs out. Give it the terminal, or a no when there is none.
  if has_tty; then
    # shellcheck disable=SC2024 # the user's own terminal, opened as the user on purpose
    sudo rpi-usb-gadget on "${force[@]}" </dev/tty || { echo "   not turned on"; return 0; }
  else
    sudo rpi-usb-gadget on "${force[@]}" <<<n || { echo "   not turned on: rpi-usb-gadget does not know this board"; return 0; }
  fi
  NEEDS_REBOOT=1
  cat <<'EOF'
   Two things gadget mode needs that this script will not do for you:
     - Pi 5 only: early EEPROMs ship with the USB-C data path disabled, and
       reflashing the card does not touch it.
           sudo rpi-eeprom-update -a
           sudo rpi-eeprom-config -e     # add a line: PSU_MAX_CURRENT=3000
     - your computer has to share its connection over the gadget interface
       before the Pi can reach the internet through the cable.
EOF
}

finish() {
  if [[ $NEEDS_REBOOT == 0 ]]; then
    echo "==> up. Kiosk: http://$(hostname -I | awk '{print $1}'):$FRAME_PORT"
    echo "    Logs: journalctl -u fugleramme-frame -f"
    return 0
  fi
  echo "==> installed, reboot needed before the panel will drive."
  if [[ $DETECTOR_MODE == bundled ]]; then
    echo "    BirdNET-Go is already listening; the frame starts itself on boot."
  else
    echo "    The frame starts itself on boot."
  fi
  if confirm "reboot now?" yes; then
    sudo reboot
  else
    echo "    Run 'sudo reboot' when you are ready."
  fi
}

main() {
  for arg in "$@"; do
    case "$arg" in
      -y|--yes) ASSUME_YES=1 ;;
      *) echo "unknown argument: $arg (accepts -y/--yes)" >&2; exit 1 ;;
    esac
  done

  require_pi
  require_network

  choose_detector

  echo "==> dependencies"
  ensure_apt_pkg git git
  ensure_uv
  if [[ $DETECTOR_MODE == bundled ]]; then
    ensure_docker
    ensure_apt_pkg arecord alsa-utils
  fi

  echo "==> repo"
  ensure_repo
  require_demo_support
  write_frame_env
  write_demo_settings
  drop_bundled_detector

  if [[ $DETECTOR_MODE == bundled ]]; then
    ensure_mic
  fi

  echo "==> groups"
  ensure_groups

  echo "==> sudo"
  ensure_sudoers

  echo "==> panel bus"
  ensure_panel_bus

  echo "==> usb gadget"
  ensure_gadget

  echo "==> converge"
  # No SPI and no group membership until the reboot, so leave the frame enabled
  # but stopped rather than let it come up web-only and look broken.
  [[ $NEEDS_REBOOT == 1 ]] && RUN_ARGS+=(--no-start)
  "$REPO_DIR/run.sh" "${RUN_ARGS[@]}"

  finish
}

# Called last so a truncated download cannot execute half a script.
main "$@"
