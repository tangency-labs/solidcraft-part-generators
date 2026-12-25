"""MISUMI ALB L wide blocks: ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): S1 and S2, MISUMI FA catalog 2019 US: p.1892 three holes, p.1893 four holes
(standard), p.1894 four holes (opposite, the mirror image). The inch blocks of the same pages are in data/refused.csv.
Code: ALB<specification>, printed "ALB 100M". Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI ALB L wide block"
TEXT = ("key", "spec", "material", "page")          # columns that stay text: 080 is no number


def _load(name):
    return {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


SPECS = _load("specs.csv")
REFUSED = _load("refused.csv")
SERIES = _load("series.csv")
FORMS = _load("forms.csv")
SELECTION = _load("selection.csv")
DOWELS = _load("dowels.csv")
MATERIALS = _load("materials.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}

CODE = re.compile(r"(ALB)[ \-_/.]?([A-Z0-9]{1,8})", re.I | re.A)       # SolidCraft takes one separator there and ignores case


@dataclass(frozen=True)
class Hole:
    """One printed hole. `at` is the place of its axis on the two other axes, in X, Y, Z order; low and high end the bore along its own axis."""
    name: str
    axis: str
    at: tuple
    low: float
    high: float
    limits: tuple | None = None      # the diameter: the printed limits of a dowel hole, the printed size of a through hole
    drill: float | None = None       # a tap drill, which the page does not print
    thread: str = ""
    blind: bool = False


@dataclass(frozen=True)
class Block:
    code: str
    part_type: str
    spec: str
    lengths: tuple                   # (printed letter and what it spans, (side, position), (side, position))
    flats: dict                      # side a flat face looks to -> positions along that axis
    slants: tuple                    # (name, outward normal, distance from the origin)
    holes: tuple
    volume: float                    # of the outline, before the holes
    left_out: tuple                  # (what is not drawn, why)
    material: str
    coating: str
    page: str
    source: str


def sides(x, y, z):
    """The flat faces: for each axis the positions that look back (-) and those that look forward (+)."""
    return {sign + axis: tuple(sorted(set(places))) for axis, pair in zip("XYZ", (x, y, z)) for sign, places in zip("-+", pair)}


def hole(name, axis, at, low, high, kind, blind=False):
    """A dowel hole (8F7), a through hole (N11) or a tapped hole (M10) as data/ describes it."""
    if kind in DOWELS:
        row = DOWELS[kind]
        limits = (row["nominal"] + row["lower"], row["nominal"] + row["upper"])
        return Hole(name, axis, at, low, high, limits=limits, blind=blind)
    row = SELECTION[kind]
    if row["kind"] == "tapped":
        return Hole(name, axis, at, low, high, drill=row["diameter"], thread=kind, blind=blind)
    return Hole(name, axis, at, low, high, limits=(row["diameter"], row["diameter"]), blind=blind)


def parse(code: str, **opts) -> Block:
    if opts:
        raise ValueError("MISUMI L wide blocks have no order options")
    text = code.strip()
    found = CODE.fullmatch(text)
    number = "ALB" + found[2].upper() if found else ""
    if number in REFUSED:                                             # generator.rhai gives the same words
        raise ValueError(f"{number}: {REFUSED[number]['reason']} (2019 US catalog p.{REFUSED[number]['page']})")
    if number not in SPECS:
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    return _block(number)


def _block(number):
    row = SPECS[number]
    series, form = SERIES[str(row["series"])], FORMS[row["form"]]
    outer, inner, free, cut = series["outer"], series["inner"], series["free"], DRAWING["chamfer"]
    low, high = -form["low_y"], form["high_y"]
    holes = []
    for leg, axis, chosen, dowel in (("base", "Z", row["base_hole"], row["base_dowel"]), ("upright leg", "X", row["upright_hole"], row["upright_dowel"])):
        def add(name, y, kind):
            at = (0.0, y) if axis == "Z" else (y, 0.0)
            holes.append(hole(f"{leg}: {name}", axis, at, -outer, -inner, kind))
        add("first dowel hole", 0.0, dowel)
        add("dowel hole at 30.000", DRAWING["dowel_2"], dowel)
        for y in str(form["selection_y"]).split("|"):
            add(f"selection hole at {y}", float(y), chosen)
    half = 2 ** -.5
    return Block(
        code=number, part_type="ALB", spec=row["spec"],
        lengths=(("45.0 overall, X", ("-X", -outer), ("+X", free)), ("45.0 overall, Z", ("-Z", -outer), ("+Z", free)),
                 ("thickness of the upright leg", ("-X", -outer), ("+X", -inner)), ("thickness of the base", ("-Z", -outer), ("+Z", -inner)),
                 ("width along the holes", ("-Y", low), ("+Y", high))),
        flats=sides(([-outer], [-inner, free]), ([low], [high]), ([-outer], [-inner, free])),
        slants=(("1.5 x 45 degrees at the outer lower corner", (-half, 0.0, -half), half * (2 * outer - cut)),),
        holes=tuple(holes), volume=(high - low) * ((outer + free) ** 2 - (inner + free) ** 2 - cut ** 2 / 2),
        left_out=(("inner corner radius", "printed R 0.50 max., drawn sharp"), ("surface roughness", "not geometry")),
        material=MATERIALS[row["material"]]["material"], coating=MATERIALS[row["material"]]["coating"], page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["ALB100M", "ALB531M"]:
        print(parse(c))
