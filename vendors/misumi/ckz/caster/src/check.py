"""Spec check of an inserted caster against MISUMI 2019 US pp.3140-3141, read from data/ on its own (never the design's tables).

Frame: the mounting face (plate top, or the top face of the screw-in hexagon) is z = 0, the wheel hangs below it, the swivel axis is Z,
the wheel trails the swivel axis toward -X and its axle runs along Y. The CSTUNS brake lever is on the -Y side.
Checked: one closed body; H, D, E with its side and B from the wheel; A, C, t and the four holes with F along the trail and G across it,
or the stud (M, l, thread) and the hexagon (b, t); a brake lever only where the type has one, on its side. The swivel radius r, the
load, materials and colors are stated as text. Fork, swivel race, axle, wheel edge chamfers, plate outline and lever shape are appearance.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

TOL = 1e-6
BAND = .01


def points(edge):
    return [p for p in (edge.get(k) for k in ("start", "mid", "end")) if isinstance(p, (list, tuple)) and len(p) == 3]


def span(values):
    """(width, middle) of a set of coordinates."""
    return (max(values) - min(values), (max(values) + min(values)) / 2) if values else (None, None)


def along(face, axis):
    return abs(face["cylinder"]["axis"][axis]) > .999999


def wheel_rows(rows, part, faces, edges, src):
    """D, the axle position (E with its side, H - D/2) and B, all from the largest cylinder along Y: the tread."""
    cylinders = hole_cylinders([f for f in faces if f.get("cylinder") and along(f, 1)])
    tread = max(cylinders, key=lambda c: c["radius"], default=None)
    radius = tread["radius"] if tread else None
    x, z = (tread["origin"][0], tread["origin"][2]) if tread else (None, None)
    rows.num("D wheel diameter", part.d, 2 * radius if radius else None, BAND, src)
    rows.num("E wheel axle behind the swivel axis (x = -E, signed)", -part.offset, x, BAND, src,
             "the wheel trails toward -X" if part.offset else "fixed type: the wheel is under the center")
    rows.num("wheel axle below the mounting face (H - D/2)", -(part.height - part.d / 2), z, BAND, src)
    stations = []
    for edge in edges:
        ring = points(edge)
        if tread is None or len(ring) != 3 or max(math.dist(p, q) for p in ring for q in ring) < TOL:
            continue
        radii = [math.hypot(p[0] - x, p[2] - z) for p in ring]
        ys = [p[1] for p in ring]
        if max(ys) - min(ys) < TOL and max(radii) - min(radii) < TOL and .25 * part.d < radii[0] <= part.d / 2 + BAND:
            stations.append(ys[0])
    width, middle = span(stations)
    rows.num("B wheel width", part.width, width, BAND, src, "between the two side faces of the wheel")
    rows.num("wheel centered in the fork (y)", 0, middle, BAND, src)


def holes(faces, radius):
    """(x, y) of every cylinder along Z of this radius."""
    return [(c["origin"][0], c["origin"][1]) for c in hole_cylinders([f for f in faces if f.get("cylinder") and along(f, 2)])
            if abs(c["radius"] - radius) < BAND]


def plate_rows(rows, part, faces, edges, src):
    top = [p for e in edges for p in points(e) if abs(p[2]) < TOL]
    for name, spec, axis in (("A plate size along the trail (X)", part.plate[0], 0),
                             (("C" if part.plate[1] != part.plate[0] else "A (C)") + " plate size across (Y)", part.plate[1], 1)):
        width, middle = span([p[axis] for p in top])
        rows.num(name, spec, width, BAND, src, "outline of the mounting face")
        rows.num(name + ", centered on the swivel axis", 0, middle, BAND, src)
    found = holes(faces, part.hole / 2)
    rows.eq("d mounting holes", 4, len(found), src)
    for name, spec, axis in (("F hole pitch along the trail (X)", part.pitch[0], 0), ("G or F hole pitch across (Y)", part.pitch[1], 1)):
        width, middle = span([p[axis] for p in found])
        rows.num(name, spec, width, BAND, src)
        rows.num(name + ", centered", 0, middle, BAND, src)
    rows.true("holes at the four corners", len(found) == 4 and all(
        sum(abs(abs(x) - part.pitch[0] / 2) < BAND and abs(abs(y) - part.pitch[1] / 2) < BAND and (x > 0) == sx and (y > 0) == sy
            for x, y in found) == 1 for sx in (True, False) for sy in (True, False)), src)
    # t: the lower rim of each hole
    depths = []
    for x, y in found:
        zs = [p[2] for e in edges for p in points(e) if abs(math.hypot(p[0] - x, p[1] - y) - part.hole / 2) < BAND]
        depths.append(-min(zs) if zs else None)
    depth = depths[0] if depths and None not in depths and len(uniq(depths, tol=BAND)) == 1 else None
    rows.num("t plate thickness", part.plate_t, depth, BAND, src, "length of the mounting holes")


def stud_rows(rows, part, box, faces, edges, threads, src):
    rows.num("l stud length above the mounting face", part.stud_length, box["max"][2] if box else None, BAND, src)
    studs = [c["radius"] for c in hole_cylinders([f for f in faces if f.get("cylinder") and along(f, 2)])
             if math.hypot(c["origin"][0], c["origin"][1]) < BAND and c["radius"] < part.nut_b / 2]
    rows.num("M stud diameter", part.stud, 2 * studs[0] if len(studs) == 1 else None, BAND, src)
    face = [p for e in edges for p in points(e) if abs(p[2]) < TOL]
    width, middle = span([p[1] for p in face])
    rows.num("b across the hexagon flats (Y)", part.nut_b, width, BAND, src, "two flats face +Y and -Y")
    corners, _ = span([p[0] for p in face])
    rows.num("hexagon across corners (X)", 2 * part.nut_b / math.sqrt(3), corners, BAND, src)
    corner = part.nut_b / math.sqrt(3)
    zs = [p[2] for e in edges for p in points(e) if abs(p[0] - corner) < BAND and abs(p[1]) < BAND]
    rows.num("t hexagon height", part.nut_t, -min(zs) if zs else None, BAND, src)
    mine = [t for t in threads if t.get("designation") == f"M{part.stud}"]
    rows.eq(f"one M{part.stud} thread on the stud", 1, len(mine) if len(mine) == len(threads) else -1, src, "coarse pitch")
    ends = None
    if len(mine) == 1:
        axis, at = mine[0]["axis"], mine[0]["axis_point"]
        ends = sorted(at[2] + axis[2] * mine[0][k] for k in ("start", "end"))
    rows.num("thread reaches the stud tip", part.stud_length, ends[1] if ends else None, BAND, src)
    rows.num("thread length, scaled from the drawing", part.thread_length, ends[1] - ends[0] if ends else None, BAND, src,
             "not printed: the drawn length against every printed vertical length of the view, smallest, rounded down")


def evaluate(part, measurement, faces, edges, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed caster body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox") if len(bodies) == 1 else None
    rows.num("H mounting face to wheel bottom", part.height, -box["min"][2] if box else None, BAND, src)
    wheel_rows(rows, part, faces, edges, src)
    if part.design == "plate-caster":
        rows.num("mounting face is the top of the part", 0, box["max"][2] if box else None, BAND, src)
        plate_rows(rows, part, faces, edges, src)
    else:
        stud_rows(rows, part, box, faces, edges, threads, src)
    lever = box["min"][1] + box["max"][1] if box and part.design == "screw-caster" else None
    if part.design == "screw-caster" and part.brake:
        rows.true("brake lever on the -Y side", lever is not None and lever < -1, src, "right side of the front view")
    elif part.design == "screw-caster":
        rows.true("no brake lever", lever is not None and abs(lever) < BAND, src, "the same reach to +Y and -Y")
    if part.swivel_radius is not None:
        rows.rows.append((GAP, "r swivel radius", f"{part.swivel_radius:g}", "-", "", src, "stated as text, not shape"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}},
                {"command": "model.edges", "params": {"body": part.code}}]
    if part.design == "screw-caster":
        commands.append({"command": "model.threads", "params": {}})
    result = run_measure(design, commands, out, "caster")
    threads = _reply(result[3], "threads") if part.design == "screw-caster" else []
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"), threads)
