"""MISUMI offset, stepped, spring and torque hinges HHSOY, HHPSSD, HHSD, HHSP, HHPT and HHPTF/HHPTFB: ordering codes and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.3260 and p.3261, one spread.
Code: <type><size>, for example HHSOY40, HHSD3.2 or HHPTF8-6. Public catalog pages only; no MISUMI CAD.

Directions, as on the page: x to the right, y up, z toward you in the front view; the hinge axis is x = 0, the lower ends of the leaves
y = 0, the lowest face of the leaves z = 0. "Left" and "right" are those of the front view. Each hinge is drawn in the position of the page.
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI HHSOY, HHPSSD, HHSD, HHSP and HHPT hinges"
PAGES = "2019 US catalog p."


def _load(name, text=()):
    return {str(r["key"]): {k: v if k in ("key", "torque_nm") or k in text else num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv", ("family", "sets", "material", "finish", "source", "status"))
FAMILIES = ("offset", "stepped", "double", "spring", "torque", "adjustable")
SIZES = {family: _load(family + ".csv", ("shape",)) for family in FAMILIES}
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
READINGS = {}
for _row in _load("readings.csv", ("figure", "name", "kind", "against", "meaning")).values():
    READINGS.setdefault(_row["figure"], {})[_row["name"]] = _row


def drawn(figure, printed):
    """What a figure shows without a size, in mm: the drawn length against every printed length it is compared with, the smallest result,
    rounded down to 0.1 mm. `printed`: the printed values of one size by the names of readings.csv; a length the size does not print is skipped."""
    marks = READINGS[figure]
    out = {}
    for name, mark in marks.items():
        if mark["kind"] != "feature":
            continue
        values = [float(mark["points"]) / float(marks[a]["points"]) * float(printed[a])
                  for a in str(mark["against"]).split() if printed.get(a) not in (None, "")]
        out[name] = math.floor(round(min(values) * 10, 6)) / 10
    return out


def printed(family, key):
    """The printed values of a size under the names of readings.csv, and the figure they are compared in."""
    row = SIZES[family][key]
    if family == "offset":
        figure = "offset_" + row["shape"].lower()
        return figure, {**row, "edge": DRAWING[figure + "_edge"]}
    if family == "stepped":
        return "stepped", row
    if family == "double":
        return "double", {"L": DRAWING["double_l"], "pitch": DRAWING["double_pitch"], "W": DRAWING["double_w"], "span": DRAWING["double_span"],
                          "knuckle": DRAWING["double_knuckle"]}
    if family == "spring":
        return "spring", row
    if family == "torque":
        return "torque", {**row, "low": DRAWING["torque_low"]}
    return "adjustable", {"L": DRAWING["adj_l"], "pitch": DRAWING["adj_pitch"], "low": DRAWING["adj_low"]}


DRAWN = {(f, k): drawn(*printed(f, k)) for f in FAMILIES for k in SIZES[f]}


def rows(family, keys=None):
    """The printed row and the drawn values of every size, for the configuration rows of the designs (runtime/row_maps)."""
    return [{**{k: v for k, v in row.items() if v is not None}, **{"drawn_" + k: v for k, v in DRAWN[family, key].items()}}
            for key, row in SIZES[family].items() if keys is None or key in keys]


OFFSET_A, OFFSET_B = rows("offset", ("40", "50")), rows("offset", ("75",))
STEPPED, DOUBLE = rows("stepped"), rows("double")
SPRING, SMALL_SPRING = rows("spring", ("25", "38", "51")), rows("spring", ("20",))
TORQUE, ADJUSTABLE = rows("torque"), rows("adjustable")

CODE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{{0,19}})$", re.I | re.A)


def design(typ, size):
    family = TYPES[typ]["family"]
    if family == "offset":
        return "long-offset-hinge" if SIZES[family][size]["shape"] == "B" else "offset-hinge"
    if family == "spring":
        return "small-spring-hinge" if size == "20" else "spring-hinge"
    return {"stepped": "stepped-hinge", "double": "double-stepped-hinge", "torque": "torque-hinge", "adjustable": "adjustable-torque-hinge"}[family]


def sizes(typ):
    return list(SIZES[TYPES[typ]["family"]])


def _page(typ):
    return f"({PAGES}{TYPES[typ]['page']})"


def near(typ):
    """The size as typed -> the answer that names the code it stands for: a missing decimal point or hyphen, or a number cut short.
    src/tables.py writes the same answers for the code reader."""
    own, meant = sizes(typ), {}
    for size in own:
        plain = size.replace("-", "").replace(".", "")
        for form in (plain, re.split(r"[.\-]", size)[0]):
            meant.setdefault(form, []).append(typ + size)
    return {k: f"did you mean {' or '.join(dict.fromkeys(v))}?" for k, v in meant.items() if k not in own}


def problem(typ, text):
    """Why the hinge is not made, or "" when it is. generator.rhai gives the same words."""
    page, no, code = _page(typ), text, typ + text
    altered = text.endswith(("-SET", "-SST"))
    if altered:
        no = text[:-4]
    if no in sizes(typ):
        if not altered:
            return ""
        if text[-3:] in str(TYPES[typ]["sets"] or "").split():
            return f"{code}: the set of screws and nuts is not modeled {page}; the hinge alone is {typ}{no}"
        return f"{code}: {text[-3:]} is not printed for this type {page}; the hinge is {typ}{no}"
    if answer := near(typ).get(no):
        return f"{code}: {answer}"
    return f"{code}: {no} is not a listed size of {typ} {page}; listed: {', '.join(sizes(typ))}"


@dataclass
class Hole:
    x: float
    y: float
    d: float
    z0: float              # lower face of the leaf
    z1: float              # upper face
    wide: float = 0        # counterbore diameter, from the upper face
    depth: float = 0


@dataclass
class Segment:
    """A stretch of a body along y with one section: rectangles (x0, x1, z0, z1) and disks (z, r) around x = 0, less bores (z, r)."""
    y0: float
    y1: float
    rects: list
    disks: list = field(default_factory=list)
    bores: list = field(default_factory=list)


@dataclass
class Body:
    name: str
    segments: list
    holes: list = field(default_factory=list)
    corners: list = field(default_factory=list)     # (x of the arc center, y of it, radius, z0, z1)


@dataclass
class Hinge:
    code: str
    part_type: str
    size: str
    design: str
    bodies: list
    W: float
    L: float
    axis_h: float
    knuckle_r: float
    pin_d: float = 0       # of the separate pin; 0: the hinge has none
    material: str = ""
    finish: str = ""
    page: str = ""
    source: str = ""
    scaled_x: tuple = ()           # |x| of the upright faces placed by a scaled length, not a printed one
    scaled_bore: bool = False      # the pin and bore diameter is scaled
    scaled_corner: bool = False    # the corner radius is scaled
    upright: tuple = ()            # (barrel radius, leaf thickness): an upright stands right of the axis, at a scaled x


def _leaf(name, sign, L, knuckles, section, beside, holes, corners=()):
    """A leaf: `section` over its own knuckles, `beside` (the same leaf cut back) everywhere else."""
    cuts = sorted({0, L, *(v for span in knuckles for v in span)})
    out = []
    for a, b in zip(cuts, cuts[1:]):
        own = any(lo <= a and b <= hi for lo, hi in knuckles)
        rects, disks, bores = section if own else (beside, [], [])
        side = [(x0, x1, z0, z1) if sign > 0 else (-x1, -x0, z0, z1) for x0, x1, z0, z1 in rects]
        out.append(Segment(a, b, side, disks, bores))
    return Body(name, out, holes, list(corners))


def _corners(x, L, r, z0, z1):
    """The two rounded corners of the outer edge at x."""
    cx = x - math.copysign(r, x)
    return [(cx, r, r, z0, z1), (cx, L - r, r, z0, z1)]


def _flat(row, W, L, t, r, c, bore, knuckles, holes, corner=0):
    """Two flat leaves whose knuckle stands on the lower face; `knuckles`: the spans of the left and of the right leaf."""
    section = ([(0, W / 2, 0, t)], [(r, r)], [(r, bore / 2)])
    out = []
    for name, sign, spans, own in (("Left leaf", -1, knuckles[0], holes[0]), ("Right leaf", 1, knuckles[1], holes[1])):
        out.append(_leaf(name, sign, L, spans, section, [(r + c, W / 2, 0, t)], [Hole(x, y, d, 0, t) for x, y, d in own],
                         _corners(sign * W / 2, L, corner, 0, t) if corner else ()))
    return out


def _offset(row, extra):
    W, L, t, r, N = row["W"], row["L"], row["t"], row["E"] / 2, row["N"]
    x = W / 2 - DRAWING["offset_" + row["shape"].lower() + "_edge"]
    n = 5 if row["shape"] == "B" else 4
    s = L / n
    if n == 4:
        knuckles = [(0, s), (3 * s, L)], [(s, 3 * s)]
    else:
        knuckles = [(s, 2 * s), (3 * s, 4 * s)], [(0, s), (2 * s, 3 * s), (4 * s, L)]
    holes = [(-x, row["P3"], N), (-x, row["P3"] + row["P2"], N)], [(x, row["L3"], N), (x, row["L3"] + row["L2"], N)]
    bodies = _flat(row, W, L, t, r, extra["clearance"], extra["pin_d"], knuckles, holes, extra.get("corner_r", 0))
    return Hinge("", "", "", "", bodies, W, L, r, r, extra["pin_d"], scaled_x=(r + extra["clearance"],), scaled_bore=True,
                 scaled_corner=True)


def _spring(row, extra):
    W, L, t, r = row["W"], row["L"], row["t"], row["C1"] / 2
    e, f = extra["end"], extra["inner"]
    knuckles = [(0, e), (L - e, L)], [(e, e + f), (L - e - f, L - e)]
    holes = [[], []]
    if row["W1"]:
        holes = [[(s * row["W1"] / 2, (L + i * row["L1"]) / 2, DRAWING["spring_hole"]) for i in (-1, 1)] for s in (-1, 1)]
    return Hinge("", "", "", "", _flat(row, W, L, t, r, 0, row["C"], knuckles, holes), W, L, r, r, row["C"])


def _upright(name, sign, L, knuckles, W, z0, t, h, r, bore, holes, corner=0):
    """A leaf that reaches the knuckle over a web: its flat part from z0 to z0 + t, the web from z0 to the axis at h."""
    section = ([(r - t, W / 2, z0, z0 + t), (r - t, r, z0, h)], [(h, r)], [(h, bore / 2)])
    beside = [(r - t, W / 2, z0, z0 + t), (r - t, r, z0, h - r)]
    return _leaf(name, sign, L, knuckles, section, beside, [Hole(x, y, d, z0, z0 + t) for x, y, d in holes],
                 _corners(sign * W / 2, L, corner, z0, z0 + t) if corner else ())


def _stepped(row, extra):
    W, L, t, d = row["W"], row["L"], DRAWING["stepped_t"], DRAWING["stepped_bore"]
    r, h, drop, e = d / 2 + t, DRAWING["stepped_axis"], DRAWING["stepped_drop"], extra["end"]
    ys = (row["K"], row["K"] + row["P"])
    left, right = -W / 2 + row["J"], -W / 2 + row["J"] + row["S"]
    flat = ([(0, W / 2, drop, drop + t)], [(h, r)], [(h, d / 2)])
    bodies = [_leaf("Left leaf", -1, L, [(e, L - e)], flat, [(r, W / 2, drop, drop + t)], [Hole(left, y, row["N"], drop, drop + t) for y in ys]),
              _upright("Right leaf", 1, L, [(0, e), (L - e, L)], W, 0, t, h, r, d, [(right, y, row["N"]) for y in ys])]
    return Hinge("", "", "", "", bodies, W, L, h, r, d)


def _double(row, extra):
    W, L, t, d = DRAWING["double_w"], DRAWING["double_l"], DRAWING["double_t"], DRAWING["double_bore"]
    r, h, e, pitch = DRAWING["double_knuckle"] / 2, row["T1"], extra["end"], DRAWING["double_pitch"]
    m = (L - 2 * e) / 3
    ys = (L / 2 - pitch, L / 2, L / 2 + pitch)
    x, n, c = DRAWING["double_span"] / 2, DRAWING["double_hole"], extra["corner_r"]
    bodies = [_upright("Left leaf", -1, L, [(e, e + m), (e + 2 * m, e + 3 * m)], W, row["T"], t, h, r, d, [(-x, y, n) for y in ys], c),
              _upright("Right leaf", 1, L, [(0, e), (e + m, e + 2 * m), (L - e, L)], W, 0, t, h, r, d, [(x, y, n) for y in ys], c)]
    return Hinge("", "", "", "", bodies, W, L, h, r, d, scaled_corner=True)


def _torque(row, extra):
    """One body: the two vanes flat, the barrel around the axis, and the upright of the right vane."""
    W, L, T, E, r, w = row["W"], row["L"], row["T"], row["E"], row["R"] / 2, extra["web"]
    a = (L - extra["barrel"]) / 2
    ends = [(-W / 2, -r, 0, T), (r, W / 2, 0, T)]
    middle = [(-W / 2, W / 2, 0, T), (w - T, w, 0, E)]
    segments = [Segment(0, a, ends), Segment(a, a + extra["barrel"], middle, [(E, r)]), Segment(a + extra["barrel"], L, ends)]
    low = DRAWING["torque_low"]
    holes = [Hole(x, y, DRAWING["torque_hole"], 0, T) for x in (-W / 2 + row["J"], -W / 2 + row["J"] + row["S"]) for y in (low, low + row["P"])]
    c = DRAWING["torque_corner"]
    body = Body("Hinge", segments, holes, _corners(-W / 2, L, c, 0, T) + _corners(W / 2, L, c, 0, T))
    return Hinge("", "", "", "", [body], W, L, E, r, scaled_x=(abs(w - T), abs(w)), upright=(r, T))


def _adjustable(row, extra):
    W, L, t, e, gap = DRAWING["adj_w"], DRAWING["adj_l"], DRAWING["adj_t"], extra["end"], extra["gap"]
    r = DRAWING["adj_housing"] / 2
    h = DRAWING["adj_height"] - r
    section = ([(0, W / 2, 0, t), (0, r, 0, h)], [(h, r)], [])
    bodies = []
    for name, sign, spans, P in (("Left leaf", -1, [(0, e), (L - e, L)], row["P1"]), ("Right leaf", 1, [(e + gap, L - e - gap)], row["P2"])):
        holes = [Hole(sign * P, y, DRAWING["adj_hole"], 0, t, DRAWING["adj_cb"], t - DRAWING["adj_floor"])
                 for y in (DRAWING["adj_low"], DRAWING["adj_low"] + DRAWING["adj_pitch"])]
        bodies.append(_leaf(name, sign, L, spans, section, [(r, W / 2, 0, t)], holes))
    return Hinge("", "", "", "", bodies, W, L, h, r)


BUILD = {"offset": _offset, "stepped": _stepped, "double": _double, "spring": _spring, "torque": _torque, "adjustable": _adjustable}


def parse(code: str, **opts) -> Hinge:
    if opts:
        raise ValueError("MISUMI hinges have no order options")
    text = code.strip()
    m = CODE.match(text)
    if not m:
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, no = m[1].upper(), m[2].upper()
    if typ in ("HHPT", "HHPTF") and no.startswith(("F", "B")):
        raise ValueError(f"`{typ}{no}` is not a {NAME} ordering code")
    if message := problem(typ, no):
        raise ValueError(message)
    kind = TYPES[typ]
    family = kind["family"]
    hinge = BUILD[family](SIZES[family][no], DRAWN[family, no])
    hinge.code, hinge.part_type, hinge.size, hinge.design = typ + no, typ, no, design(typ, no)
    hinge.material, hinge.finish = kind["material"], kind["finish"]
    hinge.page, hinge.source = str(kind["page"]), kind["source"]
    return hinge


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HHSOY40", "HHPSSD6", "HHSD3.2"]:
        print(parse(c))
