"""MISUMI square support units, fixed side (BSQ, BSV, BSA, BSWG, BSWD and the plated BSQM, BSVM, BSAM, BSWGN): parser and dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.796-797. Public catalog pages only;
no MISUMI CAD.
Code: <type><No.>, for example BSQM8, BSV10S, BSA12, BSWG10.

Letters, as the drawings show them, from the housing face on the screw side toward the nut. L is the housing. The bearing's near face is
L3 from that face (BSQ calls this L2) and the nut ends L2 past the bearing face (BSQ calls this L1). L1 (not on BSQ) is how far the cover
stands out of the housing on the nut side. h is the bore axis above the mounting face (the bottom), H the height, B the width with the axis
at B/2, B1 the width of the raised middle and H1 the height of the full-width part. P is the mounting hole pitch across, C along the axis.
BSWG has a round dowel hole and a slot in the mounting face, Y apart; seen from the nut end, the round one is on the right. BSWD has a
urethane damper on the screw-side face.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI square support units, fixed side,"
SERIES = ("bsq", "bsv", "bsa", "bswg", "bswd")
TAP = {"M5": 4.2, "M6": 5.0, "M6 x 0.75": 5.25, "M8 x 1.0": 7.0, "M10 x 1.0": 9.0, "M12 x 1.0": 11.0, "M15 x 1.0": 14.0,
       "M20 x 1.0": 19.0, "M25 x 1.5": 23.5}                       # tap drill, nominal less pitch; not printed


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
TABLES = {s: _load(f"{s}.csv") for s in SERIES}
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}


def numbers(typ):
    """The No. the page lists for a type, as printed."""
    return list(TABLES[TYPES[typ]["series"]])


def thread(text):
    """'M8 x 1.0' -> 'M8x1'; a coarse size stays 'M5'."""
    size, _, pitch = text.partition(" x ")
    return size + ("x" + f"{float(pitch):g}" if pitch else "")


@dataclass
class Unit:
    code: str
    part_type: str
    series: str
    no: str
    key: str             # the configuration: series and No.
    d: float
    L: float
    face: float          # housing face (screw side) to the bearing face
    reach: float         # bearing face to the nut end
    boss: float          # cover beyond the housing, nut side; 0 when the cover is inside
    B: float
    H: float
    h: float             # mounting face to the bore axis
    B1: float            # width above the full-width part (B when there is none)
    H1: float            # height of the full-width part (H when there is nothing above it)
    P: float
    C: float             # hole rows along the axis; 0 for one row
    Y: float             # dowel pitch; 0 without dowel holes
    d1: float
    d2: float            # counterbore; 0 without
    ell: float           # counterbore depth, or the depth of the tapped holes (BSQ)
    tapped: str          # thread of the holes tapped in the mounting face (BSQ); '' for through holes
    M: str
    T: float
    seal: float          # oil seal shaft diameter; 0 without a seal
    damper: tuple        # (a, b, c, r, t); () without
    material: str
    surface: str
    page: str
    source: str


CODE = re.compile(r"(BSQM|BSQ|BSVM|BSV|BSAM|BSA|BSWGN|BSWG|BSWD)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{0,39})", re.I | re.A)


def parse(code: str, **opts) -> Unit:
    if opts:
        raise ValueError("MISUMI square support units have no order options")
    text = code.strip()
    m = CODE.fullmatch(text)
    if not m:
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, no = m[1].upper(), m[2].upper()
    number = typ + no
    if not re.fullmatch(r"[0-9]{1,4}S?", no):
        raise ValueError(f"`{number}` is not a {NAME} ordering code")
    kind = TYPES[typ]
    series = kind["series"]
    table = TABLES[series]
    if no not in table:
        bare = no.lstrip("0")
        for other in (bare, bare + "S", bare.removesuffix("S")):
            if other in table:
                raise ValueError(f"{number}: did you mean {typ}{other}?")
        page = 797 if series.startswith("bsw") else 796
        raise ValueError(f"{number}: No. {no} is not listed for {typ}; listed: {', '.join(table)} (2019 US catalog p.{page})")
    row = table[no]
    value = lambda key: float(row[key]) if row.get(key) else 0.0
    bsq = series == "bsq"
    two_rows = DRAWING.get(f"rows_{no}", 0.0) if series in ("bswg", "bswd") else 0.0
    return Unit(
        code=typ + no, part_type=typ, series=series, no=no, key=series.upper() + no, d=value("d"), L=value("L"),
        face=value("L2" if bsq else "L3"), reach=value("L1" if bsq else "L2"), boss=0.0 if bsq else value("L1"),
        B=value("B"), H=value("H"), h=value("h"), B1=value("B1") or value("B"), H1=value("H1") or value("H"),
        P=value("P"), C=value("C") or two_rows, Y=value("Y"), d1=TAP["M" + row["M2"]] if bsq else value("d1"),
        d2=value("d2"), ell=value("ell"), tapped="M" + row["M2"] if bsq else "", M=thread(row["M"]), T=value("T"), seal=value("seal"),
        damper=tuple(value(k) for k in "abcrt") if series == "bswd" else (),
        material=kind["material"], surface=kind["surface"], page=row["page"], source=row["source"])


def holes(part):
    """(x, y) of the mounting holes; x = 0 is the screw-side face of the housing, +y the right side seen from the nut end."""
    xs = [part.L / 2 - part.C / 2, part.L / 2 + part.C / 2] if part.C else [part.L / 2]
    return [(x, s * part.P / 2) for x in xs for s in (1, -1)]


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["BSQ8", "BSWG25"]:
        print(parse(c))
