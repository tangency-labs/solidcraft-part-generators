"""MISUMI configurable L-gibs (GRRF, GRRMF, GRMZF): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.730 "Configurable L-Gibs".
Code: <type><B>-<T>-<S>-<A>-E<mm>-F<mm>[-G<mm>[-H<mm>]]. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI configurable L-gib"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
RANGES = _load("ranges.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}
HOLES = "EFGH"

TYPE = re.compile(rf"^({'|'.join(TYPES)})[ \-_/.]?([0-9])(?:[ \-_/.](?=[A-Z0-9]))?(.+)$", re.I)
NUMBER = r"((?:0|[1-9][0-9]{0,3})(?:\.[0-9]{1,3})?)"
SIZE_CODE = re.compile(rf"^{NUMBER}-{NUMBER}-{NUMBER}-{NUMBER}(?:-E{NUMBER}(?:-F{NUMBER}(?:-G{NUMBER}(?:-H{NUMBER})?)?)?)?$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


def shown(value):
    return f"{float(value):g}"


def spelled(items):
    return ", ".join(items.split("|"))


def not_listed(name, letter, value, place, items):
    return f"{name}: {letter} {value} mm is not listed{place}; listed: {spelled(items)}"


@dataclass
class LGib:
    code: str
    part_type: str
    a: float
    b: float
    t: float
    w: float
    s: float                    # printed S; its limits are s + fit
    y: float                    # from the upper edge
    d1: float
    d2: float
    h: float
    places: tuple               # E, F, G, H: hole axes from the left end
    page: str
    source: str


def _lines(typ, b):
    return [r for k, r in RANGES.items() if k.startswith(f"{TYPES[typ]['group']}-{b}-")]


def _line(typ, b, a):
    if float(a) != int(float(a)):
        return None
    return next((r for r in _lines(typ, b) if float(r["A_min"]) <= float(a) <= float(r["A_max"])), None)


def _length_problem(typ, name, b, a, page):
    if not _line(typ, b, a):
        offered = ", ".join(f"{r['A_min']} to {r['A_max']}" for r in _lines(typ, b))
        return f"{name}: A {a} mm is not offered for {typ} with B {b} {page}; offered in 1 mm steps: {offered}"
    ranges = TYPES[typ]["A"]
    ends = [[float(v) for v in r.split("-")] for r in ranges.split("|")] if ranges else []
    if ends and not any(low <= float(a) <= high for low, high in ends):
        return f"{name}: A {a} mm lies between the lengths {typ} is offered in {page}: {spelled(ranges)}"
    return ""


def _place_problem(typ, name, b, a, places, page):
    row, head = _line(typ, b, a), float(SIZES[b]["d1"])
    count = int(row["holes"])
    if len(places) != count:
        return f"{name}: A {shown(a)} has {count} holes, so the code ends with E to {HOLES[count - 1]} {page}"
    for letter, value in zip(HOLES, places):
        low, high = row[f"{letter}_min"], row[f"{letter}_max"]
        if float(value) * 2 != int(float(value) * 2) or not float(low) <= float(value) <= float(high):
            return f"{name}: {letter} must be {low} to {high} mm in 0.5 mm steps for A {shown(a)} {page}"
    at = [float(v) for v in places]
    for i in range(1, count):
        if at[i] - at[i - 1] <= head:
            return f"{name}: the counterbores at {HOLES[i - 1]} and {HOLES[i]} run into each other, d1 is {head:g} mm {page}"
    if float(a) - at[-1] <= head / 2:
        return f"{name}: the counterbore at {HOLES[count - 1]} runs out of the end at A {shown(a)}, d1 is {head:g} mm {page}"
    return ""


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does; None when it is not written as a code. generator.rhai gives the same words."""
    got = SIZE_CODE.match(rest)
    if not got:
        return None
    b, t, s, a, *places = got.groups()
    page, name = f"(2019 US catalog p.{TYPES[typ]['page']})", f"{typ}{rest}"
    if b not in SIZES:
        return not_listed(name, "B", b, f" {page}", "|".join(SIZES))
    for letter, value in (("T", t), ("S", s)):
        if shown(value) not in SIZES[b][letter].split("|"):
            return not_listed(name, letter, value, f" for B {b} {page}", SIZES[b][letter])
    return _length_problem(typ, name, b, a, page) or _place_problem(typ, name, b, a, [p for p in places if p is not None], page)


def parse(code: str, **opts) -> LGib:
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
    b, t, s, a, *places = SIZE_CODE.match(rest).groups()
    row, at = SIZES[b], tuple(float(p) for p in places if p is not None)
    code = f"{typ}{b}-{shown(t)}-{shown(s)}-{shown(a)}" + "".join(f"-{k}{v:.1f}" for k, v in zip(HOLES, at))
    return LGib(code=code, part_type=typ, a=float(a), b=float(b), t=float(t), w=float(row["W"]), s=float(s), y=float(row["Y"]), d1=float(row["d1"]),
                d2=float(row["d2"]), h=float(row["h"]), places=at, page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["GRRF20-20-5-175-E8.0-F95.0-G160.0"]:
        print(parse(c))
