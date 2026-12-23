"""MISUMI fine U nuts (FUNT, FUNTC, FUNTS): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1061 "Fine U Nuts" (types,
drawing, tolerances and the size table). Code: <type><M>, for example FUNT10. Public catalog page only; no MISUMI CAD.

The table's d is the diameter across the slot bottoms (d + 2 x T = D in every row); the drawing prints the letter d on D as well.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI FUNT, FUNTC and FUNTS fine U nuts"
PAGE = "(2019 US catalog p.1061)"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}

# SolidCraft takes one separator between the type and M, and ignores case.
CODE = re.compile(r"(FUNTC|FUNTS|FUNT)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{0,39})", re.I | re.A)


@dataclass
class Nut:
    code: str
    part_type: str
    size: str
    m: float
    outer: float           # D
    face: float            # D1
    slot_d: float          # d, across the slot bottoms
    slot_t: float          # T
    slot_w: float          # S
    height: float          # H
    height_tol: float
    body: float            # h
    thread: str
    material: str
    page: str
    source: str


def near(typ, rest):
    """The code a slightly different spelling stands for (FUNT-C-10, FUNTM10, FUNT08, FUNT10X0.75), or "". generator.rhai has the same rules."""
    if typ == "FUNT" and rest[:2] in ("C-", "S-"):
        typ, rest = typ + rest[0], rest[2:]
    rest = rest.removeprefix("M").lstrip("0")
    size, cross, pitch = rest.partition("X")
    if size not in SIZES:
        return ""
    printed = SIZES[size]["pitch"]
    if cross and pitch not in (printed, printed.removesuffix(".0")):
        return ""
    return typ + size


def parse(code: str, **opts) -> Nut:
    if opts:
        raise ValueError("MISUMI fine U nuts have no order options")
    text = code.strip()
    m = CODE.fullmatch(text)
    if not m:
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    if rest not in SIZES:
        if meant := near(typ, rest):
            raise ValueError(f"{typ}{rest}: did you mean {meant}?")
        if re.fullmatch(r"[1-9][0-9]*", rest):
            raise ValueError(f"{typ}{rest}: M{rest} is not listed {PAGE}; listed: {', '.join(SIZES)}")
        raise ValueError(f"`{typ}{rest}` is not a {NAME} ordering code")
    row = SIZES[rest]
    value = lambda key: float(row[key])
    return Nut(code=typ + rest, part_type=typ, size=rest, m=value("M"), outer=value("D"), face=value("D1"), slot_d=value("d"),
               slot_t=value("T"), slot_w=value("S"), height=value("H"), height_tol=value("H_tol"), body=value("h"),
               thread="M" + row["thread"], material=TYPES[typ]["material"], page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["FUNT10", "FUNTS50"]:
        print(parse(c))
