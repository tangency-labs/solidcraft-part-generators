"""MISUMI steel chain guides (SGDT): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1534. Public catalog pages only;
no MISUMI CAD. Codes: SGDT<No.><hole machining>-<L>, No. being the chain number, hole machining N, ST, HT or Z.

Letters. A is the width and H the height of the bar. X is the distance from an end to the first hole, Y from hole to hole. ST holes are tapped
from one side, HT holes from the back up, Z holes have a counterbore d2, Z1 deep, on one side and d1 through.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI steel chain guide"
PAGE = "(2019 US catalog p.1534)"
TYPES = ("SGDT",)


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


SIZES = _load("sizes.csv")
LENGTHS = _load("lengths.csv")
MACHINING = _load("machining.csv")
TAP = _load("tap.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}

CODE = re.compile(r"(SGDT)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{0,39})", re.I | re.A)
REST = re.compile(r"([1-9][0-9]{0,3})([A-Z]{0,2})-([1-9][0-9]{0,3})")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Guide:
    code: str
    type: str
    no: str
    machining: str
    A: float
    H: float
    length: int
    positions: tuple           # x of the hole axes, () without holes
    M: str                     # thread of ST and HT, "" otherwise
    depth: float               # thread depth
    pilot: float               # tap drill, not printed
    d1: float                  # Z only
    d2: float
    Z1: float
    source: str
    page: str


def parse(code: str, **opts) -> Guide:
    if opts:
        raise ValueError("MISUMI steel chain guides have no order options")
    text = code.strip().upper()
    if not (m := CODE.fullmatch(text)):
        raise NotPrinted(f"`{text}` is not a {FAMILY} ordering code")
    return hyphen.parse(m[1] + m[2], lambda number: _read(m[1], number), NotPrinted)


def _read(typ, number):
    """`number` with the type already read; a hyphen inside the type letters never makes a code."""
    rest = REST.fullmatch(number[len(typ):]) if number.startswith(typ) else None
    if not rest:
        raise NotPrinted(f"`{number}` is not a {FAMILY} ordering code; write SGDT<No.><hole machining>-<L>, such as SGDT50ST-500")
    no, holes, length = rest.groups()
    if no not in SIZES:
        raise ValueError(f"{number}: No. {no} is not listed; listed: {', '.join(SIZES)} {PAGE}")
    if not holes:
        raise ValueError(f"{number}: the hole machining is missing, {', '.join(MACHINING)} {PAGE}; without holes the code is SGDT{no}N-{length}")
    if holes not in MACHINING:
        raise ValueError(f"{number}: hole machining {holes} is not offered; offered: {', '.join(MACHINING)} {PAGE}")
    if length not in LENGTHS:
        raise ValueError(f"{number}: L {length} is not offered; offered: {', '.join(LENGTHS)} mm {PAGE}")
    row, place = SIZES[no], LENGTHS[length]
    tapped, bored = holes in ("ST", "HT"), holes == "Z"
    size = float(row["M"])
    return Guide(code=number, type=typ, no=no, machining=holes, A=float(row["A"]), H=float(row["H"]), length=int(length),
                 positions=() if holes == "N" else tuple(int(place["X"]) + i * int(place["Y"]) for i in range(int(place["holes"]))),
                 M=f"M{size:g}" if tapped else "", depth=size * DRAWING["thread_depth"] if tapped else 0.0,
                 pilot=float(TAP[row["M"]]["pilot"]) if tapped else 0.0, d1=float(row["d1"]) if bored else 0.0,
                 d2=float(row["d2"]) if bored else 0.0, Z1=float(row["Z1"]) if bored else 0.0, source=row["source"], page=row["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SGDT50ST-500", "SGDT60Z-1000"]:
        print(parse(c))
