"""MISUMI cable carriers with slit: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.740-741, "Cable Carriers,
With Slit". Code: <type>-<No.>-<bending radius>-<links>, for example SE14F-3-048-20. SE has its slit on the outer circumference, SZ on
the inner one. Public pages only; no MISUMI CAD. parametric/*/generator.rhai refuses the same codes with the same words.

Posture: straight. x runs from the fixed-end pivot (0) to the moving-end pivot (links x P); z = 0 is the outer circumference face and
z = B the inner one. The fixed bracket has its plate at z = 0, the moving bracket at z = B.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from runtime.hyphen import message
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
SIZES = {r["key"]: r for r in read_csv(DATA / "sizes.csv")}
FLANGES = {r["key"]: r for r in read_csv(DATA / "flanges.csv")}
RADII = {r["key"]: r for r in read_csv(DATA / "radii.csv")}
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
PAGE = " (2019 US catalog pp.740-741)"
DIGITS = "0123456789"
# Printed types that are not made, and why.
_HOLES = "p.740 gives no dimension across the carrier for the two round countersunk holes of its brackets, so it is not modeled"
NOT_MADE = {prefix + series: _HOLES for prefix in ("SE", "SZ") for series in ("200F", "300F")}
NO_SLOTS = "p.741 prints no F for No. 1, so the places of its bracket slots are unknown and it is not modeled"


class Unread(ValueError):
    """The code is not written as the catalog prints it."""


@dataclass
class Carrier:
    code: str
    part_type: str
    design: str
    series: str
    no: str
    slit: str                  # outer or inner
    radius: int
    links: int
    P: float
    end_len: float             # l: end pivot to the end face of a bracket
    A: float
    B: float
    C: float
    W: float
    G: float
    F: float | None
    teeth: int
    plate: float               # bracket plate thickness; printed for 08F and 16F, else the link wall (appearance)
    plate_printed: bool
    comb_len: float
    comb_pitch: float
    holes: list                # (x from the bracket's pivot away from the links, y), round holes
    hole_d: float | None
    sinks: list                # the holes that are countersunk
    sink_d: float | None
    sink_depth: float | None
    slots: list                # (x from the pivot, y) of the slot middles
    slot_w: float | None
    slot_straight: float | None
    page: str
    source: str


def parse(code: str, **opts) -> Carrier:
    if opts:
        raise ValueError("MISUMI cable carriers have no order options")
    try:
        return _read(code)
    except Unread:
        codes = _one_hyphen(code.strip().upper())
        if not codes:
            raise
        raise Unread(message(code.strip().upper(), codes)) from None


def _one_hyphen(text):
    """The codes made by one missing hyphen. The bending radius is printed with a leading zero (028), so only No. and links may not have one."""
    out = []
    for i in range(1, len(text)):
        candidate = text[:i] + "-" + text[i:]
        parts = candidate.split("-")
        if "-" in (text[i - 1], text[i]) or any(len(parts) > n and parts[n].startswith("0") for n in (1, 3)):
            continue
        try:
            _read(candidate)
        except ValueError:
            continue
        out.append(candidate)
    return out


def _digits(text):
    return bool(text) and all(c in DIGITS for c in text)


def _places(series, row, flange):
    """(round holes, countersunk ones, slot middles): x from the pivot, outward; both brackets have the same (x, y) pairs."""
    first = float(flange["first"])
    F = float(row["F"]) if row["F"] else None
    if series == "14F":
        far = first + float(flange["gap"])
        return [], [], [(first, F / 2), (far, -F / 2)]
    if series == "16F":
        holes = [(first, -F / 2), (first, F / 2)]
        return holes, holes, []
    column = first + float(flange["gap"])
    holes = [(first, 0.0), (column, 0.0)]
    if F:
        holes += [(column, -F / 2), (column, F / 2)]
    return holes, holes if series == "08F" else [], []


def _read(code: str) -> Carrier:
    text = code.strip().upper()
    wrong = f"`{text}` is not a MISUMI cable carrier ordering code"
    parts = text.split("-")
    typ = parts[0]
    if typ in NOT_MADE:
        raise ValueError(f"{text}: {typ} is listed, but {NOT_MADE[typ]}")
    kind = TYPES.get(typ)
    if kind is None:
        raise ValueError(wrong)
    series = kind["series"]
    usage = f"{typ} is ordered as {typ}-<No.>-<bending radius>-<links>"
    if len(parts) != 4 or not all(_digits(p) for p in parts[1:]):
        raise Unread(usage + PAGE)
    no, radius, links = parts[1:]
    row = SIZES.get(f"{series}-{no}")
    if row is None:
        if series == "14F" and no == "1":
            raise ValueError(f"{text}: {typ}-1 is listed, but {NO_SLOTS}")
        offered = ", ".join(r["no"] for r in SIZES.values() if r["series"] == series)
        raise ValueError(f"{text}: {typ} is offered with No. {offered}{PAGE}")
    table = RADII.get(f"{series}-{radius}")
    if table is None:
        padded = "0" * (3 - len(radius)) + radius
        if len(radius) < 3 and f"{series}-{padded}" in RADII:
            again = "-".join((typ, no, padded, links))
            raise ValueError(f"{text}: the bending radius is written with three digits; did you mean {again}?")
        offered = ", ".join(r["radius"] for r in RADII.values() if r["series"] == series)
        raise ValueError(f"{text}: {typ} is offered with bending radius {offered}{PAGE}")
    if len(links) > 1 and links.startswith("0"):
        raise ValueError(f"{text}: the number of links is written without a leading zero{PAGE}")
    most = int(table["links_max"])
    if len(links) > 9 or not 1 <= int(links) <= most:
        raise ValueError(f"{text}: {typ} with bending radius {radius} takes 1 to {most} links{PAGE}")
    flange = FLANGES[series]
    A, B = float(row["A"]), float(row["B"])
    printed = bool(flange["plate"])
    holes, sinks, slots = _places(series, row, flange)
    opt = lambda name: float(flange[name]) if flange[name] else None
    return Carrier(code="-".join((typ, no, radius, links)), part_type=typ, design=kind["design"], series=series, no=no, slit=kind["slit"],
                   radius=int(radius), links=int(links), P=float(row["P"]), end_len=float(row["end_len"]), A=A, B=B, C=float(row["C"]),
                   W=float(row["W"]), G=float(row["G"]), F=float(row["F"]) if row["F"] else None, teeth=int(row["teeth"]),
                   plate=float(flange["plate"]) if printed else (B - A) / 2, plate_printed=printed, comb_len=opt("comb_len") or 0.0,
                   comb_pitch=opt("comb_pitch") or 0.0, holes=holes, hole_d=opt("hole_d"), sinks=sinks, sink_d=opt("sink_d"),
                   sink_depth=opt("sink_depth"), slots=slots, slot_w=opt("slot_w"), slot_straight=opt("slot_straight"),
                   page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SE045F-16-018-10", "SZ14F-3-048-20"]:
        print(parse(c))
