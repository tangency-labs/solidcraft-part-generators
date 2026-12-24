"""MISUMI crowned mold bearings (UMBBR, UMBWR, UMSBR, UMSWR, SUMBBR): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1170 "Silicon Rubber / Urethane Mold
Bearings, Crown Type" (types, drawings, tolerances, the size tables of shapes A and B) and p.1171 (the part number example and the table of
available types). Code: <type><d>-<D>, for example UMBBR25-65. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI UMBBR, UMBWR, UMSBR, UMSWR and SUMBBR mold bearings"
SIZE_PAGE = "(2019 US catalog p.1170)"
TYPE_PAGE = "(2019 US catalog p.1171)"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SHAPES = _load("drawing.csv")
SIZES = {k: {**r, "shape": shape} for shape, name in (("A", "shape-a.csv"), ("B", "shape-b.csv")) for k, r in _load(name).items()}
AVAILABLE = _load("available.csv")
LIPS = _load("lip.csv")

# SolidCraft takes one separator between the type and d, and ignores case.
CODE = re.compile(r"(UMBBR|UMBWR|UMSBR|UMSWR|SUMBBR)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{0,39})", re.I | re.A)


@dataclass
class MoldBearing:
    code: str
    part_type: str
    size: str
    shape: str
    d: float
    outer: float           # D, over the crown
    seat: float            # D1, the bearing's outside and the tire's bore
    width: float           # B, the tire
    bearing_width: float   # B1 in shape B, B in shape A
    crown_r: float         # R
    corner_r: float        # r (min.)
    lip: float             # shape B, scaled from the drawing; 0 in shape A
    outer_tol: float
    width_tol: float
    bearing: str
    page: str
    source: str


def bores():
    """{d: [D, ...]} as printed, both shapes together."""
    out = {}
    for row in SIZES.values():
        out.setdefault(row["d"], []).append(row["D"])
    return out


def near(rest):
    """The printed size a slightly different spelling stands for (2565, 25X65, 025-65), or "". generator.rhai has the same rules."""
    text = rest.replace("X", "-")
    parts = text.split("-")
    if len(parts) == 2:
        key = parts[0].lstrip("0") + "-" + parts[1].lstrip("0")
        return key if key in SIZES else ""
    for i in range(1, len(text)):
        if text[:i] + "-" + text[i:] in SIZES:
            return text[:i] + "-" + text[i:]
    return ""


def offered(typ, size):
    return AVAILABLE[size][TYPES[typ]["column"]] == "yes"


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = typ + rest
    if rest not in SIZES and (meant := near(rest)):
        if offered(typ, meant):
            return f"{name}: did you mean {typ}{meant}?"
        return problem(typ, meant)
    listed = bores()
    if m := re.fullmatch(r"([1-9][0-9]*)(?:-([1-9][0-9]*))?", rest):
        d, outer = m.groups()
        if d not in listed:
            return f"{name}: d {d} mm is not listed {SIZE_PAGE}; listed: {', '.join(listed)}"
        if outer is None:
            return f"{name}: the outer diameter D is missing; listed for d {d} mm: {', '.join(listed[d])} {SIZE_PAGE}"
        if outer not in listed[d]:
            return f"{name}: D {outer} mm is not listed for d {d} mm {SIZE_PAGE}; listed: {', '.join(listed[d])}"
    if rest not in SIZES:
        return f"`{name}` is not a {NAME} ordering code"
    if not offered(typ, rest):
        steel = typ.replace("UMS", "UMB")
        return f"{name}: this size is not offered with a bearing of {TYPES[typ]['bearing_steel']} {TYPE_PAGE}; with {TYPES[steel]['bearing_steel']} it is {steel}{rest}"
    return ""


def parse(code: str, **opts) -> MoldBearing:
    if opts:
        raise ValueError("MISUMI mold bearings have no order options")
    text = code.strip()
    m = CODE.fullmatch(text)
    if not m:
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    if message := problem(typ, rest):
        raise ValueError(message)
    row = SIZES[rest]
    shape = SHAPES[row["shape"]]
    value = lambda key: float(row[key])
    return MoldBearing(code=typ + rest, part_type=typ, size=rest, shape=row["shape"], d=value("d"), outer=value("D"), seat=value("D1"),
                       width=value("B"), bearing_width=value("B1" if row["shape"] == "B" else "B"), crown_r=value("R"), corner_r=value("r"),
                       lip=float(LIPS[rest]["lip_h"]) if rest in LIPS else 0.0, outer_tol=float(shape["D_tol"]),
                       width_tol=float(shape["B_tol"]), bearing=row["bearing"], page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["UMBBR25-65", "UMSWR8-28"]:
        print(parse(c))
