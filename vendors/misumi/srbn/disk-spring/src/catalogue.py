"""MISUMI disk springs (SRBN, SSRBN): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2523. Public catalog pages only;
no MISUMI CAD. Codes: <type><D>-<A or B>.

Letters. D is the largest outside diameter, at the upper corner of the outer edge; d the smallest inside diameter, at the lower corner of the
inner edge; H the free height; t the thickness, square to the slanted faces; h the free height less the thickness.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI disk spring"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")

NAMES = "|".join(sorted(TYPES, key=len, reverse=True))
HYPHEN = re.compile(rf"({NAMES})-([A-Z0-9][A-Z0-9.\-]{{0,39}})")
JOINED = re.compile(rf"({NAMES})(?:[ _/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{{0,39}})")
REST = re.compile(r"([1-9][0-9]?(?:\.5)?)-([AB])")


@dataclass
class DiskSpring:
    code: str
    type: str
    size: str
    D: float
    d: float
    t: float
    H: float
    h: float
    material: str = ""
    surface: str = ""
    source: str = ""
    page: str = ""


def split(text, by="|"):
    return [item for item in text.split(by) if item]


def cite(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def diameters():
    return list(dict.fromkeys(r["D"] for r in SIZES.values()))


def form(typ):
    return f"{typ}<D>-A or {typ}<D>-B"


def example(typ):
    return f"{typ}22.5-A"


def parse(code: str, **opts) -> DiskSpring:
    """Read a code or say why the catalog does not offer it. generator.rhai gives the same words."""
    if opts:
        raise ValueError("MISUMI disk springs have no order options")
    text = code.strip().upper()
    if not (found := HYPHEN.fullmatch(text) or JOINED.fullmatch(text)):
        raise ValueError(f"`{text}` is not a {FAMILY} ordering code")
    typ, rest = found.groups()
    number, parts = typ + rest, REST.fullmatch(rest)
    if not parts:
        raise ValueError(f"`{number}` is not a {FAMILY} ordering code; write {form(typ)}, such as {example(typ)}")
    if parts[1] not in diameters():
        raise ValueError(f"{number}: D {parts[1]} mm is not offered for {typ} {cite(typ)}; offered: {', '.join(diameters())}")
    row, kind = SIZES[rest], TYPES[typ]
    return DiskSpring(code=number, type=typ, size=rest, **{k: float(row[k]) for k in ("D", "d", "t", "H", "h")}, material=kind["material"],
                      surface=kind["surface_45_50" if float(row["D"]) >= 45 else "surface"], source=kind["source"], page=kind["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SRBN22.5-A", "SSRBN50-B"]:
        print(parse(c))
