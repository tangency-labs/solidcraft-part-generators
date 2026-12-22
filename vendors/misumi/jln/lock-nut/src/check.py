"""Spec check of an inserted lock nut against MISUMI 2019 US p.1060, read from data/ on its own (never the design's tables).

The nut lies along X: the plain end face at x = 0, the chamfered end face at x = B, the slots on the Y and Z axes. Every letter is measured
on the feature its extension lines end at: D1 on the outside wall, D2 on the rim of the chamfered end face, B between the end faces, d
between the floors of opposite slots, S between the two walls of a slot, T from D1 to a slot floor, M on the bore. The volume ties them
together: a slot that stops short, an extra chamfer or a missing one changes it.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

TOL = 1e-6
SLOTS = (("+Y", 1, 1), ("+Z", 2, 1), ("-Y", 1, -1), ("-Z", 2, -1))


def points(edge):
    found = [edge.get(k) for k in ("start", "mid", "end")]
    return found if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in found) else []


def rings(edges):
    """(radius, x) of every circular edge or arc around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        found = points(edge)
        if not found or max(math.dist(p, q) for p in found for q in found) < TOL:
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in found], [p[0] for p in found]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def _single(values):
    values = uniq(values, tol=TOL)
    return values[0] if len(values) == 1 else None


def slot(faces, edges, axis, sign):
    """(floor distance from the axis, positions of the walls, first and last x of the floor's corners) of the slot on one side."""
    across = 3 - axis
    flat = [f for f in faces if f.get("plane_normal") and f.get("centroid")]
    floor = _single([sign * f["centroid"][axis] for f in flat if abs(f["plane_normal"][axis]) > 1 - TOL
                     and sign * f["centroid"][axis] > 0 and abs(f["centroid"][across]) < 1e-3])
    walls = uniq([f["centroid"][across] for f in flat if abs(f["plane_normal"][across]) > 1 - TOL
                  and sign * f["centroid"][axis] > abs(f["centroid"][across])], tol=TOL)
    corners = [] if floor is None or not walls else uniq(
        [p[0] for e in edges for p in points(e)[::2] if abs(sign * p[axis] - floor) < 1e-5 and min(abs(p[across] - w) for w in walls) < 1e-5], tol=1e-5)
    return floor, walls, corners


def volume(part):
    """The nominal volume in mm3: a ring, less the chamfer, less the slots (each integrated over its width and depth)."""
    outer, face, lean = part.outer_d / 2, part.face_d / 2, math.tan(math.radians(part.chamfer_angle))
    ring = math.pi * (outer**2 - (part.thread_d / 2)**2) * part.thickness
    leg = outer - face
    chamfer = math.pi * leg**2 * lean * (outer - leg / 3)              # Pappus: a triangle with legs `leg` and leg x lean, at the outside

    def simpson(f, a, b, n=40):
        h = (b - a) / n
        return h / 3 * sum(f(a + i * h) * (1 if i in (0, n) else 4 if i % 2 else 2) for i in range(n + 1))

    def column(z):                                                     # axial length of material, summed from the slot floor to the outside
        return simpson(lambda y: part.thickness - max(0, math.hypot(y, z) - face) * lean, part.slot_floor_d / 2, math.sqrt(outer**2 - z**2))
    return ring - chamfer - part.slots * simpson(column, -part.slot_width / 2, part.slot_width / 2)


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed nut body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    lo, hi = body.get("bbox", {}).get("min"), body.get("bbox", {}).get("max")
    rows.num("plain end face at x = 0", 0, lo[0] if lo else None, .002, src, "the side view has the chamfer on the other end")
    rows.num("B thickness", part.thickness, hi[0] - lo[0] if lo and hi else None, .002, src, "end face to end face")

    radii = sorted({round(c["radius"], 6) for c in hole_cylinders(faces)
                    if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < TOL})
    rows.eq("coaxial cylinders (bore and outside)", 2, len(radii), src)
    bore, outside = radii if len(radii) == 2 else (None, None)
    rows.num("D1 outside diameter", part.outer_d, 2 * outside if outside else None, .002, src, "the outside wall between the slots")
    rows.num("M nominal thread diameter (plain bore)", part.thread_d, 2 * bore if bore else None, .002, src)

    circles = rings(edges)
    def rim(x):
        return _single([r for r, s in circles if abs(s - x) < TOL and bore and abs(r - bore) > TOL])
    start, far = (rim(lo[0]), rim(hi[0])) if lo and hi else (None, None)
    rows.num("no chamfer on the plain end: rim diameter", part.outer_d, 2 * start if start else None, .002, src, "the left outer edge is drawn sharp")
    rows.num("D2 rim diameter of the chamfered end", part.face_d, 2 * far if far else None, .002, src)
    walls = [hi[0] - s for r, s in circles if outside and hi and abs(r - outside) < TOL and s - lo[0] > TOL]
    axial, radial = min(walls) if walls else None, outside - far if outside and far else None
    angle = math.degrees(math.atan2(axial, radial)) if axial and radial else None
    rows.num("30 degree outer chamfer, from the end face", part.chamfer_angle, angle, .01, src, "at x = B only")

    corner = part.thickness - (math.hypot(part.slot_floor_d, part.slot_width) - part.face_d) / 2 * math.tan(math.radians(part.chamfer_angle))
    floors = {}
    for name, axis, sign in SLOTS:
        floor, sides, ends = slot(faces, edges, axis, sign)
        floors[name] = floor
        rows.num(f"T depth of the {name} slot, from D1", part.slot_depth, outside - floor if outside and floor else None, .002, src)
        pair = sides if len(sides) == 2 else (None, None)
        rows.num(f"S width of the {name} slot", part.slot_width, pair[1] - pair[0] if len(sides) == 2 else None, .002, src)
        rows.num(f"{name} slot centered on the axis", 0, (pair[0] + pair[1]) / 2 if len(sides) == 2 else None, .002, src)
        rows.true(f"{name} slot runs from the plain end to the chamfer", len(ends) == 2 and abs(ends[0]) < .002 and abs(ends[1] - corner) < .002, src,
                  f"floor corners at x = 0 and x = {corner:.4f}")
    for a, b in (("+Y", "-Y"), ("+Z", "-Z")):
        rows.num(f"d between the floors of the {a} and {b} slots", part.slot_floor_d, floors[a] + floors[b] if floors[a] and floors[b] else None, .002, src)
    want = volume(part)
    rows.num("volume of the nominal shape", want, body.get("volume_mm3"), want * 1e-5, src, "derived from the printed values; mm3")

    unprinted = "appearance, approximate; never checked"
    rows.rows.append((GAP, "thread helix, pitch and core diameter", f"M{part.thread_d} x {part.pitch}", "-", "", src, "a plain bore at M; " + unprinted))
    rows.rows.append((GAP, "bore chamfers", "no size", "-", "", src, "drawn without a size, left out; never checked"))
    rows.rows.append((GAP, "reference weight", f"{part.weight} g", "-", "", src, "no density is printed and the thread is a plain bore; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "lock-nut")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
