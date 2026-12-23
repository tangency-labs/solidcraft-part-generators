"""MISUMI magnets with holders: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.2480-2481, "Magnets with
Holders". Code: <type><D>, for example HXUMN16 or HXMN-S20. Public pages only; no MISUMI CAD. parametric/*/generator.rhai refuses the
same codes with the same words.

Posture: the axis is Z, the back face (mounting side) at z = 0 and the magnet face at z = L. The HXE tapped hole is off the axis
along +X.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
TABLES = {name: {r["key"]: r for r in read_csv(DATA / (name + ".csv"))} for name in {r["table"] for r in TYPES.values()}}
DRAWING = {r["key"]: r for r in read_csv(DATA / "drawing.csv")}
# Tap drill diameters: appearance, approximate. The page prints none; the spec check never passes or fails them.
DRILL = {"M2": 1.6, "M3": 2.5, "M4": 3.3, "M5": 4.2, "M6": 5.0}
SAMARIUM = ("HXU", "HXUM", "HXUS", "HX", "HXM")
ALIAS = "HXMNS"                   # HXMN-S written without its hyphen: refused, with the code it stands for
NAMES = sorted([*TYPES, ALIAS], key=len, reverse=True)
# The host takes one separator between the type and the size (a space, -, _, / or a point), so the checker takes it too.
CODE = re.compile("(" + "|".join(NAMES) + r")(?:[ _/.\-](?![ _/.\-]|$))?([0-9]{0,4})", re.A)


@dataclass
class Holder:
    code: str
    part_type: str
    design: str
    key: str                  # the size configuration, D
    D: float
    L: float
    d1: float                 # magnet diameter
    d2: float                 # counterbore (or pocket) diameter
    B: float
    H: float                  # counterbore depth from the front face; 0 where the page prints none
    W: float                  # HXG front pole piece; else 0
    S: float                  # HXE offset of the tapped hole; else 0
    thread: str               # M2 to M6, or "" (no tapped hole)
    recess: float             # magnet face behind the front face, or the HXK cover thickness, as modeled
    recess_min: float
    recess_max: float
    back_c: float
    front_c: float
    material: str
    magnet: str
    page: str
    source: str

    @property
    def seat(self):
        """Depth of the magnet's floor from the front face."""
        if self.design == "pole-magnet":
            return self.H
        return self.B + self.recess if self.design == "cup-magnet" else self.B

    @property
    def step(self):
        """Depth of the d2 bore from the front face."""
        return self.H or self.seat

    @property
    def drill(self):
        return DRILL.get(self.thread, 0.0)


def parse(code: str, **opts) -> Holder:
    if opts:
        raise ValueError("MISUMI magnets with holders have no order options")
    text = code.strip().upper()
    found = CODE.fullmatch(text)
    if not found or not found[2]:
        raise ValueError(f"`{text}` is not a MISUMI magnet with holder ordering code, <type><D>")
    typ, rest = found.groups()
    size = rest.lstrip("0") or "0"
    if typ == ALIAS:
        message = f"{typ}{rest}: the catalog writes this type HXMN-S"
        if size in TYPES["HXMN-S"]["sizes"].split("|"):
            message += f"; did you mean HXMN-S{size}?"
        raise ValueError(message)
    kind = TYPES[typ]
    sizes = kind["sizes"].split("|")
    if size not in sizes:
        message = f"{typ}{rest}: {typ} is offered with D {', '.join(sizes)} (2019 US catalog p.{kind['page']})"
        if typ in SAMARIUM and size in ("4", "5"):
            message += ": the page prints a dash for the samarium-cobalt magnet at D 4 and 5"
        raise ValueError(message)
    if size != rest:
        raise ValueError(f"{typ}{rest}: the catalog writes this size {size}; did you mean {typ}{size}?")
    row, drawn = TABLES[kind["table"]][size], DRAWING[kind["design"]]
    number = lambda name: float(row.get(name) or 0)
    return Holder(code=typ + size, part_type=typ, design=kind["design"], key=size, D=float(size), L=number("L"), d1=number("d1"),
                  d2=number("d2"), B=number("B"), H=number("H"), W=number("W"), S=number("S"), thread=row.get("M") or "",
                  recess=float(drawn["recess_modeled"]), recess_min=float(drawn["recess_min"]), recess_max=float(drawn["recess_max"]),
                  back_c=float(drawn["back_c"]), front_c=float(drawn["front_c"]), material=kind["material"], magnet=kind["magnet"],
                  page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HXF10", "HXGS13"]:
        print(parse(c))
