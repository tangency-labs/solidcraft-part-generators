"""MISUMI L-gibs (GRR, GRRN, GRRM, GRRMN, GRMZ, GRRP): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.729 "L-Gibs" and the alteration SC on the same
page. Code: <type><B>-<A>-<S>, with -SC<depth>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI L-gib"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
PITCH = _load("pitch.csv")
NOT_MODELED = _load("refused.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}

TYPE = re.compile(rf"^({'|'.join([*TYPES, *NOT_MODELED])})[ \-_/.]?([0-9])(?:[ \-_/.](?=[A-Z0-9]))?(.+)$", re.I)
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
class LGib:
    code: str
    part_type: str
    a: float
    b: float
    t: float
    w: float
    s: float                    # relief depth from the back: printed S, or SC
    fit: tuple                  # printed limits of S; None with SC
    x: float
    y: float                    # from the upper edge
    d1: float
    d2: float
    h: float
    holes: int
    dowel: float                # d3, 0 without dowel holes
    pitch: float                # l
    page: str
    source: str


def _size_problem(typ, name, b, a, s, page):
    if b not in SIZES:
        return not_listed(name, "B", b, f" {page}", "|".join(SIZES))
    row, place, missing = SIZES[b], f" for B {b} {page}", TYPES[typ]["not_for"].split("|")
    if shown(a) not in row["A"].split("|"):
        return not_listed(name, "A", a, place, row["A"])
    if b in missing:
        return f"{name}: {typ} is not offered in B {b} {page}"
    if f"{b}-{shown(a)}" in missing:
        return f"{name}: {typ} is not offered in B {b} with A {shown(a)} {page}"
    if shown(s) not in row["S"].split("|"):
        return not_listed(name, "S", s, place, row["S"])
    return ""


def _alteration_problem(typ, name, b, extra, page):
    if not extra:
        return ""
    if not (depth := SC.fullmatch(extra)):
        return f"{name}: the alteration {extra} is not printed for {typ} {page}; printed: SC<whole mm>"
    most = float(SIZES[b]["T"]) - DRAWING["sc_rest"]
    if not DRAWING["sc_min"] <= int(depth[1]) <= most:
        return f"{name}: SC must be 1 to {most:g} mm in 1 mm steps for B {b} {page}"
    return ""


def offered(typ, rest):
    """"" for a code the page offers, the reason for any other; None when it is not written as a code."""
    got = SIZE_CODE.match(rest)
    if not got:
        return None
    b, a, s, extra = got.groups()
    page, name = f"(2019 US catalog p.{TYPES[typ]['page']})", f"{typ}{rest}"
    return _size_problem(typ, name, b, a, s, page) or _alteration_problem(typ, name, b, extra[1:], page)


def problem(typ, rest):
    """Why the code is not made here, or "" when it is; None when it is not written as a code. generator.rhai gives the same words."""
    if typ not in NOT_MODELED:
        return offered(typ, rest)
    row = NOT_MODELED[typ]
    text = f"{typ}{rest}: {typ} is not modeled (2019 US catalog p.{row['page']}): {row['reason']}"
    return text + (f"; near code: {row['near']}{rest}" if offered(row["near"], rest) == "" else "")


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
    b, a, s, extra = SIZE_CODE.match(rest).groups()
    row, kind, depth = SIZES[b], TYPES[typ], SC.fullmatch(extra[1:])
    return LGib(code=f"{typ}{b}-{shown(a)}-{shown(s)}{extra}", part_type=typ, a=float(a), b=float(b), t=float(row["T"]), w=float(row["W"]),
                s=float(depth[1] if depth else s), fit=None if depth else (float(kind["s_lower"]), float(kind["s_upper"])), x=float(row["X"]),
                y=float(row["Y"]), d1=float(row["d1"]), d2=float(row["d2"]), h=float(row["h"]), holes=3 if shown(a) in row["three"].split("|") else 2,
                dowel=float(row["d3"]) if kind["dowel"] else 0.0, pitch=float(PITCH[shown(a)]["l"]), page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["GRR20-100-10", "GRRMN30-300-20", "GRR20-100-8-SC5"]:
        print(parse(c))
