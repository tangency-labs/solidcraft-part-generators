"""MISUMI pipe rollers, bearing type (RORLA, RORLM, RORLS and the urethane types): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, printed pages 1158 and 1159.
Code: <type><D>[-T<T>]-<d>-L<L> or -LC<LC>; the urethane types need T. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI RORLA pipe rollers, bearing type"


def _load(name):
    return {str(r["key"]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")              # key: D-d
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
LININGS = str(DRAWING["linings"]).split("|")

# The same shapes of code as the templates of the design: numbers without leading zeros, required hyphens, one separator after a letter.
# D 30 has two bearings of bore 8; the page calls the wider one 8A.
N, S = r"([1-9][0-9]{0,3})", r"[ \-_/.]?"
BORE = rf"([1-9][0-9]{{0,3}}(?:{S}A)?)"
TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[0-9]))?([0-9].*)$", re.I)
WHOLE = re.compile(rf"^{N}(?:{S}T{S}([1-9][0-9]?))?-{BORE}-(LC|L){S}{N}$")
PLAIN = re.compile(rf"^{N}(?:{S}T{S}([1-9][0-9]?))?-{BORE}-{N}$")


@dataclass
class Roller:
    code: str
    part_type: str
    row: str               # the configuration row of the design
    pipe: int              # D, the outside of the pipe
    inner: float           # d1, the inside of the pipe
    seat: int              # D1, the bearing in the pipe
    width: int             # B, the bearing
    bore: int              # d, the bore of the bearing (8 for 8A)
    bearing: str
    lining: int            # T, 0 without one
    outer: int             # D + 2T
    length: int            # L or LC
    l_tolerance: str
    core_material: str
    surface: str
    hardness: str
    page: str
    source: str


def items(cell):
    return str(cell).split("|")


def spelled(cell):
    return ", ".join(items(cell))


def bores_of(column, size):
    """The d values with an inner pipe diameter in the material of that column of sizes.csv."""
    return [str(r["d"]) for r in SIZES.values() if str(r["D"]) == size and r[column] is not None]


def parts_of(found):
    """The groups of a code, the bore without the separator that may stand before its A."""
    size, lining, bore, *rest = found.groups("")
    return size, lining, re.sub(r"[ \-_/.]", "", bore), *rest


def page_of(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def spell(typ, size, lining, bore, kind, length):
    return f"{typ}{size}" + (f"-T{lining}" if lining else "") + f"-{bore}-{kind}{length}"


def size_fault(typ, size, bore):
    page, every = page_of(typ), list(dict.fromkeys(str(r["D"]) for r in SIZES.values()))
    if size not in every:
        return f"D {size} mm is not listed {page}; listed: {', '.join(every)}"
    if TYPES[typ]["sizes"] == "none":
        return f"{typ} is in the type table but in no availability table {page}"
    if size not in items(TYPES[typ]["sizes"]):
        return f"D {size} mm is not offered for {typ} {page}; offered: {spelled(TYPES[typ]['sizes'])}"
    bores = bores_of(TYPES[typ]["column"], size)
    if bore not in bores:
        return f"d {bore} mm is not offered for {typ} with D {size} mm {page}; offered: {', '.join(bores)}"
    return ""


def cut_fault(typ, size, bore, length):
    longest = int(items(SIZES[f"{size}-{bore}"]["lengths"])[-1])
    if not DRAWING["cut_min"] <= int(length) <= DRAWING["cut_max"]:
        return f"LC {length} mm is outside the printed range {DRAWING['cut_min']} to {DRAWING['cut_max']} mm {page_of(typ)}"
    if int(length) >= longest:
        return f"LC {length} mm is not shorter than {longest} mm, the longest L of D {size} mm {page_of(typ)}"
    return ""


def lining_fault(typ, size, lining, bore, kind, length):
    if TYPES[typ]["lined"] == "no":
        if not lining:
            return ""
        return f"T is not part of the code of {typ}, which has no lining {page_of(typ)}; order {spell(typ, size, '', bore, kind, length)}"
    if not lining:
        offers = " or ".join(spell(typ, size, t, bore, kind, length) for t in LININGS)
        return f"the lining thickness T is missing {page_of(typ)}; order {offers}"
    if lining not in LININGS:
        return f"T {lining} mm is not listed {page_of(typ)}; listed: {', '.join(LININGS)}"
    return ""


def fault_of(typ, size, lining, bore, kind, length):
    fault = size_fault(typ, size, bore)
    if fault:
        return fault
    if kind == "LC":
        fault = cut_fault(typ, size, bore, length)
    elif length not in items(SIZES[f"{size}-{bore}"]["lengths"]):
        fault = f"L {length} mm is not listed for D {size} mm {page_of(typ)}; listed: {spelled(SIZES[f'{size}-{bore}']['lengths'])}"
        if not cut_fault(typ, size, bore, length) and not lining_fault(typ, size, lining, bore, "LC", length):
            fault += f"; order {spell(typ, size, lining, bore, 'LC', length)}"
    return fault or lining_fault(typ, size, lining, bore, kind, length)


def problem(*code):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    fault = fault_of(*code)
    return f"{spell(*code)}: {fault}" if fault else ""


def _unknown(text):
    return f"`{text}` is not a {NAME} ordering code"


def parse(code: str, **opts) -> Roller:
    if opts:
        raise ValueError("MISUMI rollers have no order options")
    text = code.strip()
    m = TYPE.match(text)
    if not m:
        raise ValueError(_unknown(text.upper()))
    typ, rest = m[1].upper(), m[2].upper()
    if whole := WHOLE.match(rest):
        if message := problem(typ, *parts_of(whole)):
            raise ValueError(message)
        return _roller(typ, *parts_of(whole))
    if plain := PLAIN.match(rest):                       # the letter L is missing
        size, lining, bore, length = parts_of(plain)
        run = spell(typ, size, lining, bore, "", length)
        for kind in ("L", "LC"):
            if not problem(typ, size, lining, bore, kind, length):
                raise ValueError(f"{run}: did you mean {spell(typ, size, lining, bore, kind, length)}?")
        raise ValueError(_unknown(run))
    raise ValueError(_unknown(typ + rest))


def _roller(typ, size, lining, bore, kind, length):
    made, row = TYPES[typ], SIZES[f"{size}-{bore}"]
    thick = int(lining or 0)
    long = int(length)
    return Roller(code=spell(typ, size, lining, bore, kind, length), part_type=typ, row=f"{made['prefix']}-{size}-{bore}",
                  pipe=int(size), inner=row[made["column"]], seat=row["D1"], width=row["B"], bore=row["bore"], bearing=row["bearing"], lining=thick, outer=int(size) + 2 * thick,
                  length=long, l_tolerance=DRAWING["l_tolerance_long" if long > DRAWING["long_over"] else "l_tolerance"], core_material=made["core"],
                  surface=made["surface"], hardness=made["hardness"], page=str(made["page"]), source=made["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["RORLA50-20-L300"]:
        print(parse(c))
