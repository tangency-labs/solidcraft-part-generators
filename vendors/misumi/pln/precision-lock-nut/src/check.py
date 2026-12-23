"""Spec check of an inserted precision lock nut against MISUMI 2019 US p.1062, read from data/ on its own (never the design's tables).

The nut lies along X: the raised end face (bearing side) at x = 0, the far end face at x = B, the first set screw toward +Z, the slots halfway
between the Y and Z axes. Every letter is measured on the feature its extension lines end at: B between the two end faces, 0.5 from the raised
face to the shoulder, d on the raised face, D on the outside wall, S between the two walls of a slot, T from the line between the two corners of a
slot to its floor (so the floor is sqrt(D^2 - S^2)/2 - T from the axis), M on the bore, m on the set-screw holes. Where that floor is nearer to the
axis than the raised face (M12, M15) the slot runs through the raised face too. The volume ties them together: a slot or a hole that stops short
changes it.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

TOL = 1e-6
SLOTS = (45, 135, 225, 315)            # degrees from +Y toward +Z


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


def turned(p, degrees):
    """(along, across) of a point or a direction in the YZ plane, seen from the direction `degrees`."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return p[1] * c + p[2] * s, p[2] * c - p[1] * s


def slot(faces, edges, degrees):
    """(floor distance from the axis, positions of the two walls, x of both ends of the floor) of the slot on one side."""
    floors, walls = [], []
    for face in faces:
        if not face.get("plane_normal") or not face.get("centroid"):
            continue
        normal, at = turned(face["plane_normal"], degrees), turned(face["centroid"], degrees)
        if abs(normal[0]) > 1 - TOL and at[0] > 0 and abs(at[1]) < 1e-3:
            floors.append(at[0])
        if abs(normal[1]) > 1 - TOL and at[0] > abs(at[1]):
            walls.append(at[1])
    floor, walls = _single(floors), sorted(uniq(walls, tol=TOL))
    if floor is None or not walls:
        return floor, walls, []
    ends = []
    for edge in edges:
        for p in points(edge)[::2]:
            along, across = turned(p, degrees)
            if abs(along - floor) < 1e-5 and walls[0] - 1e-5 <= across <= walls[-1] + 1e-5:
                ends.append(p[0])
    ends = sorted(ends)
    return floor, walls, [ends[0], ends[-1]] if ends else []


def floor_from_axis(part):
    """T is printed from the line between the two corners of a slot, which lie on D: that line is sqrt(D^2 - S^2)/2 from the axis."""
    return math.sqrt(part.outer_d**2 - part.slot_w**2) / 2 - part.slot_t


def screw_holes(faces):
    """(radius, x, direction in degrees, distance of the hole's axis from the nut's axis) of every round hole square to the X axis."""
    walls = [f for f in faces if f.get("cylinder") and f.get("centroid") and abs(f["cylinder"]["axis"][0]) < TOL]
    out = []
    for hole in hole_cylinders(walls):
        y, z = hole["axis"][1:]
        # Two holes on one line (the nut with two set screws) are one cylinder here: each side of the axis is a hole of its own.
        for side in (1, -1):
            mine = [f for f in walls if len(hole_cylinders([hole_face(hole), f])) == 1 and side * (f["centroid"][1] * y + f["centroid"][2] * z) > 0]
            if mine:
                angle = math.degrees(math.atan2(side * z, side * y)) % 360
                out.append((hole["radius"], hole["origin"][0], angle, abs(hole["origin"][1] * z - hole["origin"][2] * y)))
    return sorted(out, key=lambda h: h[2])


def hole_face(hole):
    return {"cylinder": hole}


