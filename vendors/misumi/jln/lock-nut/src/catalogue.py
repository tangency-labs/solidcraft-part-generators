"""MISUMI lock nuts for bearings (JLN and JLNS): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1060 "Lock Nuts / Toothed Lock
Washers for Bearings", (1) Bearing Nut. Code: <type><No.>, for example JLN25. Public catalog page only; no MISUMI CAD.
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI JLN and JLNS lock nuts for bearings"
THREAD_CLASS = "JIS B 0211 6H (Class 2)"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
NOT_MODELED = _load("not_modeled.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}

# SolidCraft takes one separator between the type and the No., and ignores case.
CODE = re.compile(rf"^({'|'.join(sorted([*TYPES, *NOT_MODELED], key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9]{{1,3}})$", re.I | re.A)


@dataclass
class LockNut:
    code: str
    part_type: str
    size: str
    thread_d: float
    pitch: float
    outer_d: float         # D1
    face_d: float          # D2, on the chamfered end face only
    thickness: float       # B
    slot_floor_d: float    # d, between the floors of opposite slots
    slot_width: float      # S
    slot_depth: float      # T
    chamfer_angle: float   # from the plane of the end face
    slots: int
    weight: float
    material: str
    page: str
    source: str

    @property
    def chamfer_axial(self):
        return (self.outer_d - self.face_d) / 2 * math.tan(math.radians(self.chamfer_angle))


def material(typ, size):
    return TYPES[typ]["material_to_20" if int(size) <= 20 else "material_from_25"]


def problem(typ, size):
    """Why the part is not made, or "" when it is. generator.rhai gives the same words."""
    page = f"(2019 US catalog p.{(TYPES.get(typ) or NOT_MODELED[typ])['page']})"
    if size not in SIZES:
        return f"{typ}{size}: No. {size} is not listed {page}; listed: {', '.join(SIZES)}"
    if typ in NOT_MODELED:
        return f"{typ}{size}: the set with the tooth lock washer is not modeled {page}; the nut alone is {NOT_MODELED[typ]['nut']}{size}"
    return ""


def parse(code: str, **opts) -> LockNut:
    if opts:
        raise ValueError("MISUMI lock nuts have no order options")
    text = code.strip()
    if not (m := CODE.match(text)):
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, size = m[1].upper(), m[2].upper()
    if not size.isdigit():
        raise ValueError(f"`{typ}{size}` is not a {NAME} ordering code")
    if message := problem(typ, size):
        raise ValueError(message)
    row = SIZES[size]
    return LockNut(code=typ + size, part_type=typ, size=size, thread_d=row["M"], pitch=row["pitch"], outer_d=row["D1"], face_d=row["D2"],
                   thickness=row["B"], slot_floor_d=row["d"], slot_width=row["S"], slot_depth=row["T"],
                   chamfer_angle=DRAWING["chamfer_angle"], slots=DRAWING["slots"], weight=row[TYPES[typ]["weight_column"]],
                   material=material(typ, size), page=str(row["page"]), source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["JLN25", "JLNS10"]:
        print(parse(c))
