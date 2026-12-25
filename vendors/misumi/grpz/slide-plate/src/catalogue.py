"""MISUMI configurable oil free slide plates (GRPZ2H, GRPZ3H, GRPZ2HA, GRPZ2HB, GRPZ4H, GRPZ6H): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.734 "Oil-Free Slide Plates, Configurable
Copper Alloy". Code: GRPZ<holes>-<A>-<B>-<T>-<screw>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI configurable slide plate"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
X_PITCH = _load("x_pitch.csv")
Y_PITCH = _load("y_pitch.csv")
HOLES = _load("holes.csv")
THICKNESSES = "5|10"

TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})[ \-_/.]?(?=[A-Z0-9])(.+)$", re.I)
NUMBER = r"((?:0|[1-9][0-9]{0,3})(?:\.[0-9]{1,3})?)"
SIZE_CODE = re.compile(rf"^{NUMBER}-{NUMBER}-{NUMBER}-([PZ][0-9]+)$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


def shown(value):
    return f"{float(value):g}"


def spelled(items):
    return ", ".join(items.split("|"))


def not_listed(name, letter, value, place, items):
    return f"{name}: {letter} {value} mm is not listed{place}; listed: {spelled(items)}"


@dataclass
class SlidePlate:
    code: str
    part_type: str
    a: float
    b: float
    t: float
    head: str                   # countersink (P) or counterbore (Z)
    d: float
    d1: float
    h: float
    places: tuple               # (x, y) of the hole axes from the lower left corner
    rows: int
    page: str
    source: str


def _lines(rows, typ):
    return [r for k, r in rows.items() if k.rpartition("-")[0] == typ]


def _stepped(rows, typ, value, letter, column):
    """The value of a column of the line whose range holds `value`; "" when there is none."""
    if float(value) != int(float(value)):
        return ""
    return next((r[column] for r in _lines(rows, typ) if float(r[f"{letter}_min"]) <= float(value) <= float(r[f"{letter}_max"])), "")


def _width_problem(typ, name, a, b, page):
    kind = TYPES[typ]
    if float(b) != int(float(b)) or not float(kind["B_min"]) <= float(b) <= float(kind["B_max"]):
        return f"{name}: B must be {kind['B_min']} to {kind['B_max']} mm in 1 mm steps for {typ} {page}"
    if kind["B_clear"] and float(b) > float(kind["B_clear"]):
        return f"{name}: {typ} with B over {kind['B_clear']} mm is not modeled {page}: {kind['reason']}"
    return f"{name}: A must be B or more {page}" if float(a) < float(b) else ""


def problem(typ, rest):
    """Why the code is not made here, or "" when it is; None when it is not written as a code. generator.rhai gives the same words."""
    got = SIZE_CODE.match(rest)
    if not got:
        return None
    a, b, t, screw = got.groups()
    page, name = f"(2019 US catalog p.{TYPES[typ]['page']})", f"{typ}-{rest}"
    if shown(t) not in THICKNESSES.split("|"):
        return not_listed(name, "T", t, f" {page}", THICKNESSES)
    if not _stepped(X_PITCH, typ, a, "A", "X"):
        lines = _lines(X_PITCH, typ)
        return f"{name}: A must be {lines[0]['A_min']} to {lines[-1]['A_max']} mm in 1 mm steps for {typ} {page}"
    if wrong := _width_problem(typ, name, a, b, page):
        return wrong
    screws = TYPES[typ][f"screws_{shown(t)}"]
    if screw not in screws.split("|"):
        return f"{name}: the screw hole {screw} is not listed for {typ} with T {shown(t)} {page}; listed: {spelled(screws)}"
    return ""


def parse(code: str, **opts) -> SlidePlate:
    if opts:
        raise ValueError(f"{NAME}s have no order options")
    text = code.strip()
    if not (match := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = match[1].upper(), match[2].upper()
    lead = f"{typ}-"

    def read_code(whole):
        """`whole` is the type, a hyphen and the rest; the first two are known and never change."""
        message = problem(typ, whole[len(lead):]) if whole.startswith(lead) else None
        if message is None:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        if message:
            raise ValueError(message)
        return _part(typ, whole[len(lead):])

    return hyphen.parse(lead + rest, read_code, NotPrinted)


def _part(typ, rest):
    a, b, t, screw = SIZE_CODE.match(rest).groups()
    kind, hole, names = TYPES[typ], HOLES[screw], TYPES[typ]["places"].split("|")
    x, y = float(_stepped(X_PITCH, typ, a, "A", "X")), float(_stepped(Y_PITCH, typ, b, "B", "Y") or 0)
    columns = max(int(n[1]) for n in names)
    places = tuple((float(a) / 2 + (int(n[1]) - (columns + 1) / 2) * x, float(b) / 2 + (y / 2 if n[0] == "B" else -y / 2)) for n in names)
    return SlidePlate(code=f"{typ}-{shown(a)}-{shown(b)}-{shown(t)}-{screw}", part_type=typ, a=float(a), b=float(b), t=float(t), head=hole["head"],
                      d=float(hole["d"]), d1=float(hole["d1"]), h=float(hole["h"]), places=places, rows=len({p[1] for p in places}), page=kind["page"],
                      source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["GRPZ4H-150-100-10-Z6", "GRPZ2HA-80-60-10-P6"]:
        print(parse(c))
