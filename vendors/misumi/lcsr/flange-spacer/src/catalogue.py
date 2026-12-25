"""MISUMI height adjusting spacers for flanged linear bushings (LCSR, LCSS, LCSC): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.384, "Flanged Linear Bushings -
Height Adjusting Spacers". Code: <type><nominal>-<T>. Public catalog page only; no MISUMI CAD.
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI LCSR, LCSS and LCSC height adjusting spacers"
PAGE = "(2019 US catalog p.384)"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
THICKNESSES = _load("thicknesses.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}

# SolidCraft takes one separator between the type and the nominal, and ignores case; the hyphen before T is part of the code.
TYPE = re.compile(rf"^({'|'.join(TYPES)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9]{1,3})-([0-9][0-9.]{0,3})$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Spacer:
    code: str
    part_type: str
    shape: str              # round, square or compact
    nominal: int            # the shaft diameter of the bushing the spacer goes with
    thickness: float
    thickness_limits: tuple
    bore: float
    bore_limits: tuple
    hole: float
    flange: float           # H
    across: tuple           # the printed overall sizes along Y and Z
    holes: list             # the (y, z) centers of the mounting holes
    material: str
    page: str
    source: str


def missing_thickness(typ, nominal):
    codes = [f"{typ}{nominal}-{t}" for t in THICKNESSES]
    return f"{typ}{nominal}: the thickness T is missing; write {', '.join(codes[:-1])} or {codes[-1]} {PAGE}"


def problem(typ, nominal, thickness):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = f"{typ}{nominal}-{thickness}"
    if nominal not in SIZES:
        return f"{name}: nominal {nominal} is not listed {PAGE}; listed: {', '.join(SIZES)}"
    if thickness not in THICKNESSES:
        return f"{name}: T {thickness} mm is not offered {PAGE}; listed: {', '.join(THICKNESSES)}"
    return ""


def centers(shape, row):
    """The hole centers of p.384. The flats of the square flange lie on the Y and Z axes here, so its holes are at 45 degrees; the drawing
    shows the same flange turned by 45 degrees. The two or four holes of the compact flange are A apart along its long side, the Z axis."""
    half = row["pitch_d"] / 2
    if shape == "round":
        return [(half, 0), (0, half), (-half, 0), (0, -half)]
    if shape == "square":
        at = half / math.sqrt(2)
        return [(at, at), (-at, at), (-at, -at), (at, -at)]
    a = row["hole_a"] / 2
    if row["hole_f"] is None:
        return [(0, a), (0, -a)]
    f = row["hole_f"] / 2
    return [(f, a), (-f, a), (-f, -a), (f, -a)]


def across(shape, row):
    if shape == "round":
        return row["flange_h"], row["flange_h"]
    if shape == "square":
        return row["square_w"], row["square_w"]
    return row["bore_d"] + DRAWING["across_over_bore"], row["flange_h"]


def parse(code: str, **opts) -> Spacer:
    if opts:
        raise ValueError("MISUMI height adjusting spacers have no order options")
    text = code.strip()
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    if rest in SIZES:
        raise ValueError(missing_thickness(typ, rest))

    def read_code(whole):
        parts = REST.match(whole[len(typ):]) if whole.startswith(typ) else None
        if not parts:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        return _spacer(typ, *parts.groups())

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _spacer(typ, nominal, thickness):
    if message := problem(typ, nominal, thickness):
        raise ValueError(message)
    kind, row, plate = TYPES[typ], SIZES[nominal], THICKNESSES[thickness]
    t = plate["key"]
    return Spacer(code=f"{typ}{nominal}-{thickness}", part_type=typ, shape=kind["shape"], nominal=row["key"], thickness=t,
                  thickness_limits=(t + plate["lower"], t + plate["upper"]), bore=row["bore_d"],
                  bore_limits=(row["bore_d"] + row["bore_lower"], row["bore_d"] + row["bore_upper"]), hole=row["hole_d"],
                  flange=row["flange_h"], across=across(kind["shape"], row), holes=centers(kind["shape"], row), material=kind["material"],
                  page=str(row["page"]), source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["LCSR12-5", "LCSC25-3"]:
        print(parse(c))
