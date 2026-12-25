"""MISUMI sponge washers: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2573. Public catalog pages only;
no MISUMI CAD. Codes: <type><D>-<V>-<T> and <type><T>-D<D>-V<V>.

Letters. D is the outside, V the hole (V0: no hole), T the thickness of the whole washer. The adhesive types carry
a film of 0.14 to 0.2 mm on one face, inside T; it is not modeled as a layer of its own.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI sponge washer"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
THICK = _load("thicknesses.csv")

NAMES = "|".join(sorted(TYPES, key=len, reverse=True))
HYPHEN = re.compile(rf"({NAMES})-([A-Z0-9][A-Z0-9.\-]{{0,39}})")
JOINED = re.compile(rf"({NAMES})(?:[ _/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{{0,39}})")
REST = {"selectable": re.compile(r"([1-9][0-9]?)-([1-9][0-9]?)-([1-9][0-9]?)"),
        "configurable": re.compile(r"([1-9][0-9]?)-D([1-9][0-9]{0,2})-V(0|[1-9][0-9]?)")}


@dataclass
class SpongeWasher:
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
    return f"{typ}<D>-<V>-<T>" if TYPES[typ]["kind"] == "selectable" else f"{typ}<T>-D<D>-V<V>"


def example(typ):
    return f"{typ}20-10-5" if TYPES[typ]["kind"] == "selectable" else f"{typ}3-D12-V6"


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
    page, series = cite(typ), TYPES[typ]["series"]
    row = THICK.get(f"{series}-{T}")
    if not row:
        return f"{number}: T {T} mm is not offered for {typ} {page}; offered: {', '.join(r['T'] for r in THICK.values() if r['series'] == series)}"
    if not int(row["d_min"]) <= D <= int(row["d_max"]):
        return f"{number}: D {D} mm is outside the printed range {row['d_min']} to {row['d_max']} mm for {typ}{T} {page}"
    high = min(80, D - (5 if D <= 40 else 8))
    if V and not 5 <= V <= high:
        return f"{number}: V {V} mm is outside the printed range for D {D} mm {page}: 0 for no hole, or 5 to {high} mm"
    return ""


def parse(code: str, **opts) -> SpongeWasher:
    if opts:
        raise ValueError("MISUMI sponge washers have no order options")
    text = code.strip().upper()
    if not (found := HYPHEN.fullmatch(text) or JOINED.fullmatch(text)):
        raise ValueError(f"`{text}` is not a {FAMILY} ordering code")
    typ, rest = found.groups()
    kind = TYPES[typ]
    single = kind["kind"] == "selectable"
    number = typ + rest
    parts = REST[kind["kind"]].fullmatch(rest)
    if not parts:
        raise ValueError(f"`{number}` is not a {FAMILY} ordering code; write {form(typ)}, such as {example(typ)}")
    D, V, T = (parts[1], parts[2], parts[3]) if single else (parts[2], parts[3], parts[1])
    if wrong := selectable(typ, D, V, T, number) if single else configurable(typ, int(D), int(V), T, number):
        raise ValueError(wrong)
    return SpongeWasher(code=number, type=typ, D=float(D), V=float(V), T=float(T), adhesive=kind["adhesive"] == "yes", material=f"{kind['material']}, {kind['hardness']}",
                          surface=kind["color"], source=kind["source"], page=kind["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["WSGPA15-6-5", "WSGNA3-D12-V6"]:
        print(parse(c))
