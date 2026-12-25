"""MISUMI oil-free PTFE bushings (TFZB straight, TFZF with shoulder): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.464, "Oil-Free Bushings - Straight /
Shouldered (PTFE Resin)". Code: <type><d>-<L>. Public catalog page only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI TFZB and TFZF oil-free PTFE bushings"
PAGE = "(2019 US catalog p.464)"
MATERIAL = "PTFE resin with lubricant and special filler"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
LENGTH_LIMITS = list(_load("length_limits.csv").values())
SHOULDER_LIMITS = _load("drawing.csv")["T"]

# SolidCraft takes one separator between the type and d, and ignores case; the hyphen before L is part of the code.
TYPE = re.compile(r"^(TFZB|TFZF)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9]{1,3})-([0-9][0-9.]{0,4})$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Bushing:
    code: str
    part_type: str
    shoulder: bool
    d: int
    length: int             # L; the shoulder of TFZF is not part of it
    length_limits: tuple    # None where the page prints no limits (TFZF, L 10 and longer)
    inner_limits: tuple     # before the bushing is pressed into its housing
    outer: int
    outer_limits: tuple
    flange_d: int           # F
    flange_t: float         # T
    flange_t_limits: tuple
    chamfer: float          # a
    material: str
    page: str
    source: str


def lengths(d):
    return str(SIZES[d]["lengths"]).split("|")


def missing_length(typ, d):
    return f"{typ}{d}: the length L is missing {PAGE}; listed for d {d} mm: {', '.join(lengths(d))}"


def problem(typ, d, length):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = f"{typ}{d}-{length}"
    if d not in SIZES:
        return f"{name}: d {d} mm is not listed {PAGE}; listed: {', '.join(SIZES)}"
    if length not in lengths(d):
        return f"{name}: L {length} mm is not offered for d {d} mm {PAGE}; listed: {', '.join(lengths(d))}"
    return ""


def parse(code: str, **opts) -> Bushing:
    if opts:
        raise ValueError("MISUMI PTFE bushings have no order options")
    text = code.strip()
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    if rest in SIZES:
        raise ValueError(missing_length(typ, rest))

    def read_code(whole):
        parts = REST.match(whole[len(typ):]) if whole.startswith(typ) else None
        if not parts:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        return _bushing(typ, *parts.groups())

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _bushing(typ, d, length):
    if message := problem(typ, d, length):
        raise ValueError(message)
    row, l = SIZES[d], int(length)
    band = next((r for r in LENGTH_LIMITS if r["type"] == typ and r["l_min"] <= l <= r["l_max"]), None)
    around = lambda nominal, lower, upper: (nominal + lower, nominal + upper)
    return Bushing(code=f"{typ}{d}-{length}", part_type=typ, shoulder=TYPES[typ]["shape"] == "shoulder", d=row["key"], length=l,
                   length_limits=around(l, band["lower"], band["upper"]) if band else None,
                   inner_limits=around(row["inner_d"], row["inner_lower"], row["inner_upper"]), outer=row["outer_d"],
                   outer_limits=around(row["outer_d"], row["outer_lower"], row["outer_upper"]), flange_d=row["flange_d"],
                   flange_t=row["flange_t"], flange_t_limits=around(row["flange_t"], SHOULDER_LIMITS["lower"], SHOULDER_LIMITS["upper"]),
                   chamfer=row["chamfer"], material=MATERIAL, page=str(row["page"]), source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["TFZF12-15", "TFZB3-3"]:
        print(parse(c))
