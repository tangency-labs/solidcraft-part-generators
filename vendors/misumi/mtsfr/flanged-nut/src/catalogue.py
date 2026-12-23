"""MISUMI lead screw nuts with a flatted or square flange: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.834 and 835 "Nuts for Lead Screws -
Flanged". Code: <type><d>, for example MTSGR16. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI flanged lead screw nuts"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
NOT_MODELED = _load("not_modeled.csv")
SIZES = {table: _load(f"{table}.csv") for table in ("two_hole", "four_hole", "square")}
ROUND = _load("round.csv")               # MTSFR and MTSFL: the table has no column D
ROUND_NEAR = _load("round_near.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
ACROSS = {"two_hole": "D", "four_hole": "W", "square": "W1"}     # the letter across the flats or the sides of the flange

# SolidCraft takes one separator between the type and d, and ignores case.
CODE = re.compile(rf"^({'|'.join([*TYPES, *NOT_MODELED])})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9]{{1,3}})$", re.I | re.A)


@dataclass
class Nut:
    code: str
    part_type: str
    size: str
    shape: str             # two_hole, four_hole (two flats each), square
    hand: str
    d: float               # screw size (major diameter)
    pitch: float
    pilot_d: float         # D h8
    length: float          # L1, flange included
    flange_d: float        # D1
    flange_t: float        # T
    pcd: float
    k: float               # hole diameter
    across: float          # between the two flats (D or W) or between opposite sides of the square (W1)
    material: str
    mass: float
    page: str
    source: str
    chamfer: float
    fillet: float

    @property
    def bore_d(self):
        """The threaded hole as it is modeled, d minus the pitch: not printed, approximate."""
        return self.d - self.pitch

    @property
    def hole_angles(self):
        """Degrees in the YZ plane from +Y toward +Z (up in the front view)."""
        a = DRAWING["hole_angle"]
        return {"two_hole": [90, 270], "four_hole": [90 - a, 90 + a, 270 - a, 270 + a], "square": [0, 90, 180, 270]}[self.shape]

    @property
    def side_angles(self):
        """The directions in which the flats or the sides of the square face."""
        return [45, 135, 225, 315] if self.shape == "square" else [0, 180]

    @property
    def configuration(self):
        return TYPES[self.part_type]["prefix"] + self.size

    @property
    def thread_size(self):
        return f"d {self.d:g}, pitch {self.pitch:g}, {self.hand}-hand"


def listed(part_type):
    """The sizes the page offers for a type."""
    kind = TYPES.get(part_type) or NOT_MODELED[part_type]
    return [k for k in SIZES.get(kind.get("table"), ROUND) if int(k) >= kind["min_d"]]


def not_listed(code, size, page, sizes):
    return f"{code}: d {size} is not listed {page}; listed: {', '.join(sizes)}"


def no_pilot(code, typ, size, page):
    """The round flange: its table prints no pilot diameter, so no size of it is made."""
    if size not in listed(typ):
        if size in ROUND:
            return f"{code} is not listed: d {size} comes with right-hand thread only {page}"
        return not_listed(code, size, page, listed(typ))
    text = f"{code} is not modeled: the round flange table prints no pilot diameter D {page}"
    if near := ROUND_NEAR.get(code):
        text += f"; did you mean {near['near']}, its RoHS compliant version (p.{near['page']})?"
    return text


def problem(typ, size):
    """Why the part is not made, or "" when it is. generator.rhai gives the same words."""
    code = typ + size
    page = f"(2019 US catalog p.{(TYPES.get(typ) or NOT_MODELED[typ])['page']})"
    if typ in NOT_MODELED:
        if NOT_MODELED[typ]["reason"] == "no_pilot":
            return no_pilot(code, typ, size, page)
        near = NOT_MODELED[typ]["near"]
        if size not in listed(near):
            return not_listed(code, size, page, listed(near))
        return f"{code} is not listed: {near} comes with right-hand thread only {page}; did you mean {near}{size}?"
    if size in listed(typ):
        return ""
    if size in SIZES[TYPES[typ]["table"]]:
        return f"{code} is not listed: d {size} comes with right-hand thread only {page}; did you mean {typ[:-1]}R{size}?"
    return not_listed(code, size, page, listed(typ))


def parse(code: str, **opts) -> Nut:
    if opts:
        raise ValueError("MISUMI lead screw nuts have no order options")
    text = code.strip()
    if not (m := CODE.match(text)):
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, size = m[1].upper(), m[2].upper()
    if not size.isdigit():
        raise ValueError(f"`{typ}{size}` is not a {NAME} ordering code")
    if message := problem(typ, size):
        raise ValueError(message)
    kind = TYPES[typ]
    row = SIZES[kind["table"]][size]
    return Nut(code=typ + size, part_type=typ, size=size, shape=kind["shape"], hand=kind["hand"], d=float(size), pitch=row["P"],
               pilot_d=row["D"], length=row["L1"], flange_d=row["D1"], flange_t=row["T"], pcd=row["PCD"], k=row["K"],
               across=row[ACROSS[kind["shape"]]], material=kind["material"], mass=row["mass"], page=str(row["page"]), source=row["source"],
               chamfer=DRAWING["chamfer"], fillet=DRAWING["fillet"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["MTSNR20", "MTSGR16", "MTSCR32"]:
        print(parse(c))
