"""The docs' perch list covers every shipped perch plate and its region."""

import importlib.util
import re
from pathlib import Path

from fugleramme.names import PERCH_REGIONS, PERCHES, SUFFIXES

REPO = Path(__file__).resolve().parents[1]
ARTWORK = REPO / "assets" / "artwork"

spec = importlib.util.spec_from_file_location("perches", REPO / "hooks" / "perches.py")
assert spec and spec.loader
perches = importlib.util.module_from_spec(spec)
spec.loader.exec_module(perches)


def test_every_shipped_perch_is_listed():
    rows = perches.rows()
    shipped = {
        path.relative_to(ARTWORK).as_posix()
        for style in ARTWORK.iterdir()
        if (style / PERCHES).is_dir()
        for suffix in SUFFIXES
        for path in (style / PERCHES).glob(f"*{suffix}")
    }
    assert {row["file"] for row in rows} == shipped
    assert len(rows) == len(shipped)


def test_every_perch_has_known_region_and_source():
    for row in perches.rows():
        assert row["region"] in PERCH_REGIONS, row
        assert row["region_label"] == PERCH_REGIONS[row["region"]]
        assert row["source"], row
        assert (ARTWORK / row["file"]).is_file(), row


def test_every_country_on_the_map_maps_to_a_perch_region():
    svg = (REPO / "docs" / "assets" / "world.svg").read_text()
    drawn = set(re.findall(r'data-iso="([^"]+)"', svg)) - {"HM", "TF"}
    assert drawn <= set(perches.COUNTRY_REGIONS)
    assert set(perches.COUNTRY_REGIONS.values()) <= set(PERCH_REGIONS)
