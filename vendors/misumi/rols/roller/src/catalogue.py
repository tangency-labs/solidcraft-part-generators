"""MISUMI rollers, straight and crowned, L 15 to 100 (ROLB to ROFCUA): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, printed page 1142 (types, drawings, sizes) and page 1143 (example, alterations).
Code: <type><D>-<d>-<L>[-<alteration>]. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI ROLS roller"


def _load(name):
    return {str(r["key"]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
ALTERATIONS = _load("alterations.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
PAIRS = [{**row, "D": size, "d": bore} for size, row in SIZES.items() for bore in str(row["bores"]).split("|")]   # one row per D and d
DRILLS = {k: r["drill"] for k, r in _load("drills.csv").items()}

# The same shapes of code as the templates of the designs: numbers without leading zeros, required hyphens, one separator after the type.
TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[0-9]))?([0-9].*)$", re.I)
WHOLE = re.compile(r"^([1-9][0-9]{0,3})-([1-9][0-9]{0,3})-([1-9][0-9]{0,3})(?:-([A-Z0-9][A-Z0-9\-]{0,11}))?$")
GLUED = re.compile(rf"^([1-9][0-9]{{0,3}})-([1-9][0-9]{{0,3}})-([1-9][0-9]{{0,3}})[ _/.]?({'|'.join(ALTERATIONS)})$")
RUNS = re.compile(r"^([1-9][0-9]{0,9})-([1-9][0-9]{0,9})(?:-([A-Z0-9][A-Z0-9\-]{0,11}))?$")


@dataclass
class Roller:
    code: str
    part_type: str
    row: str               # the configuration row of the design
    outer: int             # D
    bore: int              # d
    length: int            # L
    alteration: str
    shape: str             # straight or crowned
    lined: bool
    core: int              # diameter of the core: D, or D less two linings
    lining: int            # thickness of the lining at the middle of the roller, 0 without one
    crown: float           # 0.3 on a crowned roller, else 0
    relief: bool           # longer than 4 x d: the relief between the two H7 lengths is drawn
    thread: str            # M3, M4 or M5, "" without tapped holes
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


def page_of(row):
    return f"(2019 US catalog p.{row['page']})"


def spell(typ, size, bore, length, alt):
    return f"{typ}{size}-{bore}-{length}" + (f"-{alt}" if alt else "")


def size_fault(typ, size, bore, length):
    kind = TYPES[typ]
    page = page_of(kind)
    row = SIZES.get(size)
    if row is None:
        return f"D {size} mm is not listed {page}; listed: {', '.join(SIZES)}"
    if size not in items(kind["sizes"]):
        return f"D {size} mm is not offered for {typ} {page}; offered: {spelled(kind['sizes'])}"
    if bore not in items(row["bores"]):
        return f"d {bore} mm is not listed for D {size} mm {page}; listed: {spelled(row['bores'])}"
    if kind["lengths"] == "configurable":
        low, high = row["l_min"], row["l_max"]
        if not low <= int(length) <= high:
            return f"L {length} mm is outside the printed range {low} to {high} mm for D {size} mm {page}"
    elif length not in items(row["lengths"]):
        return f"L {length} mm is not listed for D {size} mm {page}; listed: {spelled(row['lengths'])}"
    return ""


def alteration_fault(typ, alt):
    if not alt:
        return ""
    if alt not in ALTERATIONS:
        page = page_of(next(iter(ALTERATIONS.values())))
        return f"alteration {alt} is not printed {page}; printed, one per code: {', '.join(ALTERATIONS)}"
    row = ALTERATIONS[alt]
    if typ not in items(row["types"]):
        return f"{alt} is not offered for {typ} {page_of(row)}; offered for: {spelled(row['types'])}"
    return ""


def problem(typ, size, bore, length, alt):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = spell(typ, size, bore, length, alt)
    fault = size_fault(typ, size, bore, length)
    if fault:
        other = TYPES[typ]["pair"]          # the type printed for the same roller with the other choice of lengths
        if other != "none" and not size_fault(other, size, bore, length) and not alteration_fault(other, alt):
            fault += f"; offered: {spell(other, size, bore, length, alt)}"
        return f"{name}: {fault}"
    fault = alteration_fault(typ, alt)
    return f"{name}: {fault}" if fault else ""


def _unknown(text):
    return f"`{text}` is not a {NAME} ordering code"


def _suggest(typ, a, b, alt):
    """One hyphen is missing: every code the page offers after one more hyphen, in the order of its place."""
    tries = [(a[:i], a[i:], b) for i in range(1, len(a))] + [(a, b[:i], b[i:]) for i in range(1, len(b))]
    tail = f"-{alt}" if alt else ""
    found = [spell(typ, *t, alt) for t in tries if not any(x.startswith("0") for x in t) and not problem(typ, *t, alt)]
    whole = f"{typ}{a}-{b}{tail}"
    if not found:
        return _unknown(whole)
    names = " or ".join(filter(None, [", ".join(found[:-1]), found[-1]]))
    return f"{whole}: did you mean {names}?"


def parse(code: str, **opts) -> Roller:
    if opts:
        raise ValueError("MISUMI rollers have no order options")
    text = code.strip()
    m = TYPE.match(text)
    if not m:
        raise ValueError(_unknown(text.upper()))
    typ, rest = m[1].upper(), m[2].upper()
    if whole := WHOLE.match(rest):
        size, bore, length, alt = whole.groups("")
        if message := problem(typ, size, bore, length, alt):
            raise ValueError(message)
        return _roller(typ, size, bore, length, alt)
    if glued := GLUED.match(rest):
        size, bore, length, alt = glued.groups()
        run = f"{typ}{size}-{bore}-{length}{alt}"
        if problem(typ, size, bore, length, alt):
            raise ValueError(_unknown(run))
        raise ValueError(f"{run}: did you mean {spell(typ, size, bore, length, alt)}?")
    if runs := RUNS.match(rest):
        raise ValueError(_suggest(typ, *runs.groups("")))
    raise ValueError(_unknown(typ + rest))


def _roller(typ, size, bore, length, alt):
    kind, row = TYPES[typ], SIZES[size]
    outer, d, long = int(size), int(bore), int(length)
    lined = kind["lined"] == "yes"
    lining = DRAWING["lining"] if lined else 0
    tapped = kind["tapped"] == "yes" or alt == "MC"
    name = ("U" if lined else "C") + f"-{size}-{bore}" + ("-MC" if alt == "MC" else "")
    crowned = kind["shape"] == "crowned"
    return Roller(code=spell(typ, size, bore, length, alt), part_type=typ, row=name, outer=outer, bore=d, length=long, alteration=alt,
                  shape=kind["shape"], lined=lined, core=outer - 2 * lining, lining=lining, crown=DRAWING["crown"] if crowned else 0,
                  relief=long > 2 * DRAWING["bore_land"] * d, thread=row["tap"] if tapped else "",
                  l_tolerance=DRAWING["l_tolerance"], core_material=kind["core"], surface=kind["surface"],
                  hardness=kind["hardness"], page=str(kind["page"]), source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["ROUS50-12-30-MC"]:
        print(parse(c))
