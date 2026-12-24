"""MISUMI idler pins (IDP, IDPS): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1526. Public catalog pages only;
no MISUMI CAD. Codes: <type><bearing No.><S or W>-<A>-<B>.

Letters. V is the bearing seat, F its length, D the thicker rest of the pin, d the bore, L the overall length. A runs from the middle of the
bearing next to the shoulder to the far end; B is the length of the screw that comes with the pin, not a size of the pin.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI idler pin"
PAGE = "(2019 US catalog p.1526)"
KINDS = {"S": "one bearing", "W": "two bearings"}


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
PINS = _load("pins.csv")
LENGTHS = _load("lengths.csv")
SCREWS = _load("screws.csv")

CODE = re.compile(rf"({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{{0,39}})", re.I | re.A)
REST = re.compile(r"([1-9][0-9]{0,3})([A-Z]{0,2})-([1-9][0-9]{0,3})-([1-9][0-9]{0,3})")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Pin:
    code: str
    type: str
    bearing: str
    kind: str                  # S or W
    A: float
    B: int                     # screw length
    L: float
    F: float
    V: float
    D: float
    d: float
    b: float                   # width of one bearing
    M: str
    material: str
    source: str
    page: str


def bearings():
    return list(dict.fromkeys(r["bearing"] for r in PINS.values()))


def lengths(pin):
    return [r["A"] for r in LENGTHS.values() if r["pin"] == pin]


def parse(code: str, **opts) -> Pin:
    if opts:
        raise ValueError("MISUMI idler pins have no order options")
    text = code.strip().upper()
    if not (m := CODE.fullmatch(text)):
        raise NotPrinted(f"`{text}` is not a {FAMILY} ordering code")
    return hyphen.parse(m[1] + m[2], lambda number: _read(m[1], number), NotPrinted)


def _read(typ, number):
    """`number` with the type already read; a hyphen inside the type letters never makes a code."""
    rest = REST.fullmatch(number[len(typ):]) if number.startswith(typ) else None
    if not rest:
        raise NotPrinted(f"`{number}` is not a {FAMILY} ordering code; write {typ}<bearing No.><S or W>-<A>-<B>, such as {typ}6000S-16-35")
    bearing, kind, a, b = rest.groups()
    if bearing not in bearings():
        raise ValueError(f"{number}: bearing No. {bearing} is not listed; listed: {', '.join(bearings())} {PAGE}")
    if not kind:
        raise ValueError(f"{number}: the letter after the bearing No. is missing, S for one bearing or W for two {PAGE}")
    if kind not in KINDS:
        raise ValueError(f"{number}: type {kind} is not offered; offered: S for one bearing, W for two {PAGE}")
    if kind not in TYPES[typ]["kinds"].split("|"):
        raise ValueError(f"{number}: {typ} is offered as type S only {PAGE}; in carbon steel the type is IDP{bearing}{kind}")
    pin = bearing + kind
    if a not in lengths(pin):
        raise ValueError(f"{number}: A {a} is not offered for {pin}; offered: {', '.join(lengths(pin))} mm {PAGE}")
    place = LENGTHS[f"{pin}-{a}"]
    low, high, step = (int(place[k]) for k in ("B_min", "B_max", "B_step"))
    if not low <= int(b) <= high or (int(b) - low) % step:
        raise ValueError(f"{number}: B {b} is not offered for {pin} with A {a}; offered: {low} to {high} mm in {step} mm steps {PAGE}")
    row = PINS[pin]
    return Pin(code=number, type=typ, bearing=bearing, kind=kind, A=float(a), B=int(b), L=round(float(a) + float(row["over_a"]), 6),
               **{k: float(row[k]) for k in ("F", "V", "D", "d", "b")}, M=row["M"], material=TYPES[typ]["material"], source=row["source"], page=row["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["IDP6000S-16-35", "IDP6204W-30-90"]:
        print(parse(c))
