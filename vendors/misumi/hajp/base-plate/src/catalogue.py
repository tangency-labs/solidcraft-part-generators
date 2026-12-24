"""MISUMI base plates for feet and casters (HAJP, HAJPC, HAJPD and their stainless types): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2921 "Plates" (drawings, size table,
materials) and p.2920 (the units the plates belong to). Code: <type><No.>, for example HAJP5. Public catalog pages only; no MISUMI CAD.

L1 to L9 mean something else in every drawing; holes() says for each layout from which edge each hole is dimensioned.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI HAJP, HAJPC and HAJPD base plate"
PAGE = "(2019 US catalog p.2921)"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
UNITS = _load("units.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}
LETTERS = ("A", "B", "T", "D", "L1", "L2", "L3", "L4", "L5", "L6", "L7", "L8", "L9")

# SolidCraft takes one separator between the type and the No., and ignores case.
CODE = re.compile(rf"({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{{0,39}})", re.I | re.A)


@dataclass
class Plate:
    code: str
    part_type: str
    family: str            # HAJP, HAJPC or HAJPD
    no: str
    size: dict             # the printed letters in mm; a letter the row leaves out is missing. B is A where the drawing shows a square
    corner: float | None   # the hole at the lower left corner
    m1: str
    m2: str
    mass: str
    material: str
    page: str
    source: str


@dataclass
class Hole:
    kind: str              # "D", "corner", "counterbored", "M1", "M2" or "M12"
    across: tuple          # ("left" or "right" edge or "center" line, distance)
    up: tuple              # ("bottom" or "top" edge, distance)
    letters: str           # how the drawing dimensions it


def offered(typ, no):
    return no in TYPES[typ]["sizes"].split("|")


def plate_of_unit(typ, rest):
    """The plate inside a complete unit of p.2920: HAJPS5 is HAJP5 with its leveling mount."""
    if not rest.startswith("S"):
        return ""
    return UNITS.get(typ + "S" + rest[1:].replace("-", "").lstrip("0"), {}).get("plate", "")


def near(typ, rest):
    """The code a slightly different spelling stands for (HAJP-C5, HAJP05, HAJPC5040), or "". generator.rhai has the same rules."""
    head = re.match("[A-Z]*", rest)[0]
    kind, tail = typ + head, rest[len(head):]
    if kind not in TYPES:
        return ""
    no = "8" if tail == "8-45" else tail.replace("-", "").lstrip("0")
    no = "54040" if no == "5040" else no           # a note on p.2921 writes 5040 for 54040
    return kind + no if offered(kind, no) else ""


def problem(typ, no):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    number = typ + no
    if offered(typ, no):
        return ""
    if plate := plate_of_unit(typ, no):
        return f"{number}: the complete leveling mount unit of 2019 US catalog p.2920 is not modeled; its plate alone is {plate}"
    if (meant := near(typ, no)) == number:
        return f"{number}: the type is written without a separator between its letters"
    if meant:
        return f"{number}: did you mean {meant}?"
    if re.fullmatch(r"[1-9][0-9]*", no):
        text = f"{number}: No. {no} is not listed for {typ} {PAGE}; listed: {', '.join(TYPES[typ]['sizes'].split('|'))}"
        wider = TYPES[typ]["wider"]
        return text + (f"; No. {no} is {wider}{no}" if wider and offered(wider, no) else "")
    return f"`{number}` is not a {NAME} ordering code"


def parse(code: str, **opts) -> Plate:
    if opts:
        raise ValueError("MISUMI base plates have no order options")
    text = code.strip()
    m = CODE.fullmatch(text)
    if not m:
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, no = m[1].upper(), m[2].upper()
    if message := problem(typ, no):
        raise ValueError(message)
    kind = TYPES[typ]
    row = SIZES[f"{kind['family']}-{no}"]
    size = {k: float(row[k]) for k in LETTERS if row[k]}
    size.setdefault("B", size["A"])
    return Plate(code=typ + no, part_type=typ, family=kind["family"], no=no, size=size, corner=float(row["corner"]) if row["corner"] else None,
                 m1=row["M1"], m2=row["M2"], mass=row["mass"], material=kind["material"], page=row["page"], source=row["source"])


def _edge_holes(s, last):
    """HAJP and HAJPC 5, 6, 8, 2525: a corner hole, two holes on the bottom row, two on the left column."""
    a, b = s["L1"], s["L1"] + s["L2"]
    return [Hole("corner", ("left", a), ("bottom", a), "L1, L1"),
            Hole("D", ("left", b), ("bottom", a), "L1+L2, L1"), Hole("D", ("left", b + s["L3"]), ("bottom", a), "L1+L2+L3, L1"),
            Hole("D", ("left", a), ("bottom", b), "L1, L1+L2"), Hole("D", ("left", a), ("bottom", b + s[last]), f"L1, L1+L2+{last}")]


def _groups(s, left, columns, below):
    """Four D holes at the upper left and four at the lower right: `left` from the left edge, `columns` between the upper left columns and
    `below` from the bottom edge; L1 from the top and right edges and L3 everywhere else."""
    out = []
    for x, dx in ((left, ""), (left, "+" + columns)):
        for dy in ("", "+L3"):
            out.append(Hole("D", ("left", s[x] + (s[columns] if dx else 0)), ("top", s["L1"] + (s["L3"] if dy else 0)), f"{x}{dx}, L1{dy}"))
    for dx in ("", "+L3"):
        for dy in ("", "+L3"):
            out.append(Hole("D", ("right", s["L1"] + (s["L3"] if dx else 0)), ("bottom", s[below] + (s["L3"] if dy else 0)), f"L1{dx}, {below}{dy}"))
    return out


def _caster(s):
    """The four M2 threads: L6 and L8 from the left edge, L7 and L9 from the bottom edge."""
    return [Hole("M2", ("left", s["L6"] + x), ("bottom", s["L7"] + y), f"L6{'+L8' if x else ''}, L7{'+L9' if y else ''}")
            for x in (0, s["L8"]) for y in (0, s["L9"])]


def holes(part) -> list:
    """Every hole with a printed place. The four d holes of HAJPD are dimensioned along the slanted edge, see check.py."""
    s = part.size
    m1 = lambda x="L5", y="L5": Hole("M1", ("left", s[x]), ("bottom", s[y]), f"{x}, {y}")
    if part.family == "HAJP":
        return _edge_holes(s, "L3") + [m1()]
    if part.family == "HAJPD":
        out = [Hole("M1", ("center", side * s["L5"] / 2), (edge, s["L7"]), f"{'-' if side < 0 else '+'}L5/2, L7")
               for side in (-1, 1) for edge in ("bottom", "top")]
        return out + [Hole("M12", ("center", 0.0), ("bottom", s["L9"]), "center, L9")]
    if part.no in ("5", "6", "2525"):
        return _edge_holes(s, "L4") + [m1(), m1("L6", "L7")]
    if part.no == "8":
        return _edge_holes(s, "L4") + [m1()] + _caster(s)
    if part.no in ("54040", "5050"):
        return _groups(s, "L1", "L2", "L1") + [m1("L5", "L4")] + _caster(s)
    if part.no == "6060":
        extra, kind, name = DRAWING["cb_edge"], "counterbored", "42"
    else:
        extra, kind, name = s["L2"] + s["L3"], "D", "L2+L3"
    return _groups(s, "L2", "L3", "L2") + [Hole(kind, ("right", extra), ("top", s["L1"]), f"{name}, L1"),
                                           Hole(kind, ("right", s["L1"]), ("top", extra), f"L1, {name}"), m1()] + _caster(s)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HAJP5", "HAJPCS6060"]:
        print(parse(c))
