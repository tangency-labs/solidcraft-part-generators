"""MISUMI brass lead screw nuts: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.836 and 837 "Nuts for Lead
Screws". Code: <type><d>, for example MTSQR32. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI brass lead screw nuts"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
NOT_MODELED = _load("not_modeled.csv")
SIZES = {table: _load(f"{table}.csv") for table in ("compact", "slotted", "flanged", "fine")}
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}

# SolidCraft takes one separator between the type and d, and ignores case.
CODE = re.compile(rf"^({'|'.join(sorted([*TYPES, *NOT_MODELED], key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9]{{1,3}})$", re.I | re.A)


@dataclass
class Nut:
    code: str
    part_type: str
    size: str
    shape: str             # round (4 holes), two_hole (flats), slotted
    hand: str
    d: float               # screw size (major diameter)
    pitch: float
    pilot_d: float         # D h8
    length: float          # L1, flange included
    flange_d: float        # D1
    flange_t: float        # T
    pcd: float
    k: float               # hole diameter, or slot width
    material: str
    mass: float
    page: str
    source: str
    chamfer: float
    fillet: float

    @property
    def bore_d(self):
        """The drawn minor diameter of the screw thread: not printed, approximate."""
        return self.d - self.pitch

    @property
    def hole_angles(self):
        """Degrees in the YZ plane from +Y toward +Z."""
        return {"round": [0, 90, 180, 270], "two_hole": [90, 270], "slotted": []}[self.shape]

    @property
    def slot_angles(self):
        return [(DRAWING["slot_first"] + DRAWING["slot_step"] * i) % 360 for i in range(3)] if self.shape == "slotted" else []

    @property
    def configuration(self):
        return TYPES[self.part_type]["prefix"] + self.size

    @property
    def thread_size(self):
        return f"d {self.d:g}, pitch {self.pitch:g}, {self.hand}-hand"


def listed(part_type):
    """The sizes the page offers for a type."""
    kind = TYPES[part_type]
    return [k for k in SIZES[kind["table"]] if int(k) >= kind["min_d"]]


def problem(typ, size):
    """Why the part is not made, or "" when it is. generator.rhai gives the same words."""
    code = typ + size
    if typ in NOT_MODELED:
        entry = NOT_MODELED[typ]
        page = f"(2019 US catalog p.{entry['page']})"
        near = entry["near"]
        if entry["reason"] == "tapped":
            return f"{code}: MTSER is not modeled: the page labels S, where the flange sits on the pilot, and prints no value {page}"
        if entry["reason"] == "anti_backlash":
            return f"{code}: the anti-backlash nut MTBLR is not modeled: the page sizes neither the joint between its two nuts nor the set screw positions {page}"
        if size not in listed(near):
            return f"{code}: d {size} is not listed {page}; listed: {', '.join(listed(near))}"
        if entry["reason"] == "renamed":
            return f"{code} is not listed {page}; the page lists {near}, its RoHS compliant version: did you mean {near}{size}?"
        return f"{code} is not listed: {near} comes with right-hand thread only {page}; did you mean {near}{size}?"
    page = f"(2019 US catalog p.{TYPES[typ]['page']})"
    if size in listed(typ):
        return ""
    if size in SIZES[TYPES[typ]["table"]]:
        return f"{code}: d 10 and 12 come as MTSPFR only {page}; did you mean MTSPFR{size}?"
    return f"{code}: d {size} is not listed {page}; listed: {', '.join(listed(typ))}"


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
               material=kind["material"], mass=row[kind["mass_column"]], page=str(row["page"]), source=row["source"],
               chamfer=DRAWING["chamfer"], fillet=DRAWING["fillet"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["MTSPFR20", "MTSQR32"]:
        print(parse(c))
