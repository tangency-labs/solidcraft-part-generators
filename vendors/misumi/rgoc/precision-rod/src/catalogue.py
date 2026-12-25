"""MISUMI precision rods (RGOC and its other materials): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2492. Public catalog pages only;
no MISUMI CAD. Codes: <type><D>-<L>, with -MC<M> or -WMC<M> for tapped ends or -LKC for the closer length tolerance.

Letters. L runs from end face to end face, D is the ground outside, C the chamfer on the edge of both ends. MC<M> taps the left end as drawn,
WMC<M> both ends, M x 2 deep.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI precision rod"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
TAPS = _load("taps.csv")

NAMES = "|".join(sorted(TYPES, key=len, reverse=True))
HYPHEN = re.compile(rf"({NAMES})-([A-Z0-9][A-Z0-9.\-]{{0,39}})")
JOINED = re.compile(rf"({NAMES})(?:[ _/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{{0,39}})")
END = r"(?:-(?:(MC|WMC)([1-9][0-9]?)|(LKC)))?"
REST = {"selectable": re.compile(r"([1-9][0-9]?)-([1-9][0-9]{0,3})" + END), "configurable": re.compile(r"D([1-9][0-9]?)-L([1-9][0-9]{0,3})" + END)}


@dataclass
class Rod:
    code: str
    type: str
    size: str
    D: float
    length: float
    chamfer: float
    close: bool            # LKC, a tolerance only
    end: str               # "", MC (one end tapped) or WMC (both)
    thread: str            # M8, or "" without a tapped end
    drill: float           # chosen, not printed
    bores: list = field(default_factory=list)      # (name, low x, high x) of each tapped hole
    material: str = ""
    surface: str = ""
    source: str = ""
    page: str = ""


def split(text, by="|"):
    return [item for item in text.split(by) if item]


def cite(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def form(typ):
    return f"{typ}<D>-<L>" if TYPES[typ]["kind"] == "selectable" else f"{typ}-D<D>-L<L>"


def example(typ):
    return f"{typ}{split(TYPES[typ]['sizes'])[-1]}-100" if TYPES[typ]["kind"] == "selectable" else f"{typ}-D11-L113"


def tapped(end, m, length):
    """[(name, low x, high x)]: the holes are M x 2 deep; the page sends a tap through when L is at most M x 2 (MC) or M x 4 (WMC)."""
    if not end:
        return []
    depth = 2 * m
    if length <= (depth if end == "MC" else 2 * depth):
        return [("tapped through hole", 0.0, float(length))]
    holes = [("tapped hole in the left end", 0.0, float(depth))]
    return holes + ([("tapped hole in the right end", float(length - depth), float(length))] if end == "WMC" else [])


def problem(typ, size, length, end, m, number):
    """Why the catalog does not offer the code, or "". generator.rhai gives the same words."""
    page, sizes = cite(typ), split(TYPES[typ]["sizes"])
    if size not in sizes:
        return f"{number}: D {size} mm is not offered for {typ} {page}; offered: {', '.join(sizes)}"
    row = SIZES[size]
    if not int(row["l_min"]) <= length <= int(row["l_max"]):
        return f"{number}: L {length} mm is outside the printed range {row['l_min']} to {row['l_max']} mm for D {size} mm {page}"
    taps = split(row["taps"])
    if end and not taps:
        return f"{number}: tapped ends are printed for D 6 to 30 mm only {page}"
    if end and m not in taps:
        return f"{number}: M{m} is not offered for D {size} mm {page}; offered: {', '.join('M' + t for t in taps)}"
    return ""


def parse(code: str, **opts) -> Rod:
    if opts:
        raise ValueError("MISUMI precision rods have no order options")
    text = code.strip().upper()
    hyphen = HYPHEN.fullmatch(text)
    if not (found := hyphen or JOINED.fullmatch(text)):
        raise ValueError(f"`{text}` is not a {FAMILY} ordering code")
    typ, rest = found.groups()
    kind = TYPES[typ]["kind"]
    number = typ + ("-" if hyphen and kind == "configurable" else "") + rest
    parts = REST[kind].fullmatch(rest)
    if not parts or kind == "configurable" and not hyphen:
        raise ValueError(f"`{number}` is not a {FAMILY} ordering code; write {form(typ)}, with -MC<M> or -WMC<M> for tapped ends or -LKC for the closer length, such as {example(typ)}")
    size, length, end, m = parts[1], int(parts[2]), parts[3] or "", parts[4] or ""
    if wrong := problem(typ, size, length, end, m, number):
        raise ValueError(wrong)
    row = SIZES[size]
    return Rod(code=number, type=typ, size=size, D=float(size), length=float(length), chamfer=float(row["C"]), close=bool(parts[5]), end=end, thread="M" + m if end else "",
               drill=float(TAPS[end + m]["drill"]) if end else 0.0, bores=tapped(end, int(m or 0), length), material=TYPES[typ]["material"],
               surface=TYPES[typ]["surface"], source=TYPES[typ]["source"], page=TYPES[typ]["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["RGOC15-700", "RGOC20-535-MC8", "RGOM18-200-LKC"]:
        print(parse(c))
