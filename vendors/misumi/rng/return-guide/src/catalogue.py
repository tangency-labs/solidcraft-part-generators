"""MISUMI return guides (RNG): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1522. Public catalog pages only;
no MISUMI CAD. Codes: RNG<No.>, such as RNG3.

Letters. A width; B width and D depth of the groove; R outer radius and r radius of the groove bottom, both about a center that lies G behind the
flat back and G below the flat bottom; C distance of the two threads M, E from the top edge of the back down to them, F their depth.
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI return guide"
PAGE = "(2019 US catalog p.1522)"
TYPES = ("RNG",)
SIZES = {r["key"]: r for r in read_csv(DATA / "sizes.csv")}
TAP = {r["key"]: float(r["pilot"]) for r in read_csv(DATA / "tap.csv")}

CODE = re.compile(r"(RNG)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{0,39})", re.I | re.A)
REST = re.compile(r"([1-9][0-9]{0,3})(-SET)?")


@dataclass
class Guide:
    code: str
    type: str
    no: str
    A: float
    B: float
    C: float
    D: float
    E: float
    M: str
    r: float
    R: float
    F: float
    G: float
    height: float              # top edge of the back above the bottom, and the depth of the guide along the bottom
    pilot: float               # tap drill, not printed
    source: str
    page: str


def parse(code: str, **opts) -> Guide:
    if opts:
        raise ValueError("MISUMI return guides have no order options")
    text = code.strip().upper()
    if not (m := CODE.fullmatch(text)):
        raise ValueError(f"`{text}` is not a {FAMILY} ordering code")
    typ, number = m[1], m[1] + m[2]
    if not (rest := REST.fullmatch(m[2])):
        raise ValueError(f"`{number}` is not a {FAMILY} ordering code; write RNG<No.>, such as RNG3")
    no = rest[1]
    if no not in SIZES:
        raise ValueError(f"{number}: No. {no} is not listed; listed: {', '.join(SIZES)} {PAGE}")
    if rest[2]:
        raise ValueError(f"{number}: the bracket set is not modeled; the guide alone is RNG{no} {PAGE}")
    row = SIZES[no]
    size = {k: float(row[k]) for k in ("A", "B", "C", "D", "E", "r", "R", "F", "G")}
    return Guide(code=number, type=typ, no=no, **size, M=f"M{row['M']}", height=math.sqrt(size["R"] ** 2 - size["G"] ** 2) - size["G"],
                 pilot=TAP[row["M"]], source=row["source"], page=row["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["RNG3"]:
        print(parse(c))
