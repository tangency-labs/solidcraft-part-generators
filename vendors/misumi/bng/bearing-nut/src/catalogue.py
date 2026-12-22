"""MISUMI bearing lock nuts, square (BNG, BNR) and hexagon (BNCM), with their C and S materials: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1063 "Bearing Lock Nuts".
Code: <type><M>, as in the printed example BNR12. A size is offered when the page prints a thread for it in the type's column (square) or a
dot in the Available Types columns (hexagon). Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI BNG, BNR and BNCM bearing lock nuts"
PAGE = "(2019 US catalog p.1063)"
FORMS = ("square", "hexagon")


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = {form: _load(form + ".csv") for form in FORMS}
NOT_MODELED = _load("not_modeled.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}


def _either(names):
    return "|".join(sorted(names, key=len, reverse=True))


# SolidCraft takes one separator between the type and the size, and ignores case.
CODE = re.compile(rf"^({_either(TYPES)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.]{{0,5}})$", re.I)
OTHER = re.compile(rf"^({_either(NOT_MODELED)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.]{{0,5}})$", re.I)


@dataclass
class Nut:
    code: str
    part_type: str
    form: str
    key: str
    thread: str            # as printed: M12 x 1.0
    thread_d: float        # M
    flats: float           # F
    width: float           # B, the whole thickness
    collar_d: float        # d of the square nut; D in the table of the hexagon nut
    body_w: float          # thickness without the collar: B - S (square), b (hexagon)
    corner_d: float        # D of the square nut, 0 for the hexagon
    chamfer: float         # C of the hexagon nut, 0 for the square
    across_corners: float  # (e) of the hexagon nut, 0 for the square
    hole_d: float          # m or M1
    hole_x: float          # set-screw axis from the plain back face: B - C (square), b/2 (hexagon)
    hole_angles: tuple     # directions of the set-screw holes in degrees, from +Y toward +Z
    material: str
    page: str
    source: str


def offered(typ):
    """The sizes the page marks as available in a type."""
    kind = TYPES[typ]
    rows = SIZES[kind["form"]]
    if kind["form"] == "square":
        return [k for k, r in rows.items() if r[kind["thread"]]]
    return [k for k, r in rows.items() if r[typ] == "yes"]


def near(typ, size):
    """The real code meant by BNG-M12 or BNG-S12: a letter that belongs to the type, or the M of the thread; "" when there is none."""
    for kind in (typ, typ + size[:1]):
        letter = "M" if kind == typ else size[:1]
        if size.startswith(letter) and kind in TYPES and size[1:] in offered(kind):
            return kind + size[1:]
    return ""


def problem(typ, size):
    """Why the catalog does not offer the code, or "" when it does. The two generator.rhai give the same words."""
    sizes = offered(typ)
    if size in sizes:
        return ""
    kind = TYPES[typ]
    name, pair = typ + size, kind["pair"]
    if pair in TYPES and size in offered(pair):
        return f"{name}: M{size} is printed with a {TYPES[pair]['thread']} thread only {PAGE}; did you mean {pair}{size}?"
    row = SIZES[kind["form"]].get(size)
    if kind["form"] == "hexagon" and row and row["fine"]:
        return f"{name}: M{size} is printed with a fine thread only {PAGE}; its code is {pair}{size}, which is not modeled"
    if meant := near(typ, size):
        written = name if size.startswith("M") else f"{typ}-{size}"     # a type letter read apart from the type: a separator stood there
        return f"{written}: did you mean {meant}?"
    return f"{name}: size {size} is not listed for {typ} {PAGE}; listed: {', '.join(sizes)}"


def parse(code: str, **opts) -> Nut:
    if opts:
        raise ValueError("MISUMI bearing lock nuts have no order options")
    text = code.strip()
    if m := OTHER.match(text):
        other = m[1].upper()
        raise ValueError(f"{other}: {NOT_MODELED[other]['name']} are not modeled, only the types {', '.join(TYPES)} {PAGE}")
    if not (m := CODE.match(text)):
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, size = m[1].upper(), m[2].upper()
    if message := problem(typ, size):
        raise ValueError(message)
    kind = TYPES[typ]
    row = SIZES[kind["form"]][size]
    common = dict(code=typ + size, part_type=typ, form=kind["form"], key=size, thread=row[kind["thread"]], thread_d=float(size),
                  flats=float(row["F"]), width=float(row["B"]), material=kind["material"], page=str(row["page"]), source=row["source"])
    if kind["form"] == "square":
        return Nut(**common, collar_d=float(row["d"]), body_w=row["B"] - row["S"], corner_d=float(row["D"]), chamfer=0.0,
                   across_corners=0.0, hole_d=float(row["m"][1:]), hole_x=float(row["B"] - row["C"]), hole_angles=(90,))
    return Nut(**common, collar_d=float(row["D"]), body_w=float(row["b"]), corner_d=0.0, chamfer=float(row["C"]),
               across_corners=float(row["e"]), hole_d=float(row["M1"][1:]), hole_x=row["b"] / 2,
               hole_angles=(90, 90 + int(DRAWING["hole_angle"])))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["BNG12", "BNR12", "BNCM12"]:
        print(parse(c))
