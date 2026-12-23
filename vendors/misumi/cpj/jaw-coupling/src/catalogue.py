"""MISUMI jaw couplings, set screw (CPJ, CPJK): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, the spread pp.1116 and 1117
"Couplings, Jaw Set Screw": views, sizes and spacers (p.1116); part number example, keyway table and the LDC and RDC alterations (p.1117).
Code: <type><D>-<spacer>-<d1>-<d2>. data/views.csv says where the views put the set screws and keyways: a signed direction from the shaft
axis, the shaft along X with the d1 hub at x = 0, Z up in the side view and -Y toward its viewer. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI jaw coupling"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


SIZES = _load("sizes.csv")
LDC = _load("ldc.csv")
RULES = {k: r["value"] for k, r in _load("alteration-rules.csv").items()}
KEYWAYS = _load("keyway.csv")
SPACERS = _load("spacers.csv")
VIEWS = _load("views.csv")

SPECIALS = RULES["specials"].split("|")
# D values the table lists that no view on the page is drawn for.
UNDRAWN = ("55", "65", "80", "104")
TYPES = ("CPJ", "CPJK")

PAGE = "(2019 US catalog p.1116)"
ALT_PAGE = "(2019 US catalog p.1117)"
CODE = re.compile(r"^(CPJK|CPJ)(.*)$", re.S)
NUMBER = re.compile(r"^[0-9]{1,2}(?:\.[0-9]{1,3})?$")


@dataclass
class Coupling:
    code: str
    part_type: str
    size: str               # row of data/sizes.csv
    spacer: str
    d1: float
    d2: float
    D: float
    L: float
    l: float
    B: float
    C: float
    F: float
    M: str
    keyways: tuple          # per hub: None, or (direction, b, t)
    screws: tuple           # per hub: directions from the shaft axis
    source: str
    page: str
    bodies = ("Hub1", "Hub2", "Spider")


def sizes(typ):
    """The D values of a type that are modeled."""
    return [str(r["D"]) for r in SIZES.values() if r["type"] == typ]


def thousandths(text):
    whole, _, fraction = text.partition(".")
    return int(whole) * 1000 + int((fraction + "000")[:3])


def written(value):
    fraction = f"{value % 1000:03d}".rstrip("0")
    return f"{value // 1000}" + (f".{fraction}" if fraction else "")


def orderable(size, value):
    """Whether LDC or RDC can order a bore of `value` thousandths for D `size`."""
    row = LDC[size]
    inside = 1000 * int(row["min"]) <= value <= 1000 * int(row["max"])
    return inside and (value % 1000 == 0 or written(value) in SPECIALS)


def _bore(number, typ, size, side, field):
    """(canonical text, thousandths) of the first (side 0) or second bore."""
    letter, tag = ("d1", "LDC") if side == 0 else ("d2", "RDC")
    listed = SIZES[typ + size]["bores"].split("|")
    if field.startswith(("LDC", "RDC")):
        if typ != "CPJ":
            raise ValueError(f"{number}: LDC and RDC are printed for CPJ only {ALT_PAGE}")
        if not field.startswith(tag):
            raise ValueError(f"{number}: LDC belongs to the first bore and RDC to the second {ALT_PAGE}")
        text = field[3:]
        if not NUMBER.match(text):
            raise ValueError(f"{number}: {field} is not a bore size {ALT_PAGE}")
        value, row = thousandths(text), LDC[size]
        if not 1000 * int(row["min"]) <= value <= 1000 * int(row["max"]):
            raise ValueError(f"{number}: {field} is outside the printed range {row['min']} to {row['max']} mm for D {size} {ALT_PAGE}")
        if not orderable(size, value):
            if written(value) in listed:
                raise ValueError(f"{number}: write {letter} as {written(value)}, a listed bore, without {tag} {PAGE}")
            message = f"{number}: {field} is not an offered size: the page prints 1 mm steps and {', '.join(SPECIALS)}"
            if written(value) in ("3.5", "5.5"):
                message += "; its example writes LDC3.5 and RDC5.5, which are neither"
            raise ValueError(f"{message} {ALT_PAGE}")
        return tag + written(value), value
    if field in listed:
        return field, thousandths(field)
    value = thousandths(field) if NUMBER.match(field) else -1
    if value >= 0 and written(value) in listed:
        raise ValueError(f"{number}: write {letter} as {written(value)}, as printed {PAGE}")
    message = f"{number}: bore {letter} {field} mm is not listed for {typ}{size}; listed: {', '.join(listed)} {PAGE}"
    if typ == "CPJ" and value >= 0 and orderable(size, value):
        message += f"; it is ordered as {tag}{written(value)}"
    raise ValueError(message)


def _swapped(field, tag):
    return tag + field[3:] if field.startswith(("LDC", "RDC")) else field


def parse(code: str, **opts) -> Coupling:
    if opts:
        raise ValueError("MISUMI jaw couplings have no order options")
    number = code.strip().upper()
    if not (m := CODE.match(number)):
        raise ValueError(f"`{number}` is not a {NAME} ordering code")
    typ, rest = m[1], m[2]
    if rest[:1] in (" ", "_", "/", ".", "-") and rest[1:2].isdigit():     # one separator after the type, as SolidCraft takes it
        rest = rest[1:]
    number = typ + rest
    parts = rest.split("-")
    if len(parts) != 4 or not re.match(r"^[0-9]{2,3}$", parts[0]) or not all(parts):
        raise ValueError(f"`{number}` is not a {NAME} ordering code; write <type><D>-<spacer>-<d1>-<d2>, such as CPJ30-WH-8-10")
    size, spacer = parts[0], parts[1]
    if size in UNDRAWN:
        drawn = "14, 20, 30 and 40" if typ == "CPJ" else "30 and 40"
        raise ValueError(f"{number}: D {size} is not modeled: the page draws {typ} for D {drawn} only, so it does not show "
                         f"where the set screws of D {size} are {PAGE}")
    if size not in sizes(typ):
        listed = ", ".join(sizes(typ) + list(UNDRAWN))
        raise ValueError(f"{number}: D {size} is not listed for {typ}; listed: {listed} {PAGE}")
    if spacer not in SPACERS:
        why = "is printed for D 55 to 104 only" if spacer == "GR" else "is not printed"
        raise ValueError(f"{number}: spacer {spacer} {why}; D {size} takes {', '.join(SPACERS)} {PAGE}")
    first = _bore(number, typ, size, 0, parts[2])
    second = _bore(number, typ, size, 1, parts[3])
    if first[1] > second[1]:
        other = f"{typ}{size}-{spacer}-{_swapped(second[0], 'LDC')}-{_swapped(first[0], 'RDC')}"
        raise ValueError(f"{number}: the smaller bore comes first (d1 ≤ d2): did you mean {other}?")
    return _coupling(typ, size, spacer, first, second)


def _keyway(direction, bore):
    if not direction:
        return None
    row = next(r for r in KEYWAYS.values() if float(r["low"]) <= bore <= float(r["high"]))
    return direction, float(row["b"]), float(row["t"])


def _coupling(typ, size, spacer, first, second):
    row, view = SIZES[typ + size], VIEWS[typ + size]
    d1, d2 = first[1] / 1000, second[1] / 1000
    screws = [tuple(view["screws1"].split("|")), tuple(view["screws2"].split("|"))]
    two = float(RULES["two_screws_up_to"])
    if d1 <= two and d2 <= two:      # "only 2 set screws when d1 and d2 are 4 mm or less": one in each hub
        screws = [s[:1] for s in screws]
    return Coupling(code=f"{typ}{size}-{spacer}-{first[0]}-{second[0]}", part_type=typ, size=typ + size, spacer=spacer, d1=d1, d2=d2,
                    D=float(row["D"]), L=float(row["L"]), l=float(row["l"]), B=float(row["B"]), C=float(row["C"]), F=float(row["F"]),
                    M=row["M"], keyways=(_keyway(view["keyway1"], d1), _keyway(view["keyway2"], d2)), screws=tuple(screws),
                    source=row["source"], page=str(row["page"]))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["CPJ30-WH-8-10"]:
        print(parse(c))
