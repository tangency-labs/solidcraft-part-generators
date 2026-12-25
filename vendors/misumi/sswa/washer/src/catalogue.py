"""MISUMI washers for coil springs (SSWA): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2547. Public catalog pages only;
no MISUMI CAD. Codes: SSWA<D>-<t>.

Letters. D is the outside, d the hole that belongs to it, t the thickness between the two flat faces.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI coil spring washer SSWA"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")

NAMES = "|".join(sorted(TYPES, key=len, reverse=True))
HYPHEN = re.compile(rf"({NAMES})-([A-Z0-9][A-Z0-9.\-]{{0,39}})")
JOINED = re.compile(rf"({NAMES})(?:[ _/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{{0,39}})")
REST = re.compile(r"([1-9][0-9]?(?:\.[0-9])?)-([1-9])(\.[0-9])?")


@dataclass
class Washer:
    code: str
    type: str
    D: float
    d: float
    t: float
    outer: float           # as drawn: the middle of the printed limits, as are the next two
    hole: float
    thick: float
    material: str = ""
    surface: str = ""
    source: str = ""
    page: str = ""


def split(text, by="|"):
    return [item for item in text.split(by) if item]


def cite(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def form(typ):
    return f"{typ}<D>-<t>"


def example(typ):
    return f"{typ}15-2.0"


def middle(row, name):
    return (float(row[name + "_lower"]) + float(row[name + "_upper"])) / 2


def parse(code: str, **opts) -> Washer:
    """Read a code or say why the catalog does not offer it. generator.rhai gives the same words."""
    if opts:
        raise ValueError("MISUMI SSWA washers have no order options")
    text = code.strip().upper()
    if not (found := HYPHEN.fullmatch(text) or JOINED.fullmatch(text)):
        raise ValueError(f"`{text}` is not a {FAMILY} ordering code")
    typ, rest = found.groups()
    if not (parts := REST.fullmatch(rest)):
        raise ValueError(f"`{typ}{rest}` is not a {FAMILY} ordering code; write {form(typ)}, such as {example(typ)}")
    D, t, kind = parts[1], parts[2] + (parts[3] or ".0"), TYPES[typ]
    number = f"{typ}{D}-{t}"
    if D not in SIZES:
        raise ValueError(f"{number}: D {D} mm is not offered for {typ} {cite(typ)}; offered: {', '.join(SIZES)}")
    if t not in split(kind["t"]):
        raise ValueError(f"{number}: t {t} mm is not offered for {typ} {cite(typ)}; offered: {', '.join(split(kind['t']))}")
    row = SIZES[D]
    return Washer(code=number, type=typ, D=float(D), d=float(row["d"]), t=float(t), outer=float(D) + middle(row, "D"), hole=float(row["d"]) + middle(row, "d"),
                  thick=float(t) + middle(kind, "t"), material=kind["material"], surface=kind["surface"], source=kind["source"], page=kind["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SSWA15-2.0", "SSWA11.5-1.0"]:
        print(parse(c))
