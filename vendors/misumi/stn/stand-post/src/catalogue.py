"""MISUMI posts for stands, solid or hollow (STN, STA types): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2230 "Posts for Stands".
Codes: <type><D>-<L>, with -MN (no groove) or -MTC<M> (tapped at one end). Public catalog page only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI post for stands"
PAGE = "(2019 US catalog p.2230)"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
TAP = _load("tap.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}

TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})[ \-_/.]?(.*)$", re.I)
NUMBER = re.compile(r"^(?:0|[1-9][0-9]{0,3})(?:\.[0-9]{1,3})?$")
WORD = re.compile(r"^[A-Z][A-Z0-9.]*$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Post:
    code: str
    part_type: str
    hollow: bool
    d: float
    d_limits: tuple
    length: float
    neck_d: float           # (D1), the bottom of the groove; a printed reference
    groove: tuple           # (first x, last x) of the groove at the diameter D; () with MN
    bore: float             # (d) of a hollow post, a printed reference; 0 for a solid one
    tap: str                # M of MTC, "" without
    tap_depth: float
    material: str
    surface: str
    page: str = "2230"
    source: str = "S1"


def shown(value):
    return f"{value:g}"


def on_step(value, step):
    q = value / step
    return abs(q - round(q)) < 1e-6


def spelled(items):
    return ", ".join(items.split("|"))


def split_code(rest):
    """(D, L, alterations joined with a hyphen) of what follows the type; None when it is not written this way."""
    parts = rest.split("-")
    if len(parts) < 2 or not NUMBER.match(parts[0]) or not NUMBER.match(parts[1]) or not all(WORD.match(p) for p in parts[2:]):
        return None
    return parts[0], parts[1], "-".join(parts[2:])


def _size_problem(typ, name, d, length):
    if d not in SIZES:
        return f"{name}: D {d} mm is not listed {PAGE}; listed: {', '.join(SIZES)}"
    row = SIZES[d]
    if typ not in row["types"].split("|"):
        return f"{name}: {typ} is not offered with D {d} mm {PAGE}; offered: {spelled(row['types'])}"
    low, high = float(row["l_min"]), float(row["l_max"])
    if not (low <= float(length) <= high and on_step(float(length), 1)):
        return f"{name}: L must be {shown(low)} to {shown(high)} mm in 1 mm steps for D {d} {PAGE}"
    return ""


def _alteration_problem(typ, name, d, alt):
    if alt in ("", "MN"):
        return ""
    if "-" in alt:
        return f"{name}: the page shows a code with one alteration only, not {alt} {PAGE}"
    if alt == "MTC":
        return f"{name}: MTC is written with the thread size, as in MTC8 {PAGE}"
    size = alt.removeprefix("MTC")
    if size == alt or not NUMBER.match(size):
        return f"{name}: the alteration {alt} is not printed {PAGE}; printed: MN, MTC"
    if TYPES[typ]["form"] == "hollow":
        return f"{name}: MTC is for the solid types only {PAGE}; the solid type is {TYPES[typ]['other']}"
    taps = SIZES[d]["taps"]
    if not taps:
        return f"{name}: MTC is not offered with D {d} mm {PAGE}"
    if size not in taps.split("|"):
        return f"{name}: M {size} is not listed for MTC with D {d} mm {PAGE}; listed: {spelled(taps)}"
    return ""


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does; None when it is not written as a code. generator.rhai gives the same words."""
    got = split_code(rest)
    if got is None:
        return None
    d, length, alt = got
    return _size_problem(typ, typ + rest, d, length) or _alteration_problem(typ, typ + rest, d, alt)


def parse(code: str, **opts) -> Post:
    if opts:
        raise ValueError("MISUMI posts for stands have no order options")
    if not (match := TYPE.match(code.strip())):
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, rest = match[1].upper(), match[2].upper()
    shorter = next((typ[:-n] for n in (1, 2) if typ[:-n] in TYPES), "")
    if shorter and (not rest or rest[0] in " -_/."):       # STNUG--... or STNUG alone: SolidCraft then reads the shorter type STN
        typ, rest = shorter, code.strip().upper()[len(shorter):]

    def read_code(whole):
        """`whole` is the type and the rest; the type is known and never changes."""
        message = problem(typ, whole[len(typ):]) if whole.startswith(typ) else None
        if message is None:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        if message:
            raise ValueError(message)
        return _post(typ, whole[len(typ):])

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _post(typ, rest):
    d, length, alt = split_code(rest)
    info, row = TYPES[typ], SIZES[d]
    value, at, half = float(length), float(row["groove_at"]), float(row["groove_h"]) / 2
    tap = alt.removeprefix("MTC") if alt.startswith("MTC") else ""
    return Post(code=f"{typ}{d}-{shown(value)}" + (f"-{alt}" if alt else ""), part_type=typ, hollow=info["form"] == "hollow", d=float(row["d"]),
                d_limits=(float(row["d"]) + float(row["d_lower"]), float(row["d"]) + float(row["d_upper"])), length=value,
                neck_d=float(row["neck_d"]), groove=() if alt == "MN" else (at - half, at + half), bore=float(row["bore"]) if info["form"] == "hollow" else 0.0,
                tap=tap, tap_depth=DRAWING["tap_factor"] * float(tap) if tap else 0.0, material=info["material"], surface=info["surface"],
                page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["STNUG12-250", "STN8-100-MN", "STAM20-300"]:
        print(parse(c))
