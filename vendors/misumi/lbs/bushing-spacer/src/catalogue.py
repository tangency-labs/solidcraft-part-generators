"""MISUMI spacers for linear bushings (LBS, LBSA): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.384, "Flanged Linear Bushings -
Spacers" with the MC alteration (oil groove). Code: <type><No.>-<L>, with -MC for the oil groove. Public catalog page only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI LBS and LBSA linear bushing spacers"
PAGE = "(2019 US catalog p.384)"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
LIMITS = {k: (r["lower"], r["upper"]) for k, r in _load("drawing.csv").items()}

# SolidCraft takes one separator between the type and the number, and ignores case; the other hyphens are part of the code.
TYPE = re.compile(r"^(LBSA|LBS)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9]{1,3})-([0-9][0-9.]{0,5})(?:-([A-Z0-9]{1,8}))?$")
LENGTH = re.compile(r"^[1-9][0-9]*$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Spacer:
    code: str
    part_type: str
    number: int
    length: int
    length_limits: tuple
    outer: int
    outer_limits: tuple
    inner: int
    inner_limits: tuple
    oil_groove: bool
    groove_w: float         # A of the MC table: width of the groove around the outside
    groove_t: float         # B of the MC table: its depth from the outside
    oil_hole: float         # d1 of the MC table: the two holes at its middle
    material: str
    surface: str
    page: str
    source: str


def problem(typ, number, length, alt):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = f"{typ}{number}-{length}" + (f"-{alt}" if alt else "")
    if number not in SIZES:
        return f"{name}: No. {number} is not listed {PAGE}; listed: {', '.join(SIZES)}"
    if not LENGTH.match(length):
        return f"{name}: L {length} is not a whole number of millimeters {PAGE}"
    row = SIZES[number]
    if not row["l_min"] <= int(length) <= row["l_max"]:
        return f"{name}: L {length} mm is outside the printed range {row['l_min']} to {row['l_max']} mm {PAGE}"
    if alt not in ("", "MC"):
        return f"{name}: alteration {alt} is not printed; the only one is MC, the oil groove {PAGE}"
    return ""


def parse(code: str, **opts) -> Spacer:
    if opts:
        raise ValueError("MISUMI linear bushing spacers have no order options")
    text = code.strip()
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()

    def read_code(whole):
        parts = REST.match(whole[len(typ):]) if whole.startswith(typ) else None
        if not parts:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        return _spacer(typ, *parts.groups(""))

    if typ == "LBS" and rest.startswith("A"):       # LBS-A12-55: the A belongs to the type
        parts = REST.match(rest[1:])
        if parts and not problem("LBSA", *parts.groups("")):
            raise ValueError(f"LBS-{rest}: did you mean LBSA{rest[1:]}?")
        raise ValueError(f"`LBS-{rest}` is not a {NAME} ordering code")
    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _spacer(typ, number, length, alt):
    if message := problem(typ, number, length, alt):
        raise ValueError(message)
    kind, row, l = TYPES[typ], SIZES[number], int(length)
    limits = lambda nominal, key: (nominal + LIMITS[key][0], nominal + LIMITS[key][1])
    return Spacer(code=f"{typ}{number}-{length}" + (f"-{alt}" if alt else ""), part_type=typ, number=row["key"], length=l,
                  length_limits=limits(l, "L"), outer=row["outer_d"], outer_limits=limits(row["outer_d"], "D"), inner=row["inner_d"],
                  inner_limits=limits(row["inner_d"], "d"), oil_groove=alt == "MC", groove_w=row["groove_w"], groove_t=row["groove_t"],
                  oil_hole=row["oil_hole_d"], material=kind["material"], surface=kind["surface"], page=str(row["page"]), source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["LBSA12-55", "LBSA12-55-MC"]:
        print(parse(c))
