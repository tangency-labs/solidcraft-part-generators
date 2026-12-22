"""MISUMI GPA 2GT (2 mm pitch, GT2 tooth) high torque timing pulleys: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml):
  - S1: MISUMI FA catalog 2019 US, p.1340 "High Torque Timing Pulleys, 2GT Type" (GPA)
Printed and modeled: number of teeth, pitch diameter P.D., outside diameter O.D., flange shoulder diameter E, flange diameter F, the nominal belt
width (the table's A, and W = A + 2 x 1.65), the flange thickness t1.0 and the shaft bore d for the A shape with the H (round hole)
specification. Not printed as a dimensioned shape, so appearance only (data/appearance.csv, never checked): the tooth profile (a plain
cylinder at O.D.) and the slanted flange rim. The B shape (with a hub), the tapped, keyed, stepped and counterbored bores, the inch
bores and the alterations are outside this generator. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
PULLEYS = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "pulleys.csv")}
WIDTHS = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "widths.csv")}
CODE = re.compile(r"^GPA(\d+)GT2(\d+)-([A-Z])-H([1-9]\d*)$", re.I)
PAGE = "1340"


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Pulley:
    code: str
    teeth: int
    width: str
    shape: str
    bore: int
    key: str
    belt_mm: float
    pd: float
    od: float
    body_e: float
    flange_f: float
    belt_a: float
    width_w: float
    flange_t: float
    edge_gap: float
    page: str
    source: str


def bores_of(teeth) -> list[str]:
    return str(PULLEYS["T%s" % teeth]["bores_a_h"]).split("|")


def teeth_text() -> str:
    return ", ".join(str(r["teeth"]) for r in PULLEYS.values())


def parse(code: str, **opts) -> Pulley:
    if opts:
        raise ValueError("MISUMI GPA pulleys have no order options")
    return hyphen.parse(code, read_code, NotPrinted)


def read_code(code: str) -> Pulley:
    m = CODE.match(code.strip())
    if not m:
        raise NotPrinted(f"MISUMI GPA pulley: invalid code {code!r}; expected e.g. GPA20GT2060-A-H5")
    teeth, width, shape, bore = m[1], m[2], m[3].upper(), str(int(m[4]))
    name = f"GPA{teeth}GT2{width}-{shape}-H{bore}"
    wkey = "GT2" + width
    if wkey not in WIDTHS:
        raise ValueError(f"{name}: GT2{width} is not an offered belt width (2019 US catalog p.{PAGE}); offered: GT2040, GT2060, GT2090")
    row = PULLEYS.get("T" + teeth)
    if row is None:
        raise ValueError(f"{name}: {teeth} teeth is not offered (2019 US catalog p.{PAGE}); offered: {teeth_text()}")
    if shape != "A":
        raise ValueError(f"{name}: shape {shape} is not modeled here; only the A shape (flanged, no hub) is offered (2019 US catalog p.{PAGE})")
    if bore not in bores_of(teeth):
        raise ValueError(f"{name}: bore {bore} mm is not offered for {teeth} teeth (A shape, H round hole, whole millimeters, "
                         f"2019 US catalog p.{PAGE}); offered: {', '.join(bores_of(teeth))}")
    w = WIDTHS[wkey]
    return Pulley(code=f"GPA{teeth}GT2{width}-A-H{bore}", teeth=int(teeth), width=width, shape="A", bore=int(bore),
                  key="T%sGT2%s" % (teeth, width), belt_mm=w["belt_mm"], pd=row["pd"], od=row["od"], body_e=row["body_e"],
                  flange_f=row["flange_f"], belt_a=w["part_a"], width_w=w["part_w"], flange_t=w["flange_t"],
                  edge_gap=w["edge_gap"], page=PAGE, source=row["source"])


def all_codes() -> list[str]:
    return [f"GPA{t['teeth']}GT2{w[3:]}-A-H{b}" for t in PULLEYS.values() for w in WIDTHS for b in bores_of(t["teeth"])]


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["GPA20GT2060-A-H5", "GPA20GT2090-A-H5"]:
        print(parse(c))
