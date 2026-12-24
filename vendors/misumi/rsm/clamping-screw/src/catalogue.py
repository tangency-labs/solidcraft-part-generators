"""MISUMI clamping screws (ball RSM, RSU; angle FSM, FSU; non-reverse FSMB, FSUB; serration FSMG, FSUG) and long-lock screws (BALTAR,
SALTAR, BALTAN): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.1716 and 1717.
Code: <type><M>-<L>, for example RSM4-10.5. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI clamping screw"
DESIGNS = {"ball": "rsm-ball", "flat": "rsm-flat-face", "long": "rsm-long-lock", "long-flat": "rsm-long-lock-flat"}


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
BALL = _load("ball.csv")
FLAT = _load("flat.csv")
LONG = _load("long-lock.csv")
LONG_FLAT = _load("long-lock-flat.csv")
SCALED = _load("scaled.csv")

NAMES = sorted(TYPES, key=lambda t: (-len(t), t))
# SolidCraft takes one separator between the type and M, and ignores case.
TYPE = re.compile(rf"^({'|'.join(NAMES)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
SHAPE = re.compile(r"^([0-9]{1,2})-([0-9]{1,3}(?:\.[0-9]{1,2})?)$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Screw:
    code: str
    part_type: str
    design: str                # ball, flat, long or long-flat
    key: str                   # the configuration row
    M: float                   # thread size
    length: float              # L
    B: float                   # hex socket across flats
    depth: float               # socket depth l (long-lock: l2)
    tip_d: float               # d1 (ball), d2 (flat), d or d1 (long-lock head)
    S: float = 0.0             # S, S1 or S2
    SR: float = 0.0
    F: float = 0.0
    h: float = 0.0
    thread_l: float = 0.0      # long-lock: l, the full thread diameter
    neck_d: float = 0.0        # scaled from the drawing
    head_l: float = 0.0        # scaled from the drawing (SR head)
    neck_l: float = 0.0        # scaled from the drawing (flat head)
    material: str = ""
    surface: str = ""
    page: str = "1716"
    source: str = "S1"


def rows(typ):
    """The table rows of a type, each with its list of L."""
    design = TYPES[typ]["design"]
    if design == "ball":
        return list(BALL.values())
    if design == "flat":
        group = "angle" if typ in ("FSM", "FSU") else "limited"
        return [r for r in FLAT.values() if r["group"] == group]
    return [dict(r, lengths=r["L"]) for r in (LONG if design == "long" else LONG_FLAT).values() if typ in r["types"].split("|")]


def lengths(typ, size):
    """Every L the page offers this type in size M, as printed, shortest first."""
    if size not in TYPES[typ]["sizes"].split("|"):
        return []
    found = [v for r in rows(typ) if r["M"] == size for v in r["lengths"].split("|")]
    return sorted(found, key=float)


def starred(typ, size):
    """The L marked with an asterisk: their socket depth is the value in parentheses."""
    if size not in TYPES[typ]["sizes"].split("|"):
        return []
    return [v for r in rows(typ) if r["M"] == size and r["key"].endswith("-short") for v in r["lengths"].split("|")]


def near(typ, size, length):
    """The types beside it on the page that have this very M and L."""
    found = [f"{other}{size}-{length}" for other in filter(None, TYPES[typ]["near"].split("|")) if length in lengths(other, size)]
    return "; the page offers " + ", ".join(found) if found else ""


def problem(typ, size, length):
    """Why the page does not offer the code, or "" when it does. The generator.rhai readers give the same words."""
    if length in lengths(typ, size):
        return ""
    page = f"(2019 US catalog p.{TYPES[typ]['page']})"
    sizes = TYPES[typ]["sizes"].split("|")
    if size not in sizes:
        return (f"{typ}{size}-{length}: {typ} is not offered in M{size} {page}; offered: {', '.join('M' + s for s in sizes)}"
                + near(typ, size, length))
    return (f"{typ}{size}-{length}: L {length} mm is not a listed length for {typ}{size} {page}; listed: "
            f"{', '.join(lengths(typ, size))}" + near(typ, size, length))


def split_type(whole):
    """(type, rest) of the longest type name the text starts with, a separator after it removed."""
    if not (m := TYPE.match(whole)):
        raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
    return m[1].upper(), m[2].upper()


def _read(whole):
    typ, rest = split_type(whole)
    if not (m := SHAPE.match(rest)):
        raise NotPrinted(f"`{typ}{rest}` is not a {NAME} ordering code")
    size, length = m.groups()
    if message := problem(typ, size, length):
        raise ValueError(message)
    kind = TYPES[typ]
    design = kind["design"]
    row = next(r for r in rows(typ) if r["M"] == size and length in r["lengths"].split("|"))
    part = Screw(code=f"{typ}{size}-{length}", part_type=typ, design=design, key=row["key"], M=num(size), length=float(length),
                 B=float(row["B"]), depth=float(row["l" if design in ("ball", "flat") else "l2"]),
                 tip_d=float(row[{"ball": "d1", "flat": "d2", "long": "d", "long-flat": "d1"}[design]]),
                 material=kind["material"], surface=kind["surface"], page=kind["page"], source=kind["source"])
    if design in ("ball", "flat"):
        part.S = float(row["S"])
        return part
    part.thread_l = float(row["l"])
    drawn = SCALED[("sr-M" if design == "long" else "flat-M") + size]
    part.neck_d = float(drawn["neck_d"])
    if design == "long":
        part.SR, part.F, part.head_l = float(row["SR"]), float(row["F"]), float(drawn["head_l"])
    else:
        part.h, part.neck_l = float(row["h"]), float(drawn["neck_l"])
    return part


def parse(code: str, **opts) -> Screw:
    if opts:
        raise ValueError("MISUMI clamping screws have no order options")
    typ, rest = split_type(code.strip().upper())
    return hyphen.parse(typ + rest, _read, NotPrinted)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["RSM4-10.5", "FSMB6-16", "BALTAR6-30"]:
        print(parse(c))
