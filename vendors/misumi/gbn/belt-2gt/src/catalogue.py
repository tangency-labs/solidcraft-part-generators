"""MISUMI GBN 2GT (GT2) endless timing belts: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml):
  - S1: MISUMI FA catalog 2019 US, p.1430, "High Torque Timing Belts, 2GT, 3GT Type" (the 2GT table, pitch 2 mm)
Printed here: pitch (2 mm), the belt's total thickness H (1.38 mm), the tooth height h, the circumferential length (66 to
994 mm, the belt number is the same number), the number of teeth and the three nominal widths 4, 6 and 9 mm.
Not printed as a shape, so appearance only (data/appearance.csv, never checked): the teeth themselves and the loop. The belt
is modeled as a straight solid strip of the printed length. Public catalog pages only; no MISUMI CAD.
The part number is the three printed fields of the catalog's example: GBN, belt number with type, width code.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
BELTS = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "belts.csv")}
WIDTHS = {r["code"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "widths.csv")}
CODE = re.compile(r"^GBN([1-9]\d*)-2GT-(\d+)$", re.I)


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Belt:
    code: str
    length: int
    teeth: int
    width_code: str
    width: float
    pitch: float
    H: float
    h: float
    page: str
    source: str


def parse(code: str, **opts) -> Belt:
    if opts:
        raise ValueError("MISUMI GBN belts have no order options")
    return hyphen.parse(code, read_code, NotPrinted)


def read_code(code: str) -> Belt:
    m = CODE.match(code.strip())
    if not m:
        raise NotPrinted(f"MISUMI GBN 2GT belt: invalid code {code!r}; expected e.g. GBN188-2GT-60 "
                         "(circumferential length in mm, 2GT, width code 40, 60 or 90)")
    length, wc = int(m[1]), m[2]
    belt = BELTS["2GT"]
    widths = {k: v for k, v in WIDTHS.items()}
    if wc not in widths:
        raise ValueError(f"GBN{length}-2GT-{wc}: width code {wc} is not printed; listed: "
                         + ", ".join(f"{k} ({int(v['width_mm'])} mm)" for k, v in widths.items()) + f" (2019 US catalog p.{belt['page']})")
    listed = str(belt["lengths"]).split("|")
    if str(length) not in listed:
        raise ValueError(f"GBN{length}-2GT-{wc}: {length} mm is not a listed 2GT belt length (2019 US catalog p.{belt['page']}); "
                         f"listed: {', '.join(listed)}")
    return Belt(code=f"GBN{length}-2GT-{wc}", length=length, teeth=length // 2, width_code=wc, width=widths[wc]["width_mm"],
                pitch=belt["pitch"], H=belt["H"], h=belt["h"], page=str(belt["page"]), source=belt["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["GBN188-2GT-60", "GBN200-2GT-90"]:
        print(parse(c))
