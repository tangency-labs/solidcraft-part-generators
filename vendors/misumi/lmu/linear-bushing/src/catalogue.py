"""MISUMI LMU and LMUW standard linear bushings: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml):
  - S1: MISUMI FA catalog 2019 US, p.375 (the right page of the 374-375 PDF), "Linear Bushings (Straight) Standard Type":
    the Single table (LMU) and the Double table (LMUW).
Printed here: the shaft diameter dr (the bore of the bushing), the outside diameter D and the length L. Not modeled: the
retaining ring groove position B, width W and diameter D1, the balls, the retainer and the seals. Public catalog pages only;
no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
BUSHINGS = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "bushings.csv")}
TYPES = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "types.csv")}
CODE = re.compile(r"^(LMUW|LMU)(\d{1,2})$", re.I)


@dataclass
class Bushing:
    code: str
    part_type: str
    dr: int
    key: str
    D: float
    L: float
    page: str
    source: str
    material: str


def parse(code: str, **opts) -> Bushing:
    if opts:
        raise ValueError("MISUMI linear bushings have no order options")
    m = CODE.match(code.strip())
    if not m:
        raise ValueError(f"MISUMI linear bushing: invalid code {code!r}; expected e.g. LMU8 or LMUW8")
    typ, size = m[1].upper(), m[2]
    kind = TYPES[typ]
    row = BUSHINGS.get(typ + size)
    if row is None:
        raise ValueError(f"{typ}{size}: {size} mm is not a listed {typ} shaft diameter (2019 US catalog p.{kind['page']}); "
                         f"listed: {kind['listed']}")
    return Bushing(code=f"{typ}{int(size)}", part_type=typ, dr=int(size), key=row["key"], D=row["D"], L=row["L"],
                   page=str(kind["page"]), source=kind["source"], material=kind["material"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["LMU8", "LMUW8"]:
        print(parse(c))
