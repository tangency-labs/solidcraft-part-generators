"""MISUMI oil free slide plates (STRL, STRLU, STRLUP, STRLT): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.733 "Oil-Free Slide Plates".
Code: <type><W>-<L>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI oil free slide plate"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
LAYOUT = _load("layout.csv")
HOLES = _load("holes.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}
LENGTHS = {}
for _row in LAYOUT.values():
    LENGTHS.setdefault(_row["W"], []).append(_row["L"])

TYPE = re.compile(rf"^({'|'.join(TYPES)})[ \-_/.]?([0-9])(?:[ \-_/.](?=[A-Z0-9]))?(.+)$", re.I)
NUMBER = r"(?:0|[1-9][0-9]{0,3})(?:\.[0-9]{1,3})?"
SIZE_CODE = re.compile(rf"^({NUMBER})-({NUMBER})$")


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
    l: float
    w: float
    thick: float
    head: str                   # counterbore or countersink
    d: float
    d1: float
    t: float
    xs: tuple                   # hole axes from the left end
    ys: tuple                   # rows from the lower edge
    page: str
    source: str


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does; None when it is not written as a code. generator.rhai gives the same words."""
    got = SIZE_CODE.match(rest)
    if not got:
        return None
    w, l = got.groups()
    kind = TYPES[typ]
    page, name = f"(2019 US catalog p.{kind['page']})", f"{typ}{rest}"
    if w not in LENGTHS:
        return not_listed(name, "W", w, f" {page}", "|".join(LENGTHS))
    if w not in kind["W"].split("|"):
        return f"{name}: {typ} is not offered in W {w} {page}; offered: {spelled(kind['W'])}"
    if shown(l) not in LENGTHS[w]:
        return not_listed(name, "L", l, f" for W {w} {page}", "|".join(LENGTHS[w]))
    if kind["L"] and shown(l) not in kind["L"].split("|"):
        return f"{name}: {typ} is not offered in L {shown(l)} {page}; offered: {spelled(kind['L'])}"
    return ""


def parse(code: str, **opts) -> SlidePlate:
    if opts:
        raise ValueError(f"{NAME}s have no order options")
    text = code.strip()
    if not (match := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = match[1].upper(), (match[2] + match[3]).upper()

    def read_code(whole):
        """`whole` is the type and the rest; the type is known and never changes."""
        message = problem(typ, whole[len(typ):]) if whole.startswith(typ) else None
        if message is None:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        if message:
            raise ValueError(message)
        return _part(typ, whole[len(typ):])

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _part(typ, rest):
    w, l = SIZE_CODE.match(rest).groups()
    size = f"{w}-{shown(l)}"
    row, kind, hole = LAYOUT[size], TYPES[typ], HOLES[f"{typ}-{w}"]
    columns = int(row["columns"])
    xs = (float(l) / 2,) if columns == 1 else tuple(float(row["X"]) + i * float(row["l1"]) for i in range(columns))
    ys = (float(row["Y"]), float(row["Y"]) + float(row["l2"])) if row["Y"] else (float(w) / 2,)
    return SlidePlate(code=f"{typ}{size}", part_type=typ, l=float(l), w=float(w), thick=float(kind["thick"]), head=kind["head"], d=float(hole["d"]),
                      d1=float(hole["d1"]), t=float(hole["t"]), xs=xs, ys=ys, page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["STRLU30-150", "STRLT20-60", "STRL80-300"]:
        print(parse(c))
