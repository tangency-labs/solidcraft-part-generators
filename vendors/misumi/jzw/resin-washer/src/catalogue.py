"""MISUMI oil-free resin washers (JZW): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.465, "Oil-Free Resin Washers".
Code: JZW<No.>. Public catalog page only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI JZW oil-free resin washer"
PAGE = "(2019 US catalog p.465)"
MATERIAL = "polyacetal resin with lubricant and special filler"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


SIZES = _load("sizes.csv")
LIMITS = {letter: row["plus_minus"] for letter, row in _load("drawing.csv").items()}

# SolidCraft takes one separator between the type and the number, and ignores case.
CODE = re.compile(r"^JZW(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{0,19})$", re.I)


@dataclass
class Washer:
    code: str
    number: int             # No.: the size in the code. It is not the hole for No. 8, 10 and 12
    thickness: float        # T
    hole: float             # d
    outer: float            # D
    limits: dict            # letter -> half of the printed tolerance band
    material: str
    page: str
    source: str


def problem(size):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    if not re.fullmatch("[0-9]+", size):
        return f"`JZW{size}` is not a {NAME} ordering code"
    if size in SIZES:
        return ""
    return f"JZW{size}: No. {size} is not listed {PAGE}; listed: {', '.join(SIZES)}"


def parse(code: str, **opts) -> Washer:
    if opts:
        raise ValueError("MISUMI JZW washers have no order options")
    text = code.strip()
    if not (m := CODE.match(text)):
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    size = m[1].upper()
    if message := problem(size):
        raise ValueError(message)
    row = SIZES[size]
    return Washer(code=f"JZW{size}", number=row["key"], thickness=row["thickness"], hole=row["hole_d"], outer=row["outer_d"], limits=LIMITS,
                  material=MATERIAL, page=str(row["page"]), source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["JZW10", "JZW23"]:
        print(parse(c))
