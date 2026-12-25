"""MISUMI small idlers (SDRCH): ordering-code parser and catalog dimensions.

Source (every number is in data/sizes.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1528. Public catalog pages only;
no MISUMI CAD. Codes: SDRCH<No.>-<D>, No. being the chain number.

Letters. D is the outside of the land T in the middle, H the step on the radius from the land down to the shoulders, L the overall length. The
bearing (bore d, outside D1, width B) stands S from both ends; dh is the opening past the bearing.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI small idler"
PAGE = "(2019 US catalog p.1528)"
TYPES = ("SDRCH",)
SIZES = {r["key"]: r for r in read_csv(DATA / "sizes.csv")}

CODE = re.compile(r"(SDRCH)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{0,39})", re.I | re.A)
REST = re.compile(r"([1-9][0-9]{0,3})-([1-9][0-9]{0,3})")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Idler:
    code: str
    type: str
    no: str
    D: float
    d: float
    L: float
    T: float
    dh: float
    H: float
    S: float
    D1: float
    B: float
    bearing: str
    ring: str
    source: str
    page: str


def numbers():
    return list(dict.fromkeys(r["no"] for r in SIZES.values()))


def outsides(no):
    return [r["D"] for r in SIZES.values() if r["no"] == no]


def parse(code: str, **opts) -> Idler:
    if opts:
        raise ValueError("MISUMI small idlers have no order options")
    text = code.strip().upper()
    if not (m := CODE.fullmatch(text)):
        raise NotPrinted(f"`{text}` is not a {FAMILY} ordering code")
    return hyphen.parse(m[1] + m[2], lambda number: _read(m[1], number), NotPrinted)


def _read(typ, number):
    """`number` with the type already read; a hyphen inside the type letters never makes a code."""
    rest = REST.fullmatch(number[len(typ):]) if number.startswith(typ) else None
    if not rest:
        raise NotPrinted(f"`{number}` is not a {FAMILY} ordering code; write SDRCH<No.>-<D>, such as SDRCH40-60")
    no, outside = rest.groups()
    if no not in numbers():
        raise ValueError(f"{number}: No. {no} is not listed; listed: {', '.join(numbers())} {PAGE}")
    if outside not in outsides(no):
        raise ValueError(f"{number}: D {outside} is not listed for No. {no}; listed: {', '.join(outsides(no))} {PAGE}")
    row = SIZES[f"{no}-{outside}"]
    return Idler(code=number, type=typ, no=no, **{k: float(row[k]) for k in ("D", "d", "L", "T", "dh", "H", "S", "D1", "B")},
                 bearing=row["bearing"], ring=row["ring"], source=row["source"], page=row["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SDRCH40-60"]:
        print(parse(c))
