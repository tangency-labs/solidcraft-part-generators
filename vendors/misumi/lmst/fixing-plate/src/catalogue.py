"""MISUMI fixing plates for linear bushings (LMST): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.384, "Flanged Linear Bushings -
Fixing Plates". Code: LMST<dr>. Public catalog page only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI LMST linear bushing fixing plate"
PAGE = "(2019 US catalog p.384)"
MATERIAL = "304 stainless steel"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


SIZES = _load("sizes.csv")
DRAWING = _load("drawing.csv")

# SolidCraft takes one separator between the type and the size, and ignores case.
CODE = re.compile(r"^LMST(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{0,19})$", re.I)


@dataclass
class Plate:
    code: str
    size: int               # dr, the shaft diameter of the bushing
    groove_d: float         # D1: the arc about the bushing axis
    groove_limits: tuple
    width: float            # W
    top: float              # H: bushing axis to the far edge
    side: float             # B: the length of the two side edges, corner chamfer included
    thickness: float        # t
    thickness_limits: tuple
    hole: float             # d
    pitch: float            # P
    hole_h: float           # h: bushing axis to the hole centers
    corner: float           # C1
    reference: dict
    page: str
    source: str


def problem(size):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    if not re.match(r"^[0-9]+$", size):
        return f"`LMST{size}` is not a {NAME} ordering code"
    if size not in SIZES:
        return f"LMST{size}: dr {size} is not listed {PAGE}; listed: {', '.join(SIZES)}"
    return ""


def parse(code: str, **opts) -> Plate:
    if opts:
        raise ValueError("MISUMI fixing plates have no order options")
    text = code.strip()
    if not (m := CODE.match(text)):
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    size = m[1].upper()
    if message := problem(size):
        raise ValueError(message)
    row = SIZES[size]
    limits = lambda nominal, key: (nominal + DRAWING[key]["lower"], nominal + DRAWING[key]["upper"])
    return Plate(code=f"LMST{size}", size=row["key"], groove_d=row["groove_d"], groove_limits=limits(row["groove_d"], "D1"), width=row["width"],
                 top=row["top_h"], side=row["side_b"], thickness=row["thickness"], thickness_limits=limits(row["thickness"], "t"),
                 hole=row["hole_d"], pitch=row["pitch"], hole_h=row["hole_h"], corner=DRAWING["corner_c"]["value"],
                 reference={"D": row["bushing_d"], "F": row["bushing_f"], "G": row["bushing_g"], "mass": row["mass_g"]},
                 page=str(row["page"]), source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["LMST16"]:
        print(parse(c))
