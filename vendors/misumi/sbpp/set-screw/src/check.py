"""Spec check of an inserted soft tip set screw or crush pad against MISUMI 2019 US p.2410, read from data/ on its own (never the
design's tables).

The part lies along X. Set screw: the socket end face at x = 0, the threaded body to x = L, the soft tip from x = L to L + S; L leaves
out the tip, as drawn. Cap form: the head's top face at x = -E, the seat at x = 0, the thread end at x = L, the tip end at x = L + S.
Pad: x from 0 to t. Every diameter is measured from the circles at its own station, so it is tied to one end of the part: a swapped
letter or a mirrored part puts a circle at the wrong station. The thread is a plain cylinder; the pitch is not printed.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = 1e-5


def rings(edges):
    """(radius, x) of every circular edge around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < TOL:
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def stations(part):
    """(name of the side, x, [(letter, diameter)]) of every station that has circles."""
    if part.family == "pad":
        c, r, t = part.chamfer, part.d, part.length
        return [("first end face", 0, [("d - 2C", r - 2 * c)]), ("first chamfer foot", c, [("d", r)]),
                ("second chamfer foot", t - c, [("d", r)]), ("second end face", t, [("d - 2C", r - 2 * c)])]
    end, tip = part.length, part.length + part.S
    out = [("thread end at the tip side", end, [("M", part.M), ("d", part.d)]), ("tip end face", tip, [("d", part.d)])]
    if part.family == "set":
        return [("socket end face", 0, [("M", part.M)])] + out
    return [("head top face at the socket end", -part.E, [("A", part.A)]),
            ("seat under the head", 0, [("A", part.A), ("M", part.M)])] + out


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    start = -part.E if part.family == "cap" else 0
    ends = [f["centroid"][0] for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) > .999]
    circles = rings(edges)
    want = stations(part)
    for side, x, letters in want:
        here = sorted({round(2 * r, 4) for r, s in circles if abs(s - x) < TOL})
        expected = sorted(v for _, v in letters)
        rows.true(f"circles at the {side}: {' and '.join(f'{k} {v:g}' for k, v in letters)}",
                  len(here) == len(expected) and all(abs(a - b) <= .005 for a, b in zip(here, expected)), src,
                  f"measured diameters {here} at x = {x:g}")
    stray = [(round(r, 4), round(s, 4)) for r, s in circles if not any(abs(s - x) < TOL for _, x, _ in want)]
    rows.true("no circle at any other station", not stray, src, f"(radius, x) {stray}")
    widest = part.A if part.family == "cap" else part.d if part.family == "pad" else part.M
    for axis, name in ((1, "Y"), (2, "Z")):
        rows.num(f"widest diameter ({name})", widest, hi[axis] - lo[axis] if lo and hi else None, .005, src)
    if part.family == "pad":
        rows.num("t thickness", part.length, hi[0] - lo[0] if lo and hi else None, .005, src)
        rows.num("first end face at x = 0", 0, lo[0] if lo else None, .005, src)
        if part.chamfer_below:
            face = [r for r, s in circles if abs(s) < TOL]
            leg = part.d / 2 - face[0] if face else None
            rows.true("C less than the printed limit", leg is not None and 0 <= leg < part.chamfer_below, src,
                      f"measured {leg}, printed C<{part.chamfer_below:g}")
        return rows
    tip = part.length + part.S
    rows.num("socket end of the part (x)", start, lo[0] if lo else None, .005, src,
             "head top: E from the seat" if part.family == "cap" else "socket end face")
    rows.num("tip end of the part (x): L + S", tip, hi[0] if hi else None, .005, src, "L leaves out the tip S")
    rows.true("L: thread end face at the tip side", any(abs(x - part.length) <= .005 for x in ends), src, f"x = {part.length:g}")
    if part.family == "cap":
        rows.true("E: seat face under the head", any(abs(x) <= .005 for x in ends), src, "x = 0")
    walls = [f for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) < .01]
    flats = [abs(f["plane_normal"][1] * f["centroid"][1] + f["plane_normal"][2] * f["centroid"][2]) for f in walls]
    rows.eq("hex socket flats", 6, len(flats), src)
    for index, distance in enumerate(flats):
        rows.num(f"B across flats {index}", part.B, 2 * distance, .005, src)
    floor = [x for x in ends if not any(abs(x - v) <= .005 for v in (start, 0, part.length, tip))]
    rows.true("hex socket opens at the socket end face, not at the tip",
              len(floor) == 1 and bool(walls) and all(abs(2 * f["centroid"][0] - floor[0] - start) <= .005 for f in walls), src)
    depth = floor[0] - start if len(floor) == 1 else None
    if part.family == "set":
        rows.num("C socket depth", part.socket_depth, depth, .005, src, "printed C (Min.); the model sits at it")
    else:
        rows.gap("socket depth", part.socket_depth, depth, src,
                 "not printed: scaled from the drawing (appearance, approximate)")
    rows.rows.append((GAP, "thread pitch and helix, chamfers, pad seat", "not printed", "-", "", src, "not modeled; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "set-screw")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
