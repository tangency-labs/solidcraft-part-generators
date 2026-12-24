"""MISUMI timing belt guides (BTG, BTGZ): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1446. Public catalog pages only;
no MISUMI CAD. Codes: BTG<nominal>-<L> without holes, BTGZ<nominal>-<L>-P<pitch>-H<number of holes>-K<screw> with counterbored holes.

Letters. A is the width of the channel, C the overall width, D the overall height, B the height of the channel floor above the flat back
and E the depth of the channel (D = B + E). d is the through hole, d1 the counterbore, h its depth from the channel floor.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI timing belt guide"
PAGE = "(2019 US catalog p.1446)"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
SCREWS = _load("screws.csv")
RANGES = _load("ranges.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}

NAMES = "|".join(sorted(TYPES, key=len, reverse=True))
CODE = re.compile(rf"({NAMES})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{{0,39}})", re.I | re.A)
WHOLE = r"[1-9][0-9]{0,3}"
REST = re.compile(rf"({WHOLE}[A-Z]?)-({WHOLE})(?:-P({WHOLE})-H({WHOLE})-K({WHOLE}))?")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Guide:
    code: str
    type: str
    nominal: str
    A: float
    B: float
    C: float
    D: float
    E: float
    length: int
    pitch: int                 # 0 without holes
    positions: tuple           # x of the hole axes
    screw: str
    d: float
    d1: float
    h: float
    belts: str
    material: str
    source: str
    page: str


def offered(name):
    """The printed range in words."""
    row = RANGES[name]
    unit = f" {row['unit']}" if row["unit"] else ""
    step = f" in {row['step']}{unit} steps" if row["step"] != "1" else ""
    return f"{row['low']} to {row['high']}{unit}{step}"


def _in_range(name, value, number):
    low, high, step = (int(RANGES[name][k]) for k in ("low", "high", "step"))
    if not low <= value <= high or (value - low) % step:
        raise ValueError(f"{number}: {name} {value} is not offered; offered: {offered(name)} {PAGE}")


def parse(code: str, **opts) -> Guide:
    if opts:
        raise ValueError("MISUMI timing belt guides have no order options")
    text = code.strip().upper()
    if not (m := CODE.fullmatch(text)):
        raise NotPrinted(f"`{text}` is not a {FAMILY} ordering code")
    return hyphen.parse(m[1] + m[2], lambda number: _read(m[1], number), NotPrinted)


def _read(typ, number):
    """`number` with the type already read; a hyphen inside the type letters never makes a code."""
    rest = REST.fullmatch(number[len(typ):]) if number.startswith(typ) else None
    if not rest:
        raise NotPrinted(f"`{number}` is not a {FAMILY} ordering code; write BTG<nominal>-<L>, such as BTG150-300, "
                         "or BTGZ<nominal>-<L>-P<pitch>-H<holes>-K<screw>, such as BTGZ200A-1200-P160-H8-K5")
    nominal, length = rest[1], int(rest[2])
    if nominal not in SIZES:
        raise ValueError(f"{number}: nominal {nominal} is not listed; listed: {', '.join(SIZES)} {PAGE}")
    _in_range("L", length, number)
    drilled = rest[3] is not None
    row = SIZES[nominal]
    if TYPES[typ]["holes"] == "yes" and row["holes"] == "no":
        raise ValueError(f"{number}: nominal {nominal} is not available for BTGZ {PAGE}; without holes the code is BTG{nominal}-{length}")
    if TYPES[typ]["holes"] == "yes" and not drilled:
        raise ValueError(f"{number}: BTGZ needs the holes, -P<pitch>-H<holes>-K<screw> {PAGE}; without holes the code is BTG{nominal}-{length}")
    if TYPES[typ]["holes"] == "no" and drilled:
        raise ValueError(f"{number}: BTG has no holes {PAGE}; with holes the type is BTGZ")
    positions, pitch, screw = (), 0, None
    if drilled:
        pitch, count, screw = int(rest[3]), int(rest[4]), rest[5]
        _in_range("P", pitch, number)
        _in_range("H", count, number)
        if screw not in SCREWS:
            raise ValueError(f"{number}: K {screw} is not offered; offered: {', '.join(SCREWS)} {PAGE}")
        needed = pitch * (count - 1) + 2 * int(DRAWING["f_min"])
        if length < needed:
            raise ValueError(f"{number}: the hole row needs L {needed} mm or more, F {int(DRAWING['f_min'])} mm at both ends {PAGE}")
        first = (length - pitch * (count - 1)) / 2
        positions = tuple(first + pitch * i for i in range(count))
    hole = SCREWS.get(screw)
    return Guide(code=number, type=typ, nominal=nominal, **{k: float(row[k]) for k in "ABCDE"}, length=length, pitch=pitch,
                 positions=positions, screw=screw or "", d=float(hole["d"]) if hole else 0.0, d1=float(hole["d1"]) if hole else 0.0,
                 h=float(hole["h"]) if hole else 0.0, belts=row["belts"], material=TYPES[typ]["material"], source=row["source"],
                 page=row["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["BTG150-300", "BTGZ200A-1200-P160-H8-K5"]:
        print(parse(c))
