"""Spec check of an inserted 5 series tabbed bracket against MISUMI 2019 US pp.2692 to 2695, read from data/ (never the design's tables).

The bracket stands in the corner of its two mounting faces: the foot runs along +Y with its mounting face at z = 0, the upright along +Z
with its mounting face at y = 0, the width along X about x = 0. Stand at the inside of the corner with the foot pointing toward you: +X is
on your left. The letters, each on the feature its lines end at on the page:

  legs        corner (y = 0 or z = 0) to the tip of the foot and of the upright, two different faces
  thickness   the printed one is the foot's, z = 0 to the pocket floor; the upright's is printed on HBLFSNF5 only
  holes       foot: distance from the back of the upright, upright: height over the underside of the foot; the two legs never swap
  tab height  underside of the foot, or back of the upright, to the tip of the tab; a leg without tabs has nothing past its mounting face
  C           one M5 thread in each side wall, 12 from both mounting faces

A size scaled from the figure or chosen is never compared: it is a GAP row.
"""
from runtime.check import GAP, Rows, run_measure

from .catalogue import CAST, NUT_FIXING, TABS, THICK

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

    def envelope(self, width, foot, upright):
        lo, hi = self.box["min"], self.box["max"]
        self.num("side face -X, your right", -width / 2, lo[X])
        self.num("side face +X, your left", width / 2, hi[X])
        self.num("foot tip, from the back of the upright", foot, hi[Y])
        self.num("upright tip, over the underside of the foot", upright, hi[Z])

    def holes(self, leg, axis, places, diameter):
        """Exactly these bores go through the leg; each is named by its printed place."""
        found = bores(self.faces, axis)
        self.rows.eq(f"{leg}: number of holes", len(places), len(found), self.src)
        for x, at in places:
            here = [d for fx, fat, d in found if abs(fx - x) < TOL and abs(fat - at) < TOL]
            self.num(f"{leg}: hole at x {x:g}, {at:g} from the corner, diameter", diameter, here[0] if len(here) == 1 else None)

    def tabs(self, leg, axis, height, columns, present):
        """Tabs stand past the leg's mounting face, one row of them on each hole column."""
        along = Z if axis == Y else Y
        self.num(f"{leg}: lowest point past its mounting face", -height if present else 0, self.box["min"][axis])
        tips = [c for o, c in flats(self.faces, axis) if abs(o + height) < TOL and c[along] > 0]
        if present:
            for x in columns:
                self.true(f"{leg}: tabs on the hole column x {x:g}", any(abs(c[X] - x) < 0.1 for c in tips), "flat tips at the printed height")
        else:
            self.true(f"{leg}: no tabs", not tips, "the page prints tabs on the other leg only")

    def cover(self, at, width, drawn=True):
        on = self.part.alteration == "C"
        near = [(x, r, c) for x, r, c in round_faces(self.faces, X) if abs(x[0] - at) < 1 and abs(x[1] - at) < 1]
        if not (on and drawn):
            self.rows.eq("M5 cover threads", 0, len(self.threads), self.src)
            self.rows.eq("cover holes in the side walls", 0, len(near), self.src)
            if on:
                self.gap("M5 cover threads of alteration C: no depth is printed, not drawn")
            return
        self.rows.eq("M5 cover threads", 2, len(self.threads), self.src)
        for side, sign in SIDES:
            mine = [t for t in self.threads if t[1] == X and t[3] * sign > 0 and t[4] * sign > 0]
            one = mine[0] if len(mine) == 1 else (None, X, (None,) * 3, None, None)
            self.rows.eq(f"cover thread, {side}", "M5", one[0], self.src)
            self.num(f"cover thread, {side}: from the back of the upright", at, one[2][Y])
            self.num(f"cover thread, {side}: over the underside of the foot", at, one[2][Z])
            self.num(f"cover thread, {side}: starts at the side face", sign * width / 2, one[4] if sign > 0 else one[3])
        self.true("cover holes in the outer side walls only", len(near) >= 2 and all(abs(c[X]) > width / 4 for _, _, c in near if c))
        self.gap("cover thread length (the wall is not printed)", "cover tap drill")

    def walls(self, width, foot_t):
        inside = [c[X] for _, c in flats(self.faces, X) if c[Y] > foot_t and c[Z] > foot_t and abs(c[X]) < width / 2 - 0.5]
        for side, sign in SIDES:
            self.true(f"side wall, {side}: an inner face", any(x * sign > width / 2 - 4 for x in inside))
        return [x for x in inside if abs(x) < 4]

    def foot(self, foot_t):
        self.true("foot thickness: pocket floor at the printed height", flat_at(self.faces, Z, foot_t, lambda c: c[Y] > foot_t), f"z = {foot_t:g}")


