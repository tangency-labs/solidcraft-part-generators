"""MISUMI ALB33 and ALB44 configurable L blocks with side holes: ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): S1, S2 and S3, MISUMI FA catalog 2019 US: p.1895 3H3, p.1896 3V3, p.1897 4H4,
p.1898 4V4 (drawings, ranges, selections, dowel limits, part number examples).
Code: <type><W>-T<T>-A<A>-B<B>-<hole>-<dowel hole>-<hole of the upright leg>-<dowel hole of the upright leg>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI ALB33 and ALB44 L block"
TEXT = ("key", "page")


def _load(name):
    return {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SELECTION = _load("selection.csv")
DOWELS = _load("dowels.csv")
HOLES = _load("holes.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
CHOICES = {"hole": [k for k in SELECTION if "A" not in k], "dowel": [k for k in DOWELS if "A" not in k],
           "up": [k for k in SELECTION if "A" in k], "pin": [k for k in DOWELS if "A" in k]}
PLACES = {"hole": "hole of the base", "dowel": "dowel hole of the base", "up": "hole of the upright leg", "pin": "dowel hole of the upright leg"}

# SolidCraft takes one separator between the type and W, and ignores case; the other hyphens are part of the code.
CODE = re.compile(r"(S?ALB(?:33|44)[HV]S)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9\-]{0,59})", re.I | re.A)
REST = re.compile(r"([1-9][0-9]{0,3})-T([1-9][0-9]{0,3})-A([1-9][0-9]{0,3})-B([1-9][0-9]{0,3})-([A-Z0-9]+)-([A-Z0-9]+)-([A-Z0-9]+)-([A-Z0-9]+)")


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
    """A dowel hole (D8F, DA8F), a through hole (N11, NA11) or a tapped hole (M10, MA10) as data/ describes it."""
    if kind in DOWELS:
        row = DOWELS[kind]
        limits = (row["nominal"] + row["lower"], row["nominal"] + row["upper"])
        return Hole(name, axis, at, low, high, limits=limits, blind=blind)
    row = SELECTION[kind]
    if row["kind"] == "tapped":
        return Hole(name, axis, at, low, high, drill=row["diameter"], thread=row["thread"], blind=blind)
    return Hole(name, axis, at, low, high, limits=(row["diameter"], row["diameter"]), blind=blind)


def _outside(name, letter, value, low, high, page):
    return "" if low <= int(value) <= high else f"{name}: {letter} {value} mm is outside the printed range {low} to {high} mm {page}"


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words in the same order."""
    kind, name = TYPES[typ], typ + rest
    found = REST.fullmatch(rest)
    if not found:
        return f"`{name}` is not a {NAME} ordering code"
    w, t, a, b, *chosen = found.groups()
    chosen = dict(zip(("hole", "dowel", "up", "pin"), chosen))
    page = f"(2019 US catalog p.{kind['page']})"
    widths = kind["widths"].split("|")
    if w not in widths:
        return f"{name}: W {w} mm is not printed {page}; printed: {', '.join(widths)}"
    wrong = _outside(name, "T", t, kind["t_min"], kind["t_max"], page) or _outside(name, "A", a, kind["a_min"], kind["a_max"], page)
    if wrong:
        return wrong
    if int(b) == kind["b_open"]:
        return (f"{name}: B {b} mm is printed, but the last hole of the base would lie under the upright leg and the page prints no depth "
                f"for it {page}")
    if wrong := _outside(name, "B", b, kind["b_min"], kind["b_max"], page):
        return wrong
    for part, item in chosen.items():
        if item not in CHOICES[part]:
            return f"{name}: {item} is not a printed {PLACES[part]} {page}; printed: {', '.join(CHOICES[part])}"
        if part == "hole" and kind["n_b_min"] and item.startswith("N") and int(b) < kind["n_b_min"]:
            return f"{name}: with {item} the page offers B {kind['n_b_min']} to {kind['b_max']} mm {page}"
    return ""


def parse(code: str, **opts) -> Block:
    if opts:
        raise ValueError("MISUMI L blocks have no order options")
    text = code.strip()
    found = CODE.fullmatch(text)
    if not found:
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = found[1].upper(), found[2].upper()
    if message := problem(typ, rest):
        raise ValueError(message)
    return _block(typ, rest)


def _block(typ, rest):
    kind, (w, t, a, b, chosen, dowel, chosen_up, pin) = TYPES[typ], REST.fullmatch(rest).groups()
    w, t, a, b = map(int, (w, t, a, b))
    side_base = kind["form"] == "HS"                                  # the base holes run across W, otherwise those of the upright leg do
    leg, line, cut, half = DRAWING["leg"], DRAWING["hole_line"], DRAWING["chamfer"], w / 2
    upright, base = (t, leg) if side_base else (leg, t)
    count = HOLES[str(kind["holes"])]
    holes = []
    for x, item in zip(map(float, count["base"].split("|")), (dowel, chosen, dowel, chosen)):
        name = f"base: {'dowel' if item == dowel else 'selection'} hole {x:g} from the toe"
        if side_base:
            holes.append(hole(name, "Y", (x, line), -half, half, item))
        else:
            holes.append(hole(name, "Z", (x, 0.0), 0.0, base, item))
    first = a - count["top"]
    steps = (0.0, DRAWING["selection"], DRAWING["dowel_2"], DRAWING["selection_2"])[:kind["holes"]]
    for up, item in zip(steps, (pin, chosen_up, pin, chosen_up)):
        name = f"upright leg: {'dowel' if item == pin else 'selection'} hole {count['top'] - up:g} below the top"
        if side_base:
            holes.append(hole(name, "X", (0.0, first + up), b - upright, b, item))
        else:
            holes.append(hole(name, "Y", (b - line, first + up), -half, half, item))
    root = 2 ** -.5
    thick = ("T, thickness of the upright leg", ("-X", b - t), ("+X", b)) if side_base else ("T, thickness of the base", ("-Z", 0.0), ("+Z", t))
    other = ("20.0, height of the base", ("-Z", 0.0), ("+Z", leg)) if side_base else ("20.0, thickness of the upright leg", ("-X", b - leg), ("+X", b))
    return Block(
        code=typ + rest, part_type=typ, spec=rest,
        lengths=(("W, across the block", ("-Y", -half), ("+Y", half)), thick, ("A, bottom to the top of the upright leg", ("-Z", 0.0), ("+Z", a)),
                 ("B, toe to the outer face of the upright leg", ("-X", 0.0), ("+X", b)), other),
        flats=sides(([0.0, b - upright], [b]), ([-half], [half]), ([0.0], [base, a])),
        slants=(("1.5 x 45 degrees at the outer lower corner", (root, 0.0, -root), root * (b - cut)),),
        holes=tuple(holes), volume=w * (a * upright + (b - upright) * base - cut ** 2 / 2),
        left_out=(("inner corner radius", "printed R 0.50 max., drawn sharp"), ("surface roughness", "not geometry")),
        material=kind["material"], coating=kind["coating"], page=kind["page"], source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SALB33HS25-T17-A74-B62-M8-D8F-MA8-DA8F"]:
        print(parse(c))
