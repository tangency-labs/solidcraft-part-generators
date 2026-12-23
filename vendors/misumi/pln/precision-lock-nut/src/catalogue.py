"""MISUMI precision lock nuts (PLN, PLNY): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1062 "Precision Lock Nuts" (types,
materials, drawing and the size table). Code: <type><M>, for example PLNY8. Public catalog page only; no MISUMI CAD.

Letters, as the page draws them: B runs from the raised end face to the far end face, so the raised 0.5 mm are inside B. d is the diameter of
the raised end face, on the bearing side only. T is the depth of a slot from the line between its two corners to its floor.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI PLN and PLNY precision lock nuts"
PAGE = "(2019 US catalog p.1062)"
THREAD_CLASS = "ISO class 4H"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}

# SolidCraft takes one separator between the type and M, and ignores case.
CODE = re.compile(r"(PLNY|PLN)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{0,39})", re.I | re.A)


@dataclass
class LockNut:
    code: str
    part_type: str
    size: str
    thread: str
    thread_d: float        # M
    outer_d: float         # D
    boss_d: float          # d, the raised end face
    boss_h: float          # 0.5, inside B
    width: float           # B
    slot_w: float          # S
    slot_t: float          # T, from the line between the corners of a slot
    slots: int
    screw_d: float         # m
    screw_angles: tuple    # degrees from +Y toward +Z
    angles_measured: bool  # False: two screws, whose places the page does not draw
    torque: str
    perpendicularity: str
    material: str
    page: str
    source: str


def near(typ, rest):
    """The code a slightly different spelling stands for (PLN-Y8, PLNM20, PLNY08, PLN8X0.75), or "". generator.rhai has the same rules."""
    if typ == "PLN" and rest.startswith("Y"):
        typ, rest = "PLNY", rest[1:].removeprefix("-")
    rest = rest.removeprefix("M").lstrip("0")
    size, cross, pitch = rest.partition("X")
    if size not in SIZES:
        return ""
    printed = SIZES[size]["pitch"]
    if cross and pitch not in (printed, printed.removesuffix(".0")):
        return ""
    return typ + size


def parse(code: str, **opts) -> LockNut:
    if opts:
        raise ValueError("MISUMI precision lock nuts have no order options")
    text = code.strip()
    m = CODE.fullmatch(text)
    if not m:
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    if rest not in SIZES:
        if meant := near(typ, rest):
            hyphen = "-" if typ == "PLN" and rest.startswith("Y") else ""
            raise ValueError(f"{typ}{hyphen}{rest}: did you mean {meant}?")
        if re.fullmatch(r"[1-9][0-9]*", rest):
            raise ValueError(f"{typ}{rest}: M{rest} is not listed {PAGE}; listed: {', '.join(SIZES)}")
        raise ValueError(f"`{typ}{rest}` is not a {NAME} ordering code")
    row, kind = SIZES[rest], TYPES[typ]
    value = lambda key: float(row[key])
    three = row["screws"] == "3"
    turns = (0, DRAWING["screw_angle"], -DRAWING["screw_angle"]) if three else (0, DRAWING["screw_angle_two"])
    return LockNut(code=typ + rest, part_type=typ, size=rest, thread=f"M{row['M']} x {row['pitch']}", thread_d=value("M"), outer_d=value("D"),
                   boss_d=value("d"), boss_h=DRAWING["boss_height"], width=value("B"), slot_w=value("S"), slot_t=value("T"),
                   slots=int(DRAWING["slots"]), screw_d=value("m"), screw_angles=tuple(sorted((90 + a) % 360 for a in turns)),
                   angles_measured=three, torque=row["torque"], perpendicularity=kind["perpendicularity"], material=kind["material"],
                   page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["PLNY8", "PLN20"]:
        print(parse(c))
