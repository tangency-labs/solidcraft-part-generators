"""MISUMI straight rollers with set screw holes (RONUS to ROENHA): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, printed page 1154.
Code: <type><D>-<d>-<L>[-T<T>][-UDC]; the types with a selectable lining thickness need T. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI RONUS, ROEKUS and ROENUS rollers with set screw holes"


def _load(name):
    return {str(r["key"]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")              # key: the size table (fixed or thick) and D
ALTERATIONS = _load("alterations.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
DRILLS = {k: r["drill"] for k, r in _load("drills.csv").items()}
ROWS = [{**row, "d": d, "t": t} for row in SIZES.values() for d in str(row["bores"]).split("|") for t in str(row["linings"]).split("|")]

# The same shapes of code as the templates of the design: numbers without leading zeros, required hyphens, one separator after a letter.
N, S, UDC = r"([1-9][0-9]{0,3})", r"[ \-_/.]?", "|".join(ALTERATIONS)
TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[0-9]))?([0-9].*)$", re.I)
WHOLE = re.compile(rf"^{N}-{N}-{N}(?:-T{S}([1-9][0-9]?))?(?:-({UDC}))?$")
LOOSE = re.compile(rf"^{N}-{N}-{N}(?:{S}T{S}([1-9][0-9]?))?(?:{S}({UDC}))?$")
OTHER = re.compile(rf"^{N}-{N}-{N}(?:-T{S}([1-9][0-9]?))?-([A-Z0-9][A-Z0-9\-]{{0,11}})$")
RUNS = re.compile(rf"^([1-9][0-9]{{0,9}})-([1-9][0-9]{{0,9}})(?:-T{S}([1-9][0-9]?))?(?:-({UDC}))?$")


@dataclass
class Roller:
    code: str
    part_type: str
    row: str               # the configuration row of the design
    outer: int             # D, over the lining
    bore: int              # d
    length: int            # L, the lining
    lining: int            # T
    core: int              # D - 2T
    collar: int            # B, the bare end of the core
    ends: int              # 1 or 2: how many ends are bare and have set screw holes
    thread: str
    total: int             # L + B or L + 2B, the core
    alteration: str
    relief: bool
    core_material: str
    surface: str
    hardness: str
    page: str
    source: str

    @property
    def stations(self):
        """x of the set screw holes: B/2 from each bare end."""
        return [self.collar / 2, self.total - self.collar / 2][:self.ends]


def items(cell):
    return str(cell).split("|")


def spelled(cell):
    return ", ".join(items(cell))


def page_of(row):
    return f"(2019 US catalog p.{row['page']})"


def spell(typ, size, bore, length, lining, alt):
    return f"{typ}{size}-{bore}-{length}" + (f"-T{lining}" if lining else "") + (f"-{alt}" if alt else "")


def sizes_of(group):
    return [str(row["D"]) for row in SIZES.values() if row["group"] == group]


def fault_of(typ, size, bore, length, lining, alt):
    kind = TYPES[typ]
    page = page_of(kind)
    row = SIZES.get(f"{kind['group']}-{size}")
    if row is None:
        return f"D {size} mm is not listed for {typ} {page}; listed: {', '.join(sizes_of(kind['group']))}"
    if bore not in items(row["bores"]):
        return f"d {bore} mm is not listed for D {size} mm {page}; listed: {spelled(row['bores'])}"
    if length not in items(row["lengths"]):
        return f"L {length} mm is not listed for D {size} mm {page}; listed: {spelled(row['lengths'])}"
    if alt and typ not in items(ALTERATIONS.get(alt, {"types": ""})["types"]):
        if alt not in ALTERATIONS:
            return f"alteration {alt} is not printed {page}; printed: {', '.join(ALTERATIONS)}"
        return f"{alt} is not offered for {typ} {page}; offered for: {spelled(ALTERATIONS[alt]['types'])}"
    if kind["group"] == "fixed":
        if lining:
            return f"T is not part of the code of {typ}, whose lining is always {row['linings']} mm thick {page}; order {spell(typ, size, bore, length, '', alt)}"
    elif not lining:
        offers = " or ".join(spell(typ, size, bore, length, t, alt) for t in items(row["linings"]))
        return f"the lining thickness T is missing {page}; order {offers}"
    elif lining not in items(row["linings"]):
        return f"T {lining} mm is not listed for D {size} mm {page}; listed: {spelled(row['linings'])}"
    return ""


def problem(*code):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    fault = fault_of(*code)
    return f"{spell(*code)}: {fault}" if fault else ""


def _unknown(text):
    return f"`{text}` is not a {NAME} ordering code"


def _suggest(typ, a, b, lining, alt):
    """One hyphen between the numbers is missing: every code the page offers after one more hyphen, in the order of its place."""
    tries = [(a[:i], a[i:], b) for i in range(1, len(a))] + [(a, b[:i], b[i:]) for i in range(1, len(b))]
    found = [spell(typ, *t, lining, alt) for t in tries if not any(x.startswith("0") for x in t) and not problem(typ, *t, lining, alt)]
    whole = f"{typ}{a}-{b}" + (f"-T{lining}" if lining else "") + (f"-{alt}" if alt else "")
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
        if message := problem(typ, *whole.groups("")):
            raise ValueError(message)
        return _roller(typ, *whole.groups(""))
    if loose := LOOSE.match(rest):
        size, bore, length, lining, alt = loose.groups("")
        run = f"{typ}{size}-{bore}-{length}" + (f"T{lining}" if lining else "") + alt
        if problem(typ, *loose.groups("")):
            raise ValueError(_unknown(run))
        raise ValueError(f"{run}: did you mean {spell(typ, *loose.groups(''))}?")
    if other := OTHER.match(rest):
        raise ValueError(problem(typ, *other.groups("")))
    if runs := RUNS.match(rest):
        raise ValueError(_suggest(typ, *runs.groups("")))
    raise ValueError(_unknown(typ + rest))


def _roller(typ, size, bore, length, lining, alt):
    kind = TYPES[typ]
    row = SIZES[f"{kind['group']}-{size}"]
    thick = int(lining or row["linings"])
    total = int(length) + kind["ends"] * row["collar"]
    return Roller(code=spell(typ, size, bore, length, lining, alt), part_type=typ, row=f"{kind['prefix']}-{size}-{bore}-{thick}", outer=int(size),
                  bore=int(bore), length=int(length), lining=thick, core=int(size) - 2 * thick, collar=row["collar"], ends=kind["ends"], thread=row["tap"],
                  total=total, alteration=alt, relief=total > 2 * DRAWING["bore_land"] * int(bore), core_material=kind["core"],
                  surface=kind["surface"], hardness=kind["hardness"], page=str(kind["page"]), source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["ROEKUA50-15-80-T10"]:
        print(parse(c))