def volume(part):
    """The nominal volume in mm3: the ring and its raised face, less the slots, less the set-screw holes."""
    outer, bore, deep = part.outer_d / 2, part.thread_d / 2, part.width - part.boss_h
    ring = math.pi * ((outer**2 - bore**2) * deep + ((part.boss_d / 2)**2 - bore**2) * part.boss_h)
    half, floor, boss = part.slot_w / 2, floor_from_axis(part), part.boss_d / 2
    segment = half * math.sqrt(outer**2 - half**2) + outer**2 * math.asin(half / outer) - 2 * half * floor      # over the slot floor, inside D
    notch = boss**2 * math.acos(floor / boss) - floor * math.sqrt(boss**2 - floor**2) if floor < boss else 0     # off the raised face
    r, n = part.screw_d / 2, 200
    hole = 0                                                            # chords of the round hole, each from the bore wall to the outside wall
    for i in range(n):
        t = math.pi * ((i + .5) / n - .5)
        hole += 2 * (r * math.cos(t))**2 * (math.sqrt(outer**2 - (r * math.sin(t))**2) - math.sqrt(bore**2 - (r * math.sin(t))**2)) * math.pi / n
    return ring - part.slots * (segment * deep + notch * part.boss_h) - len(part.screw_angles) * hole


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed nut body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    lo, hi = body.get("bbox", {}).get("min"), body.get("bbox", {}).get("max")
    rows.num("raised end face at x", 0, lo[0] if lo else None, .002, src, "the bearing side; the far end is at x = B")
    rows.num("B width", part.width, hi[0] - lo[0] if lo and hi else None, .002, src, "raised end face to far end face")
    for axis, label in ((1, "Y"), (2, "Z")):
        rows.num(f"D outside diameter ({label})", part.outer_d, hi[axis] - lo[axis] if lo and hi else None, .002, src)

    radii = sorted({round(c["radius"], 6) for c in hole_cylinders(faces)
                    if abs(c["axis"][0]) > 1 - TOL and math.hypot(c["origin"][1], c["origin"][2]) < TOL})
    rows.eq("round walls about the axis (bore, raised face, outside)", 3, len(radii), src)
    bore, boss, outside = radii if len(radii) == 3 else (None, None, None)
    rows.num("M nominal thread diameter (plain bore)", part.thread_d, 2 * bore if bore else None, .002, src, f"printed thread {part.thread}")
    rows.num("d wall of the raised end face", part.boss_d, 2 * boss if boss else None, .002, src)
    rows.num("D outside wall", part.outer_d, 2 * outside if outside else None, .002, src)

    circles = rings(edges)
    rim = _single([r for r, x in circles if lo and abs(x - lo[0]) < TOL and bore and abs(r - bore) > TOL])
    rows.num("d rim of the face at x = 0", part.boss_d, 2 * rim if rim else None, .002, src, "on the bearing side only")
    steps = uniq([f["centroid"][0] for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) > 1 - TOL
                  and lo and lo[0] + TOL < f["centroid"][0] < hi[0] - TOL], tol=TOL)
    shoulder = steps[0] if len(steps) == 1 else None
    rows.num("0.5 raised face to shoulder", part.boss_h, shoulder - lo[0] if shoulder is not None else None, .002, src)

    want_floor = floor_from_axis(part)
    for degrees in SLOTS:
        floor, walls, ends = slot(faces, edges, degrees)
        name = f"slot at {degrees} degrees"
        rows.num(f"T floor of the {name}, from the axis", want_floor, floor, .002, src, "sqrt(D^2 - S^2)/2 - T")
        pair = walls if len(walls) == 2 else None
        rows.num(f"S width of the {name}", part.slot_w, pair[1] - pair[0] if pair else None, .002, src)
        rows.num(f"{name}, centered", 0, (pair[0] + pair[1]) / 2 if pair else None, .002, src)
        start = lo[0] if lo and want_floor < part.boss_d / 2 else shoulder
        rows.true(f"{name} runs to the far end, from the shoulder or through the raised face", start is not None and len(ends) == 2
                  and abs(ends[0] - start) < .002 and abs(ends[1] - hi[0]) < .002, src)

    holes = screw_holes(faces)
    want = part.screw_angles
    rows.eq("m number of set-screw holes", len(want), len(holes), src)
    middle = (part.boss_h + part.width) / 2
    for index, angle in enumerate(want):
        radius, x, got, off = holes[index] if len(holes) == len(want) else (None,) * 4
        name = f"m set-screw hole {index + 1}"
        rows.num(f"{name}, size", part.screw_d, 2 * radius if radius else None, .002, src, "a plain hole at the nominal diameter")
        rows.num(f"{name}, axis through the nut's axis", 0, off, .002, src)
        rows.num(f"{name}, middle of the outside wall", middle, x - lo[0] if lo and x is not None else None, .005, src,
                 "measured from the drawing; not a printed dimension")
        if part.angles_measured:
            rows.num(f"{name}, direction", angle, got, .01, src,
                     "degrees from +Y toward +Z; 110 degrees from the first, measured from the drawing; not a printed dimension")
        else:
            rows.gap(f"{name}, direction", angle, got, src, "the page does not draw a nut with two set screws; appearance, approximate")
    nominal = volume(part)
    rows.num("volume of the nominal shape", nominal, body.get("volume_mm3"), nominal * 1e-4, src, "derived from the values above; mm3")

    for name, spec, why in (("thread helix, pitch and core diameter", part.thread, "a plain bore at M"),
                            ("set screws and locking metal", f"{len(want)} x M{part.screw_d:g}", "no length is printed; left out"),
                            ("chamfer on the outer edge of the far end", "no size", "drawn without a size, left out"),
                            ("perpendicularity of the end face", f"{part.perpendicularity} max", "a tolerance, not geometry")):
        rows.rows.append((GAP, name, spec, "-", "", src, why + "; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "precision-lock-nut")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
