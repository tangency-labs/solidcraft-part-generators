"""MISUMI ANI NC blocks, I-shaped: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1922 "I-Shaped" with three holes and
p.1923 with four holes (drawings, specification numbers, hole selection, dowel limits, materials).
Code: ANI-<specification number>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI ANI NC block"
TEXT = ("key", "spec", "material", "page")          # columns that stay text: 080 is no number


def _load(name):
    return {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


SPECS = _load("specs.csv")
SERIES = _load("series.csv")
SELECTION = _load("selection.csv")
DOWELS = _load("dowels.csv")
MATERIALS = _load("materials.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}

CODE = re.compile(r"(ANI)[ \-_/.]?([A-Z0-9]{1,8})", re.I | re.A)       # SolidCraft takes one separator there and ignores case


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


def problem(typ, spec):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    number = f"{typ}-{spec}"
    if not re.fullmatch("[0-9]+", spec):
        return f"`{number}` is not a {NAME} ordering code"
    if number in SPECS:
        return ""
    near = f"{typ}-{spec.lstrip('0').rjust(3, '0')}"
    hint = f"; did you mean {near}?" if near != number and near in SPECS else ""
    return f"{number}: specification {spec} is not printed (2019 US catalog pp.1922-1923){hint}"


def parse(code: str, **opts) -> Block:
    if opts:
        raise ValueError("MISUMI NC blocks have no order options")
    text = code.strip()
    found = CODE.fullmatch(text)
    if not found:
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, spec = found[1].upper(), found[2].upper()
    if message := problem(typ, spec):
        raise ValueError(message)
    return _block(f"{typ}-{spec}")


def _block(number):
    row = SPECS[number]
    half, tall, deep, edge = SERIES[str(row["series"])]["half_width"], row["A"], row["B"], DRAWING["edge"]
    top, second = tall - edge, DRAWING["dowel_2"]
    places = [("first dowel hole", 0.0, row["dowel"]), ("selection hole at 15.00", DRAWING["selection_1"], row["selection"]),
              ("dowel hole at 30.000", second, row["dowel"])]
    if row["holes"] == 4:
        places.append(("selection hole at 45.00", DRAWING["selection_2"], row["selection"]))
    left_out = [("part number marking", "the page shows its place, not its size"), ("surface roughness", "not geometry")]
    return Block(
        code=number, part_type=row["key"].split("-")[0], spec=row["spec"],
        lengths=(("A, bottom edge to top edge", ("-Z", -edge), ("+Z", top)), ("B, front face to back face", ("-Y", 0.0), ("+Y", deep)),
                 ("twice the distance of the hole line from each edge", ("-X", -half), ("+X", half))),
        flats=sides(([-half], [half]), ([0.0], [deep]), ([-edge], [top])), slants=(),
        holes=tuple(hole(name, "Y", (0.0, z), 0.0, deep, kind) for name, z, kind in places),
        volume=2 * half * deep * tall, left_out=tuple(left_out), material=MATERIALS[row["material"]]["material"],
        coating=MATERIALS[row["material"]]["coating"], page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["ANI-080", "ANI-427"]:
        print(parse(c))
