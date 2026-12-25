"""MISUMI idler sprockets with hub (DRCBW, DRCSBW): ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): MISUMI FA catalog 2019 US, p.1527 (single pitch) and p.1528 (double pitch);
the chain roller diameters, used for the look of the teeth only, pp.1513 to 1519. Public catalog pages only; no MISUMI CAD.
Codes: <type><No.>-<number of teeth>, No. being the chain number.

Letters. T is the width of the toothed plate, H the hub diameter, L the overall length. A bearing (bore d, outside D1, width b) is flush with each
end; Dh is the bore between them. Dp is the pitch circle, Do the outside of the teeth.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI idler sprocket with hub"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
ROLLERS = _load("rollers.csv")

CODE = re.compile(rf"({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{{0,39}})", re.I | re.A)
REST = re.compile(r"([1-9][0-9]{0,3})-([1-9][0-9]{0,3})")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Sprocket:
    code: str
    type: str
    no: str
    teeth: int
    d: float
    Dp: float
    Do: float
    Dh: float
    H: float
    L: float
    T: float
    D1: float
    b: float
    bearing: str
    groove: bool               # the hub has a groove the page gives no size for
    material: str
    source: str
    page: str


def numbers():
    return list(dict.fromkeys(r["no"] for r in SIZES.values()))


def teeth_of(no):
    return [r["teeth"] for r in SIZES.values() if r["no"] == no]


def page_of(no):
    return f"(2019 US catalog p.{next(r['page'] for r in SIZES.values() if r['no'] == no)})"


def parse(code: str, **opts) -> Sprocket:
    if opts:
        raise ValueError("MISUMI idler sprockets with hub have no order options")
    text = code.strip().upper()
    if not (m := CODE.fullmatch(text)):
        raise NotPrinted(f"`{text}` is not a {FAMILY} ordering code")
    return hyphen.parse(m[1] + m[2], lambda number: _read(m[1], number), NotPrinted)


def _read(typ, number):
    """`number` with the type already read; a hyphen inside the type letters never makes a code."""
    rest = REST.fullmatch(number[len(typ):]) if number.startswith(typ) else None
    if not rest:
        raise NotPrinted(f"`{number}` is not a {FAMILY} ordering code; write {typ}<No.>-<number of teeth>, such as {typ}50-20")
    no, teeth = rest.groups()
    if no not in numbers():
        raise ValueError(f"{number}: No. {no} is not listed; listed: {', '.join(numbers())} (2019 US catalog pp.1527 and 1528)")
    if teeth not in teeth_of(no):
        raise ValueError(f"{number}: {teeth} teeth are not listed for No. {no}; listed: {', '.join(teeth_of(no))} {page_of(no)}")
    if no not in TYPES[typ]["numbers"].split("|"):
        raise ValueError(f"{number}: No. {no} is not offered in stainless steel {page_of(no)}; in carbon steel the code is DRCBW{no}-{teeth}")
    row = SIZES[f"{no}-{teeth}"]
    return Sprocket(code=number, type=typ, no=no, teeth=int(teeth), **{k: float(row[k]) for k in ("d", "Dp", "Do", "Dh", "H", "L", "T", "D1", "b")},
                    bearing=row["bearing"], groove=row["groove"] == "yes", material=TYPES[typ]["material"], source=row["source"], page=row["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["DRCBW50-20", "DRCBW2040-23"]:
        print(parse(c))
