"""MISUMI oil-free polyacetal bushings (JZB straight, JZF with shoulder): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.463, "Oil-Free Bushings - Straight /
Shouldered (Polyacetal Resin)". Code: <type><d>-<L>. Public catalog page only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI JZB and JZF oil-free polyacetal bushings"
PAGE = "(2019 US catalog p.463)"
MATERIAL = "polyacetal resin with lubricant and special filler"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
LENGTH_LIMITS = list(_load("length_limits.csv").values())
STRAIGHT_TIP = _load("drawing.csv")["straight_tip"]["value"]
SHORT_LEAD = _load("short_lead.csv")
CONFLICTS = _load("conflicts.csv")

# SolidCraft takes one separator between the type and d, and ignores case; the hyphen before L is part of the code.
TYPE = re.compile(r"^(JZB|JZF)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9]{1,3})-([0-9][0-9.]{0,4})$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Bushing:
    code: str
    part_type: str
    shoulder: bool
    d: int
    length: int             # L; the shoulder of JZF is not part of it
    length_limits: tuple
    inner_limits: tuple     # after press-fit: the only bore the page prints
    outer: int
    outer_limits: tuple
    flange_d: int           # F
    flange_t: float         # T
    flange_t_limits: tuple
    lead: float             # a: length of the smaller far end, along the axis
    tip: float              # 0.3 (JZB) or c (JZF): how much smaller it is per side
    mouth_form: str         # b: C (chamfer) or R (round)
    mouth: float            # b: its size
    material: str
    page: str
    source: str


def lengths(typ, d):
    return str(SIZES[d]["lengths_" + typ.lower()]).split("|")


def missing_length(typ, d):
    return f"{typ}{d}: the length L is missing {PAGE}; listed for d {d} mm: {', '.join(lengths(typ, d))}"


def problem(typ, d, length):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = f"{typ}{d}-{length}"
    if d not in SIZES:
        return f"{name}: d {d} mm is not listed {PAGE}; listed: {', '.join(SIZES)}"
    if clash := CONFLICTS.get(name):
        return (f"{name}: the page contradicts itself {PAGE}: the L column lists {clash['column']} for d {d} mm, the Available Types table of {typ} "
                f"marks {clash['dots']}; offered: {', '.join(lengths(typ, d))}")
    if length not in lengths(typ, d):
        text = f"{name}: L {length} mm is not offered for {typ}{d} {PAGE}; listed: {', '.join(lengths(typ, d))}"
        other = "JZF" if typ == "JZB" else "JZB"
        return text + (f"; {other}{d}-{length} is listed" if length in lengths(other, d) else "")
    return ""


def parse(code: str, **opts) -> Bushing:
    if opts:
        raise ValueError("MISUMI polyacetal bushings have no order options")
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
    row, l, code = SIZES[d], int(length), f"{typ}{d}-{length}"
    shoulder = TYPES[typ]["shape"] == "shoulder"
    band = next((r for r in LENGTH_LIMITS if r["l_min"] <= l <= r["l_max"]))
    around = lambda nominal, lower, upper: (nominal + lower, nominal + upper)
    return Bushing(code=code, part_type=typ, shoulder=shoulder, d=row["key"], length=l,
                   length_limits=around(l, band["lower"], band["upper"]),
                   inner_limits=around(row["inner_d"], row["inner_lower"], row["inner_upper"]), outer=row["outer_d"],
                   outer_limits=around(row["outer_d"], row["outer_lower"], row["outer_upper"]), flange_d=row["flange_d"],
                   flange_t=row["flange_t"], flange_t_limits=around(row["flange_t"], row["flange_t_lower"], 0),
                   lead=SHORT_LEAD[code]["lead"] if code in SHORT_LEAD else row["lead"], tip=row["tip"] if shoulder else STRAIGHT_TIP,
                   mouth_form=row["mouth_form"], mouth=row["mouth"], material=MATERIAL, page=str(row["page"]), source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["JZF12-15", "JZB3-3"]:
        print(parse(c))
