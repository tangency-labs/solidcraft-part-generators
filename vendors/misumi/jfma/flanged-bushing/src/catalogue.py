"""MISUMI flanged oil-free bushings (JFMA round, JFRA compact): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.465, "Flanged Oil-Free Bushings".
Code: <type><d>. Public catalog page only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI JFMA and JFRA flanged oil-free bushings"
PAGE = "(2019 US catalog p.465)"
MATERIAL = "aluminum alloy housing, clear anodized, with a polyacetal resin bushing"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}

# SolidCraft takes one separator between the type and d, and ignores case.
CODE = re.compile(r"^(JFMA|JFRA)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{0,19})$", re.I)


@dataclass
class FlangedBushing:
    code: str
    shape: str              # round or compact
    d: int
    inner_limits: tuple     # d
    pilot: float            # D h7, next to the flange
    pilot_limits: tuple
    relief_limits: tuple    # the sleeve beyond L1
    length: float           # L, overall
    pilot_length: float     # L1, from the back of the flange
    insert_length: float    # S: length of the resin bushing inside; not modeled
    flange: float           # H
    thickness: float        # T
    across: tuple           # the printed overall sizes along Y and Z
    holes: list             # the (y, z) centers of the mounting holes
    hole: float             # d1
    cbore: float            # d2
    cbore_depth: float      # t, from the free face of the flange
    material: str
    page: str
    source: str


def problem(typ, size):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    if not re.fullmatch("[0-9]+", size):
        return f"`{typ}{size}` is not a {NAME} ordering code"
    if size in SIZES:
        return ""
    return f"{typ}{size}: d {size} mm is not listed {PAGE}; listed: {', '.join(SIZES)}"


def centers(shape, row):
    """The hole centers of p.465: four on P.C.D. on the Y and Z axes (JFMA), two A apart along Z or four spaced F by A (JFRA)."""
    if shape == "round":
        half = row["pitch_d"] / 2
        return [(half, 0), (0, half), (-half, 0), (0, -half)]
    a = row["hole_a"] / 2
    if row["hole_f"] is None:
        return [(0, a), (0, -a)]
    f = row["hole_f"] / 2
    return [(f, a), (-f, a), (-f, -a), (f, -a)]


def parse(code: str, **opts) -> FlangedBushing:
    if opts:
        raise ValueError("MISUMI flanged oil-free bushings have no order options")
    text = code.strip()
    if not (m := CODE.match(text)):
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, size = m[1].upper(), m[2].upper()
    if message := problem(typ, size):
        raise ValueError(message)
    shape, row = TYPES[typ]["shape"], SIZES[size]
    around = lambda nominal, lower, upper: (nominal + lower, nominal + upper)
    wide = row["flange_h"] if shape == "round" else row["pilot_d"] + DRAWING["across_over_pilot"]
    return FlangedBushing(code=f"{typ}{size}", shape=shape, d=row["key"], inner_limits=around(row["inner_d"], row["inner_lower"], row["inner_upper"]),
                          pilot=row["pilot_d"], pilot_limits=around(row["pilot_d"], row["pilot_lower"], 0),
                          relief_limits=around(row["pilot_d"], DRAWING["relief_lower"], DRAWING["relief_upper"]), length=row["length"],
                          pilot_length=row["pilot_l"], insert_length=row["insert_l"], flange=row["flange_h"], thickness=row["flange_t"],
                          across=(wide, row["flange_h"]), holes=centers(shape, row), hole=row["hole_d"], cbore=row["cbore_d"],
                          cbore_depth=row["cbore_t"], material=MATERIAL, page=str(row["page"]), source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["JFMA12", "JFRA16"]:
        print(parse(c))
