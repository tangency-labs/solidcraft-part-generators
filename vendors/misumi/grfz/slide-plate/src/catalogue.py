"""MISUMI multi-layer slide plates (GRFZ, GRFZ2H, GRFZ4H, GRFZ6H): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.736 "Oil-Free Slide Plates, Configurable
Multi-Layer Resin". Code: GRFZ-<A>-<B>-<T>, and GRFZ<n>H-<A>-<B>-<T>-X<X>-Y<Y>-<screw> with holes. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI multi-layer slide plate"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
THICK = _load("thick.csv")
HOLES = _load("holes.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}

TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})[ \-_/.]?(?=[A-Z0-9])(.+)$", re.I)
NUMBER = r"((?:0|[1-9][0-9]{0,3})(?:\.[0-9]{1,3})?)"
PLAIN = re.compile(rf"^{NUMBER}-{NUMBER}-{NUMBER}$")
DRILLED = re.compile(rf"^{NUMBER}-{NUMBER}-{NUMBER}-X{NUMBER}-Y{NUMBER}-([NP][0-9]+)$")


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
    t: float                    # printed T; its limits are t + fit
    d: float
    d1: float                   # countersink, 0 for a plain hole
    h: float
    xs: tuple                   # hole axes from the left end
    ys: tuple                   # rows from the lower edge
    page: str
    source: str


def _split(typ, rest):
    return (DRILLED if int(TYPES[typ]["columns"]) else PLAIN).match(rest)


def _range_problem(name, letter, value, low, high, page):
    if float(value) == int(float(value)) and float(low) <= float(value) <= float(high):
        return ""
    return f"{name}: {letter} must be {low} to {high} mm in 1 mm steps {page}"


def _size_problem(name, a, b, t, page):
    if shown(t) not in THICK:
        return not_listed(name, "T", t, f" {page}", "|".join(THICK))
    row = THICK[shown(t)]
    return (_range_problem(name, "A", a, row["A_min"], row["A_max"], page)
            or _range_problem(name, "B", b, row["B_min"], row["B_max"], f"for T {shown(t)} {page}")
            or (f"{name}: A must be B or more {page}" if float(a) < float(b) else ""))


def _rule_problem(name, letter, value, least, most, page):
    if least <= float(value) <= most:
        return ""
    return f"{name}: {letter} must be {shown(least)} to {shown(most)} mm for this plate and screw {page}"


def _hole_problem(typ, name, a, b, t, x, y, screw, page):
    kind, screws = TYPES[typ], THICK[shown(t)]["screws"]
    if screw not in screws.split("|"):
        return f"{name}: the screw hole {screw} is not listed for T {shown(t)} {page}; listed: {spelled(screws)}"
    if wrong := (_range_problem(name, "X", x, kind["X_min"], kind["X_max"], page) or _range_problem(name, "Y", y, kind["Y_min"], kind["Y_max"], page)):
        return wrong
    head = float(HOLES[screw]["d1"] or HOLES[screw]["d"])                    # "d for through hole, d1 for countersunk"
    apart, edge = head + 2 * DRAWING["wall"], head / 2 + DRAWING["wall"]
    if wrong := _rule_problem(name, "X", x, apart, float(a) / 2 - edge if kind["columns"] == "3" else float(a) - apart, page):
        return wrong
    return _rule_problem(name, "Y", y, *((edge, float(b) - edge) if kind["rows"] == "1" else (apart, float(b) - apart)), page)


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does; None when it is not written as a code. generator.rhai gives the same words."""
    got = _split(typ, rest)
    if not got:
        return None
    a, b, t, *holes = got.groups()
    page, name = f"(2019 US catalog p.{TYPES[typ]['page']})", f"{typ}-{rest}"
    return _size_problem(name, a, b, t, page) or (_hole_problem(typ, name, a, b, t, *holes, page) if holes else "")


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
    a, b, t, *holes = _split(typ, rest).groups()
    kind, code, d, d1, h, xs, ys = TYPES[typ], f"{typ}-{shown(a)}-{shown(b)}-{shown(t)}", 0.0, 0.0, 0.0, (), ()
    if holes:
        x, y, screw = float(holes[0]), float(holes[1]), holes[2]
        code += f"-X{shown(x)}-Y{shown(y)}-{screw}"
        d, d1, h = (float(HOLES[screw][c] or 0) for c in ("d", "d1", "h"))
        columns = int(kind["columns"])
        xs = tuple(float(a) / 2 + (i - (columns - 1) / 2) * x for i in range(columns))
        ys = (y,) if kind["rows"] == "1" else ((float(b) - y) / 2, (float(b) + y) / 2)
    return SlidePlate(code=code, part_type=typ, a=float(a), b=float(b), t=float(t), d=d, d1=d1, h=h, xs=xs, ys=ys, page=kind["page"], source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["GRFZ-150-50-1", "GRFZ2H-100-50-1-X80-Y25-N5"]:
        print(parse(c))
