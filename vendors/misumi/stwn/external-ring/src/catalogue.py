"""MISUMI external retaining rings (STWN, STWS) and E-rings (NETW, NETWS): ordering-code parser and catalog values.

Source S1: MISUMI FA catalog 2019 US, p.2459 (right half of the spread 2019_US_2458.pdf), "Retaining Rings: External C-Rings /
E-Rings". Every number is in data/*.csv. The gap between the jaws of a C-ring is scaled from the drawing (data/scaled.csv) and is
never dimension-checked.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
PAGE = "2019 US catalog p.2459"
CODE = re.compile(r"^(STWN|STWS|NETWS|NETW)[ _/-]?([0-9.]+)$", re.I)
NUMBER = re.compile(r"^(?:\d+(?:\.\d*)?|\.\d+)$")
C_TYPES = ("STWN", "STWS")


def _text(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


def _numbers(name, columns):
    return {k: {c: num(r[c]) for c in columns} for k, r in _text(name).items()}


TYPES = _text("types.csv")
SMALL = _numbers("small.csv", ["d3", "t", "b", "a", "d0", "d2"])
LARGE = _numbers("large.csv", ["d3", "t", "b", "a", "d0", "d2"])
ERING = _numbers("ering.csv", ["d", "D", "H", "t", "d2"])
GAP = {r["key"]: float(r["value"]) for r in read_csv(DATA / "scaled.csv")}


@dataclass
class Part:
    code: str
    design: str
    part_type: str
    size: str
    row: str
    dims: dict
    gap: float
    name: str
    material: str
    finish: str
    page: str = "2459"
    source: str = "S1"


def listed(typ):
    return TYPES[typ]["sizes_text"].split(", ")


def _nearest(sizes, wanted):
    """The listed spellings next to a number: the same number written differently, or the closest below and above."""
    value = float(wanted)
    same = [s for s in sizes if float(s) == value]
    if same:
        return same
    below = [s for s in sizes if float(s) < value]
    above = [s for s in sizes if float(s) > value]
    return below[-1:] + above[:1]


def _unlisted(typ, size):
    text = f"{typ}{size}: No. {size} is not listed for {typ} ({PAGE}); listed: {TYPES[typ]['sizes_text']}"
    if NUMBER.match(size):
        text += "; did you mean " + " or ".join(typ + s for s in _nearest(listed(typ), size)) + "?"
        other = {"STWN": "STWS", "STWS": "STWN"}.get(typ)
        if other and size in listed(other):
            text += f" No. {size} is listed for {other}: {other}{size}."
    return ValueError(text)


def parse(code: str, **opts) -> Part:
    if opts:
        raise ValueError("MISUMI retaining rings have no order options")
    m = CODE.match(code.strip())
    if not m:
        raise ValueError(f"`{code.strip()[:40]}` is not a MISUMI external retaining ring or E-ring ordering code; "
                         "expected e.g. STWS6 or NETW9")
    typ, size = m[1].upper(), m[2]
    if size not in listed(typ):
        raise _unlisted(typ, size)
    if typ not in C_TYPES:
        design, row, dims = "stwn-e-ring", size, ERING[size]
    elif typ + size in SMALL:
        design, row, dims = "stwn-c-ring-slot", typ + size, SMALL[typ + size]
    else:
        design, row, dims = "stwn-c-ring", size, LARGE[size]
    kind = TYPES[typ]
    return Part(code=typ + size, design=design, part_type=typ, size=size, row=row, dims=dims, gap=GAP.get(row, 0.0),
                name=kind["name"], material=kind["material"], finish=kind["finish"])
