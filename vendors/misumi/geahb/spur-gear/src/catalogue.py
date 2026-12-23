"""MISUMI spur gears, module 1.5, pressure angle 20 degrees (GEAHB, GEAB, GEAKB and their BB, BG and S forms): code parser and dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1480 (drawings, types, shapes,
the table of d, D, G, H, L, l1, l2, M and the bore ranges) and p.1481 (Available Types); K1, the keyway dimension table; S2409, the
coarse pitch and tap drill of M4 to M6.
Code: <type>1.5-<teeth>-15-[<shape>-]<bore>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI GEAHB, GEAB and GEAKB spur gears module 1.5"


def _load(name):
    return {str(r["key"]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


SIZES = _load("sizes.csv")
TYPES = _load("types.csv")
SHAPES = _load("shapes.csv")
KEYWAYS = _load("keyways.csv")
THREADS = _load("threads.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}


def ranges(numbers):
    """12-30, 32, 34-36: the printed tooth counts in short form."""
    out, run = [], []
    for n in numbers + [None]:
        if run and n == run[-1] + 1:
            run.append(n)
            continue
        if run:
            out += [f"{run[0]}-{run[-1]}"] if len(run) > 2 else [str(x) for x in run]
        run = [n]
    return ", ".join(out)


OFFERED = ranges([int(k) for k, r in SIZES.items() if r["listed"] == "yes"])

# SolidCraft takes one separator between the type and the module, and ignores case; the other hyphens are part of the code.
CODE = re.compile(r"^(" + "|".join(sorted(TYPES, key=len, reverse=True)) + r")(?:[ \-_/.](?=1))?1\.5-"
                  r"([0-9]{1,3})-([0-9]{1,3})-(?:([ABK])-)?([0-9][0-9.]{0,4}[NK]?)$", re.I)
BORE = re.compile(r"^([1-9][0-9]?)(\.[0-9]{1,2})?([NK])?$")
TEETH = re.compile(r"^[1-9][0-9]{0,2}$")


@dataclass
class Gear:
    code: str
    part_type: str
    family: str            # straight, tap or keyway
    shape: str             # A, B or K
    teeth: int
    bore: float
    bore_code: str
    ref_d: float
    tip_d: float
    root_d: float
    hub_d: float
    face: float            # B
    length: float          # L; B for shape A
    hub_off: float         # l2
    screw: int             # M size; 0 without a tapped hole
    key_b: float           # 0 without a keyway
    key_t: float
    material: str
    surface: str
    page: str
    source: str


def problem(typ, teeth, width, shape, bore):
    """(shape used, "") or (shape, why the catalog does not offer the code). generator.rhai gives the same words."""
    kind = TYPES[typ]
    family = kind["family"]
    name = f"{typ}1.5-{teeth}-{width}-" + (f"{shape}-" if shape else "") + bore
    if teeth not in SIZES:
        return shape, f"{name}: {teeth} teeth is not in the dimension table (2019 US catalog p.1480); offered: {OFFERED}"
    row = SIZES[teeth]
    if row["listed"] != "yes":
        return shape, (f"{name}: p.1480 has a row for {teeth} teeth but Available Types on p.1481 has none, so it is not offered; "
                       f"offered: {OFFERED}")
    if width != str(DRAWING["B"]):
        return shape, f"{name}: the face width B is {DRAWING['B']} mm (2019 US catalog p.1480)"
    if kind["is_stainless"] == "yes" and row["stainless"] != "yes":
        return shape, (f"{name}: {typ} is not available with {teeth} teeth (2019 US catalog p.1480 and p.1481); "
                       f"{kind['carbon_type']} in carbon steel is")
    used = shape or ("K" if int(teeth) <= 13 else "B")
    allowed = str(SHAPES[family]["teeth_12_13" if int(teeth) <= 13 else "teeth_14_up"]).split("|")
    if used not in allowed:
        if family == "tap" and used == "A":
            return used, (f"{name}: shaft bores with set screws are not available for shape A (2019 US catalog p.1480); "
                          f"write -{allowed[0]}-")
        if family == "keyway" and used == "K":
            text = (f"{name}: p.1480 prints both \"Keyway + Tap (Shape B)\" and \"Keyway + Tap Shape B / Shape K\", so a keyway bore "
                    "in shape K is not offered")
            if not shape:
                text += f"; without a shape letter {teeth} teeth are shape K, write -A- for a keyway without a tapped hole"
            return used, text
        return used, f"{name}: shape {used} is not selectable with {teeth} teeth (2019 US catalog p.1480); selectable: {', '.join(allowed)}"
    m = BORE.match(bore)
    whole, fraction, suffix = m[1], m[2] or "", m[3] or ""
    if family == "keyway":
        low, high = int(row["keyway_min"]), int(row["keyway_max"])
        span = f"{low}N" if low == high else f"{low}N to {high}N"
        if not suffix:
            text = f"{name}: a keyway bore is written with N (2019 US catalog p.1480)"
            if not fraction and low <= int(whole) <= high and whole in [k[:-1] for k in KEYWAYS]:
                return used, text + f"; write {whole}N"
            return used, text + f"; printed for {teeth} teeth: {span}"
        size = whole + fraction + suffix
        if size == "9N":
            return used, f"{name}: the keyway table has no 9 mm row, so bore 9N has no printed keyway size"
        if size not in KEYWAYS or not low <= KEYWAYS[size]["P"] <= high:
            return used, f"{name}: keyway bore {size} is not offered with {teeth} teeth; printed (2019 US catalog p.1480): {span}"
        if size == "10K" and used == "A":
            return used, f"{name}: 10K is printed for Keyway + Tap only (2019 US catalog p.1480); with shape A write 10N"
        return used, ""
    low, high = int(row["straight_min"]), int(row["straight_max"])
    extra = str(DRAWING["bore_extra"])
    span = f"{low} to {high} mm in 1 mm steps" + (f", and {extra}" if low <= 6 else "")
    if suffix:
        return used, f"{name}: a straight bore is written without N or K (2019 US catalog p.1480); printed for {teeth} teeth: {span}"
    offered = whole + fraction == extra and low <= 6 or not fraction and low <= int(whole) <= high
    if not offered:
        return used, f"{name}: bore {bore} mm is not offered with {teeth} teeth; printed (2019 US catalog p.1480): {span}"
    return used, ""


def parse(code: str, **opts) -> Gear:
    if opts:
        raise ValueError("MISUMI spur gears have no order options")
    text = code.strip().upper()
    m = CODE.match(text)
    if not m or not TEETH.match(m[2]) or not TEETH.match(m[3]) or not BORE.match(m[5]):
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    typ, teeth, width, shape, bore = m[1].upper(), m[2], m[3], (m[4] or "").upper(), m[5].upper()
    shape, message = problem(typ, teeth, width, shape, bore)
    if message:
        raise ValueError(message)
    kind, row = TYPES[typ], SIZES[teeth]
    keyed = kind["family"] == "keyway"
    key = KEYWAYS[bore] if keyed else None
    tapped = shape != "A" and kind["family"] != "straight"
    face = float(DRAWING["B"])
    return Gear(code=f"{typ}1.5-{teeth}-{width}-{shape}-{bore}", part_type=typ, family=kind["family"], shape=shape, teeth=int(teeth),
                bore=float(key["P"] if keyed else bore), bore_code=bore, ref_d=float(row["d"]), tip_d=float(row["D"]),
                root_d=float(row["G"]), hub_d=float(row["H"]), face=face, length=face if shape == "A" else float(row["L"]),
                hub_off=float(row["l2"]), screw=int(row["M"]) if tapped else 0, key_b=float(key["b"]) if keyed else 0.0,
                key_t=float(key["t"]) if keyed else 0.0, material=kind["material"], surface=kind["surface"], page=str(row["page"]),
                source=row["source"])


def half_angle(teeth, radius):
    """Half the tooth angle (radians) of the involute of module 1.5, 20 degrees, at this radius; no backlash."""
    press = math.radians(float(DRAWING["pressure_angle"]))
    base = float(DRAWING["module"]) * teeth / 2 * math.cos(press)
    at = math.acos(min(1.0, base / radius))
    return math.pi / (2 * teeth) + (math.tan(press) - press) - (math.tan(at) - at)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["GEAB1.5-20-15-B-8", "GEAKBG1.5-30-15-A-10N", "GEAS1.5-12-15-K-8"]:
        print(parse(c))
