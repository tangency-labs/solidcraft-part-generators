"""MISUMI spur gears, module 0.8, pressure angle 20 degrees (GEAHB, GEAB and their BN, BB, BG and BS forms): code parser and dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1474 (drawings, types, 12 to 50
teeth) and p.1475 (51 to 120 teeth, default shape, alterations); S2409, the coarse pitch and tap drill of M3 and M4.
Code: <type>0.8-<teeth>-<B>-[<shape>-]<bore>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI GEAHB and GEAB spur gears module 0.8"


def _load(name):
    return {str(r["key"]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


SIZES = _load("sizes.csv")
TYPES = _load("types.csv")
THREADS = _load("threads.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}


def ranges(numbers):
    """12-30, 32-36, 38: the printed tooth counts in short form."""
    out, run = [], []
    for n in numbers + [None]:
        if run and n == run[-1] + 1:
            run.append(n)
            continue
        if run:
            out += [f"{run[0]}-{run[-1]}"] if len(run) > 2 else [str(x) for x in run]
        run = [n]
    return ", ".join(out)


OFFERED = ranges([int(k) for k in SIZES])

# SolidCraft takes one separator between the type and the module (the page prints `GEABS 0.8`), and ignores case.
CODE = re.compile(r"^(" + "|".join(sorted(TYPES, key=len, reverse=True)) + r")(?:[ \-_/.](?=0))?0\.8-"
                  r"([0-9]{1,3})-([0-9]{1,3})-(?:([ABK])-)?([0-9.]{1,6})(?:-([A-Z0-9.-]{1,40}))?$", re.I)
BORE = re.compile(r"^[1-9][0-9]?(\.[0-9]{1,2})?$")
COUNT = re.compile(r"^[1-9][0-9]{0,2}$")


@dataclass
class Gear:
    code: str
    part_type: str
    family: str            # straight or tap
    shape: str             # A, B or K
    teeth: int
    bore: float
    ref_d: float
    tip_d: float
    root_d: float
    hub_d: float
    face: float            # B
    length: float          # L; B for shape A
    hub_off: float         # l2; 0 without a tapped hole
    screw: int             # M size; 0 without a tapped hole
    material: str
    surface: str
    page: str
    source: str


def problem(typ, teeth, width, shape, bore):
    """(shape used, "") or (shape, why the catalog does not offer the code). generator.rhai gives the same words."""
    kind = TYPES[typ]
    name = f"{typ}0.8-{teeth}-{width}-" + (f"{shape}-" if shape else "") + bore
    if teeth not in SIZES:
        return shape, (f"{name}: {teeth} teeth is not in the dimension table (2019 US catalog p.1474 and p.1475); offered: {OFFERED}")
    row = SIZES[teeth]
    page = f" (2019 US catalog p.{row['page']})"
    tapped = kind["family"] == "tap"
    if tapped and row["l2"] in (None, ""):
        return shape, (f"{name}: the place l2 of the tapped hole is not printed for {teeth} teeth{page}, so the tapped types are not modeled "
                       f"there; {kind['straight_type']} without the tapped hole is")
    if kind["is_brass"] == "yes" and row["brass"] != "yes":
        return shape, (f"{name}: the page prints a dash for brass with {teeth} teeth{page}, so {typ} is not offered; "
                       f"{kind['steel_type']} in carbon steel is")
    widths = str(row["widths"]).split("|")
    if width not in widths:
        return shape, f"{name}: the face width B is {' or '.join(widths)} mm with {teeth} teeth{page}"
    used = shape or row["default_shape"]
    if used == "none":
        return shape, (f"{name}: no gear shape is written, and the page prints a default for 12 to 50 teeth only{page}; "
                       "write -A- or -B-")
    shapes = str(row["shapes"]).split("|")
    if tapped and used == "A":
        return used, f"{name}: shaft bores with set screws are not available for shape A{page}; write -{shapes[-1]}-"
    if used not in shapes:
        selectable = shapes[-1:] if tapped else shapes
        return used, f"{name}: shape {used} is not selectable with {teeth} teeth{page}; selectable: {', '.join(selectable)}"
    low, high, extra = int(row["bore_min"]), int(row["bore_max"]), str(DRAWING["bore_extra"])
    also = row["bore_635"] == "yes"
    if also and bore == extra or "." not in bore and low <= int(bore) <= high:
        return used, ""
    return used, (f"{name}: bore {bore} mm is not offered with {teeth} teeth; printed{page}: {low} to {high} mm in 1 mm steps"
                  + (f", and {extra}" if also else ""))


def parse(code: str, **opts) -> Gear:
    if opts:
        raise ValueError("MISUMI spur gears have no order options")
    text = code.strip().upper()
    m = CODE.match(text)
    if not m or not COUNT.match(m[2]) or not COUNT.match(m[3]) or not BORE.match(m[5]):
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    typ, teeth, width, shape, bore = m[1], m[2], m[3], m[4] or "", m[5]
    used, message = problem(typ, teeth, width, shape, bore)
    if message:
        raise ValueError(message)
    if m[6]:
        plain = f"{typ}0.8-{teeth}-{width}-" + (f"{shape}-" if shape else "") + bore
        raise ValueError(f"{plain}-{m[6]}: alterations are not modeled; write {plain}")
    kind, row = TYPES[typ], SIZES[teeth]
    tapped = kind["family"] == "tap"
    return Gear(code=f"{typ}0.8-{teeth}-{width}-{used}-{bore}", part_type=typ, family=kind["family"], shape=used, teeth=int(teeth),
                bore=float(bore), ref_d=float(row["d"]), tip_d=float(row["D"]), root_d=float(row["G"]), hub_d=float(row["H"]),
                face=float(width), length=float(width) if used == "A" else float(row["L"]), hub_off=float(row["l2"]) if tapped else 0.0,
                screw=int(row["M"]) if tapped else 0, material=kind["material"], surface=kind["surface"], page=str(row["page"]),
                source=row["source"])


def half_angle(teeth, radius):
    """Half the tooth angle (radians) of the involute of module 0.8, 20 degrees, at this radius; no backlash."""
    press = math.radians(float(DRAWING["pressure_angle"]))
    base = float(DRAWING["module"]) * teeth / 2 * math.cos(press)
    at = math.acos(min(1.0, base / radius))
    return math.pi / (2 * teeth) + (math.tan(press) - press) - (math.tan(at) - at)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["GEAB0.8-25-5-B-6", "GEAHB0.8-30-7-A-8", "GEABS0.8-15-7-K-5"]:
        print(parse(c))
