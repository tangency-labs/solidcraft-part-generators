"""MISUMI spacer blocks with two tapped or two through holes (BLT, BLH, FLT and FLH types): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2228 "Spacer Blocks".
Codes: <type><No.>-<A>-<B> for the standard types, <type><No.>-<A>-<B>-<X> for the types with configurable outside sizes and hole position,
each with -NC when a tapped block has no taps on one side. Public catalog page only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI spacer block"
PAGE = "(2019 US catalog p.2228)"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
POSITIONS = _load("positions.csv")          # X of the standard types, per A and No.
TAP = _load("tap.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}

TYPE = re.compile(rf"^({'|'.join(TYPES)})[ \-_/.]?(.*)$", re.I)
NUMBER = re.compile(r"^(?:0|[1-9][0-9]{0,3})(?:\.[0-9]{1,3})?$")
WORD = re.compile(r"^[A-Z][A-Z0-9.]*$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Block:
    code: str
    part_type: str
    number: str
    tapped: bool
    one_side: bool          # NC: taps in the upper end face only
    a: float
    b: float
    t: float
    x: float                # from each end of A to its hole
    hole: float             # the through hole N, or the nominal size of the thread M
    thread_depth: float     # from each tapped face; B when the taps go through; 0 without threads
    open: str               # "taps" (threaded from face to face), "pilots" (only the drill goes through) or "" (blind)
    material: str
    surface: str
    page: str = "2228"
    source: str = "S1"


def shown(value):
    return f"{value:g}"


def on_step(value, step):
    q = value / step
    return abs(q - round(q)) < 1e-6


def spelled(items):
    return ", ".join(items)


def split_code(rest):
    """(No., A, B, X or None, alteration) of what follows the type; None when it is not written this way."""
    parts = rest.split("-")
    alt = ""
    if len(parts) > 1 and WORD.match(parts[-1]):
        alt = parts.pop()
    if len(parts) not in (3, 4) or not all(NUMBER.match(p) for p in parts):
        return None
    return (*parts, None, alt) if len(parts) == 3 else (*parts, alt)


def _size_problem(typ, name, number, a, b, x, alt):
    if number not in SIZES:
        return f"{name}: No. {number} is not listed {PAGE}; listed: {spelled(SIZES)}"
    tail = f"-{alt}" if alt else ""
    if TYPES[typ]["form"] == "standard" and x is not None:
        return f"{name}: X is printed for {typ}, not chosen {PAGE}; write {typ}{number}-{a}-{b}{tail}"
    if TYPES[typ]["form"] == "free" and x is None:
        low, high = SIZES[number]["x_min"], shown(DRAWING["x_max"])
        return f"{name}: the hole position X is missing {PAGE}; write {typ}{number}-{a}-{b}-<X>{tail}, X {low} to {high} mm"
    return ""


def _outside_problem(typ, name, number, a, b):
    info, row = TYPES[typ], SIZES[number]
    low, high = DRAWING["a_min"], DRAWING["a_max"]
    if info["form"] == "standard" and shown(float(a)) not in POSITIONS:
        text = f"{name}: A {a} mm is not listed {PAGE}; listed: {spelled(POSITIONS)}"
        if low <= float(a) <= high and on_step(float(a), 1):
            text += f"; {info['other']} takes A in 1 mm steps"
        return text
    if info["form"] == "free" and not (low <= float(a) <= high and on_step(float(a), 1)):
        return f"{name}: A must be {shown(low)} to {shown(high)} mm in 1 mm steps {PAGE}"
    low, high = float(row[f"b_min_{info['holes']}"]), float(row[f"b_max_{info['holes']}"])
    step = DRAWING[f"b_step_{info['form']}"]
    if not (low <= float(b) <= high and on_step(float(b), step)):
        return f"{name}: B must be {shown(low)} to {shown(high)} mm in {shown(step)} mm steps for {typ}{number} {PAGE}"
    return ""


def _hole_problem(name, number, a, x):
    low, high, span = float(SIZES[number]["x_min"]), DRAWING["x_max"], DRAWING["span_min"]
    if not (low <= float(x) <= high and on_step(float(x), 1)):
        return f"{name}: X must be {shown(low)} to {shown(high)} mm in 1 mm steps for No. {number} {PAGE}"
    if float(a) - 2 * float(x) < span:
        return f"{name}: A - 2 x X must be at least {shown(span)} mm, here it is {shown(float(a) - 2 * float(x))} mm {PAGE}"
    return ""


def _alteration_problem(typ, name, alt):
    if not alt:
        return ""
    if alt != "NC":
        return f"{name}: the alteration {alt} is not printed {PAGE}; printed: NC"
    if TYPES[typ]["holes"] != "tapped":
        return f"{name}: NC is for the tapped types only {PAGE}"
    return ""


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does; None when it is not written as a code. generator.rhai gives the same words."""
    got = split_code(rest)
    if got is None:
        return None
    number, a, b, x, alt = got
    name = typ + rest
    found = _size_problem(typ, name, number, a, b, x, alt) or _outside_problem(typ, name, number, a, b)
    if not found and x is not None:
        found = _hole_problem(name, number, a, x)
    return found or _alteration_problem(typ, name, alt)


def parse(code: str, **opts) -> Block:
    if opts:
        raise ValueError(f"{NAME}s have no order options")
    if not (match := TYPE.match(code.strip())):
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, rest = match[1].upper(), match[2].upper()

    def read_code(whole):
        """`whole` is the type and the rest; the type is known and never changes."""
        message = problem(typ, whole[len(typ):]) if whole.startswith(typ) else None
        if message is None:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        if message:
            raise ValueError(message)
        return _block(typ, whole[len(typ):])

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _block(typ, rest):
    number, a, b, x, alt = split_code(rest)
    info, row = TYPES[typ], SIZES[number]
    a, b = float(a), float(b)
    code = f"{typ}{number}-{shown(a)}-{shown(b)}" + (f"-{shown(float(x))}" if x is not None else "") + (f"-{alt}" if alt else "")
    x = float(x if x is not None else POSITIONS[shown(a)][f"x_{number}"])
    tapped, one_side = info["holes"] == "tapped", alt == "NC"
    m = float(row["m"])
    depth, opened = (DRAWING["tap_factor"] * m, "") if tapped else (0.0, "")
    if tapped and (depth >= b if one_side else b <= DRAWING["open_factor"] * m):
        depth, opened = b, "taps"
    elif tapped and not one_side and b <= DRAWING["pilot_factor"] * m:
        opened = "pilots"
    return Block(code=code, part_type=typ, number=number, tapped=tapped, one_side=one_side, a=a, b=b, t=float(row[info["t_column"]]), x=x,
                 hole=m if tapped else float(row["n"]), thread_depth=depth, open=opened, material=info["material"], surface=info["surface"],
                 page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["BLTB4-38-25", "BLHM8-60-30", "FLTM6-78-35-30"]:
        print(parse(c))
