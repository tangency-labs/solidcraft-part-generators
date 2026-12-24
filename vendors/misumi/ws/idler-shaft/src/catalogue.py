"""MISUMI idler shafts (WS): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1429. Public catalog pages only;
no MISUMI CAD. Codes: WS<No.>, such as WS222S.

Letters. From one end to the other: thread M2, l2 long; bearing seat D, A long; hexagon E across flats, B long; thread M1, l1 long. L is the sum.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI idler shaft"
PAGE = "(2019 US catalog p.1429)"
TYPES = ("WS",)
SIZES = {r["key"]: r for r in read_csv(DATA / "sizes.csv")}
DRAWING = {r["key"]: float(r["value"]) for r in read_csv(DATA / "drawing.csv")}

CODE = re.compile(r"(WS)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{0,39})", re.I | re.A)
REST = re.compile(r"[0-9]{3}[A-Z]")


@dataclass
class Shaft:
    code: str
    type: str
    A: float
    B: float
    D: float                   # nominal
    l1: float
    M1: float
    P1: float
    l2: float
    M2: float
    P2: float
    E: float
    L: float
    source: str
    page: str


def parse(code: str, **opts) -> Shaft:
    if opts:
        raise ValueError("MISUMI idler shafts have no order options")
    text = code.strip().upper()
    if not (m := CODE.fullmatch(text)):
        raise ValueError(f"`{text}` is not a {FAMILY} ordering code")
    typ, size = m[1], m[2]
    number = typ + size
    if not REST.fullmatch(size):
        raise ValueError(f"`{number}` is not a {FAMILY} ordering code; write WS<No.>, such as WS222S")
    if size not in SIZES:
        raise ValueError(f"{number}: {size} is not listed; listed: {', '.join(SIZES)} {PAGE}")
    row = SIZES[size]
    return Shaft(code=number, type=typ, **{k: float(row[k]) for k in ("A", "B", "D", "l1", "M1", "P1", "l2", "M2", "P2", "E", "L")},
                 source=row["source"], page=row["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["WS222S"]:
        print(parse(c))
