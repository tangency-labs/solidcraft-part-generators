"""MISUMI pipes (PISS, PISK, PISN, PIPS): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2497. Public catalog pages only;
no MISUMI CAD. Codes: <type><D>-<V>-<L>, with -LKC for the tighter length tolerance, -MC or -WMC for the fixed thread,
and PIPS<D>-<t>-<L> without alterations.

Letters. L runs from end face to end face, D is the outside, V the bore of PISS, PISK and PISN, t the wall of PIPS. C is the chamfer on the
outside edge of both ends of PIPS.
MC is at the left end, WMC at both ends, each 2M deep; M is fixed by the D/V alteration cell.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI pipe"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
ENDS = _load("ends.csv")
TAPPED = _load("tapped_sizes.csv")
TAPS = _load("taps.csv")

NAMES = "|".join(sorted(TYPES, key=len, reverse=True))
HYPHEN = re.compile(rf"({NAMES})-([A-Z0-9][A-Z0-9.\-]{{0,39}})")
JOINED = re.compile(rf"({NAMES})(?:[ _/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{{0,39}})")
REST = re.compile(r"([1-9][0-9]?)-([0-9]{1,2}(?:\.[0-9])?)-([1-9][0-9]{0,3})(?:-([A-Z0-9]+(?:-[A-Z0-9]+)*))?")


@dataclass
class Pipe:
    code: str
    type: str
    D: float
    V: float               # printed bore, 0 for PIPS
    t: float               # printed wall, 0 for the others
    length: float
    outer: float           # as drawn: the middle of the printed limits of D
    bore: float            # as drawn: the middle of the printed limits of V, or D - 2t
    chamfer: float         # 0 where the page only says "C0.5 or less"
    close: bool            # LKC
    end: str = ""          # MC at the left, WMC at both ends
    thread: str = ""
    drill: float = 0.0     # unprinted usual drill, never a checked dimension
    bores: list = field(default_factory=list)  # (name, low x, high x) of each thread
    material: str = ""
    surface: str = ""
    source: str = ""
    page: str = ""


def split(text, by="|"):
    return [item for item in text.split(by) if item]


def cite(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def second(typ):
    return TYPES[typ]["second"]


def offered(typ):
    return [r["D"] for r in SIZES.values() if r["second"] == second(typ)]


def form(typ):
    return f"{typ}<D>-<V>-<L>" if second(typ) == "bore" else f"{typ}<D>-<t>-<L>"


def example(typ):
    return f"{typ}20-10-400" if second(typ) == "bore" else f"{typ}4-1-125"


def problem(typ, size, inner, length, ending, number):
    """Why the code is refused, or "". generator.rhai gives the same words."""
    page, letter = cite(typ), "V" if second(typ) == "bore" else "t"
    if size not in offered(typ):
        return f"{number}: D {size} mm is not offered for {typ} {page}; offered: {', '.join(offered(typ))}"
    row = SIZES[f"{second(typ)}-{size}"]
    if second(typ) == "bore" and size == "25" and inner == "6":
        return f"{number}: V 6 is printed in the alteration table but absent from all three size tables for D 25 mm {page}; use the offered V 8: {typ}25-8-{length}" + (f"-{ending}" if ending else "")
    if inner not in split(row["offered"]):
        return f"{number}: {letter} {inner} mm is not offered for {typ}{size} {page}; offered: {', '.join(split(row['offered']))}"
    if not int(row["l_min"]) <= length <= int(row["l_max"]):
        return f"{number}: L {length} mm is outside the printed range {row['l_min']} to {row['l_max']} mm for {typ}{size} {page}"
    if typ == "PIPS" and inner == "0.5":
        return f"{number}: the printed chamfer C0.5 on a wall of t 0.5 mm leaves no end face {page}, so this wall is not modeled; the next one is {typ}{size}-1-{length}"
    plain = f"{typ}{size}-{inner}-{length}"
    if ending.startswith(("MC", "WMC")) and ending not in ("MC", "WMC") and "-" not in ending:
        right = "WMC" if ending.startswith("WMC") else "MC"
        return f"{number}: the thread is fixed by D and V, not a number after {right} {page}; write {plain}-{right}"
    if "-" in ending:
        return f"{number}: combined alterations are not printed {page}; choose one of MC, WMC or LKC"
    if ending not in ("", "MC", "WMC", "LKC"):
        return f"{number}: alteration {ending} is not printed {page}; choose MC, WMC or LKC"
    if ending in ("MC", "WMC"):
        tap = TAPPED.get(f"{size}-{inner}")
        if not tap or tap["offered"] != "yes":
            return f"{number}: {ending} is not offered for D {size}, V {inner} {page}; without it: {plain}"
        depth = int(tap["M"]) * int(tap["depth_factor"])
        reach = depth * (2 if ending == "WMC" else 1)
        if length <= reach:
            return f"{number}: {ending} needs L greater than {reach} mm to leave separate thread ends {page}; through threads are not printed; without it: {plain}"
    if ending == "LKC" and not 100 <= length <= 500:
        return f"{number}: LKC is printed for L 100 to 500 mm {page}; without it: {typ}{size}-{inner}-{length}"
    return ""


def middle(row, name):
    return (float(row[name + "_lower"]) + float(row[name + "_upper"])) / 2 if row[name + "_lower"] else 0.0


def parse(code: str, **opts) -> Pipe:
    if opts:
        raise ValueError("MISUMI pipes have no order options")
    text = code.strip().upper()
    if not (found := HYPHEN.fullmatch(text) or JOINED.fullmatch(text)):
        raise ValueError(f"`{text}` is not a {FAMILY} ordering code")
    typ, rest = found.groups()
    number, parts = typ + rest, REST.fullmatch(rest)
    if not parts or parts[4] and second(typ) == "wall":
        raise ValueError(f"`{number}` is not a {FAMILY} ordering code; write {form(typ)}, such as {example(typ)}")
    size, inner, length, ending = parts[1], parts[2], int(parts[3]), parts[4] or ""
    if wrong := problem(typ, size, inner, length, ending, number):
        raise ValueError(wrong)
    by_bore = second(typ) == "bore"
    end = ENDS["PLAIN" if by_bore else "C05" if int(size) <= int(ENDS["C05"]["d_to"]) else "C10"]
    D, value = float(size), float(inner)
    tap = TAPPED[f"{size}-{inner}"] if ending in ("MC", "WMC") else None
    m = tap["M"] if tap else ""
    depth = float(m) * float(tap["depth_factor"]) if tap else 0
    bores = [("left thread", 0.0, depth)] if tap else []
    if ending == "WMC":
        bores.append(("right thread", length - depth, float(length)))
    return Pipe(code=number, type=typ, D=D, V=value if by_bore else 0.0, t=0.0 if by_bore else value, length=float(length), outer=D + middle(end, "d"),
                bore=value + middle(end, "v") if by_bore else D - 2 * value, chamfer=float(end["C"] or 0), close=ending == "LKC",
                end=ending if tap else "", thread="M" + m if tap else "", drill=float(TAPS[ending + m]["drill"]) if tap else 0.0, bores=bores,
                material=TYPES[typ]["material"], surface=TYPES[typ]["surface"], source=TYPES[typ]["source"], page=TYPES[typ]["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["PISS20-10-400", "PIPS4-1-125"]:
        print(parse(c))
