"""MISUMI milled plastic rollers with bearings, straight and double flanged (RORPOS, RORPOWF and 10 other types): ordering-code parser and dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, printed pages 1152 and 1153.
Codes: straight <type><No.>-L<L>; double flanged <type><No.>-D<D>-L<L>-E<E>-G<G>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI RORPOS plastic roller with bearings"


def _load(name):
    return {str(r["key"]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")              # key: S-<No.> straight, F-<No.> double flanged

# The same shapes of code as the templates of the designs: numbers without leading zeros, required hyphens, one separator after a letter.
N, S = r"([1-9][0-9]{0,3})", r"[ \-_/.]?"
TYPE = re.compile(rf"^({'|'.join(TYPES)})(?:[ \-_/.](?=[0-9]))?([0-9].*)$", re.I)
STRAIGHT = re.compile(rf"^{N}(?:-{N})?-L{S}{N}$")
STRAIGHT_PLAIN = re.compile(rf"^{N}(?:-{N})?-{N}$")
FLANGED = re.compile(rf"^{N}-D{S}{N}-L{S}{N}-E{S}{N}-G{S}{N}$")
FLANGED_PLAIN = re.compile(rf"^{N}-{N}-{N}-{N}-{N}$")


@dataclass
class Roller:
    code: str
    part_type: str
    row: str               # the configuration row of the design
    flanged: bool
    barrel: int            # D
    outer: int             # F of a flanged roller, else D
    near: int              # E, the flange at x = 0; 0 without flanges
    far: int               # G, the flange at the other end; 0 without flanges
    barrel_length: int     # L: between the flanges, or the whole straight roller
    length: int            # E + L + G
    bore: int              # d, the bore of the bearings
    seat: int              # D1, the outside of the bearings and their seats
    width: int             # B, the bearings
    inner: int             # dh, the hole between the bearings
    bearing: str
    bearing_material: str
    material: str
    page: str
    source: str


def items(cell):
    return str(cell).split("|")


def spell(typ, size, given):
    """`given`: (letter, value) pairs in the order of the code; an empty letter where the code has none."""
    return f"{typ}{size}" + "".join(f"-{letter}{value}" for letter, value in given)


def problem(typ, size, given):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    kind, name = TYPES[typ], spell(typ, size, given)
    page = f"(2019 US catalog p.{kind['page']})"
    if size not in items(kind["sizes"]):
        return f"{name}: No. {size} is not listed for {typ} {page}; listed: {', '.join(items(kind['sizes']))}"
    row = SIZES[f"{kind['group']}-{size}"]
    for letter, value in given:
        low, high = row[f"{letter}_min"], row[f"{letter}_max"]
        if not low <= int(value) <= high:
            return f"{name}: {letter} {value} mm is outside the printed range {low} to {high} mm of {typ}{size} {page}"
    return ""


def _unknown(text):
    return f"`{text}` is not a {NAME} ordering code"


def _letters_missing(typ, size, letters, values):
    run, given = spell(typ, size, [("", v) for v in values]), list(zip(letters, values))
    if problem(typ, size, given):
        return _unknown(run)
    return f"{run}: did you mean {spell(typ, size, given)}?"


def parse(code: str, **opts) -> Roller:
    if opts:
        raise ValueError("MISUMI rollers have no order options")
    text = code.strip()
    m = TYPE.match(text)
    if not m:
        raise ValueError(_unknown(text.upper()))
    typ, rest = m[1].upper(), m[2].upper()
    flanged = TYPES[typ]["group"] == "F"
    if flanged:
        letters = "DLEG"
        if whole := FLANGED.match(rest):
            size, *values = whole.groups()
        elif plain := FLANGED_PLAIN.match(rest):
            size, *values = plain.groups()
            raise ValueError(_letters_missing(typ, size, letters, values))
        else:
            raise ValueError(_unknown(typ + rest))
    else:
        letters = "L"
        whole = STRAIGHT.match(rest) or STRAIGHT_PLAIN.match(rest)
        if not whole:
            raise ValueError(_unknown(typ + rest))
        size, values = whole[1] + (f"-{whole[2]}" if whole[2] else ""), [whole[3]]
        if "L" not in rest:
            raise ValueError(_letters_missing(typ, size, letters, values))
    given = list(zip(letters, values))
    if message := problem(typ, size, given):
        raise ValueError(message)
    return _roller(typ, size, given)


def _roller(typ, size, given):
    kind, sent = TYPES[typ], {letter: int(value) for letter, value in given}
    row = SIZES[f"{kind['group']}-{size}"]
    flanged = kind["group"] == "F"
    barrel, near, far = (sent["D"], sent["E"], sent["G"]) if flanged else (row["outer"], 0, 0)
    return Roller(code=spell(typ, size, given), part_type=typ, row=f"{kind['group']}-{size}", flanged=flanged, barrel=barrel, outer=row["outer"], near=near, far=far,
                  barrel_length=sent["L"], length=near + sent["L"] + far, bore=row["d"], seat=row["D1"], width=row["B"], inner=row["dh"], bearing=row["bearing"],
                  bearing_material=kind["bearing"], material=kind["material"], page=str(kind["page"]), source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["RORPOWF80-D60-L90-E10-G10"]:
        print(parse(c))
