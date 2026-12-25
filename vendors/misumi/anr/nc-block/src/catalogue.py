"""MISUMI ANR NC blocks, rectangular: ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): S1, S2 and S3, MISUMI FA catalog 2019 US: p.1927 three holes through the
thickness, p.1928 three side holes, p.1929 four holes through the thickness, p.1930 four side holes.
Code: ANR-<specification number>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI ANR NC block"
TEXT = ("key", "spec", "material", "page")          # columns that stay text: 080 is no number


def _load(name):
    return {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


SPECS = _load("specs.csv")
SERIES = _load("series.csv")
SELECTION = _load("selection.csv")
DOWELS = _load("dowels.csv")
MATERIALS = _load("materials.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}

CODE = re.compile(r"(ANR)[ \-_/.]?([A-Z0-9]{1,8})", re.I | re.A)       # SolidCraft takes one separator there and ignores case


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
    return f"{number}: specification {spec} is not printed (2019 US catalog pp.1927-1930){hint}"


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
    row, series = SPECS[number], SERIES[str(SPECS[number]["series"])]
    through = row["form"] == "through"
    tall, edge, right = row["A"], DRAWING["edge"], series["edge_x"]
    left = DRAWING["long"] - right if through else right
    deep = series["thickness"] if through else DRAWING["long"]
    stop = deep if through else series["side_depth"]                 # where the bores end
    places = [("first dowel hole", 0.0, row["dowel"]), ("selection hole at 15.00", DRAWING["selection_1"], row["selection"]),
              ("dowel hole at 30.000", DRAWING["dowel_2"], row["dowel"])]
    if row["holes"] == 4:
        places.append(("selection hole at 45.00", DRAWING["selection_2"], row["selection"]))
    left_out = [("part number marking", "the page shows its place, not its size"), ("surface roughness", "not geometry")]
    if not through:
        left_out.append(("drill points and the tap drill beyond the thread", "drawn on the page without a size"))
    long_side = (("-X", -left), ("+X", right)) if through else (("-Y", 0.0), ("+Y", deep))
    thin_side = (("-Y", 0.0), ("+Y", deep)) if through else (("-X", -left), ("+X", right))
    front = [0.0] if through else [0.0, stop]                        # the floor of a side hole looks back to the drilled face
    return Block(
        code=number, part_type="ANR", spec=row["spec"],
        lengths=(("A, bottom edge to top edge", ("-Z", -edge), ("+Z", tall - edge)), ("100.0, the long side", *long_side),
                 ("25.0 or 20.0, the thickness", *thin_side)),
        flats=sides(([-left], [right]), (front, [deep]), ([-edge], [tall - edge])), slants=(),
        holes=tuple(hole(name, "Y", (0.0, z), 0.0, stop, kind, blind=not through) for name, z, kind in places),
        volume=(left + right) * deep * tall, left_out=tuple(left_out), material=MATERIALS[row["material"]]["material"],
        coating=MATERIALS[row["material"]]["coating"], page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["ANR-130", "ANR-540"]:
        print(parse(c))
