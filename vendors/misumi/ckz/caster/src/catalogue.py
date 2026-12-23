"""MISUMI casters CKZJ, CKZK, CGZJ (plate mount) and CSTUN, CSTUNS (screw-in): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.3140 "Casters, Super Heavy
Load / Low Profile" and p.3141 "Casters, Screw Fit". Code: <type><D>-<wheel material>, for example CKZJ65-P or CSTUN75B-R.
Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI casters"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
NOT_MODELED = _load("not_modeled.csv")
WHEELS = _load("wheels.csv")
SIZES = {**_load("plate.csv"), **_load("screw.csv")}
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}


def readings(text):
    """Every (type, rest) the designs' templates can see, longest type first: one separator may follow the type."""
    out = []
    for typ in sorted([*TYPES, *NOT_MODELED], key=len, reverse=True):
        if m := re.match(rf"^{typ}(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", text):
            out.append((typ, m[1]))
    return out


REST = re.compile(r"^([A-Z0-9]{1,4})-([A-Z0-9]{1,8})$")


@dataclass
class Caster:
    code: str
    part_type: str
    design: str
    key: str
    wheel: str
    d: float               # wheel diameter D
    width: float           # wheel width B
    height: float          # H, seat face to wheel bottom
    offset: float          # E, 0 for the fixed type
    swivel_radius: float | None
    plate: tuple | None    # (A along the trail, C across)
    pitch: tuple | None    # (F along the trail, G across)
    hole: float | None
    plate_t: float | None
    stud: int | None       # M
    stud_length: float | None
    thread_length: float | None
    nut_b: float | None
    nut_t: float | None
    brake: bool
    load: int
    page: str
    source: str


def sizes(typ):
    return [str(r["code"]) for r in SIZES.values() if r["type"] == typ]


def printed_wheels(key):
    return str(SIZES[key]["wheels"]).split("|")


# printed lengths that run up the figure, and those that run along the trail or the axle
UP, ACROSS = ("H", "l", "t"), ("E", "D", "B", "b", "A", "C", "F", "G")


def scale(typ, letters):
    """mm per page point: the smallest over every printed length of the type's figure among `letters`, for every size."""
    rows = [r for r in SIZES.values() if r["type"] == typ]
    return min(float(r[k] or r[{"C": "A", "G": "F"}[k]]) / DRAWING[f"{typ}_{k}"]
               for k in letters if f"{typ}_{k}" in DRAWING for r in rows)


def scaled(typ, name, letters=ACROSS):
    """A length the page does not print: the drawn one at the smallest scale, rounded down to 0.1 mm."""
    return math.floor(10 * DRAWING[f"{typ}_{name}"] * scale(typ, letters) + 1e-9) / 10


def thread_length(typ):
    return scaled(typ, "thread", UP)


def appearance(key):
    """The design's unprinted lengths for one size, all appearance: scaled from the type's figure. The wheel edge is
    the drawn corner, or the smallest chamfer that keeps the wheel inside the printed swivel radius when that is more."""
    row = SIZES[key]
    typ = row["type"]
    up = ["race_h", "crown_h"] + (["lever_h"] if f"{typ}_lever_h" in DRAWING else [])
    across = ["race_d", "wall", "gap", "lug", "axle_d", "head_h", "head_d"]
    across += [n for n in ("lever_x", "lever_t", "pedal_y", "pedal_x") if f"{typ}_{n}" in DRAWING]
    out = {n: scaled(typ, n, UP) for n in up} | {n: scaled(typ, n) for n in across}
    edge = scaled(typ, "corner", UP + ACROSS)
    if row["r"] not in ("", None):
        trail, half, r = float(row["E"]) + float(row["D"]) / 2, float(row["B"]) / 2, float(row["r"])
        forced = max(half - math.sqrt(r * r - trail * trail), trail - math.sqrt(r * r - half * half))
        edge = max(edge, math.ceil(10 * forced - 1e-9) / 10)
    out["edge"] = edge
    return out


