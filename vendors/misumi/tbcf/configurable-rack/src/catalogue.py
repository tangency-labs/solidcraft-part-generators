"""MISUMI timing belt fittings, hole position configurable type (TBCF): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1449. Public catalog pages only;
no MISUMI CAD. Codes: TBCF-<belt type><belt nominal width>-<holes>-<hole specification><screw>-L<L>-P<P>, such as TBCF-S5M250-4H-M4-L48-P31.5.

Letters. A along the belt, B across it, W belt width and width of the toothed strip, T1 back to tooth tips, h height of the teeth over the
shoulders, L first to last hole along the belt, P between the two rows of holes.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI hole position configurable belt fitting"
PAGE = "(2019 US catalog p.1449)"
FORM = "write TBCF-<belt type><belt nominal width>-<holes>-<N or M><screw>-L<L>-P<P>, such as TBCF-S5M250-4H-M4-L48-P31.5"
TYPES = ("TBCF",)


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


SIZES = _load("sizes.csv")
WITHHELD = {k: r["reason"] for k, r in _load("withheld.csv").items()}
SCREWS = {k: float(r["d"]) for k, r in _load("screws.csv").items()}
COLUMNS = {k: int(r["columns"]) for k, r in _load("holes.csv").items()}
LIMITS = {k: float(r["value"]) for k, r in _load("limits.csv").items()}
TAP = {k: float(r["pilot"]) for k, r in _load("tap.csv").items()}
BELTS = list(dict.fromkeys(r["belt"] for r in SIZES.values()))

CODE = re.compile(r"(TBCF)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{0,38})", re.I | re.A)
REST = re.compile(r"([A-Z0-9]{1,4})([0-9]{3})-([1-9]H)-([NM])([1-9])-L([1-9][0-9]{0,2})-P([1-9][0-9]?(?:\.[0-9])?)((?:-[AB]C[1-9][0-9]{0,2}){0,2})")


@dataclass
class Rack:
    code: str
    type: str
    belt: str
    W: float
    A: float
    B: float
    T1: float
    h: float
    L: float
    P: float
    columns: int               # of holes along the belt, two holes each
    tapped: bool
    M: str                     # "" for through holes
    d: float                   # through hole, 0 for tapped ones
    pilot: float               # tap drill, not printed; 0 for through holes
    source: str
    page: str

    @property
    def shoulder(self):
        """Height of the shoulders, which hold the holes, over the back."""
        return self.T1 - self.h


def widths(belt):
    return [r["width"] for r in SIZES.values() if r["belt"] == belt]


def parse(code: str, **opts) -> Rack:
    if opts:
        raise ValueError("MISUMI hole position configurable belt fittings have no order options")
    text = code.strip().upper()
    if not (m := CODE.fullmatch(text)):
        raise ValueError(f"`{text}` is not a {FAMILY} ordering code")
    typ, number = m[1], f"{m[1]}-{m[2]}"
    if not (rest := REST.fullmatch(m[2])):
        raise ValueError(f"`{number}` is not a {FAMILY} ordering code; {FORM}")
    belt, width, holes, kind, screw, long, across, cuts = rest.groups()
    if belt not in BELTS:
        raise ValueError(f"{number}: belt type {belt} is not offered; offered: {', '.join(BELTS)} {PAGE}")
    size = belt + width
    if size in WITHHELD:
        raise ValueError(f"{number}: {WITHHELD[size]} {PAGE}")
    if size not in SIZES:
        raise ValueError(f"{number}: belt width {width} is not offered for {belt}; offered: {', '.join(widths(belt))} {PAGE}")
    row = SIZES[size]
    if holes not in COLUMNS:
        raise ValueError(f"{number}: {holes} is not offered; offered: {', '.join(COLUMNS)} {PAGE}")
    screws = row["screws"].split("|")
    if screw not in screws:
        raise ValueError(f"{number}: screw size {screw} is not offered for {size}; offered: {', '.join(screws)} {PAGE}")
    if cuts:
        raise ValueError(f"{number}: the cuts AC and BC are not modeled {PAGE}")
    _limits(number, row, COLUMNS[holes], float(screw) if kind == "M" else SCREWS[screw], int(long), across)
    return Rack(code=number, type=typ, belt=belt, **{k: float(row[k]) for k in ("W", "A", "B", "T1", "h")}, L=float(long), P=float(across),
                columns=COLUMNS[holes], tapped=kind == "M", M=f"M{screw}" if kind == "M" else "", d=0.0 if kind == "M" else SCREWS[screw],
                pilot=TAP[screw] if kind == "M" else 0.0, source=row["source"], page=row["page"])


def _limits(number, row, columns, hole, long, across):
    """The printed ranges first, then the machining limits; `hole` is M or d."""
    low, high = int(row["L_min"]), int(row["L_max"])
    if not low <= long <= high:
        raise ValueError(f"{number}: L {long} is outside {low}-{high} mm {PAGE}")
    if across.endswith(".0") or float(across) % LIMITS["P_step"]:
        raise ValueError(f"{number}: P {across} is not offered; P goes in steps of 0.5 mm, a whole number without a decimal {PAGE}")
    low, high = int(row["P_min"]), int(row["P_max"])
    if not low <= float(across) <= high:
        raise ValueError(f"{number}: P {across} is outside {low}-{high} mm {PAGE}")
    if columns == 4 and long % 3:
        raise ValueError(f"{number}: with 8H L must be a multiple of 3 mm {PAGE}")
    A, B, W = (float(row[k]) for k in "ABW")
    if A < long + hole + LIMITS["end_wall"]:
        raise ValueError(f"{number}: L {long} is too long; A {A:g} must be at least L + {hole:g} + 6 mm {PAGE}")
    if long / (columns - 1) < hole + LIMITS["between"]:
        raise ValueError(f"{number}: L {long} is too short; hole to hole must be at least {hole + 3:g} mm {PAGE}")
    if B < float(across) + hole + LIMITS["side_wall"]:
        raise ValueError(f"{number}: P {across} is too wide; B {B:g} must be at least P + {hole:g} + 4 mm {PAGE}")
    if float(across) < round(W + hole + LIMITS["tooth_gap"], 6):
        raise ValueError(f"{number}: P {across} is too narrow; it must be at least W {W:g} + {hole:g} + 1 mm {PAGE}")


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["TBCF-S5M250-4H-M4-L48-P31.5"]:
        print(parse(c))
