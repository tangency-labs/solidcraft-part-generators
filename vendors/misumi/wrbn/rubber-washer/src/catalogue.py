"""MISUMI rubber washers: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2572. Public catalog pages only;
no MISUMI CAD. Codes: <type><D>-<V>-<T> and <type>-D<D>-V<V>-T<T>.

Letters. D is the outside, V the hole (V0: no hole), T the thickness of the rubber. The adhesive types carry
a film of 0.14 to 0.2 mm on one face, outside T; it is not modeled.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI rubber washer"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
BANDS = _load("bands.csv")

NAMES = "|".join(sorted(TYPES, key=len, reverse=True))
HYPHEN = re.compile(rf"({NAMES})-([A-Z0-9][A-Z0-9.\-]{{0,39}})")
JOINED = re.compile(rf"({NAMES})(?:[ _/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{{0,39}})")
REST = {"selectable": re.compile(r"([1-9][0-9]?)-([1-9][0-9]?)-([1-9][0-9]?)"),
        "configurable": re.compile(r"D([1-9][0-9]{0,2})-V(0|[1-9][0-9]?)-T([1-9][0-9]?)")}


@dataclass
class RubberWasher:
    code: str
    type: str
    D: float
    V: float               # 0: no hole
    T: float
    adhesive: bool
    material: str = ""
    surface: str = ""
    source: str = ""
    page: str = ""


def split(text, by="|"):
    return [item for item in text.split(by) if item]


def cite(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def form(typ):
    return f"{typ}<D>-<V>-<T>" if TYPES[typ]["kind"] == "selectable" else f"{typ}-D<D>-V<V>-T<T>"


def example(typ):
    return f"{typ}20-10-5" if TYPES[typ]["kind"] == "selectable" else f"{typ}-D35-V18-T8"


def selectable(typ, D, V, T, number):
    """Why the catalog does not offer the code, or "". generator.rhai gives the same words, here and below."""
    page = cite(typ)
    if D not in SIZES:
        return f"{number}: D {D} mm is not offered for {typ} {page}; offered: {', '.join(SIZES)}"
    for name, value in (("V", V), ("T", T)):
        if value not in split(SIZES[D][name]):
            return f"{number}: {name} {value} mm is not offered for {typ}{D} {page}; offered: {', '.join(split(SIZES[D][name]))}"
    return ""


def configurable(typ, D, V, T, number):
    page = cite(typ)
    if not 6 <= D <= 100:
        return f"{number}: D {D} mm is outside the printed range 6 to 100 mm for {typ} {page}"
    band = next(r for r in BANDS.values() if D <= int(r["d_max"]))
    low, high = int(band["v_min"]), min(int(band["v_max"]), D - 6)
    if V and not low <= V <= high:
        return f"{number}: V {V} mm is outside the printed range for D {D} mm {page}: 0 for no hole" + (f", or {low} to {high} mm" if high >= low else " only")
    if int(T) > 10:
        return f"{number}: T {T} mm is outside the printed range 1 to 10 mm for {typ} {page}"
    return ""


def parse(code: str, **opts) -> RubberWasher:
    if opts:
        raise ValueError("MISUMI rubber washers have no order options")
    text = code.strip().upper()
    hyphen = HYPHEN.fullmatch(text)
    if not (found := hyphen or JOINED.fullmatch(text)):
        raise ValueError(f"`{text}` is not a {FAMILY} ordering code")
    typ, rest = found.groups()
    kind = TYPES[typ]
    single = kind["kind"] == "selectable"
    number = typ + ("-" if hyphen and not single else "") + rest
    parts = REST[kind["kind"]].fullmatch(rest)
    if not parts or not single and not hyphen:
        raise ValueError(f"`{number}` is not a {FAMILY} ordering code; write {form(typ)}, such as {example(typ)}")
    D, V, T = parts[1], parts[2], parts[3]
    if wrong := selectable(typ, D, V, T, number) if single else configurable(typ, int(D), int(V), T, number):
        raise ValueError(wrong)
    return RubberWasher(code=number, type=typ, D=float(D), V=float(V), T=float(T), adhesive=kind["adhesive"] == "yes", material=f"{kind['material']}, {kind['hardness']}",
                          surface=kind["color"], source=kind["source"], page=kind["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["WUNS20-10-5", "WRBNA20-10-5", "FWUNS-D19-V3-T5"]:
        print(parse(c))
