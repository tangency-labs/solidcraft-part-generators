"""MISUMI electroconductive rubber feet (ECRK, ECRKC): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1537. Public catalog pages only;
no MISUMI CAD. Codes: <type><No.>.

Letters. H is the height. D is the wide end, D1 the narrow end. The large hole d1 opens at the narrow end and is h deep; d goes on through.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI electroconductive rubber foot"
PAGE = "(2019 US catalog p.1537)"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")

CODE = re.compile(rf"({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{{0,39}})", re.I | re.A)
REST = re.compile(r"[1-9][0-9]{0,3}")


@dataclass
class Foot:
    code: str
    type: str
    no: str
    H: float
    h: float
    D: float
    D1: float
    d: float
    d1: float
    insert: str
    source: str
    page: str


def numbers(typ):
    return [r["no"] for r in SIZES.values() if r["type"] == typ]


def parse(code: str, **opts) -> Foot:
    if opts:
        raise ValueError("MISUMI electroconductive rubber feet have no order options")
    text = code.strip().upper()
    if not (m := CODE.fullmatch(text)):
        raise ValueError(f"`{text}` is not a {FAMILY} ordering code")
    typ, no = m[1], m[2]
    number = typ + no
    if not REST.fullmatch(no):
        raise ValueError(f"`{number}` is not a {FAMILY} ordering code; write {typ}<No.>, such as {typ}3225")
    if no not in numbers(typ):
        others = [t for t in TYPES if no in numbers(t)]
        raise ValueError(f"{number}: No. {no} is not listed for {typ}; listed: {', '.join(numbers(typ))} {PAGE}"
                         + (f"; {others[0]}{no} is listed" if others else ""))
    row = SIZES[number]
    if row["shape"] != "cone":
        raise ValueError(f"{number}: not modeled, its domed outside is drawn without a size {PAGE}")
    return Foot(code=number, type=typ, no=no, **{k: float(row[k]) for k in ("H", "h", "D", "D1", "d", "d1")}, insert=TYPES[typ]["insert"],
                source=row["source"], page=row["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["ECRKC3225", "ECRK10"]:
        print(parse(c))
