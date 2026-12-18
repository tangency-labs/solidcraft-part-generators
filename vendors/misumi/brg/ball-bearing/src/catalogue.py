"""MISUMI B, BR, FL and MFL double shielded small deep groove ball bearings: ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml):
  - S1: MISUMI FA catalog 2019 US, p.1028, "Deep Groove Ball Bearings, Small, Double Shielded" (B, BR)
  - S2: MISUMI FA catalog 2019 US, p.1032, "Deep Groove Ball Bearings, Small, Double Shielded with Flange" (FL, MFL)
Printed here: bore d, outside diameter D and width B for every part; the flange diameter D1 and the flange thickness C for the
flanged types. B is the overall width, flange included, as the page's installation drawing shows it. Not printed, so appearance
only (data/appearance.csv, never checked): the balls, the cage, the shield sheets and the recess drawn on each face.
Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
BEARINGS = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "bearings.csv")}
TYPES = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "types.csv")}
CODE = re.compile(r"^(MFL|FL|BR|B)(\d{2,3}A|\d{2,4})ZZ$", re.I)


@dataclass
class Bearing:
    code: str
    part_type: str
    series: str
    key: str
    d: float
    D: float
    B: float
    D1: float | None
    C: float | None
    flanged: bool
    page: str
    source: str
    material: str
    closure: str


def parse(code: str, **opts) -> Bearing:
    if opts:
        raise ValueError("MISUMI ball bearings have no order options")
    m = CODE.match(code.strip())
    if not m:
        raise ValueError(f"MISUMI ball bearing: invalid code {code!r}; expected e.g. B625ZZ, B682AZZ, BR148ZZ, FL695ZZ or MFL104ZZ")
    typ, series = m[1].upper(), m[2].upper()
    kind = TYPES[typ]
    row = BEARINGS.get(typ + series)
    if row is None:
        raise ValueError(f"{typ}{series}ZZ: {series} is not a listed {typ} series (2019 US catalog p.{kind['page']}); "
                         f"listed: {kind['listed']}")
    flanged = typ in ("FL", "MFL")
    return Bearing(code=f"{typ}{series}ZZ", part_type=typ, series=series, key=row["key"], d=row["d"], D=row["D"], B=row["B"],
                   D1=row["D1"] if flanged else None, C=row["C"] if flanged else None, flanged=flanged,
                   page=str(kind["page"]), source=kind["source"], material=kind["material"], closure=kind["closure"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["B625ZZ", "BR148ZZ", "FL695ZZ", "MFL104ZZ"]:
        print(parse(c))
