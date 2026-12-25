"""MISUMI timing belt fittings, overpressure prevention type (TBCK): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1448. Public catalog pages only;
no MISUMI CAD. Codes: TBCK-<belt type><belt nominal width>, such as TBCK-XL025.

Letters. A along the belt, B across it, W belt width and width of the toothed strip. Rack: T1 back to tooth tips, h height of the teeth over the
shoulders, threads M. Support plate: T2 thick, channel W+1 wide and T3 deep, holes d. L first to last hole, P between the two rows.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI overpressure prevention belt fitting"
PAGE = "(2019 US catalog p.1448)"
TYPES = ("TBCK",)


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


SIZES = _load("sizes.csv")
WITHHELD = {k: r["reason"] for k, r in _load("withheld.csv").items()}
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}
TAP = {k: float(r["pilot"]) for k, r in _load("tap.csv").items()}
BELTS = list(dict.fromkeys(r["belt"] for r in SIZES.values()))

CODE = re.compile(r"(TBCK)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{0,38})", re.I | re.A)
REST = re.compile(r"([A-Z0-9]{1,4})([0-9]{3})")


@dataclass
class Fitting:
    code: str
    type: str
    belt: str
    W: float
    A: float
    B: float
    T1: float
    T2: float
    T3: float
    h: float
    L: float
    P: float
    M: str
    d: float
    holes: int                 # in each plate
    screw: str                 # included, not modeled
    channel: float             # W+1
    pilot: float               # tap drill, not printed
    source: str
    page: str

    @property
    def shoulder(self):
        """Height of the rack's shoulders over its back; the support plate lies on them."""
        return self.T1 - self.h


def widths(belt):
    return [r["width"] for r in SIZES.values() if r["belt"] == belt]


def parse(code: str, **opts) -> Fitting:
    if opts:
        raise ValueError("MISUMI overpressure prevention belt fittings have no order options")
    text = code.strip().upper()
    if not (m := CODE.fullmatch(text)):
        raise ValueError(f"`{text}` is not a {FAMILY} ordering code")
    typ, size = m[1], m[2]
    number = f"{typ}-{size}"
    if not (rest := REST.fullmatch(size)):
        raise ValueError(f"`{number}` is not a {FAMILY} ordering code; write TBCK-<belt type><belt nominal width>, such as TBCK-XL025")
    belt, width = rest.groups()
    if belt not in BELTS:
        raise ValueError(f"{number}: belt type {belt} is not offered; offered: {', '.join(BELTS)} {PAGE}")
    if size in WITHHELD:
        raise ValueError(f"{number}: {WITHHELD[size]} {PAGE}")
    if size not in SIZES:
        raise ValueError(f"{number}: belt width {width} is not offered for {belt}; offered: {', '.join(widths(belt))} {PAGE}")
    row = SIZES[size]
    return Fitting(code=number, type=typ, belt=belt, **{k: float(row[k]) for k in ("W", "A", "B", "T1", "T2", "T3", "h", "L", "P", "d")},
                   M=f"M{row['M']}", holes=int(row["holes"]), screw=row["screw"], channel=float(row["W"]) + DRAWING["channel_more"],
                   pilot=TAP[row["M"]], source=row["source"], page=row["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["TBCK-XL025"]:
        print(parse(c))
