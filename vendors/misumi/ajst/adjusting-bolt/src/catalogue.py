"""MISUMI adjusting bolts (AJST, AJSTC, AJSTR, AJKTN, AJSTK and their material and fine thread types): ordering-code parser and dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1710 (AJST and AJSTC tables) and
p.1711 (AJSTR, AJKTN and AJSTK tables). Code: <type><M>-<L>, L in 5 mm steps. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI AJST, AJSTC, AJSTR, AJKTN and AJSTK adjusting bolt"
DESIGNS = {"AJST": "ajst-hex-head", "AJSTC": "ajst-hex-head", "AJSTR": "ajst-hex-head", "AJKTN": "ajst-knob", "AJSTK": "ajst-knob"}


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = {family: _load(family.lower() + ".csv") for family in DESIGNS}
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
SHOULDER = {k: r["shoulder_d"] for k, r in _load("shoulder.csv").items()}

# SolidCraft takes one separator between the type and M, and ignores case; the hyphen before L is part of the code.
TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9]{1,3})-([0-9][0-9.]{0,5})$")
LETTERS = re.compile(r"^([A-Z]+)-?(.*)$")
LENGTH = re.compile(r"^[1-9][0-9]*$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Bolt:
    code: str
    part_type: str
    family: str
    design: str
    m: int
    length: int
    fine: bool
    pitch: float | None            # None: AJSTK, the page prints "coarse thread" and no pitch
    row: dict = field(repr=False)  # the printed size row, by printed letter
    d_limits: tuple = ()
    D_limits: tuple = ()
    T_limits: tuple = ()
    shoulder_l: int = 0            # printed 1 or 5; 0 with a hexagon head
    shoulder_d: float = 0          # scaled from the drawing
    material: str = ""
    surface: str = ""
    page: str = ""
    source: str = ""


def offered(family, m):
    """The types of the family that the page offers in size M: the dots of its table, or every type when the table has none."""
    dots = SIZES[family][m].get("offered")
    return dots.split("|") if dots else [t for t, r in TYPES.items() if r["family"] == family]


def sizes_of(typ):
    family = TYPES[typ]["family"]
    return [m for m in SIZES[family] if typ in offered(family, m)]


def instead(typ, m):
    """The types to order instead of one with a dash: those with the same thread, else those with the other one."""
    there = offered(TYPES[typ]["family"], m)
    same = [t for t in there if TYPES[t]["thread"] == TYPES[typ]["thread"]]
    return same or there


def problem(typ, m, length):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    kind = TYPES[typ]
    family, page = kind["family"], f"(2019 US catalog p.{kind['page']})"
    name = f"{typ}{m}-{length}"
    if m not in SIZES[family]:
        return f"{name}: M{m} is not listed for {typ} {page}; listed: {', '.join(sizes_of(typ))}"
    if not LENGTH.match(length):
        return f"{name}: L {length} is not a whole number of millimeters, such as 25 {page}"
    low, high, value = SIZES[family][m]["l_min"], SIZES[family][m]["l_max"], int(length)
    if not low <= value <= high:
        return f"{name}: L {length} mm is outside the printed range {low} to {high} mm for M{m} {page}"
    if value % 5:
        below = value - value % 5
        return f"{name}: L is offered in 5 mm steps {page}; did you mean {typ}{m}-{below} or {typ}{m}-{below + 5}?"
    if typ not in offered(family, m):
        return f"{name}: M{m} is not offered as {typ} {page}; offered: {', '.join(f'{t}{m}-{length}' for t in instead(typ, m))}"
    return ""


def parse(code: str, **opts) -> Bolt:
    if opts:
        raise ValueError("MISUMI adjusting bolts have no order options")
    text = code.strip()
    if not (found := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = found[1].upper(), found[2].upper()
    split = LETTERS.match(rest)
    if split and typ + split[1] in TYPES and _design(typ + split[1]) == _design(typ):      # AJST-MF8-25: the type itself has a hyphen
        whole, tail = typ + split[1], split[2]
        if (parts := REST.match(tail)) and not problem(whole, *parts.groups()):
            raise NotPrinted(f"{typ}-{rest}: did you mean {whole}{tail}?")
        typ, rest = whole, tail

    def read_code(whole):
        """`whole` is the type and the rest; the type is known, so its letters are never read as another type."""
        parts = REST.match(whole[len(typ):]) if whole.startswith(typ) else None
        if not parts:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        return _bolt(typ, *parts.groups())

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _pitch(cell):
    """0.75 of the printed cell "8 x 0.75"; None when the table prints no pitch."""
    return float(cell.split(" x ")[1]) if cell else None


def _design(typ):
    return DESIGNS[TYPES[typ]["family"]]


def _bolt(typ, m, length):
    if message := problem(typ, m, length):
        raise ValueError(message)
    kind = TYPES[typ]
    family = kind["family"]
    row = SIZES[family][m]

    def limits(letter):
        return tuple(round(row[letter] + DRAWING[f"{letter}_{end}"], 6) for end in ("lower", "upper"))
    return Bolt(code=f"{typ}{m}-{length}", part_type=typ, family=family, design=DESIGNS[family], m=row["key"], length=int(length),
                fine=kind["thread"] == "fine", pitch=_pitch(row.get(kind["thread"])), row=row, d_limits=limits("d"), D_limits=limits("D"),
                T_limits=limits("T"), shoulder_l=DRAWING.get(f"shoulder_{family}", 0), shoulder_d=SHOULDER.get(f"{family}-{m}", 0),
                material=kind["material"], surface=kind["surface"], page=str(kind["page"]), source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["AJST8-25", "AJKTN10-80"]:
        print(parse(c))
