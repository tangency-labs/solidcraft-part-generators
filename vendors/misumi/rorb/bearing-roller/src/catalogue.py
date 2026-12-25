"""MISUMI rollers with bearings, straight and crowned, L 15 to 100 (RORB to ROFRTS): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, printed page 1148 (types, drawings, sizes) and page 1149 (examples, availability, alterations).
Code: <type><No>-<L>[-<alteration>]. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI RORB roller with bearings"


def _load(name):
    return {str(r["key"]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")              # key: <group of types>-<size as ordered>
ALTERATIONS = _load("alterations.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}

# The same shapes of code as the templates of the designs: numbers without leading zeros, required hyphens, one separator after the type.
SIZE, ALT = r"([1-9][0-9]{0,3}(?:[ \-_/.]?A)?)", r"([A-Z0-9][A-Z0-9\-]{0,11})"
TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[0-9]))?([0-9].*)$", re.I)
WHOLE = re.compile(rf"^{SIZE}-([1-9][0-9]{{0,3}})(?:-{ALT})?$")
GLUED = re.compile(rf"^{SIZE}-([1-9][0-9]{{0,3}})[ _/.]?({'|'.join(ALTERATIONS)})$")
RUN = re.compile(rf"^([1-9][0-9]{{0,9}})(?:-{ALT})?$")


@dataclass
class Roller:
    code: str
    part_type: str
    row: str               # the configuration row of the design
    outer: int             # D
    core: int              # diameter of the core: D, or D less two linings
    lining: int            # thickness of the lining at the middle of the roller, 0 without one
    crown: float           # 0.3 on a crowned roller, else 0
    bore: int              # d, the bore of the bearings
    seat: int              # D1, the outside of the bearings and their seats in the core
    width: int             # B, the bearings
    inner: int             # dh, the hole between the bearings
    bearing: str
    length: int            # L
    alteration: str
    l_tolerance: str
    core_material: str
    surface: str
    hardness: str
    bearing_material: str
    page: str
    source: str


def items(cell):
    return str(cell).split("|")


def spelled(cell):
    return ", ".join(items(cell))


def page_of(row):
    return f"(2019 US catalog p.{row['page']})"


def spell(typ, size, length, alt):
    return f"{typ}{size}-{length}" + (f"-{alt}" if alt else "")


BOTH_PAGES = "(2019 US catalog pp.1148-1149)"


def size_fault(typ, size, length):
    kind = TYPES[typ]
    page = page_of(kind)
    if size not in items(kind["sizes"]):
        return f"No. {size} is not offered for {typ} {page}; offered: {spelled(kind['sizes'])}"
    row = SIZES[f"{kind['group']}-{size}"]
    if row["lengths"] is None:
        low, high = row["l_min"], row["l_max"]
        if not low <= int(length) <= high:
            return f"L {length} mm is outside the range {low} to {high} mm that both pages print for {typ}{size} {BOTH_PAGES}"
    elif length not in items(row["lengths"]):
        return f"L {length} mm is not listed for {typ}{size} {page}; listed: {spelled(row['lengths'])}"
    return ""


def alteration_fault(typ, alt):
    if not alt:
        return ""
    if alt not in ALTERATIONS:
        page = page_of(next(iter(ALTERATIONS.values())))
        return f"alteration {alt} is not printed {page}; printed, one per code: {', '.join(ALTERATIONS)}"
    row = ALTERATIONS[alt]
    if typ not in items(row["types"]):
        return f"{alt} is not offered for {typ} {page_of(row)}; {row['why_not']}"
    return ""


def problem(typ, size, length, alt):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = spell(typ, size, length, alt)
    fault = size_fault(typ, size, length)
    if fault:
        other = TYPES[typ]["pair"]          # the type printed for the same roller with the other choice of lengths
        if other != "none" and not size_fault(other, size, length) and not alteration_fault(other, alt):
            fault += f"; offered: {spell(other, size, length, alt)}"
        return f"{name}: {fault}"
    fault = alteration_fault(typ, alt)
    return f"{name}: {fault}" if fault else ""


def _unknown(text):
    return f"`{text}` is not a {NAME} ordering code"


def _suggest(typ, run, alt):
    """The hyphen before L is missing: every code the page offers with it, in the order of its place."""
    tries = [(run[:i], run[i:]) for i in range(1, len(run))]
    found = [spell(typ, *t, alt) for t in tries if not t[1].startswith("0") and not problem(typ, *t, alt)]
    whole = f"{typ}{run}" + (f"-{alt}" if alt else "")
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
        size, length, alt = whole.groups("")
        size = re.sub(r"[^0-9A]", "", size)
        if message := problem(typ, size, length, alt):
            raise ValueError(message)
        return _roller(typ, size, length, alt)
    if glued := GLUED.match(rest):
        size, length, alt = glued.groups()
        size = re.sub(r"[^0-9A]", "", size)
        run = f"{typ}{size}-{length}{alt}"
        if problem(typ, size, length, alt):
            raise ValueError(_unknown(run))
        raise ValueError(f"{run}: did you mean {spell(typ, size, length, alt)}?")
    if run := RUN.match(rest):
        raise ValueError(_suggest(typ, *run.groups("")))
    raise ValueError(_unknown(typ + rest))


def _roller(typ, size, length, alt):
    kind = TYPES[typ]
    row = SIZES[f"{kind['group']}-{size}"]
    lined, crowned = kind["lined"] == "yes", kind["shape"] == "crowned"
    lining = DRAWING["lining"] if lined else 0
    return Roller(code=spell(typ, size, length, alt), part_type=typ, row=f"{kind['prefix']}-{size}", outer=row["D"], core=row["D"] - 2 * lining, lining=lining,
                  crown=DRAWING["crown"] if crowned else 0, bore=row["d"], seat=row["D1"], width=row["B"], inner=row["dh"], bearing=row["bearing"], length=int(length),
                  alteration=alt, l_tolerance=DRAWING["l_tolerance"], core_material=kind["core"], hardness=kind["hardness"],
                  surface=ALTERATIONS["UDC"]["becomes"] if alt == "UDC" else kind["surface"],
                  bearing_material=ALTERATIONS["SB"]["becomes"] if alt == "SB" else kind["bearing"], page=str(kind["page"]), source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["RORUS40-30"]:
        print(parse(c))
