"""Spec check of an inserted HBLFSR6 against MISUMI 2019 US p.2736, read from data/ (never the design's tables).

The bracket stands in the corner of its two mounting faces: the foot runs along +Y with its mounting face at z = 0, the upright along +Z
with its mounting face at y = 0, the width along X about x = 0. Stand at the inside of the corner with the foot pointing toward you: +X is
on your left. The letters, each on the feature its lines end at on the page:

  28, 28          corner (y = 0 or z = 0) to the tip of the foot and of the upright, two different faces
  4.5             thickness of the foot, z = 0 to the pocket floor; the upright's is not printed
  11.7, 15, 22.3  foot only, from the back of the upright: slot end next to the corner and long tab face, nearer and farther screw place
  6.2             upright only (back view): the side walls of its slot
  8, 4            foot only (back view): width of its long tab, and underside of the foot to the tip of that tab
  C               one M5 thread in each side wall, 12 from both mounting faces

A size scaled from the figure or chosen is never compared: it is a GAP row.
"""
from runtime.check import GAP, Rows, run_measure

from .catalogue import NUT_FIXING

TOL = 0.005
X, Y, Z = 0, 1, 2
SIDES = (("-X side, your right", -1), ("+X side, your left", 1))


def flats(faces, axis):
    """(offset, centroid) of the plane faces square to the axis."""
    return [(f["centroid"][axis], f["centroid"]) for f in faces
            if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][axis]) > 0.9999]


def flat_at(faces, axis, offset, where):
    return any(abs(o - offset) < TOL and where(c) for o, c in flats(faces, axis))


def round_faces(faces, axis):
    """(center in the two other coordinates, radius, centroid) of the cylinder faces along the axis."""
    keep = [i for i in range(3) if i != axis]
    return [([f["cylinder"]["origin"][i] for i in keep], f["cylinder"]["radius"], f.get("centroid")) for f in faces
            if f.get("cylinder") and abs(f["cylinder"]["axis"][axis]) > 0.9999]


def bores(faces, axis):
    """Every bore along the axis once: (x, distance, diameter), sorted."""
    return sorted({(round(c[0], 3) + 0.0, round(c[1], 3) + 0.0, round(2 * r, 3)) for c, r, _ in round_faces(faces, axis)})


def placed_threads(threads):
    """(designation, axis, axis point, low, high): SolidCraft gives start and end along the thread's own axis from its axis point."""
    out = []
    for t in threads:
        axis, point = t["axis"], t["axis_point"]
        k = max(range(3), key=lambda i: abs(axis[i]))
        low, high = sorted(point[k] + axis[k] * t[e] for e in ("start", "end"))
        out.append((t.get("designation"), k, point, low, high))
    return out


