"""MISUMI washers for coil springs: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.2546 and 2547. Public catalog pages only;
no MISUMI CAD. Codes: <type><H>-<D>-<N> with a plain bore, <type><H>-<D>-<M> tapped.

Letters. L runs from the free end of the hub to the flat face of the flange, T is the flange, H its diameter, D the hub, N the bore, M the thread
through the whole part, B across the two flats of the flange of SPGMC and SPGMS. C1 is on the free end of the hub.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
FAMILY = "MISUMI coil spring washer"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
LIMITS = _load("limits.csv")
TAPS = _load("taps.csv")

NAMES = "|".join(sorted(TYPES, key=len, reverse=True))
HYPHEN = re.compile(rf"({NAMES})-([A-Z0-9][A-Z0-9.\-]{{0,39}})")
JOINED = re.compile(rf"({NAMES})(?:[ _/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{{0,39}})")
REST = re.compile(r"([1-9][0-9]?)-([1-9][0-9]?)-([1-9][0-9]?)")


@dataclass
class SpringWasher:
    code: str
    type: str
    H: float
    D: float
    N: float               # printed bore, 0 when tapped
    thread: str            # M6, or "" with a plain bore
    drill: float           # chosen, not printed
    L: float
    T: float
    B: float               # across the flats of the flange, 0 without
    flange: str            # round, flat or knurled
    disc: float            # H, D and N as drawn: the middle of their printed limits
    hub: float
    bore: float
    chamfer: float
    material: str = ""
    surface: str = ""
    source: str = ""
    page: str = ""


def split(text, by="|"):
    return [item for item in text.split(by) if item]


def cite(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def heights(typ):
    return [r["H"] for r in SIZES.values() if r["series"] == TYPES[typ]["series"]]


def letter(typ):
    return "M" if TYPES[typ]["series"] == "tapped" else "N"


def form(typ):
    return f"{typ}<H>-<D>-<{letter(typ)}>"


def example(typ):
    return f"{typ}20-16-6" if letter(typ) == "M" else f"{typ}20-9-6"


def problem(typ, disc, hub, inner, number):
    """Why the catalog does not offer the code, or "". generator.rhai gives the same words."""
    page, name = cite(typ), letter(typ)
    if disc not in heights(typ):
        return f"{number}: H {disc} mm is not offered for {typ} {page}; offered: {', '.join(heights(typ))}"
    row = SIZES[f"{TYPES[typ]['series']}-{disc}"]
    low, high = int(row["d_min"]), int(row["d_max"])
    if not low <= hub <= high:
        return f"{number}: D {hub} mm is outside the printed range {low} to {high} mm for {typ}{disc} {page}"
    if inner not in split(row["offered"]):
        return f"{number}: {name} {inner} is not offered for {typ}{disc} {page}; offered: {', '.join(split(row['offered']))}"
    if hub - int(inner) < 3:
        return f"{number}: the page asks for D - {name} of at least 3 mm {page}; {name} {inner} needs D {int(inner) + 3} mm or more"
    return ""


def middle(row, name):
    return (float(row[name + "_lower"]) + float(row[name + "_upper"])) / 2


def parse(code: str, **opts) -> SpringWasher:
    if opts:
        raise ValueError("MISUMI coil spring washers have no order options")
    text = code.strip().upper()
    if not (found := HYPHEN.fullmatch(text) or JOINED.fullmatch(text)):
        raise ValueError(f"`{text}` is not a {FAMILY} ordering code")
    typ, rest = found.groups()
    number, parts = typ + rest, REST.fullmatch(rest)
    if not parts:
        raise ValueError(f"`{number}` is not a {FAMILY} ordering code; write {form(typ)}, such as {example(typ)}")
    disc, hub, inner = parts[1], int(parts[2]), parts[3]
    if wrong := problem(typ, disc, hub, inner, number):
        raise ValueError(wrong)
    kind, tapped = TYPES[typ], letter(typ) == "M"
    row, limits = SIZES[f"{kind['series']}-{disc}"], LIMITS["TAPPED" if tapped else "STANDARD"]
    drill = float(TAPS["M" + inner]["drill"]) if tapped else 0.0
    return SpringWasher(code=number, type=typ, H=float(disc), D=float(hub), N=0.0 if tapped else float(inner), thread="M" + inner if tapped else "",
                        drill=drill, L=float(row["L"]), T=float(row["T"]), B=float(row["B"]) if kind["flange"] == "flat" else 0.0, flange=kind["flange"],
                        disc=int(disc) + middle(limits, "h"), hub=hub + middle(limits, "d"), bore=drill or int(inner) + middle(limits, "n"),
                        chamfer=float(limits["C"]), material=kind["material"], surface=kind["surface"], source=kind["source"], page=kind["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SPGCS20-9-6", "SPGMC20-16-6", "SPGRS25-20-12"]:
        print(parse(c))
