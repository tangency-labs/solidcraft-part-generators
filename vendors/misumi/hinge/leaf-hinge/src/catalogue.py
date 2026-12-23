"""MISUMI hinges SHPSNA, SHHPSZ and detachable hinges HHPNL/R, HHPNLK/RK, HHPNDLK/DRK: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2940 (SHPSNA, SHHPSZ) and p.2941
(the detachable hinges). Code: <type><No.>, for example HHPNL6 or HHPNDLK845-5. Public catalog pages only; no MISUMI CAD.

Directions, as on the page: x to the right, y up, z toward you when you look at the side where the knuckle stands out and the countersinks
open. The hinge axis is x = 0, the lower ends of the leaves y = 0, the back (mounting) face z = 0. The hinge lies open and flat.
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI SHPSNA, SHHPSZ and HHPN hinges"
SIDES = {"left": -1, "right": 1}
READING = .01          # mm: a drawn value this close below a tenth is read as that tenth


def _load(name):
    return {str(r["key"]): {k: num(v) if k != "key" else v for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = {family: _load(family + ".csv") for family in ("slotted", "heavy", "aluminum", "cast", "mixed")}
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
READINGS = {}
for _row in _load("readings.csv").values():
    READINGS.setdefault(_row["figure"], {})[_row["name"]] = _row
CAST_FIGURE = {"L": DRAWING["cast_L"], "P": DRAWING["cast_P"], "K": DRAWING["cast_K"], "T": DRAWING["cast_T"]}


def drawn(figure, printed):
    """What a figure shows without a size, in mm for one size, rounded down to 0.1 mm.

    `heights`: the reading against every printed height of the same figure, the smallest result. `L`: joints divide the height of the leaf, so
    they follow L alone. `R`: diameters around the hinge axis follow the printed knuckle radius.
    """
    marks = READINGS[figure]
    heights = [name for name, m in marks.items() if m["kind"] == "height"]
    out = {}
    for name, mark in marks.items():
        if mark["kind"] in ("feature", "depth"):
            against = heights if mark["scaled_by"] == "heights" else [mark["scaled_by"]]
            value = min(mark["points"] / marks[a]["points"] * printed[a] for a in against)
            slack = 0 if mark["kind"] == "depth" else READING          # an unprinted depth is never rounded up
            out[name] = math.floor(round((value + slack) * 10, 6)) / 10
    return out


def _all_drawn():
    out = {}
    for family, rows in SIZES.items():
        for key, row in rows.items():
            printed = {**CAST_FIGURE, "h": row["h"]} if family in ("cast", "mixed") else {**row, "T": row.get("T", DRAWING["aluminum_t"])}
            out[family, key] = drawn("cast" if family == "mixed" else family, printed)
    return out


DRAWN = _all_drawn()


def rows(*families):
    """The printed row and the drawn values of every size, for the configuration rows of the designs (runtime/row_maps)."""
    return [{**{k: v for k, v in row.items() if v is not None}, **{"drawn_" + k: v for k, v in DRAWN[f, key].items()}}
            for f in families for key, row in SIZES[f].items()]


SLOTTED, HEAVY, ALUMINUM, CAST, MIXED = (rows(f) for f in SIZES)

# SolidCraft takes one separator between the type and the No., and ignores case. HHPNL or HHPNR with a K is another type.
CODE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{{0,19}})$", re.I | re.A)
WITHOUT_K = ("HHPNL", "HHPNR")


@dataclass
class Hole:
    x: float               # signed: negative on the left
    y: float
    d: float               # through hole; the width of a slot
    kind: str = "plain"    # plain, slot, countersink, counterbore
    wide: float = 0        # overall length of a slot along x, or the diameter at the front face
    depth: float = 0       # of the countersink or counterbore, from the front face


@dataclass
class Half:
    name: str              # the body
    side: str              # left or right, seen from the front
    reach: float           # hinge axis to the outer edge
    knuckles: list         # (from y, to y) of its knuckles
    clear: float           # hinge axis to its edge beside the knuckles of the other half
    holes: list
    pin: bool = False      # carries the pin
    bore: bool = True      # its knuckles have a bore for the pin


@dataclass
class Hinge:
    code: str
    part_type: str
    size: str
    design: str
    hand: str              # none, left, right
    W: float
    L: float
    leaf_t: float
    axis_h: float
    knuckle_r: float
    pin_d: float
    halves: list
    corner_r: float = 0    # of the leaf corners in the front view
    corner_text: str = ""
    edge_r: float = 0      # of the front edge along the outer side
    edge_text: str = ""
    recess: float = 0      # half width of the step under the hinge axis
    pin_span: tuple = ()   # (from y, to y)
    below: tuple = ()      # (diameter, from y, to y) of the parts under the lower knuckle
    cap: float = 0
    material: str = ""
    finish: str = ""
    page: str = ""
    source: str = ""
    bodies: list = field(default_factory=list)

    def half(self, side):
        return next(h for h in self.halves if h.side == side)


def design(typ):
    kind = TYPES[typ]
    family = "cast" if kind["family"] == "mixed" else kind["family"]
    return f"{family}-hinge" + ("" if kind["hand"] == "none" else "-" + kind["hand"])


def sizes(typ):
    return list(SIZES[TYPES[typ]["family"]])


def _page(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def near(typ):
    """No. as typed -> the answer that names the code it stands for: a missing or misplaced hyphen, half of a double No., a finish letter in
    the wrong place, a size of the sister type. src/tables.py writes the same answers for the code reader."""
    own, out, meant = sizes(typ), {}, {}
    for size in own:
        digits = size.replace("-", "")
        for i in range(1, len(digits) + 1):
            meant.setdefault(digits[:i] + ("-" if i < len(digits) else "") + digits[i:], []).append(typ + size)
        if "-" in size:
            meant.setdefault(size.split("-")[0], []).append(typ + size)
        for letter in "BS":
            forms = (f"{letter}{size}", f"{size}-{letter}", f"{size}{letter}")
            if TYPES[typ]["family"] == "mixed":
                out.update(dict.fromkeys(forms, f"the black and the silver metallic finish are not offered for this type {_page(typ)}; "
                                                f"the shot blasted hinge is {typ}{size}"))
            elif typ + "-" + letter in TYPES:
                for form in forms:
                    meant.setdefault(form, []).append(f"{typ}-{letter}{size}")
    plain = typ.split("-")[0]
    sister = {"HHPNL": "HHPNLK", "HHPNR": "HHPNRK", "HHPNLK": "HHPNDLK", "HHPNRK": "HHPNDRK", "HHPNDLK": "HHPNLK", "HHPNDRK": "HHPNRK"}.get(plain)
    for size in sizes(sister) if sister else ():
        out.setdefault(size, f"No. {size} is not listed for this type {_page(typ)}; {sister}{size} is offered")
    for key, codes in meant.items():
        if out.get(key, "").startswith("No. ") and key != codes[0].removeprefix(typ).split("-")[0]:
            continue                                     # printed exactly like that for the sister type
        out[key] = f"did you mean {' or '.join(dict.fromkeys(codes))}?"
    return {k: v for k, v in out.items() if k not in own}


def problem(typ, text):
    """Why the hinge is not made, or "" when it is. generator.rhai gives the same words."""
    page, no, code = _page(typ), text, typ + text
    altered = text.endswith(("-SET", "-SST"))
    if altered:
        no = text[:-4]
    if no in sizes(typ):
        if not altered:
            return ""
        if TYPES[typ]["sets"] == "yes":
            return f"{code}: the set of screws and nuts is not modeled (2019 US catalog p.2941); the hinge alone is {typ}{no}"
        return f"{code}: SET and SST are not printed for this type (2019 US catalog p.2941); the hinge is {typ}{no}"
    if answer := near(typ).get(no):
        return f"{code}: {answer}"
    return f"{code}: No. {no} is not listed for this type {page}; listed: {', '.join(sizes(typ))}"


def parse(code: str, **opts) -> Hinge:
    if opts:
        raise ValueError("MISUMI hinges have no order options")
    text = code.strip()
    m = CODE.match(text)
    if not m:
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, no = m[1].upper(), m[2].upper()
    if typ in WITHOUT_K and no.startswith("K"):
        raise ValueError(f"`{typ}{no}` is not a {NAME} ordering code")
    if message := problem(typ, no):
        raise ValueError(message)
    kind = TYPES[typ]
    row, extra = SIZES[kind["family"]][no], DRAWN[kind["family"], no]
    hinge = {"slotted": _slotted, "heavy": _heavy, "aluminum": _aluminum, "cast": _cast, "mixed": _cast}[kind["family"]](row, extra, kind["hand"])
    hinge.code, hinge.part_type, hinge.size, hinge.design, hinge.hand = typ + no, typ, no, design(typ), kind["hand"]
    hinge.material, hinge.finish, hinge.page, hinge.source = kind["material"], kind["finish"], str(row["page"]), row["source"]
    hinge.bodies = [h.name for h in hinge.halves] + ([] if any(h.pin for h in hinge.halves) else ["Pin"])
    return hinge


def _hinge(**values):
    return Hinge(code="", part_type="", size="", design="", hand="", **values)


def _slotted(row, extra, hand):
    """Round holes in the left leaf, slots in the right one; from the top the knuckles are right, left, right, left, a quarter of L each."""
    W, L, R = row["W"], row["L"], row["R"]
    x, ys, clear, q = W / 2 - row["J"], (row["K"], row["K"] + row["P"]), R + extra["clearance"], L / 4
    round_ = Half("Round-hole leaf", "left", W / 2, [(0, q), (2 * q, 3 * q)], clear, [Hole(-x, y, row["N"]) for y in ys])
    slots = Half("Slotted leaf", "right", W / 2, [(q, 2 * q), (3 * q, L)], clear,
                 [Hole(row["J"] + row["S"] - W / 2, y, row["Z_width"], "slot", row["Z_length"]) for y in ys])
    return _hinge(W=W, L=L, leaf_t=row["T"], axis_h=row["E"], knuckle_r=R, pin_d=row["D"], halves=[round_, slots], corner_r=row["CR"],
                  corner_text="CR", pin_span=(0, L))


def _heavy(row, extra, hand):
    """The left leaf has the two outer knuckles, the right leaf the middle one."""
    W, L, R, end = row["W"], row["L"], row["C1"] / 2, extra["end_knuckle"]
    ys, inner = ((L - row["P"]) / 2, (L + row["P"]) / 2), end + extra["joint_gap"]
    sink = dict(d=row["N"], kind="countersink", wide=row["N_countersunk"], depth=(row["N_countersunk"] - row["N"]) / 2)
    halves = [Half(name, side, W / 2, spans, R + extra["clearance"], [Hole(SIDES[side] * row["S"] / 2, y, **sink) for y in ys])
              for name, side, spans in (("Outer-knuckle leaf", "left", [(0, end), (L - end, L)]), ("Middle-knuckle leaf", "right", [(inner, L - inner)]))]
    return _hinge(W=W, L=L, leaf_t=row["T"], axis_h=R, knuckle_r=R, pin_d=row["C"], halves=halves, corner_r=extra["corner_r"],
                  corner_text="as drawn", edge_r=extra["corner_r"], edge_text="as drawn", pin_span=(0, L))


def _detachable(hand, pin_reach, free_reach, knuckle, clear, L, holes):
    """Left-hand: the left half has the lower knuckle and the pin. Right-hand: its mirror image, the right half has them."""
    pin_side, free_side = ("left", "right") if hand == "left" else ("right", "left")
    return [Half("Pin half", pin_side, pin_reach, [(0, knuckle)], clear, holes(SIDES[pin_side], True), pin=True, bore=False),
            Half("Free half", free_side, free_reach, [(L - knuckle, L)], clear, holes(SIDES[free_side], False))]


def _aluminum(row, extra, hand):
    W, L, R, knuckle = row["W"], row["L"], row["R"], extra["knuckle"]
    sink = dict(d=row["N"], kind="countersink", wide=row["N_countersunk"], depth=(row["N_countersunk"] - row["N"]) / 2)
    halves = _detachable(hand, W / 2, W / 2, knuckle, R + extra["clearance"], L,
                         lambda sign, pin: [Hole(sign * (W / 2 - row["J"]), y, **sink) for y in (row["K"], row["K"] + row["P"])])
    below = ((extra["washer_d"], -extra["washer_t"], 0), (extra["ring_d"], -extra["ring_end"], -extra["washer_t"]))
    return _hinge(W=W, L=L, leaf_t=DRAWING["aluminum_t"], axis_h=row["E"], knuckle_r=R, pin_d=extra["pin_d"], halves=halves,
                  edge_r=DRAWING["aluminum_edge_r"], edge_text="R1", pin_span=(-extra["pin_out"], knuckle + extra["pin_reach"]), below=below)


def _cast(row, extra, hand):
    """HHPNLK/RK: both leaves alike. HHPNDLK/DRK: the pin half is the J1/F1 leaf with O6.5 and O11 holes, the free half the F2/J2 leaf."""
    L, mixed = DRAWING["cast_L"], "F1" in row
    f1, f2 = (row["F1"], row["F2"]) if mixed else (row["S"] / 2, row["S"] / 2)
    j1, j2 = (row["J1"], row["J2"]) if mixed else (row["J"], row["W"] - row["J"] - row["S"])
    own = dict(d=row["d"], kind="counterbore", wide=row["D"], depth=row["h"])
    wide = dict(d=DRAWING["mixed_wide_d"], kind="counterbore", wide=DRAWING["mixed_wide_D"], depth=extra["wide_h"]) if mixed else own
    ys = (DRAWING["cast_K"], DRAWING["cast_K"] + DRAWING["cast_P"])
    halves = _detachable(hand, f1 + j1, f2 + j2, extra["knuckle"], extra["clear_edge"], L,
                         lambda sign, pin: [Hole(sign * (f1 if pin else f2), y, **(wide if pin else own)) for y in ys])
    return _hinge(W=row["W"], L=L, leaf_t=DRAWING["cast_T"], axis_h=DRAWING["cast_T"], knuckle_r=DRAWING["cast_R"], pin_d=DRAWING["cast_pin_d"],
                  halves=halves, corner_r=extra["corner_r"], corner_text="as drawn", edge_r=extra["corner_r"], edge_text="as drawn",
                  recess=extra["recess"], pin_span=(0, L), cap=DRAWING["cast_cap"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SHPSNA6", "HHPNL6", "HHPNDRK8-5"]:
        print(parse(c))
