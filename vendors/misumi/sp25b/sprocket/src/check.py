"""Spec check of an inserted sprocket against MISUMI 2019 US p.1512 (25B) and p.1513 (35B), read from data/ on its own (never the
design's tables).

The sides are named from the page, not from the recipe. The axis is X. The free face of the toothed plate is at x = 0 and the hub ends at
x = L, on the +X side. The keyway, the tapped hole over it and a tooth tip are on +Y. The second tapped hole is 120 degrees from the keyway.
The page does not settle to which side, so the side is not checked.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

TOL = 1e-4
THREAD_TOL = 0.5           # a tapped hole ends on two curved faces


def points(edge):
    out = [edge.get(k) for k in ("start", "mid", "end")]
    return out if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in out) else None


def radius(p):
    return math.hypot(p[1], p[2])


def clockwise(p):
    """Angle in degrees from +Y, clockwise for someone who looks at the end of the hub (from +X toward -X, +Y up)."""
    return math.degrees(math.atan2(-p[2], p[1])) + 0.0


def at_station(edges, x):
    return [ps for ps in map(points, edges) if ps and all(abs(p[0] - x) < TOL for p in ps)]


def tips(part, edges, x):
    """{tooth number: (lowest, highest angle in radians from its center)} on the outside circle at this station; tooth 0 is on +Y."""
    pitch, out = 2 * math.pi / part.teeth, {}
    for ps in at_station(edges, x):
        if not all(abs(radius(p) - part.outside_d / 2) < TOL for p in ps) or max(math.dist(p, ps[1]) for p in ps) < TOL:
            continue
        number = math.floor(math.atan2(ps[1][2], ps[1][1]) / pitch + .5)
        offsets = [(math.atan2(p[2], p[1]) - number * pitch + math.pi) % (2 * math.pi) - math.pi for p in ps]
        low, high = out.get(number % part.teeth, (math.inf, -math.inf))
        out[number % part.teeth] = (min(low, *offsets), max(high, *offsets))
    return out


def flats(faces, axis):
    """(centroid, side it faces) of the flat faces across this axis. A curved face can report a normal too, so the type decides."""
    return [(f["centroid"], 1 if f["plane_normal"][axis] > 0 else -1) for f in faces
            if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid") and abs(abs(f["plane_normal"][axis]) - 1) < 1e-9]


def one(values, want):
    """The measured value nearest to the printed one."""
    return min(values, key=lambda v: abs(v - want), default=None)


def plate(rows, part, faces, edges, src):
    """The toothed plate: Do, Dp, the number of teeth and the width."""
    around = [c for f in faces if (c := f.get("cylinder")) and abs(c["axis"][0]) > .999999]
    seats = [c for c in around if math.hypot(*c["origin"][1:]) > 1]
    seat_rings = uniq([2 * math.hypot(*c["origin"][1:]) for c in seats], tol=TOL)
    rows.num("Dp pitch circle through the centers of the roller seats", part.pitch_d, seat_rings[0] if len(seat_rings) == 1 else None, TOL, src)
    rows.eq("roller seats", part.teeth, len(uniq([math.atan2(c["origin"][2], c["origin"][1]) for c in seats])), src)
    for x, side in ((0.0, "free face"), (part.tooth_w, "hub-side face")):
        rows.eq(f"teeth on the {side} of the plate", part.teeth, len(tips(part, edges, x)), src, f"on the circle Do, at x = {x:g}")
    first = tips(part, edges, 0.0).get(0)
    offset = abs(sum(first)) / 2 * part.outside_d / 2 if first else None
    rows.num("offset between tooth tip and keyway (+Y)", 0, offset, .5, src, "printed: within 0.5 mm")
    return [c for c in around if math.hypot(*c["origin"][1:]) < TOL]


def keyway(rows, part, faces, edges, src):
    # inside the hub only: with some numbers of teeth a tooth flank is flat across Y or Z too
    floor = [c for c, _ in flats(faces, 1) if radius(c) < part.hub_d / 2]
    walls = sorted(c[2] for c, _ in flats(faces, 2) if radius(c) < part.hub_d / 2)
    if not part.key_b:
        rows.eq("no keyway (S)", 0, len(floor) + len(walls), src)
        return
    top = part.bore / 2 + part.key_t
    heights = uniq([c[1] for c in floor], tol=TOL)
    rows.num("t2 keyway floor above the shaft axis (+Y): D/2 + t2", top, heights[0] if len(heights) == 1 else None, TOL, src)
    rows.num("b2 keyway width", part.key_b, walls[-1] - walls[0] if walls else None, TOL, src)
    rows.num("middle of the keyway", 0, (walls[-1] + walls[0]) / 2 if walls else None, TOL, src)
    for x, side in ((0.0, "plate"), (part.length, "hub")):
        open_ = any(all(abs(p[1] - top) < TOL for p in ps) for ps in at_station(edges, x))
        rows.true(f"the keyway is open at the {side} end", open_, src)


def tapped(rows, part, faces, threads, src):
    across = [c for c in hole_cylinders(faces) if abs(c["axis"][0]) < 1e-6]
    if not part.screw:
        rows.eq("no tapped holes (S)", 0, len(across) + len(threads), src)
        return
    x = part.length - part.tap_off
    rows.eq("tapped hole axes", 2, len(across), src)
    for c in across:
        rows.num("l tapped hole axis from the end of the hub", part.tap_off, part.length - c["origin"][0], TOL, src, f"x = {x:g}")
        rows.num("the tapped hole axis meets the shaft axis", 0, radius(c["origin"]), TOL, src)
    rows.eq(f"M{part.screw} threads", [f"M{part.screw}"] * 2, [t.get("designation") for t in threads], src)
    ends = []
    for t in threads:
        both = [[o + a * t[k] for o, a in zip(t["axis_point"], t["axis"])] for k in ("start", "end")]
        ends.append(sorted(both, key=radius))
    from .catalogue import DRAWING
    for name, angle, start in (("over the keyway", 0.0, part.bore / 2 + part.key_t), ("in the plain wall", float(DRAWING["tap_angle"]), part.bore / 2)):
        pair = min(ends, key=lambda e: abs(abs(clockwise(e[1])) - angle), default=None)
        note = "from the keyway, to either side"
        rows.num(f"angle of the tapped hole {name}", angle, abs(clockwise(pair[1])) if pair else None, .01, src, note)
        rows.num(f"x of the thread {name}", x, pair[1][0] if pair else None, TOL, src)
        rows.num(f"the thread {name} ends at the outside of the hub", part.hub_d / 2, radius(pair[1]) if pair else None, THREAD_TOL, src)
        rows.num(f"the thread {name} starts at the " + ("keyway floor" if angle == 0 else "bore"), start, radius(pair[0]) if pair else None,
                 THREAD_TOL, src)


def evaluate(part, measurement, faces, edges, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed sprocket body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    rows.num("free face of the toothed plate at x = 0", 0, lo[0] if lo else None, TOL, src)
    rows.num("L overall length", part.length, hi[0] - lo[0] if lo else None, TOL, src)
    rows.num("Do/2 at the tooth tip on +Y", part.outside_d / 2, hi[1] if hi else None, TOL, src)
    coaxial = plate(rows, part, faces, edges, src)
    diameters = uniq([2 * c["radius"] for c in coaxial], tol=TOL)
    want = {"D shaft bore": part.bore, "H hub diameter": part.hub_d, "Do outside diameter": part.outside_d}
    if part.groove_d:
        want["GD groove diameter"] = part.groove_d
    for name, value in want.items():
        rows.num(name, value, one(diameters, value), TOL, src)
    rows.eq("diameters around the shaft axis", len(want), len(diameters), src, "no other step")
    # Which flat face looks to which side: this fixes the width of the plate, the side of the hub and the side of the groove.
    stops = [(0.0, -1, "free face of the plate"), (part.tooth_w, 1, "hub-side face of the plate"), (part.length, 1, "end of the hub")]
    if part.groove_w:
        stops.append((part.tooth_w + part.groove_w, -1, "hub-side end of the groove"))
    found = [(c[0], side) for c, side in flats(faces, 0)]
    for x, side, name in stops:
        rows.num(f"x of the {name}", x, one([v for v, s in found if s == side], x), TOL, src, f"faces {side:+d} X")
    measured = sorted({(round(x, 3) + 0.0, side) for x, side in found})
    rows.eq("flat faces across the axis (x, side)", sorted((round(x, 3) + 0.0, side) for x, side, _ in stops), measured, src)
    rim = [radius(p) for ps in at_station(edges, part.length) for p in ps]
    rows.num("H at the end of the hub (x = L)", part.hub_d, 2 * max(rim) if rim else None, TOL, src, "hub on the +X side")
    if part.groove_d:
        edge = [radius(p) for ps in at_station(edges, part.tooth_w + part.groove_w) for p in ps]
        rows.num("H where the groove ends", part.hub_d, 2 * max(edge) if edge else None, TOL, src)
        rows.num("GD at the end of the groove", part.groove_d, 2 * one(edge, part.groove_d / 2) if edge else None, TOL, src)
    keyway(rows, part, faces, edges, src)
    tapped(rows, part, faces, threads, src)
    for name, note in (("tooth form: seat radius, flank and tip width", "not printed; the seat has the printed roller diameter, the flank angle is chosen"),
                       ("taper of the tooth tips and round of the hub edge", "drawn without a size; not modeled"),
                       *([("bore of the tapped holes (tap drill)", "not printed; a usual tap drill, chosen"),
                        ("side of the second tapped hole", "the page does not settle it; drawn clockwise from the keyway, seen from the hub end")]
                      if part.screw else [])):
        rows.rows.append((GAP, name, "not printed", "-", "", src, "appearance, approximate; never checked: " + note))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": "Sprocket"}},
                                  {"command": "model.edges", "params": {"body": "Sprocket"}},
                                  {"command": "model.threads", "params": {}}], out, "sprocket")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"), _reply(result[3], "threads"))
