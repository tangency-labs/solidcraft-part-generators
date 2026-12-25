"""MISUMI mini rods (MRS and its other materials): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2493. Public catalog pages only;
no MISUMI CAD. Codes: <type><D>-<L>, with -AC<length> for a tapered point.

Letters. D is the ground outside, L runs from end face to end face, AC is the length of the 15 degree taper on one end, the left one as drawn.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI mini rod"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")

NAMES = "|".join(sorted(TYPES, key=len, reverse=True))
HYPHEN = re.compile(rf"({NAMES})-([A-Z0-9][A-Z0-9.\-]{{0,39}})")
JOINED = re.compile(rf"({NAMES})(?:[ _/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{{0,39}})")
NUMBER = r"((?:0|[1-9][0-9]{0,2})(?:\.[0-9])?)"
REST = re.compile(NUMBER + "-" + NUMBER + "(?:-AC" + NUMBER + ")?")
TAPER = 15                 # degrees a side, printed


@dataclass
class MiniRod:
    code: str
    type: str
    D: float
    length: float
    point: float           # AC, 0 without the taper
    material: str = ""
    surface: str = ""
    source: str = ""
    page: str = ""


def split(text, by="|"):
    return [item for item in text.split(by) if item]


def cite(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def form(typ):
    return f"{typ}<D>-<L> or {typ}<D>-<L>-AC<length>"


def example(typ):
    return f"{typ}1.2-60.0"


def tenths(text):
    """The number with one decimal, as the catalog writes it."""
    return text if "." in text else text + ".0"


def problem(typ, D, L, point, number):
    """Why the catalog does not offer the code, or "". generator.rhai gives the same words."""
    page = cite(typ)
    if D not in SIZES:
        return f"{number}: D {D} mm is not offered for {typ} {page}; offered: 0.5 to 5.0 mm in steps of 0.1 mm"
    row = SIZES[D]
    if not float(row["l_min"]) <= float(L) <= float(row["l_max"]):
        return f"{number}: L {L} mm is outside the printed range 5 to {float(row['l_max']):g} mm for D {D} mm {page}"
    if not point:
        return ""
    if not .5 <= float(point) <= float(row["ac_max"]):
        return f"{number}: AC {point} mm is outside the range for D {D} mm {page}: 0.5 to {float(row['ac_max']):.1f} mm, so that the tip keeps 0.2 mm"
    if float(point) >= float(L):
        return f"{number}: a taper of AC {point} mm leaves no straight part of L {L} mm; the page shows one {page}"
    return ""


def parse(code: str, **opts) -> MiniRod:
    if opts:
        raise ValueError("MISUMI mini rods have no order options")
    text = code.strip().upper()
    if not (found := HYPHEN.fullmatch(text) or JOINED.fullmatch(text)):
        raise ValueError(f"`{text}` is not a {FAMILY} ordering code")
    typ, rest = found.groups()
    if not (parts := REST.fullmatch(rest)):
        raise ValueError(f"`{typ}{rest}` is not a {FAMILY} ordering code; write {form(typ)}, such as {example(typ)}")
    D, L, point = tenths(parts[1]), tenths(parts[2]), tenths(parts[3]) if parts[3] else ""
    number = f"{typ}{D}-{L}" + (f"-AC{point}" if point else "")
    if wrong := problem(typ, D, L, point, number):
        raise ValueError(wrong)
    kind = TYPES[typ]
    return MiniRod(code=number, type=typ, D=float(D), length=float(L), point=float(point or 0), material=f"{kind['material']}, hardness {kind['hardness']}",
                   surface=kind["surface"], source=kind["source"], page=kind["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["MRS1.2-60.0", "MRS1.2-60.0-AC1.0"]:
        print(parse(c))