class Check:
    def __init__(self, part, measurement, faces, threads):
        self.part, self.faces, self.threads = part, faces, placed_threads(threads)
        self.rows, self.src = Rows(), f"{part.source} 2019 US p.{part.page}"
        bodies = measurement.get("bodies", [])
        self.body = bodies[0] if len(bodies) == 1 else {}
        self.rows.eq("closed bodies", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, self.src)
        self.box = self.body.get("bbox") or {"min": [None] * 3, "max": [None] * 3}

    def num(self, name, spec, got):
        self.rows.num(name, spec, got, TOL, self.src)

    def true(self, name, cond, note=""):
        self.rows.true(name, cond, self.src, note)

    def gap(self, *names):
        for name in names:
            self.rows.rows.append((GAP, name, "not printed", "-", "", self.src, "scaled from the drawing or chosen; never checked"))

    def envelope(self, s):
        lo, hi = self.box["min"], self.box["max"]
        self.num("side face -X, your right", -s["width"] / 2, lo[X])
        self.num("side face +X, your left", s["width"] / 2, hi[X])
        self.num("foot tip, from the back of the upright", s["leg_y"], hi[Y])
        self.num("upright tip, over the underside of the foot", s["leg_z"], hi[Z])
        self.num("foot: tip of the long tab under the mounting face", -s["tab_h"], lo[Z])
        self.true("upright: long tab past the mounting face", lo[Y] is not None and lo[Y] < -1)

    def foot(self, s):
        thick, slot_in, slot_out = s["foot_t"], s["foot_in"], s["foot_out"]
        self.true("foot thickness: pocket floor at the printed height", flat_at(self.faces, Z, thick, lambda c: c[Y] > thick), f"z = {thick:g}")
        inside = [c for _, c in flats(self.faces, X) if 0 < c[Z] < thick and abs(c[Y] - (slot_in + slot_out) / 2) < TOL and abs(c[X]) < 5]
        for side, sign in SIDES:
            self.true(f"foot slot wall, {side}, from {slot_in:g} to {slot_out:g}", any(c[X] * sign > 0 for c in inside), "square end to the center of the round end")
            self.true(f"long tab of the foot, {side} face",
                      flat_at(self.faces, X, sign * s["tab_w"] / 2, lambda c: -s["tab_h"] < c[Z] < -1 and 0 < c[Y] < slot_in), f"{s['tab_w']:g} wide")
        # the slot's inner end lies in the same plane: alone its centroid is at half the foot, joined with the tab face it is near z = 0
        self.true("foot: tab face toward the tip, from the back of the upright", flat_at(self.faces, Y, slot_in, lambda c: c[Z] < 1), f"y = {slot_in:g}")
        ends = bores(self.faces, Z)
        self.rows.eq("foot: round slot ends", 1, len(ends), self.src)
        self.num("foot: axis of the round slot end, from the back of the upright", slot_out, ends[0][1] if ends else None)
        self.num("foot: slot on the middle plane", 0, ends[0][0] if ends else None)
        self.true("foot: nearer screw place inside the slot",
                  bool(ends) and slot_in < s["foot_mid"] - ends[0][2] / 2 and s["foot_mid"] < ends[0][1], f"y = {s['foot_mid']:g}")

    def upright(self, s):
        for side, sign in SIDES:
            self.true(f"upright slot wall, {side}",
                      flat_at(self.faces, X, sign * s["slot_w"] / 2, lambda c: 0 < c[Y] < 5 and c[Z] > s["foot_t"]), f"{s['slot_w']:g} wide")
        ends = bores(self.faces, Y)
        self.rows.eq("upright: round slot ends", 1, len(ends), self.src)
        self.num("upright: diameter of the round slot end", s["slot_w"], ends[0][2] if ends else None)
        self.num("upright: slot on the middle plane", 0, ends[0][0] if ends else None)

    def walls(self, s):
        half = s["width"] / 2
        inside = [c[X] for _, c in flats(self.faces, X) if c[Y] > s["foot_t"] and c[Z] > s["foot_t"] and abs(c[X]) < half - 0.5]
        self.inner = inside
        for side, sign in SIDES:
            found = any(x * sign > half - 4 for x in inside)
            self.rows.rows.append((GAP if found else False, f"side wall, {side}: an inner face", "not printed", "found" if found else "-", "", self.src,
                                   "the wall is scaled from the drawing; only its presence is looked at"))

    def cover(self, at, width):
        near = [c for x, _, c in round_faces(self.faces, X) if abs(x[0] - at) < 1 and abs(x[1] - at) < 1]
        if self.part.alteration != "C":
            self.rows.eq("M5 cover threads", 0, len(self.threads), self.src)
            self.rows.eq("cover holes in the side walls", 0, len(near), self.src)
            return
        self.rows.eq("M5 cover threads", 2, len(self.threads), self.src)
        for side, sign in SIDES:
            mine = [t for t in self.threads if t[1] == X and t[3] * sign > 0 and t[4] * sign > 0]
            one = mine[0] if len(mine) == 1 else (None, X, (None,) * 3, None, None)
            self.rows.eq(f"cover thread, {side}", "M5", one[0], self.src)
            self.num(f"cover thread, {side}: from the back of the upright", at, one[2][Y])
            self.num(f"cover thread, {side}: over the underside of the foot", at, one[2][Z])
            self.num(f"cover thread, {side}: starts at the side face", sign * width / 2, one[4] if sign > 0 else one[3])
            end = one[3] if sign > 0 else one[4]
            self.true(f"cover thread, {side}: ends at the inner face of its side wall",
                      end is not None and any(x * sign > width / 2 - 4 and abs(x - end) < TOL for x in self.inner),
                      "through the wall and no further; the wall itself is not printed")
        self.gap("cover thread length (the wall is not printed)", "cover tap drill")


def evaluate(part, measurement, faces, threads=()):
    m, s = Check(part, measurement, faces, threads), NUT_FIXING[part.row]
    m.envelope(s)
    m.foot(s)
    m.upright(s)
    m.walls(s)
    m.gap("foot: slot width", "upright thickness", "upright: slot ends and long tab", "side wall thickness", "free edge between the two tips",
          "foot: length of the long tab", "end tabs", "relief behind the upright")
    m.cover(s["cover_at"], s["width"])
    volume = m.body.get("volume_mm3")
    m.rows.gap("mass at 2.70 g/cm3", part.mass_g, None if volume is None else volume * 2.70 / 1000, m.src,
               "walls are scaled from the figure and casting rounds are left out, so the mass is not expected to match")
    return m.rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": "Bracket"}},
                                  {"command": "model.threads", "params": {}}], out, "bracket-6")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces, result[-1]["threads"])
