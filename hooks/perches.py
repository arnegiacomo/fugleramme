"""Publish the perch list as `perches.json` beside the docs.

The perches page reads it: one row per bare-branch plate shipped under
`assets/artwork/<style>/perches/`, with its native region and source metadata
from the style's `manifest.json`, built from the tree at build time rather
than kept by hand.
"""

import json
from pathlib import Path

from fugleramme.names import PERCH_REGIONS, PERCHES, artwork_in, origin_of, region_of, source_of

REPO = Path(__file__).resolve().parents[1]
ARTWORK = REPO / "assets" / "artwork"
OUT = "perches.json"
SNAPSHOT = Path(__file__).with_name("species_by_country.json")
_NAMES = {
    "vonwright": "von Wright",
}

# ISO 3166-1 alpha-2 -> PERCH_REGIONS key for shading the perches world map.
_REGION_COUNTRIES: dict[str, str] = {
    "europe": (
        "AD AL AT AX BA BE BG BY CH CY CZ DE DK EE ES FI FO FR GB GG GR HR HU IE "
        "IM IS IT JE LI LT LU LV MC MD ME MK MT NL NO PL PT RO RS RU SE SI SJ SK "
        "SM UA VA XK"
    ),
    "asia": (
        "AE AF AM AZ BD BH BN BT CC CN CX GE HK ID IL IN IQ IR JO JP KG KH KP KR "
        "KW KZ LA LB LK MM MN MO MV MY NP OM PH PK PS QA SA SG SY TH TJ TL TM TR "
        "TW UZ VN YE"
    ),
    "north-america": "BM CA GL MX PM US",
    "central-south-america": (
        "AG AI AR AW BB BL BO BQ BR BS BZ CL CO CR CU CW DM DO EC FK GD GF GP GT "
        "GY HN HT JM KN LC MF MQ MS NI PA PE PR PY SR SV SX TC TT UY VC VE VG VI"
    ),
    "africa": (
        "AO BF BI BJ BW CD CF CG CI CM CV DJ DZ EG EH ER ET GA GH GM GN GQ GW KE "
        "KM LR LS LY MA MG ML MR MU MW MZ NA NE NG RE RW SC SD SH SL SN SO SS ST "
        "SZ TD TG TN TZ UG YT ZA ZM ZW"
    ),
    "oceania": "AS AU CK FJ GU KI NC NF NR NU NZ PF PG PN SB TV VU WS",
}

COUNTRY_REGIONS: dict[str, str] = {
    iso: region for region, isos in _REGION_COUNTRIES.items() for iso in isos.split()
}


def _display_source(name: str) -> str:
    if not name:
        return ""
    return _NAMES.get(name, name.replace("-", " ").title())


def rows() -> list[dict[str, str]]:
    """One row per shipped perch plate across every style, sorted by plant name."""
    listed: list[dict[str, str]] = []
    for style in sorted(ARTWORK.iterdir()):
        if not (style / PERCHES).is_dir():
            continue
        for path in artwork_in(style / PERCHES):
            region = region_of(path)
            listed.append(
                {
                    "name": path.stem.replace("-", " ").capitalize(),
                    "style": style.name,
                    "region": region,
                    "region_label": PERCH_REGIONS.get(region, region),
                    "source": _display_source(source_of(path)),
                    "origin": origin_of(path),
                    "file": path.relative_to(ARTWORK).as_posix(),
                }
            )
    return sorted(listed, key=lambda row: (row["name"], row["style"]))


def _countries() -> dict[str, dict[str, str]]:
    snapshot = json.loads(SNAPSHOT.read_text())["countries"]
    return {
        iso: {"name": snapshot.get(iso, {}).get("name", iso), "region": region}
        for iso, region in COUNTRY_REGIONS.items()
    }


def payload() -> dict[str, object]:
    """Region list, country-to-region map, and all shipped perch rows."""
    return {
        "regions": [{"id": key, "label": label} for key, label in PERCH_REGIONS.items()],
        "countries": _countries(),
        "perches": rows(),
    }


def on_post_build(config, **_) -> None:
    site = Path(config["site_dir"])
    (site / OUT).write_text(json.dumps(payload(), ensure_ascii=False))