def near(typ, d, wheel):
    """Codes of the same type whose D differs only by a leading zero or a letter, with the same wheel material."""
    bare = d.lstrip("0")
    if bare[-1:] in ("A", "B"):
        bare = bare[:-1]
    return [f"{typ}{s}-{wheel}" for s in sizes(typ)
            if (s == bare or s in (bare + "A", bare + "B")) and wheel in printed_wheels(typ + s)]


def either(codes):
    return " or ".join(codes) if len(codes) < 3 else ", ".join(codes[:-1]) + " or " + codes[-1]


def problem(typ, d, wheel):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    page = f"(2019 US catalog p.{TYPES[typ]['page']})"
    name = f"{typ}{d}-{wheel}"
    if d not in sizes(typ):
        text = f"{name}: {typ} has no D {d} {page}; listed: {', '.join(sizes(typ))}"
        codes = near(typ, d, wheel)
        return text + (f"; did you mean {either(codes)}?" if codes else "")
    offered = printed_wheels(typ + d)
    if wheel not in offered:
        text = f"{name}: wheel material {wheel} is not printed for {typ}{d} {page}; printed: {', '.join(offered)}"
        return text + (f"; did you mean {typ}{d}-{offered[0]}?" if len(offered) == 1 else "")
    return ""


def _suggest(typ, rest):
    """A code that is not written as printed: the codes one hyphen away, a missing wheel material, or no code at all."""
    codes = []
    for i in range(1, len(rest)):
        d, wheel = rest[:i], rest[i:]
        if "-" not in rest and not problem(typ, d, wheel):
            codes.append(f"{typ}{d}-{wheel}")
    if codes:
        return f"{typ}{rest}: did you mean {either(codes)}?"
    if rest in sizes(typ):
        offered = printed_wheels(typ + rest)
        return (f"{typ}{rest}: the wheel material is missing; printed for {typ}{rest}: {', '.join(offered)} "
                f"(2019 US catalog p.{TYPES[typ]['page']})")
    return f"`{typ}{rest}` is not a {NAME} ordering code"


def parse(code: str, **opts) -> Caster:
    if opts:
        raise ValueError("MISUMI casters have no order options")
    text = code.strip().upper()
    if not (found := readings(text)):
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    # the first template, <type><D>-<wheel>, wins over the others: CSTUNS-X is CSTUN with D "S"
    typ, rest = next(((t, r) for t, r in found if t in TYPES and REST.match(r)), found[0])
    if typ in NOT_MODELED:
        raise ValueError(f"{typ} casters are not modeled: {NOT_MODELED[typ]['reason']} (2019 US catalog p.{NOT_MODELED[typ]['page']})")
    if not (parts := REST.match(rest)):
        raise ValueError(_suggest(typ, rest))
    d, wheel = parts.groups()
    if message := problem(typ, d, wheel):
        raise ValueError(message)
    return _caster(typ, d, wheel)


def _caster(typ, d, wheel):
    kind, row = TYPES[typ], SIZES[typ + d]
    plate = kind["design"] == "plate-caster"
    height, t = float(row["H"]), float(row["t"])
    return Caster(
        code=f"{typ}{d}-{wheel}", part_type=typ, design=kind["design"], key=typ + d, wheel=wheel,
        d=float(row["D"]), width=float(row["B"]), height=height, offset=float(row["E"] or 0),
        swivel_radius=float(row["r"]) if row["r"] not in ("", None) else None,
        plate=(float(row["A"]), float(row["C"] or row["A"])) if plate else None,
        pitch=(float(row["F"]), float(row["G"] or row["F"])) if plate else None,
        hole=float(row["d"]) if plate else None, plate_t=t if plate else None,
        stud=None if plate else int(row["M"]), stud_length=None if plate else float(row["l"]),
        thread_length=None if plate else thread_length(typ),
        nut_b=None if plate else float(row["b"]), nut_t=None if plate else t,
        brake=kind["brake"] == "yes", load=int(row["load"]), page=str(row["page"]), source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["CKZJ65-P", "CSTUN75B-R"]:
        print(parse(c))
