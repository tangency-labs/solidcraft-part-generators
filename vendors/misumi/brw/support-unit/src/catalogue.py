"""MISUMI round support units: C-BRW (fixed side), C-BRW...-SET (both sides), C-BUR, BUR, BURM, BURR (support side) and BTR, BTRM
(support side with a retaining ring inside).

Sources (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.808-809; S2, p.802. Public
catalog pages only; no MISUMI CAD.

Letters, as the drawings show them. The axis is X and x = 0 is the end of the round pilot D, the side that faces the ball screw. F is the
pilot's length: the mounting face of the flange is at x = F. H is the flange, so it ends at x = L = F + H; the counterbores d2 (depth ell)
of the four through holes d1 are in the far face, at x = L. The flange is a square B wide with its corners on the circle A; the holes are on
its diagonals on the circle P.C.D. Fixed side: T1 runs from x = 0 to the bearing face, E from the bearing face to the end of the nut, L1
from x = L to the end of the nut; T is the width across the flats of the nut and M its fine thread; the oil seal value is the shaft
diameter of the seal at x = 0. Support side: V is the bore that holds the bearing, d the bearing bore; on BTR and BTRM, C runs from the face at x = L to the deeper wall
of the groove of the inside retaining ring. The page prints no groove width or depth: each is the drawn size (data/groove.csv) scaled by
the smallest ratio of a printed length of the same drawing in that direction (width: C, F, H, L, ell; depth: d, V, D, P.C.D., A, d1, d2)
to its drawn length, rounded down to 0.1 mm.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI round support units"
TAP = {"M6 x 0.75": 5.25, "M8 x 1.0": 7.0, "M10 x 1.0": 9.0, "M12 x 1.0": 11.0, "M15 x 1.0": 14.0, "M20 x 1.0": 19.0}   # not printed
GAP = 10                                    # between the two units of a SET; appearance
# Printed rows that are not made: the pilot diameter cannot be trusted.
_WIDE = ("p.808 prints the pilot D 57 for No. 15S and 15, wider than the flange width B 52 that the drawing shows around it; "
         "ask MISUMI for the diameter")
LEFT_OUT = {"15S": _WIDE, "15": _WIDE,
            "20": "p.808 prints the pilot D 50 for No. 20, but C-BUR20 (p.809) and BRW20 (p.800) print 57 on the same flange; "
                  "ask MISUMI for the diameter"}


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
TABLES = {s: _load(f"{s}.csv") for s in ("brw", "cbur", "bur")}
GROOVE = _load("groove.csv")
SETS = {k: r["support"] for k, r in _load("sets.csv").items()}
TABLES["btr"] = {k: r for k, r in TABLES["bur"].items() if k != "25"}     # p.802: no size 25 with the inside ring


def numbers(typ):
    """The No. that are made for a type."""
    return [n for n in TABLES[TYPES[typ]["series"]] if not (typ == "C-BRW" and n in LEFT_OUT)]


def thread(text):
    """'M8 x 1.0' -> 'M8x1'."""
    size, _, pitch = text.partition(" x ")
    return size + "x" + f"{float(pitch):g}"


@dataclass
class Fixed:
    no: str
    d: float
    L: float
    H: float
    F: float
    E: float
    D: float
    A: float
    PCD: float
    B: float
    L1: float
    T1: float
    d1: float
    d2: float
    ell: float
    M: str
    T: float
    seal: float


@dataclass
class Support:
    no: str
    d: float
    L: float
    H: float
    F: float
    D: float
    A: float
    PCD: float
    B: float
    V: float
    d1: float
    d2: float
    ell: float
    bearing: str
    ring: str
    C: float = 0.0               # BTR, BTRM: face at L to the deeper wall of the ring groove
    groove_width: float = 0.0    # scaled from the drawing, not printed
    groove_depth: float = 0.0


@dataclass
class Unit:
    code: str
    part_type: str
    key: str                     # the configuration
    fixed: Fixed | None
    support: Support | None
    material: str
    surface: str
    page: str
    source: str


def _row(cls, row, **text):
    values = {k: float(row[k]) for k in cls.__dataclass_fields__ if k not in ("no", "C", "groove_width", "groove_depth") and k not in text}
    return cls(no=row["key"], **values, **text)


def fixed_row(no):
    row = TABLES["brw"][no]
    return _row(Fixed, row, M=thread(row["M"]))


def support_row(series, no):
    row = TABLES[series][no]
    unit = _row(Support, row, bearing=row["bearing"], ring=row["ring"])
    if series == "btr":
        unit.C = float(row["C"])
        unit.groove_width, unit.groove_depth = float(GROOVE[no]["width"]), float(GROOVE[no]["depth"])
    return unit


CODE = re.compile(r"(C-BRW|CBRW|C-BUR|CBUR|BURM|BURR|BUR|BTRM|BTR)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{0,39})", re.I | re.A)
NUMBER = re.compile(r"([0-9]{1,3}S?)(-SET)?")


def parse(code: str, **opts) -> Unit:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip()
    m = CODE.fullmatch(text)
    if not m:
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    number = typ + rest
    if typ in ("CBRW", "CBUR"):
        raise ValueError(f"{number}: did you mean C-{typ[1:]}{rest}?")
    loose = re.fullmatch(r"([0-9]{1,3}S?)[ ._/]?SET", rest)
    if loose:
        raise ValueError(f"{number}: did you mean {typ}{loose[1]}-SET?")
    found = NUMBER.fullmatch(rest)
    if not found:
        raise ValueError(f"`{number}` is not a {NAME} ordering code")
    no, unit_set = found[1], bool(found[2])
    if unit_set and typ != "C-BRW":
        raise ValueError(f"{number}: only C-BRW is sold as a -SET (2019 US catalog p.809)")
    kind = TYPES[typ]
    series = kind["series"]
    table = TABLES[series]
    suffix = "-SET" if unit_set else ""
    if no not in table:
        bare = no.lstrip("0")
        for other in (bare, bare + "S", bare.removesuffix("S")):
            if other in numbers(typ):
                raise ValueError(f"{number}: did you mean {typ}{other}{suffix}?")
        page = {"brw": 808, "cbur": 809, "bur": 802, "btr": 802}[series]
        raise ValueError(f"{number}: No. {no} is not listed for {typ}; listed: {', '.join(table)} (2019 US catalog p.{page})")
    if typ == "C-BRW" and no in LEFT_OUT:
        raise ValueError(f"{number}: not made here: {LEFT_OUT[no]}")
    fixed = fixed_row(no) if series == "brw" else None
    support = None
    if unit_set:
        support = support_row("cbur", SETS[no])
    elif series != "brw":
        support = support_row(series, no)
    key = {"bur": "BUR", "btr": "BTR"}.get(series, typ) + no + suffix
    return Unit(code=typ + no + suffix, part_type=typ, key=key, fixed=fixed, support=support, material=kind["material"],
                surface=kind["surface"], page=table[no]["page"], source=table[no]["source"])


def offset(part):
    """Where the support unit of a SET stands beside the fixed unit, along Y; appearance."""
    return (part.fixed.B + part.support.B) / 2 + GAP if part.fixed and part.support else 0


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["C-BRW10", "C-BRW10-SET", "BTR20"]:
        print(parse(c))
