"""MISUMI ANL NC blocks, L-shaped: ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): S1 and S2, MISUMI FA catalog 2019 US: p.1924 three holes, p.1925 four
through holes, p.1926 four tapped holes. The numbers in data/refused.csv are printed, but the page leaves a size of the solid open.
Code: ANL-<specification number>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI ANL NC block"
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

CODE = re.compile(r"(ANL)[ \-_/.]?([A-Z0-9]{1,8})", re.I | re.A)       # SolidCraft takes one separator there and ignores case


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
    if number in REFUSED:
        return f"{number}: {REFUSED[number]['reason']} (2019 US catalog p.{REFUSED[number]['page']})"
    near = f"{typ}-{spec.lstrip('0').rjust(3, '0')}"
    hint = f"; did you mean {near}?" if near != number and near in SPECS else ""
    return f"{number}: specification {spec} is not printed (2019 US catalog pp.1924-1926){hint}"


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
    series, form = SERIES[str(row["series"])], FORMS[row["form"]]
    toe, face, far, leg, tall, half = form["toe"], series["face_x"], series["far_x"], series["leg_height"], row["A"], series["width"] / 2
    near, second, under = DRAWING["selection"], DRAWING["dowel_2"], DRAWING["dowel_2"] + DRAWING["selection_under"]
    holes = [hole("first dowel hole", "Z", (0.0, 0.0), 0.0, leg, row["dowel"]),
             hole("selection hole at 15.00, upright side", "Z", (near, 0.0), 0.0, leg, row["selection"]),
             hole("dowel hole at 30.000", "Z", (second, 0.0), 0.0, leg, row["dowel"])]
    floors = []
    left_out = [("part number marking", "the page shows its place, not its size"), ("surface roughness", "not geometry")]
    if form["left"] == "yes":
        holes.append(hole("selection hole at 15.00, toe side", "Z", (-near, 0.0), 0.0, leg, row["selection"]))
    if form["under"] == "yes":
        floors.append(series["under_depth"])                         # the floor of that hole looks down to its opening
        holes.append(hole("tapped hole under the upright leg", "Z", (under, 0.0), 0.0, series["under_depth"], row["selection"], blind=True))
        left_out.append(("drill point and the tap drill beyond the thread under the upright leg", "drawn on the page without a size"))
    return Block(
        code=number, part_type="ANL", spec=row["spec"],
        lengths=(("A, bottom to the top of the upright leg", ("-Z", 0.0), ("+Z", tall)), ("B, toe to the outer face of the upright leg", ("-X", -toe), ("+X", far)),
                 ("W, across the block", ("-Y", -half), ("+Y", half)), ("25.0 or 20.0, height of the short leg", ("-Z", 0.0), ("+Z", leg)),
                 ("inner to outer face of the upright leg", ("-X", face), ("+X", far))),
        flats=sides(([-toe, face], [far]), ([-half], [half]), ([0.0, *floors], [leg, tall])), slants=(),
        holes=tuple(holes), volume=2 * half * ((toe + far) * leg + (far - face) * (tall - leg)), left_out=tuple(left_out),
        material=MATERIALS[row["material"]]["material"], coating=MATERIALS[row["material"]]["coating"], page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["ANL-060", "ANL-404"]:
        print(parse(c))
