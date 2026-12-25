"""MISUMI raised tracks (GDT) and channels (GDC) for conveyor chain: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1533. Public catalog pages only;
no MISUMI CAD. Codes: <type><No.>-<L>, No. being the chain number.

Letters. On the raised track A is the rib width and B the rib height. On the channel B, G and H are depths from the open top: the slot is E wide
down to B, F wide from B to G and A wide from G to H. C is the overall width and D the overall height of both.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI raised track or channel"
PAGE = "(2019 US catalog p.1533)"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
LENGTHS = list(_load("lengths.csv"))

CODE = re.compile(rf"({'|'.join(TYPES)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{{0,39}})", re.I | re.A)
REST = re.compile(r"([1-9][0-9]{0,3})-([1-9][0-9]{0,3})")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Rail:
    code: str
    type: str
    no: str
    A: float
    B: float
    C: float
    D: float
    E: float                   # E, F, G and H are 0 on the raised track
    F: float
    G: float
    H: float
    length: int
    mass_per_m: float
    material: str
    source: str
    page: str


def numbers(typ):
    return [r["no"] for r in SIZES.values() if r["type"] == typ]


def parse(code: str, **opts) -> Rail:
    if opts:
        raise ValueError("MISUMI raised tracks and channels have no order options")
    text = code.strip().upper()
    if not (m := CODE.fullmatch(text)):
        raise NotPrinted(f"`{text}` is not a {FAMILY} ordering code")
    return hyphen.parse(m[1] + m[2], lambda number: _read(m[1], number), NotPrinted)


def _read(typ, number):
    """`number` with the type already read; a hyphen inside the type letters never makes a code."""
    rest = REST.fullmatch(number[len(typ):]) if number.startswith(typ) else None
    if not rest:
        raise NotPrinted(f"`{number}` is not a {FAMILY} ordering code; write {typ}<No.>-<L>, such as {typ}50-450")
    no, length = rest[1], rest[2]
    if no not in numbers(typ):
        raise ValueError(f"{number}: No. {no} is not listed; listed: {', '.join(numbers(typ))} {PAGE}")
    if length not in LENGTHS:
        raise ValueError(f"{number}: L {length} is not offered; offered: {', '.join(LENGTHS)} mm {PAGE}")
    row = SIZES[typ + no]
    return Rail(code=number, type=typ, no=no, **{k: float(row[k] or 0) for k in "ABCDEFGH"}, length=int(length), mass_per_m=float(row["kg_per_m"]),
                material=TYPES[typ]["material"], source=row["source"], page=row["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["GDT50-450", "GDC60-2000"]:
        print(parse(c))
