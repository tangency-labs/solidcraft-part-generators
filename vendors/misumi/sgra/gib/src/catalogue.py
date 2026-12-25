"""MISUMI grooved gibs (SGRA, SGRB): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.737 "Gibs" and the alterations SC and NC on
the same page. Code: <type><B>-<A>-<S>, with -SC<depth> or -NC. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI grooved gib"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
TAPS = _load("taps.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}

TYPE = re.compile(rf"^({'|'.join(TYPES)})[ \-_/.]?([0-9])(?:[ \-_/.](?=[A-Z0-9]))?(.+)$", re.I)
NUMBER = r"(?:0|[1-9][0-9]{0,3})(?:\.[0-9]{1,3})?"
SIZE_CODE = re.compile(rf"^({NUMBER})-({NUMBER})-({NUMBER})((?:-[A-Z][A-Z0-9]*)*)$")
SC = re.compile(r"SC([1-9][0-9]{0,2})")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


def shown(value):
    return f"{float(value):g}"


def spelled(items):
    return ", ".join(items.split("|"))


def not_listed(name, letter, value, place, items):
    return f"{name}: {letter} {value} mm is not listed{place}; listed: {spelled(items)}"


@dataclass
class Gib:
    code: str
    part_type: str
    a: float
    b: float
    t: float
    w: float                    # printed W; its limits are w + fit
    s: float                    # groove depth: printed S, or SC
    altered: bool               # SC gives the depth; no limits are printed for it
    x: float
    y: float
    d1: float
    d2: float
    h: float
    thread: str                 # M of SGRB, "" for SGRA
    dowel: float                # d of NC, 0 without it
    page: str
    source: str


def _alteration_problem(typ, name, b, extra, page):
    if extra in ("", "NC"):
        return ""
    if "-" in extra:
        return f"{name}: the page shows a code with one alteration only, not {extra} {page}"
    if not (depth := SC.fullmatch(extra)):
        return f"{name}: the alteration {extra} is not printed for {typ} {page}; printed: SC<whole mm>, NC"
    most = SIZES[b]["sc_max"]
    if not most:
        return f"{name}: SC is not applicable to B {b} {page}"
    if not DRAWING["sc_min"] <= int(depth[1]) <= int(most):
        return f"{name}: SC must be 1 to {most} mm in 1 mm steps for B {b} {page}"
    return ""


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does; None when it is not written as a code. generator.rhai gives the same words."""
    got = SIZE_CODE.match(rest)
    if not got:
        return None
    b, a, s, extra = got.groups()
    page, name = f"(2019 US catalog p.{TYPES[typ]['page']})", f"{typ}{rest}"
    if b not in SIZES:
        return not_listed(name, "B", b, f" {page}", "|".join(SIZES))
    row = SIZES[b]
    for letter, value in (("A", a), ("S", s)):
        if shown(value) not in row[letter].split("|"):
            return not_listed(name, letter, value, f" for B {b} {page}", row[letter])
    return _alteration_problem(typ, name, b, extra[1:], page)


def parse(code: str, **opts) -> Gib:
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
    b, a, s, extra = SIZE_CODE.match(rest).groups()
    row, depth = SIZES[b], SC.fullmatch(extra[1:])
    return Gib(code=f"{typ}{b}-{shown(a)}-{shown(s)}{extra}", part_type=typ, a=float(a), b=float(b), t=float(row["T"]), w=float(row["W"]),
               s=float(depth[1] if depth else s), altered=bool(depth), x=float(row["X"]), y=float(row["Y"]), d1=float(row["d1"]), d2=float(row["d2"]),
               h=float(row["h"]), thread=row["M"] if TYPES[typ]["holes"] == "groove" else "", dowel=float(row["nc_d"]) if extra == "-NC" else 0.0,
               page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SGRA40-50-12", "SGRB80-100-25-SC10"]:
        print(parse(c))