def cast(m):
    s, tabs = CAST[m.part.row], TABS[m.part.row]
    m.envelope(s["width"], s["leg_y"], s["leg_z"])
    m.foot(s["foot_t"])
    columns = sorted({-s["hole_x"], s["hole_x"]})
    places = lambda a, b: [(x, at) for x in columns for at in (s[a], s[b]) if at]
    m.holes("foot", Z, places("foot_at1", "foot_at2"), s["hole_d"])
    m.holes("upright", Y, places("up_at1", "up_at2"), s["hole_d"])
    m.tabs("foot", Z, s["tab_h"], columns, tabs["foot_tabs"] == "yes")
    m.tabs("upright", Y, s["tab_h"], columns, tabs["up_tabs"] == "yes")
    middle = m.walls(s["width"], s["foot_t"])
    ribbed = m.part.row == "HBLFSDW5"
    m.true("middle rib" if ribbed else "no middle rib", (min(middle, default=0) < 0 < max(middle, default=0)) == ribbed)
    outline = [x for x, r, _ in round_faces(m.faces, X) if r > 10]
    if m.part.row in ("HBLFSNF5", "HBLFSSW5", "HBLFSDW5"):
        # the chord between the tips is the line leg_z * y + leg_y * z = leg_y * leg_z
        past = [s["leg_z"] * y + s["leg_y"] * z > s["leg_y"] * s["leg_z"] for y, z in outline]
        bulges = m.part.row == "HBLFSNF5"
        m.true("free edge curved " + ("outward" if bulges else "inward"), bool(past) and all(p != bulges for p in past))
    else:
        m.true("free edge straight", not outline)
    if s["up_t_printed"]:
        m.true("upright thickness: pocket back at the printed depth", flat_at(m.faces, Y, s["up_t_printed"], lambda c: c[Z] > s["foot_t"]))
    else:
        m.gap("upright thickness")
    m.gap("side wall thickness", "free edge between the two tips", "length and place of the tabs along the leg", "tab width")
    if ribbed:
        m.gap("middle rib thickness")
    m.cover(s["cover_at"], s["width"])


def nut_fixing(m):
    s = NUT_FIXING[m.part.row]
    m.envelope(s["width"], s["leg_y"], s["leg_z"])
    m.foot(s["foot_t"])
    m.num("foot: tip of the long tab under the mounting face", -s["tab_h"], m.box["min"][Z])
    half, wall = s["slot_w"] / 2, (s["foot_in"] + s["foot_out"]) / 2
    for side, sign in SIDES:
        m.true(f"foot slot wall, {side}, from {s['foot_in']:g} to {s['foot_out']:g}",
               flat_at(m.faces, X, sign * half, lambda c: 0 < c[Z] < s["foot_t"] and abs(c[Y] - wall) < TOL), "slot width and both ends")
        m.true(f"long tab of the foot, {side} face", flat_at(m.faces, X, sign * s["tab_w"] / 2, lambda c: -s["tab_h"] < c[Z] < -1 and c[Y] < s["foot_in"]))
    ends = bores(m.faces, Z)
    m.rows.eq("foot: round slot ends", 1, len(ends), m.src)
    m.num("foot: axis of the round slot end, from the back of the upright", s["foot_out"], ends[0][1] if ends else None)
    m.num("foot: diameter of the round slot end", s["slot_w"], ends[0][2] if ends else None)
    m.true("foot: tab face toward the tip, from the back of the upright", flat_at(m.faces, Y, s["foot_in"], lambda c: c[Z] < 0), f"y = {s['foot_in']:g}")
    m.true("foot: nearer screw place inside the slot", bool(ends) and s["foot_in"] < s["foot_mid"] - half and s["foot_mid"] < ends[0][1])
    ups = bores(m.faces, Y)
    m.rows.eq("upright: round slot ends", 1, len(ups), m.src)
    m.true("upright: long tab past the mounting face", m.box["min"][Y] is not None and m.box["min"][Y] < -1)
    m.walls(s["width"], s["foot_t"])
    m.gap("upright thickness", "upright: slot and tab sizes and places", "side wall thickness", "free edge between the two tips", "long tab length", "end tabs")
    m.cover(s["cover_at"], s["width"])


def thick(m):
    s = THICK[m.part.row]
    m.envelope(s["width"], s["leg"], s["leg"])
    m.true("foot thickness: top of the foot at the printed height", flat_at(m.faces, Z, s["foot_t"], lambda c: c[Y] > s["at"] - 10), f"z = {s['foot_t']:g}")
    columns = [-s["hole_x"], s["hole_x"]]
    for leg, axis in (("foot", Z), ("upright", Y)):
        m.holes(leg, axis, [(x, s["at"]) for x in columns], s["hole_d"])
        m.tabs(leg, axis, s["tab_h"], columns, True)
    m.gap("upright thickness", "tip cuts and diagonal", "length and place of the tabs along the leg", "tab width", "hollow back (not modeled)")
    m.cover(s["cover_at"], s["width"], drawn=False)


def evaluate(part, measurement, faces, threads=()):
    m = Check(part, measurement, faces, threads)
    {"hblfsn5-cast-bracket": cast, "hblfsn5-nut-fixing-bracket": nut_fixing, "hblfsn5-thick-bracket": thick}[part.design](m)
    volume = m.body.get("volume_mm3")
    m.rows.gap("mass at 2.70 g/cm3", part.mass_g, None if volume is None else volume * 2.70 / 1000, m.src,
               "walls are scaled from the figure and the casting reliefs are left out, so the mass is not expected to match")
    return m.rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": "Bracket"}},
                                  {"command": "model.threads", "params": {}}], out, "bracket-5")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces, result[-1]["threads"])
