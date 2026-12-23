"""MISUMI ball screw nut brackets, block type (BNFB, BNFM, BNFR, BNFA): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.810 (the left page of the file).
Code: <type><No.>-<H>, for example BNFB802S-20. The page's part number example prints no H (BNFB802S): the -<H> suffix is our form.
Public catalog pages only; no MISUMI CAD.

Letters, as p.810 draws them: the top face is the mounting face, H runs from it to the bore axis and B to the bottom face. A is the width,
with the bore axis at A/2. D is the bore, open downward through a slot F wide. The end view is the datum face A: the four M1 holes are tapped
in it on the circle P.C.D. at the angle K above and below the horizontal through the bore axis. L is the length along the bore. The four M2
holes are tapped from the mounting face, l1 apart across, the first row l2 from datum face A and the second l3 further.
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI ball screw nut brackets"
PAGE = "(2019 US catalog p.810)"
TAP = {"M3": 2.5, "M4": 3.3, "M5": 4.2, "M6": 5.0, "M8": 6.8, "M10": 8.5}    # tap drill, ISO coarse: nominal less pitch; not printed
H_COLUMNS = ("h_first", "h20", "h23", "h25", "h28", "h30", "h35", "h40", "h45", "h55")


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")


def heights(size):
    """The H the catalog prints for a No."""
    return [int(SIZES[size][c]) for c in H_COLUMNS if SIZES[size][c]]


def modeled(size):
    return bool(SIZES[size]["L"] and SIZES[size]["l3"])


def thread(text):
    """'M4 x 7' -> ('M4', 7.0)."""
    name, depth = text.split(" x ")
    return name, float(depth)


CODE = re.compile(r"(BNF[BMRA])(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{0,39})", re.I | re.A)
REST = re.compile(r"([0-9]{3,4}[CRSX])(?:[ \-_/.]?([0-9]{1,3}))?")
NEAR = re.compile(r"([0-9]{3,4}[CRSX])[ \-_/.]*H?[ \-_/.]*0*([1-9][0-9]*)(?:\.0)?")


@dataclass
class Bracket:
    code: str
    part_type: str
    size: str
    H: int               # mounting face to bore axis
    A: float
    B: float
    length: float        # L
    bore: float          # D
    slot: float          # F
    pcd: float
    angle: float         # K, degrees
    m1: str
    m1_tap: float
    m1_depth: float
    holes1: int
    l1: float
    l2: float
    l3: float
    m2: str
    m2_tap: float
    m2_depth: float
    material: str
    surface: str
    page: str
    source: str


def parse(code: str, **opts) -> Bracket:
    if opts:
        raise ValueError("MISUMI ball screw nut brackets have no order options")
    text = code.strip()
    wrong = f"`{text.upper()}` is not a {NAME} ordering code"
    m = CODE.fullmatch(text)
    if not m:
        raise ValueError(wrong)
    typ, rest = m[1].upper(), m[2].upper()
    number = typ + rest
    wrong = f"`{number}` is not a {NAME} ordering code"
    parts = REST.fullmatch(rest)
    size = parts[1] if parts else ""
    if size and size not in SIZES:
        raise ValueError(f"{number}: size {size} is not listed {PAGE}")
    if size and not modeled(size):
        raise ValueError(f"{number}: size {size} is not modeled, the page prints no L and no l3 for it {PAGE}")
    if parts and parts[2] and not parts[2].startswith("0") and int(parts[2]) in heights(size):
        h = int(parts[2])
    else:
        listed = lambda s: ", ".join(str(v) for v in heights(s))
        if parts and not parts[2]:
            raise ValueError(f"{number}: H is missing; {size} is listed with H {listed(size)}, for example {typ}{size}-{heights(size)[0]} {PAGE}")
        near = NEAR.fullmatch(rest)
        if near and near[1] in SIZES and modeled(near[1]):
            if int(near[2]) in heights(near[1]) and not (parts and parts[2] == near[2]):
                raise ValueError(f"{number}: did you mean {typ}{near[1]}-{near[2]}?")
            raise ValueError(f"{number}: H {near[2]} is not listed for {near[1]}; listed: {listed(near[1])} {PAGE}")
        raise ValueError(wrong)
    row, kind = SIZES[size], TYPES[typ]
    (m1, d1), (m2, d2) = thread(row["M1"]), thread(row["M2"])
    value = lambda key: float(row[key])
    return Bracket(code=f"{typ}{size}-{h}", part_type=typ, size=size, H=h, A=value("A"), B=h + float(row["B"].removeprefix("H+")),
                   length=value("L"), bore=value("D"), slot=value("F"), pcd=value("pcd"), angle=value("K"), m1=m1, m1_tap=TAP[m1],
                   m1_depth=d1, holes1=2 if value("K") == 0 else 4, l1=value("l1"), l2=value("l2"), l3=value("l3"), m2=m2, m2_tap=TAP[m2],
                   m2_depth=d2, material=kind["material"], surface=kind["surface"], page=row["page"], source=row["source"])


def m1_places(part):
    """(y, z) of the M1 holes on datum face A, the bore axis at the origin."""
    y, z = part.pcd / 2 * math.cos(math.radians(part.angle)), part.pcd / 2 * math.sin(math.radians(part.angle))
    zs = [0.0] if part.holes1 == 2 else [z, -z]
    return [(s * y, h) for h in zs for s in (1, -1)]


def m2_places(part):
    """(x, y) of the M2 holes on the mounting face; datum face A is at x = -L/2."""
    return [(-part.length / 2 + x, s * part.l1 / 2) for x in (part.l2, part.l2 + part.l3) for s in (1, -1)]


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["BNFB802S-20", "BNFA1505C-45"]:
        print(parse(c))
