"""Build assets/bird_sizes.csv, the body mass each bird is drawn to.

    uv run python tools/vendor_sizes.py

Two datasets go in, both CC BY 4.0, each a spreadsheet at a pinned Figshare file:

- AVONET (Tobias et al. 2022, Ecology Letters), its eBird 2021 sheet, comes first:
  its masses are measured means.
- BIRDBASE v2025.1 (Sekercioglu et al. 2025, Scientific Data) fills in the species
  AVONET has no row for. It names each species under four taxonomies, eBird/Clements
  2024 among them, so it knows the birds split since AVONET was measured. It only
  fills in because its average is the midpoint of the lightest and heaviest bird
  it has on record, which a single odd value moves a long way.

One row a name, `scientific_name,mass_g,source`, and one row a species as
`names.normalize` keys it, since `sizes` looks a mass up by that key. A BIRDBASE
species is listed under every name its taxonomies give it; where two species
share a name the eBird/Clements one keeps it, since that is the taxonomy the
detector's models speak.
"""

from __future__ import annotations

import csv
import io
import urllib.request
import zipfile
from collections.abc import Iterator
from xml.etree import ElementTree

from fugleramme.config import REPO_ROOT
from fugleramme.names import normalize

SIZES = REPO_ROOT / "assets" / "bird_sizes.csv"  # not from `render.sizes`, which loads it

FIGSHARE = "https://ndownloader.figshare.com/files"
BIRDBASE = f"{FIGSHARE}/55634729"  # BIRDBASE v2025.1 Sekercioglu et al. Final.xlsx
AVONET = f"{FIGSHARE}/38429873"  # ELEData.zip, which holds the sheet below
AVONET_SHEET = "ELEData/TraitData/AVONET2_eBird.xlsx"

# BIRDBASE's name columns, in the order a name shared by two species is settled.
TAXONOMIES = (
    "eBird/Clements (V2024b)",
    "AviList v1 2025",
    "IOC World Bird List (v15.1)",
    "HBW/BirdLife International (v9.1)",
    "Latin (BirdLife > IOC > Clements>AviList)",
)

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def _fetch(url: str) -> zipfile.ZipFile:
    with urllib.request.urlopen(url, timeout=300) as response:
        return zipfile.ZipFile(io.BytesIO(response.read()))


def _rows(book: zipfile.ZipFile, sheet: str) -> Iterator[dict[str, str]]:
    """A worksheet's rows, each as column letters -> text. An .xlsx is a zip of
    XML: a cell either holds its value or indexes the workbook's shared strings,
    and an empty cell is simply absent, so a row is keyed by column, not position."""
    shared = ElementTree.parse(book.open("xl/sharedStrings.xml")).getroot()
    strings = ["".join(text.text or "" for text in item.iter(f"{_NS}t")) for item in shared]
    for _event, row in ElementTree.iterparse(book.open(f"xl/worksheets/{sheet}.xml")):
        if row.tag != f"{_NS}row":
            continue
        cells = {}
        for cell in row:
            value = cell.findtext(f"{_NS}v")
            if value is not None:
                column = cell.get("r", "").rstrip("0123456789")
                cells[column] = strings[int(value)] if cell.get("t") == "s" else value
        yield cells
        row.clear()


def _table(book: zipfile.ZipFile, sheet: str, header: int) -> Iterator[dict[str, str]]:
    """The rows under a worksheet's header row, each as heading -> text."""
    rows = _rows(book, sheet)
    for _ in range(header):
        next(rows)
    head = {column: name.strip() for column, name in next(rows).items()}
    return ({head[column]: text for column, text in row.items() if column in head} for row in rows)


def _mass(text: str) -> float | None:
    try:
        return float(text)
    except ValueError:
        return None


def _birdbase() -> Iterator[tuple[str, float]]:
    """(name, grams) for every name BIRDBASE gives a species it has a mass for."""
    # Its headings are the second row; the first groups them.
    rows = list(_table(_fetch(BIRDBASE), "sheet1", header=1))
    for taxonomy in TAXONOMIES:
        for row in rows:
            name, mass = row.get(taxonomy, "").strip(), _mass(row.get("Average Mass", ""))
            if name and mass:
                yield name, mass


def _avonet() -> Iterator[tuple[str, float]]:
    book = zipfile.ZipFile(io.BytesIO(_fetch(AVONET).read(AVONET_SHEET)))
    for row in _table(book, "sheet2", header=0):
        mass = _mass(row.get("Mass", ""))
        if mass:
            yield row["Species2"].strip(), mass


def main() -> None:
    masses: dict[str, tuple[str, float, str]] = {}
    # Where two AVONET rows fold to one species the later one stands, as it did
    # when `sizes` read AVONET's own sheet.
    for name, mass in _avonet():
        masses[normalize(name)] = (name, round(mass, 1), "avonet")
    for name, mass in _birdbase():
        masses.setdefault(normalize(name), (name, round(mass, 1), "birdbase"))
    with SIZES.open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["scientific_name", "mass_g", "source"])
        writer.writerows(sorted(masses.values()))
    birdbase = sum(source == "birdbase" for _name, _mass, source in masses.values())
    print(f"{SIZES.name}: {len(masses)} species, {birdbase} of them from BIRDBASE")


if __name__ == "__main__":
    main()
