"""MISUMI square support units, standard: C-BSW (fixed side), C-BSW...-SET (both sides) and C-BUN (support side): parser and dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.804-805. Public catalog pages only;
no MISUMI CAD.
Code: <type><No.>, and -SET after a C-BSW number for both sides, for example C-BSW15, C-BSW15-SET, C-BUN10.

Letters, as the drawings show them. The shaft is the X axis, x = 0 is the housing face of the fixed unit on the ball screw side and the nut is
toward +X. L is the housing. L3 runs from the screw-side face to the bearing pair, L2 from the bearing pair to the end of the nut. h is the
bore axis above the mounting face (the bottom), H the height, H1 the height of the wide part, B its width with the axis at B/2, B1 the width of
the raised middle. The two holes d1 are P apart at L/2; No. 6 to 8 have a counterbore d2, ell deep from the top of the wide part. T is the
width across the flats of the clamping nut and M its thread. V is the bore of the support unit, d of either unit the bore of its bearing.

L1 is drawn from the nut-side face to the end of the nut. No. 6 to 8 agree with that: L + L1 = L3 + L2. No. 10 to 20 do not (24 + 6 against
6 + 29.5), so the nut follows L3 + L2 there, and L1 is taken as the cover outside the housing, which is where p.797 (S2) draws L1 for the same
numbers. The check never counts that as a pass.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI C-BSW and C-BUN square support units"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
TABLES = {"fixed": _load("fixed.csv"), "support": _load("support.csv")}
SETS = {k: r["support"] for k, r in _load("sets.csv").items()}
SCALED = _load("scaled.csv")
SCALED_SUPPORT = _load("scaled-support.csv")
SET_GAP = float(_load("chosen.csv")["set_gap"]["value"])      # free length between the two units of a SET


def level_with(no):
    """The C-BUN numbers whose bore axis is as high as that of C-BSW<no>, on a base of the same width."""
    row = TABLES["fixed"][no]
    return [k for k, r in TABLES["support"].items() if (r["h"], r["B"]) == (row["h"], row["B"])]


def uneven(no):
    """The SET table pairs this No. with a support unit whose bore axis is at another height."""
    return TABLES["support"][SETS[no]]["h"] != TABLES["fixed"][no]["h"]


def thread(text):
    """'M8 x 1.0' -> 'M8x1'."""
    size, _, pitch = text.partition(" x ")
    return size + "x" + f"{float(pitch):g}"


@dataclass
class Fixed:
    no: str
    d: float
    L: float
    L1: float
    L2: float
    L3: float
    B: float
    H: float
    h: float
    B1: float
    H1: float
    P: float
    d1: float
    d2: float            # counterbore; 0 without
    ell: float           # its depth
    M: str
    T: float
    seal: float

    @property
    def flush(self):
        """The cover sits inside the housing: the d=6 to 8 drawing."""
        return self.d < 10


@dataclass
class Support:
    no: str
    d: float
    L: float
    B: float
    H: float
    h: float
    B1: float
    H1: float
    P: float
    V: float
    d1: float
    d2: float
    ell: float
    bearing: str
    ring: str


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
    return cls(no=row["key"], **{k: float(row[k] or 0) for k in cls.__dataclass_fields__ if k != "no" and k not in text}, **text)


def fixed_row(no):
    row = TABLES["fixed"][no]
    return _row(Fixed, row, M=thread(row["M"]))


def support_row(no):
    row = TABLES["support"][no]
    return _row(Support, row, bearing=row["bearing"], ring=row["ring"])


CODE = re.compile(r"(C-BSW|C-BUN|CBSW|CBUN)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{0,39})", re.I | re.A)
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
    if typ in ("CBSW", "CBUN"):
        raise ValueError(f"{number}: did you mean C-{typ[1:]}{rest}?")
    loose = re.fullmatch(r"([0-9]{1,3}S?)[ ._/]?SET", rest)
    if loose:
        raise ValueError(f"{number}: did you mean {typ}{loose[1]}-SET?")
    found = NUMBER.fullmatch(rest)
    if not found:
        raise ValueError(f"`{number}` is not a {NAME} ordering code")
    no, both = found[1], bool(found[2])
    if both and typ != "C-BSW":
        raise ValueError(f"{number}: only C-BSW is sold as a -SET (2019 US catalog p.805)")
    kind = TYPES[typ]
    table = TABLES[kind["series"]]
    suffix = "-SET" if both else ""
    if no not in table:
        bare = no.lstrip("0")
        for other in (bare, bare + "S", bare.removesuffix("S")):
            if other in table and not (both and uneven(other)):
                raise ValueError(f"{number}: did you mean {typ}{other}{suffix}?")
        page = {"fixed": 804, "support": 805}[kind["series"]]
        raise ValueError(f"{number}: No. {no} is not listed for {typ}; listed: {', '.join(table)} (2019 US catalog p.{page})")
    if both and uneven(no):
        unit, high = SETS[no], table[no]["h"]
        near = level_with(no)[0]
        raise ValueError(f"{number}: not made here: the SET table pairs it with C-BUN{unit}, whose bore axis is "
                         f"{TABLES['support'][unit]['h']} mm above the base, not {high} mm (2019 US catalog pp.804-805); "
                         f"C-BSW{no} and C-BUN{near} ({high} mm) can be inserted one by one; ask MISUMI about the SET")
    fixed = fixed_row(no) if typ == "C-BSW" else None
    support = support_row(SETS[no] if both else no) if both or not fixed else None
    return Unit(code=typ + no + suffix, part_type=typ, key=typ + no + suffix, fixed=fixed, support=support, material=kind["material"],
                surface=kind["surface"], page="804-805" if both else table[no]["page"], source=table[no]["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["C-BSW10", "C-BSW15-SET", "C-BUN20"]:
        print(parse(c))
