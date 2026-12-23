"""MISUMI stepped spacers (DCL, MCL) and simultaneous grinding spacers (DWSS): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2322 "Simultaneous
Grinding Spacers" and p.2323 "Stepped Spacers".
Codes, as the part number examples print them: <type>-D<D>-V<V>-H<H>-T<T>-L<L> and <type>-D<D>-V<V>-L<L>.
All lengths are compared in tenths of a millimeter. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI DCL, MCL and DWSS spacers"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
STEPPED = _load("stepped.csv")
GRINDING = _load("grinding.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}

LETTERS = {"stepped": "DVHTL", "grinding": "DVL"}
NUMBER = re.compile(r"^(0|[1-9][0-9]{0,3})(?:\.([0-9]))?$")
_TYPES = "|".join(sorted(TYPES, key=len, reverse=True))
TYPE = re.compile(rf"^({_TYPES})(.*)$")
SEPARATOR = re.compile(rf"^({_TYPES})[ _/.](?=[A-Z0-9])")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Spacer:
    code: str
    part_type: str
    family: str             # "stepped" or "grinding"
    key: str                # the table row (D range)
    d: float
    v: float                # 0: no bore (grinding spacers only)
    h: float                # 0 for a grinding spacer
    t: float                # 0 for a grinding spacer
    length: float           # L; a stepped spacer is T + L long
    relief: bool            # the central relief of p.2323
    material: str
    surface: str
    hardness: str
    tolerances: str
    page: str
    source: str

    @property
    def total(self):
        return (round(10 * self.t) + round(10 * self.length)) / 10


def tenths(value):
    return round(10 * value)


def shown(value):
    """12 or 12.5, from tenths."""
    return f"{value // 10}" + (f".{value % 10}" if value % 10 else "")


def read_number(text):
    m = NUMBER.match(text)
    return 10 * int(m[1]) + int(m[2] or 0) if m else None


def problem(typ, texts):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    family = TYPES[typ]["family"]
    page = f"(2019 US catalog p.{TYPES[typ]['page']})"
    name = typ + "".join(f"-{letter}{text}" for letter, text in zip(LETTERS[family], texts))
    values = []
    for letter, text in zip(LETTERS[family], texts):
        value = read_number(text)
        if value is None:
            return f"{name}: {letter} {text} is not a number in 0.1 mm steps, such as 12 or 12.5 {page}"
        values.append(value)
    table = STEPPED if family == "stepped" else GRINDING
    d = values[0]
    if d % 5:
        return f"{name}: D {shown(d)} mm is not a 0.5 mm step; the nearest are {shown(d - d % 5)} and {shown(d - d % 5 + 5)} {page}"
    rows = [r for r in table.values() if tenths(r["d_min"]) <= d <= tenths(r["d_max"])]
    if not rows:
        low = min(tenths(r["d_min"]) for r in table.values())
        high = max(tenths(r["d_max"]) for r in table.values())
        return f"{name}: D {shown(d)} mm is outside the printed {shown(low)} to {shown(high)} mm {page}"
    row = rows[0]
    return (_stepped if family == "stepped" else _grinding)(typ, name, page, row, values)


def _stepped(typ, name, page, row, values):
    d, v, h, t, length = values
    low, high = tenths(row["v_min"]), min(tenths(row["v_max"]), d - tenths(row["v_gap"]))
    if v % 5 or not low <= v <= high:
        return (f"{name}: V {shown(v)} mm is not offered with D {shown(d)} mm: 0.5 mm steps from {shown(low)} to {shown(high)} "
                f"(printed {shown(tenths(row['v_min']))} to {shown(tenths(row['v_max']))} and V <= D - {row['v_gap']}) {page}")
    low = max(tenths(row["h_min"]), d + tenths(row["h_add_min"]))
    high = min(tenths(row["h_max"]), d + tenths(row["h_add_max"]))
    if h % 5 or not low <= h <= high:
        return (f"{name}: H {shown(h)} mm is not offered with D {shown(d)} mm: 0.5 mm steps from {shown(low)} to {shown(high)} "
                f"(printed {shown(tenths(row['h_min']))} to {shown(tenths(row['h_max']))} and D + {row['h_add_min']} <= H <= D + "
                f"{row['h_add_max']}) {page}")
    for letter, value, column in (("T", t, "t"), ("L", length, "l")):
        low, high = tenths(row[column + "_min"]), tenths(row[column + "_max"])
        if not low <= value <= high:
            return f"{name}: {letter} {shown(value)} mm is outside the printed {shown(low)} to {shown(high)} mm {page}"
    most = DRAWING["length_ratio"] * v
    if length + t > most:
        return (f"{name}: L + T is {shown(length + t)} mm, over V x {DRAWING['length_ratio']} = {shown(most)} mm; "
                f"the page prints L + T <= V x {DRAWING['length_ratio']} {page}")
    return ""


def _grinding(typ, name, page, row, values):
    d, v, length = values
    small = [tenths(row[c]) for c in ("v_solid", "v_small_1", "v_small_2")]
    low, high = tenths(row["v_from"]), tenths(row["v_max"])
    if v not in small and (v % 5 or not low <= v <= high):
        return (f"{name}: V {shown(v)} mm is not listed for D {shown(d)} mm: 0, 2, 2.6 or 0.5 mm steps from {shown(low)} "
                f"to {shown(high)} {page}")
    low, high = tenths(row["l_min"]), tenths(row["l_max"])
    if not low <= length <= high:
        return f"{name}: L {shown(length)} mm is outside the printed {shown(low)} to {shown(high)} mm for D {shown(d)} mm {page}"
    if typ == "DWSSS" and length < tenths(DRAWING["stainless_l_min"]):
        return f"{name}: L {shown(length)} mm is too short for DWSSS; the page prints L >= {DRAWING['stainless_l_min']} {page}"
    ends = [tenths(float(x)) for x in str(row["tier_l"]).split("|")]
    gaps = [tenths(float(x)) for x in str(row["tier_gap"]).split("|")]
    gap = next(g for end, g in zip(ends, gaps) if length <= end)
    if d - v < gap:
        return (f"{name}: D - V is {shown(d - v) if d >= v else '-' + shown(v - d)} mm; at L {shown(length)} mm the page prints "
                f"D - V >= {shown(gap)} {page}")
    most = DRAWING["length_ratio"] * v
    if v and length > most:          # V 0 has no bore, so the bore length condition has nothing to limit
        return (f"{name}: L {shown(length)} mm is over V x {DRAWING['length_ratio']} = {shown(most)} mm; "
                f"the page prints L <= V x {DRAWING['length_ratio']} {page}")
    # Asked last, so that the DWSS code it names is one the page does offer.
    if typ.startswith("DWSSK") and row["tool_steel"] != "yes":
        other = "DWSS" + typ[5:] + name[len(typ):]
        return (f"{name}: D {shown(d)} mm is not available in DWSSKB and DWSSKM; {other} is the 1045 carbon steel type "
                f"with the same surface treatment {page}")
    return ""


def parse(code: str, **opts) -> Spacer:
    if opts:
        raise ValueError("MISUMI DCL, MCL and DWSS spacers have no order options")

    def read(whole):
        m = TYPE.match(whole)
        family = TYPES[m[1]]["family"] if m else None
        parts = family and re.fullmatch("".join(rf"-{letter}([0-9.]{{1,6}})" for letter in LETTERS[family]), m[2])
        if not parts:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        return _spacer(m[1], parts.groups())

    # SolidCraft skips one separator after the type, so `DCLB D20-...` reads there like `DCLBD20-...`.
    text = SEPARATOR.sub(r"\1", code.strip().upper())
    return hyphen.parse(text, read, NotPrinted)


def _spacer(typ, texts):
    if message := problem(typ, texts):
        raise ValueError(message)
    kind = TYPES[typ]
    family = kind["family"]
    values = [read_number(x) for x in texts]
    code = typ + "".join(f"-{letter}{shown(x)}" for letter, x in zip(LETTERS[family], values))
    table = STEPPED if family == "stepped" else GRINDING
    row = next(r for r in table.values() if tenths(r["d_min"]) <= values[0] <= tenths(r["d_max"]))
    number = [x / 10 for x in values]
    relief = False
    if family == "stepped":
        d, v, h, t, length = number
        relief = (values[1] >= tenths(DRAWING["relief_v_min"]) and
                  values[3] + values[4] > DRAWING["relief_ratio"] * values[1])     # at exactly V x 4 the relief has no length
        limits = f"L {kind['l_upper']:+g}/{kind['l_lower']:+g}".replace("+0/", "0/").replace("/+0", "/0")
        tolerances = f"D h7, V H7, H 0/-0.2, T +-0.05, {limits} mm"
    else:
        d, v, length = number
        h = t = 0.0
        tolerances = "D 0/-0.2, V +0.3/+0.1, L +-0.05 mm"
    return Spacer(code=code, part_type=typ, family=family, key=row["key"], d=d, v=v, h=h, t=t, length=length, relief=relief,
                  material=kind["material"], surface=kind["surface"], hardness=kind["hardness"], tolerances=tolerances,
                  page=str(kind["page"]), source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["DCLS-D25.5-V12.5-H33.5-T10.7-L40.2", "DWSSS-D35.5-V12.5-L58.4"]:
        print(parse(c))
