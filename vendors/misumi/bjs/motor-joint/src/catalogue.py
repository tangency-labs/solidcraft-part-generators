"""MISUMI motor joint units for AC servo motors (BJS, BJSM): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.811. Public catalog page only;
no MISUMI CAD. The screw axis is X, x = 0 is the frame face that carries the support unit and x = B1 the motor face; z = 0 is the axis
and the underside of the frame is at z = -E.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI motor joint units"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


SIZES = _load("sizes.csv")
TYPES = _load("types.csv")
OFFERED = {k: r["sizes"].split("|") for k, r in _load("offered.csv").items()}
TAP = _load("tap.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}
# A printed row that cannot be made.
LEFT_OUT = {"15B": "p.811 prints the width W1 70 for No. 15B, equal to its pilot bore D1 70, which leaves the motor wall no sides "
                   "(every other No. has W1 = K, here 82); ask MISUMI for W1"}
NUMBERS = ("d", "B1", "B2", "D1", "D2", "D3", "E", "F", "H1", "H2", "J", "K", "L", "N", "Q", "S", "T1", "T2", "W1", "W2", "X1",
           "X2", "Y1", "Y2", "PCD", "d1")
SHAPE = re.compile(r"[0-9]{1,2}[A-C]")


@dataclass
class Unit:
    code: str
    part_type: str
    size_no: str
    d: float
    B1: float
    B2: float
    D1: float
    D2: float
    D3: float
    E: float
    F: float
    H1: float
    H2: float
    J: float
    K: float
    L: float
    N: float
    Q: float
    S: float
    T1: float
    T2: float
    W1: float
    W2: float
    X1: float
    X2: float
    Y1: float
    Y2: float
    PCD: float
    d1: float
    M2: str
    depth: float          # of the M2 threads from the motor face; N where the page says through
    through: bool
    counterbore: bool     # the 56 x 16 counterbore of No. 20A
    drill: float
    material: str
    surface: str
    unit_surface: str
    source: str = "S1"
    page: str = "811"


def listed(typ):
    """The No. that are made for a type."""
    return [n for n in OFFERED[typ] if n not in LEFT_OUT]


def _near(typ, no):
    """Printed No. of this type that the text may mean: leading zeros, or the letter is missing."""
    bare = no.lstrip("0")
    if bare in listed(typ):
        return [bare]
    return [n for n in listed(typ) if n[:-1] == bare]


def _refuse(typ, number, no):
    if no in LEFT_OUT and no in OFFERED[typ]:
        raise ValueError(f"{number}: not made here: {LEFT_OUT[no]}")
    if typ == "BJSM" and no in OFFERED["BJS"] and no not in OFFERED["BJSM"]:
        raise ValueError(f"{number}: No. {no} is marked * on p.811 and sold as BJS only; the same dimensions: BJS{no}")
    if near := _near(typ, no):
        raise ValueError(f"{number}: did you mean " + " or ".join(typ + n for n in near) + "?")
    raise ValueError(f"{number}: No. {no} is not listed for {typ}; listed: {', '.join(listed(typ))} (2019 US catalog p.811)")


def parse(code: str, **opts) -> Unit:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    typ = next((t for t in ("BJSM", "BJS") if text.startswith(t)), None)
    if typ is None:
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    rest = text[len(typ):]
    if rest[:1] in (" ", "-", "_", "/", "."):       # SolidCraft takes one separator after the type
        rest = rest[1:]
        text = typ + rest
    if rest.startswith("M") and typ == "BJS" and rest[1:] in listed("BJSM"):
        raise ValueError(f"{typ}{rest}: did you mean BJSM{rest[1:]}?")
    if not (SHAPE.fullmatch(rest) or rest.isdigit() and len(rest) <= 2):
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    if rest not in listed(typ):
        _refuse(typ, text, rest)
    return _unit(typ, rest)


def _unit(typ, no):
    row, kind = SIZES[no], TYPES[typ]
    through = row["depth"] == "through"
    numbers = {k: float(row[k]) for k in NUMBERS}
    return Unit(code=typ + no, part_type=typ, size_no=no, M2=row["M2"], depth=numbers["N"] if through else float(row["depth"]),
                through=through, counterbore=no == "20A", drill=float(TAP[row["M2"]]["drill"]), material=kind["material"],
                surface=kind["surface"], unit_surface=kind["unit_surface"], **numbers)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["BJS8A", "BJSM20A"]:
        print(parse(c))
