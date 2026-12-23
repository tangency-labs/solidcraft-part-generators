"""MISUMI HBLCR5 three-way corner bracket: ordering-code reader and catalog values.

Source S1: MISUMI FA catalog 2019 US, printed p.2703 (the right half of 2019_US_2702.pdf). Every number is in data/*.csv.
"""
from dataclasses import dataclass
from pathlib import Path
import re

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
PRODUCT = {k: num(v) for k, v in read_csv(DATA / "product.csv")[0].items()}
DRAWING = {k: num(v) for k, v in read_csv(DATA / "drawing.csv")[0].items()}
SCALED = {r["name"]: num(r["value"]) for r in read_csv(DATA / "scaled.csv")}
CODE = re.compile(r"^HBLCR5-([BS])$", re.I)


@dataclass(frozen=True)
class Bracket:
    code: str
    cap_color: str
    width_x: float
    depth_y: float
    height_z: float
    access_hole_d: float
    access_hole_qty: int
    screw_hole_d: float
    screw_hole_qty: int
    source: str
    page: str


def parse(code, **opts):
    if opts:
        raise ValueError("MISUMI HBLCR5 has no order options")
    match = CODE.match(code.strip())
    if not match:
        raise ValueError(f"MISUMI HBLCR5: invalid code {code!r}; expected HBLCR5-B (black cap) or HBLCR5-S (gray cap)")
    key = "HBLCR5-" + match[1].upper()
    row = TYPES[key]
    return Bracket(code=key, cap_color=row["cap_color"], width_x=DRAWING["width_x"], depth_y=DRAWING["depth_y"],
                   height_z=DRAWING["height_z"], access_hole_d=DRAWING["access_hole_d"],
                   access_hole_qty=int(DRAWING["access_hole_qty"]), screw_hole_d=DRAWING["screw_hole_d"],
                   screw_hole_qty=int(DRAWING["screw_hole_qty"]), source=row["source"], page=row["page"])
