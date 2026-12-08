"""Build assets/bird_labels.txt, every bird a model BirdNET-Go runs can name.

    uv run python tools/vendor_birds.py

Three label lists go in. BirdNET v2.4's is in the repo, and a label on it is a
bird unless its genus is one of `taxa.NON_BIRD_GENERA`. BirdNET+ v3.0's and
Perch v2's are fetched, with the BirdNET v3.0 `taxonomy.csv` BirdNET-Go downloads
beside both to name what they hear: it gives every species a class, so a label
of theirs is a bird when its row says `aves`, read rather than judged.

One line a name, `<scientific name>_<common name>` as BirdNET writes a label.
A bird two models spell differently keeps both lines under one common name:
v2.4's where it has the bird, since that is the name a frame has always given
it, else the one beside the bird's current name.
"""

from __future__ import annotations

import csv
import io
import urllib.request

from fugleramme.config import REPO_ROOT
from fugleramme.names import canonical, normalize
from fugleramme.taxa import LABELS, NON_BIRD_GENERA

V2_4 = REPO_ROOT / "assets" / "birdnet_labels_v2.4.txt"
# The files BirdNET-Go's model catalog downloads, each at a pinned commit. The
# taxonomy is the one it pairs with both models: the same repo's v3.0.4 file has
# no American Barn Owl.
HUB = "https://huggingface.co/tphakala"
TAXONOMY = f"{HUB}/BirdNET-Geomodel/resolve/67cc263fe9d9c0ceb2f34534e75374e877ca2666/taxonomy.csv"
NEWER = (
    f"{HUB}/BirdNET-Plus-V3.0/resolve/070e7e11f47cd8cf1ac57945ddb0665289a7a3e3/full/birdnet-plus-v3.0.1-labels-b1.txt",
    f"{HUB}/Perch-v2-Models/resolve/5097dffb20f9d4157ee165f4c0b54c4e74d6daba/full/perch_v2_labels.txt",
)


def _fetch(url: str) -> str:
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read().decode()


def _newer() -> dict[str, str]:
    """Scientific -> common for the birds among BirdNET+ v3.0's and Perch v2's labels."""
    # BirdNET+ labels carry a common name after the "_", Perch's are the name alone.
    named = {line.split("_")[0] for url in NEWER for line in _fetch(url).splitlines()}
    rows = csv.DictReader(io.StringIO(_fetch(TAXONOMY)))
    return {
        row["sci_name"]: row["com_name"]
        for row in rows
        if row["class_name"] == "aves" and row["sci_name"] in named
    }


def _v2_4() -> dict[str, str]:
    """Scientific -> common for the birds among v2.4's labels."""
    rows = (line.split("_", 1) for line in V2_4.read_text().splitlines() if "_" in line)
    return {
        sci: common
        for sci, common in rows
        if normalize(sci).partition("-")[0] not in NON_BIRD_GENERA
    }


def _named(birds: dict[str, str]) -> dict[str, str]:
    """Species key -> common name. The row under the species' current name is read
    last, so it is the one that names a bird a model lists under two."""
    return {normalize(sci): birds[sci] for sci in sorted(birds, key=lambda s: canonical(s) == s)}


def main() -> None:
    newer, v2_4 = _newer(), _v2_4()
    birds = {**newer, **v2_4}
    common = _named(newer) | _named(v2_4)
    LABELS.write_text("".join(f"{sci}_{common[normalize(sci)]}\n" for sci in sorted(birds)))
    print(f"{LABELS.name}: {len(birds)} names")


if __name__ == "__main__":
    main()
