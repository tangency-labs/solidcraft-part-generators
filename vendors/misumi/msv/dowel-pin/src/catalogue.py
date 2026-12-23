"""MISUMI dowel pins (MSV, MSVC, MSTP, MSTPC, MSTPCS, MST, MSTM, MSTMS, THS, THSS, MTT): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2450 (MSV, MSVC, MSTP, MSTPC,
MSTPCS) and p.2451 (MST, MSTM, MSTMS, THS, THSS, MTT). Code: <type><D>-<L>, both as printed. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI dowel pins"
K15 = 0.26794919                       # tan 15 degrees


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
UNCLEAR = _load("unclear.csv")
L2_CHAMFER = _load("l2_chamfer.csv")
DRILLS = {k: float(r["drill"]) for k, r in _load("tap.csv").items()}
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}

TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9][0-9.]{0,2})-([0-9]{1,3})$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Pin:
    code: str
    part_type: str
    design: str
    key: str
    d: float
    length: float
    l1: float                          # chamfer on the plain end; 0 for MTT
    l2: float                          # chamfer on the other (MST, THS: tapped) end; 0 where the type has none
    l2_radial: float
    thread: str                        # "M3x0.5", or "" for a solid pin
    drill: float
    depth: float                       # printed l
    tolerance: str
    material: str
    hardness: str
    page: str
    source: str = "S1"


def thread_of(row):
    return f"M{row['m']}x{row['pitch']}" if row["m"] else ""


def tolerance_of(row):
    return f"{row['tol_upper']}/{row['tol_lower']}"


def problem(typ, size, length):
    """Why the catalog does not offer the code, or "" when it does. The designs' generator.rhai gives the same words."""
    page = f"(2019 US catalog p.{TYPES[typ]['page']})"
    key = typ + size
    name = f"{key}-{length}"
    if key not in SIZES:
        sizes = ", ".join(r["D"] for r in SIZES.values() if r["type"] == typ)
        return f"{name}: D {size} mm is not listed for {typ} {page}; listed: {sizes}"
    if name in UNCLEAR:
        return f"{name} is left out: {UNCLEAR[name]['reason']} {page}"
    lengths = SIZES[key]["lengths"].split("|")
    if length not in lengths:
        return f"{name}: L {length} mm is not listed for {typ} D {size} {page}; listed: {', '.join(lengths)}"
    return ""


def parse(code: str, **opts) -> Pin:
    if opts:
        raise ValueError("MISUMI dowel pins have no order options")
    if not (m := TYPE.match(code.strip())):
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()

    def read_code(whole):
        """`whole` is the type and the rest; the type is known, so MSTM-S6 never turns into MSTMS6."""
        parts = REST.match(whole[len(typ):]) if whole.startswith(typ) else None
        if not parts:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        return _pin(typ, *parts.groups())

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _pin(typ, size, length):
    if message := problem(typ, size, length):
        raise ValueError(message)
    kind, row = TYPES[typ], SIZES[typ + size]
    design = kind["design"]
    l1, l2 = float(row["l1"] or 0), float(row["l2"] or 0)
    radial = 0.0
    if design == "straight-pin":
        radial = l2 * K15
    elif l2:
        radial = float(L2_CHAMFER[f"{design}-{row['l2']}"]["radial"])
    depth = row["l_cell"].lstrip("*")
    if length == "10" and row["l_at_10"]:
        depth = row["l_at_10"]
    return Pin(code=f"{typ}{size}-{length}", part_type=typ, design=design, key=row["key"], d=float(size), length=float(length),
               l1=l1, l2=l2, l2_radial=radial, thread=thread_of(row), drill=DRILLS[row["m"]] if row["m"] else 0.0,
               depth=float(depth or 0), tolerance=tolerance_of(row), material=kind["material"], hardness=kind["hardness"],
               page=row["page"], source=row["source"])


def crown(d):
    """(height of the crown above the small end face, its radius): R = D on a small end of diameter D."""
    radius = DRAWING["crown"] * d
    return radius - math.sqrt(radius * radius - (d / 2) ** 2), radius


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["MSV2-6", "MSTM8-30"]:
        print(parse(c))
