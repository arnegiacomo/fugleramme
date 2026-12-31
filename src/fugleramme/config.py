"""Static, per-launch configuration for the frame service.

Paths, the detector's address and the network binding come from CLI flags.
Presentation settings that change at runtime (kiosk resolution, rotation,
lookback) live in the admin-owned settings file instead - see settings.py.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# Kiosk render heights, named for the screen they match. Locked to the panel, the
# width follows the panel's aspect: a different shape packs a different page.
WEB_HEIGHTS: dict[str, int] = {
    "720p": 720,
    "1080p": 1080,
    "1440p": 1440,
    "4K": 2160,
}

DEFAULT_WEB_RESOLUTION = "1080p"

# The kiosk's own shape once unlocked from the panel, as (width, height).
WEB_ASPECTS: dict[str, tuple[int, int]] = {
    "16:9": (16, 9),
    "16:10": (16, 10),
    "4:3": (4, 3),
    "3:2": (3, 2),
}

# The fallback panel's shape: what a panel-less kiosk packs unless told otherwise.
DEFAULT_WEB_ASPECT = "4:3"

# The Inky Impressions inky.auto knows, by diagonal in inches, as native landscape
# (w, h): the sizes an external panel can be picked at.
PANEL_SIZES: dict[str, tuple[int, int]] = {
    "4": (640, 400),
    "5.7": (600, 448),
    "7.3": (800, 480),
    "7.5": (1024, 600),
    "13.3": (1600, 1200),
    "13.3-portrait": (1600, 1200),
}

# Sizes whose /frame.png is portrait. The page is the landscape size's.
PORTRAIT_PANELS = frozenset({"13.3-portrait"})

# Nothing picked: the external panel takes this frame's Inky's size, as it did
# before there was a pick, else the 13.3".
SAME_AS_INKY = ""
DEFAULT_PANEL_SIZE = "13.3"

# Network defaults, single source for the app. The kiosk + admin bind here; the
# BirdNET-Go container publishes its own UI on BIRDNET_PORT (detector/docker-compose.yml).
DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 8080
BIRDNET_PORT = 8090

# The bundled container publishes here, so an existing appliance keeps working
# with nothing written to settings.json.
DEFAULT_DETECTOR_URL = f"http://127.0.0.1:{BIRDNET_PORT}"

# Published docs site (mkdocs.yml site_url).
DOCS_URL = "https://arnegiacomo.dev/fugleramme/"

# Self-update source. HTTPS, not the ssh origin: a service fetch has no agent.
REPO_HTTPS_URL = "https://github.com/arnegiacomo/fugleramme.git"
RELEASES_API = "https://api.github.com/repos/arnegiacomo/fugleramme/releases/latest"

# The styles the admin offers. Read from main, so one is listed without a release.
STYLES_URL = "https://raw.githubusercontent.com/arnegiacomo/fugleramme/main/assets/styles.json"

# Where the admin sends a list of birds without art.
NEW_ISSUE_URL = "https://github.com/arnegiacomo/fugleramme/issues/new"

# Repo root: src/fugleramme/config.py -> repo root is three parents up.
REPO_ROOT = Path(__file__).resolve().parents[2]


# BirdNET-Go's SQLite, bind-mounted to detector/data. The frame reads the API,
# not this file; the path is here for the backup a container image bump needs.
DEFAULT_DB_PATH = REPO_ROOT / "detector" / "data" / "birdnet.db"

# Runtime presentation settings (#2), gitignored next to the DB.
DEFAULT_CONFIG_PATH = REPO_ROOT / "detector" / "data" / "settings.json"


@dataclass(frozen=True)
class Config:
    images_dir: Path
    detector_url: str | None  # the --detector flag; None leaves the env or the default
    output_path: Path
    host: str
    port: int
    config_path: Path
