"""MISUMI bearing spacers for the inner ring (CLBU, CLBP and their B, M and S types): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1064 "Bearing Spacers"
(types, drawing, tolerances, d, D, the L range, Ds, the availability per material and length) and p.1065 (the part number example
and the LKC and UKC alterations).
Code: <type><d>-<D>-<L>, L in 0.1 mm steps, with -LKC or -UKC when the length tolerance is altered. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI CLBU and CLBP bearing spacers for the inner ring"
BANDS = (25, 50, 100)          # the upper ends of the three length columns: L1.0-25.0, 25.1-50.0 and 50.1-100.0


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
ALTERATIONS = _load("alterations.csv")
NOT_MODELED = _load("not_modeled.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}


def _either(names):
    return "|".join(sorted(names, key=len, reverse=True))


# SolidCraft takes one separator between the type and d, and ignores case; the other hyphens are part of the code.
TYPE = re.compile(rf"^({_either(TYPES)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
OUTER = re.compile(rf"^({_either(NOT_MODELED)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9]{1,3})-([0-9]{1,3})-([0-9][0-9.]{0,5})(?:-([A-Z0-9]{1,8}))?$")
LENGTH = re.compile(r"^(0|[1-9][0-9]*)(?:\.([0-9]))?$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Spacer:
    code: str
    part_type: str
    key: str
    d: int
    outer: int
    length: float
    alteration: str
    chamfer: float
    short: bool            # L less than 3 mm: the printed chamfer is "C0.2 or less"
    d_limits: tuple
    outer_limits: tuple
    length_limits: tuple
    end_d: int             # (Ds), a reference dimension
    bearings: str
    material: str
    surface: str
    page: str
    source: str


def longest(size, column):
    """The longest L the page offers in a material: the end of the last length column with a dot; 0 when the size has none."""
    ends = [end for end, cell in zip(BANDS, str(size[column]).split("|")) if cell == "yes"]
    return min(ends[-1], int(size["l_max"])) if ends else 0


def problem(typ, d, outer, length, alt):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    kind = TYPES[typ]
    page = f"(2019 US catalog p.{kind['page']})"
    key = f"{d}-{outer}"
    name = f"{typ}{key}-{length}" + (f"-{alt}" if alt else "")
    bores = list(dict.fromkeys(str(r["d"]) for r in SIZES.values()))
    if d not in bores:
        return f"{name}: d {d} mm is not listed {page}; listed: {', '.join(bores)}"
    if key not in SIZES:
        listed = ", ".join(str(r["D"]) for r in SIZES.values() if str(r["d"]) == d)
        return f"{name}: D {outer} mm is not listed for d {d} mm {page}; listed: {listed}"
    row = SIZES[key]
    m = LENGTH.match(length)
    if not m:
        return f"{name}: L {length} is not a length in 0.1 mm steps, such as 33 or 33.5 {page}"
    longest_here = longest(row, kind["column"])
    if not longest_here:
        return f"{name}: d {d} mm with D {outer} mm is not offered in {kind['material']} {page}"
    tenths = 10 * int(m[1]) + int(m[2] or 0)
    low, high = int(row["l_min"]), int(row["l_max"])
    if not 10 * low <= tenths <= 10 * high:
        return f"{name}: L {length} mm is outside the printed range {low} to {high} mm {page}"
    if tenths > 10 * longest_here:
        return f"{name}: L {length} mm is not offered in {kind['material']}, only up to {longest_here} mm {page}"
    if alt and alt not in ALTERATIONS:
        return f"{name}: alteration {alt} is not printed; printed: {', '.join(ALTERATIONS)} (2019 US catalog p.1065)"
    if alt and ALTERATIONS[alt]["tolerance_side"] != kind["tolerance_side"]:
        side = ALTERATIONS[alt]["tolerance_side"]
        return f"{name}: {alt} is printed for the {side} tolerance types only (2019 US catalog p.{ALTERATIONS[alt]['page']})"
    return ""


def parse(code: str, **opts) -> Spacer:
    if opts:
        raise ValueError("MISUMI bearing spacers have no order options")
    text = code.strip()
    if m := OUTER.match(text):
        raise ValueError(f"{m[1].upper()}: spacers for the outer ring are not modeled, only the inner ring types "
                         f"{', '.join(TYPES)} (2019 US catalog p.{NOT_MODELED[m[1].upper()]['page']})")
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    split = typ + rest[:1] in TYPES and rest[1:2] == "-" and rest[2:3].isalnum()     # CLBU-S-10-17-5: the type itself is written with a hyphen
    if split:
        typ, rest = typ + rest[0], rest[2:]

    def read_code(whole):
        """`whole` is the type and the rest; the type is known, so CLBU-B10 never turns into CLBUB10."""
        parts = REST.match(whole[len(typ):]) if whole.startswith(typ) else None
        if not parts or split and whole == typ + rest:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        return _spacer(typ, *parts.groups(""))

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _spacer(typ, d, outer, length, alt):
    if message := problem(typ, d, outer, length, alt):
        raise ValueError(message)
    kind, row = TYPES[typ], SIZES[f"{d}-{outer}"]
    whole, tenth = LENGTH.match(length).groups()
    text = whole + (f".{tenth}" if tenth and tenth != "0" else "")
    value = float(text)
    short = value < DRAWING["short_below"]
    band = ALTERATIONS[alt] if alt else kind
    limits = lambda nominal, upper, lower: (nominal + lower, nominal + upper)
    return Spacer(code=f"{typ}{d}-{outer}-{text}" + (f"-{alt}" if alt else ""), part_type=typ, key=row["key"], d=row["d"],
                  outer=row["D"], length=value, alteration=alt, chamfer=DRAWING["chamfer_short" if short else "chamfer"], short=short,
                  d_limits=limits(row["d"], DRAWING["d_upper"], DRAWING["d_lower"]),
                  outer_limits=limits(row["D"], DRAWING["D_upper"], DRAWING["D_lower"]),
                  length_limits=limits(value, band["l_upper"], band["l_lower"]), end_d=row["Ds"], bearings=row["bearings"],
                  material=kind["material"], surface=kind["surface"], page=str(row["page"]), source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["CLBU10-17-33.5", "CLBPB3-5-1"]:
        print(parse(c))
