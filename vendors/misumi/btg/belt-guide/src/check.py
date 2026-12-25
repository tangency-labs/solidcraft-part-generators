"""Spec check of an inserted belt guide against MISUMI 2019 US p.1446, read from data/ (never the design's tables).

The sides are named from the page: the flat back is z = 0, the channel is open toward +Z, the guide runs along X from x = 0 to x = L and
y = 0 is the middle of the width. The counterbores start at the channel floor. Every face is looked for in the region of its own feature.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 1e-3


def near(a, b, tol=TOL):
    return a is not None and b is not None and abs(a - b) <= tol


def flats(faces, axis, sign):
    """Centroids of the flat faces that look along +axis (sign 1) or -axis (sign -1)."""
    return [f["centroid"] for f in faces if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")
            and f["plane_normal"][axis] * sign > .999999]


def heights(edges, x, radius):
    """The z of the circular edges of this radius around the upright line through (x, 0)."""
    out = set()
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points) or math.dist(points[0], points[1]) < TOL:
            continue
        if all(near(math.hypot(p[0] - x, p[1]), radius) and near(p[2], points[0][2]) for p in points):
            out.add(round(points[0][2], 3) + 0.0)
    return sorted(out)


def _channel(rows, part, faces, src):
    walls = {}
    for sign, side in ((1, "-Y"), (-1, "+Y")):          # the wall on the -Y side looks toward +Y, into the channel
        found = [c for c in flats(faces, 1, sign) if c[1] * sign < 0]
        rows.eq(f"one channel wall on the {side} side", 1, len(found), src)
        walls[side] = found[0] if len(found) == 1 else None
        rows.num(f"A/2 channel wall on the {side} side", -sign * part.A / 2, walls[side][1] if walls[side] else None, TOL, src)
        rows.num(f"middle of the wall height on the {side} side, between B and D", (part.B + part.D) / 2,
                 walls[side][2] if walls[side] else None, TOL, src, "the wall runs from the channel floor to the lip")
    up = flats(faces, 2, 1)
    lips = [c for c in up if abs(c[1]) > part.A / 2]
    rows.eq("lip faces on both sides at D", [round(part.D, 3)] * 2, [round(c[2], 3) + 0.0 for c in lips], src)
    floor = [c for c in up if abs(c[1]) < part.A / 2 and c[2] > part.B - .5]
    rows.eq("one channel floor", 1, len(floor), src)
    height = floor[0][2] if len(floor) == 1 else None
    rows.num("B channel floor above the back", part.B, height, TOL, src)
    rows.num("E depth of the channel below the lips", part.E, lips[0][2] - height if lips and height is not None else None, TOL, src)


def _holes(rows, part, faces, edges, src):
    found = hole_cylinders(faces)
    rows.eq("cylinders (two for each counterbored hole)", 2 * len(part.positions), len(found), src)
    for n, x in enumerate(part.positions, 1):
        note = f"x = {x:g}, F + {n - 1} x P" if n > 1 else f"x = F = {x:g}"
        rows.eq(f"hole {n}: d from the back to the counterbore floor", [0.0, round(part.B - part.h, 3)], heights(edges, x, part.d / 2), src, note)
        rows.eq(f"hole {n}: d1, h deep from the channel floor", [round(part.B - part.h, 3), round(part.B, 3)],
                heights(edges, x, part.d1 / 2), src, note)
    if part.positions:
        rows.num("F from the last hole to the far end", part.positions[0], part.length - max(c["origin"][0] for c in found) if found else None, TOL, src)


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    if not lo or not hi:
        rows.true("the body has a size", False, src)
        return rows
    for name, spec, got in (("start end at x = 0", 0, lo[0]), ("L far end", part.length, hi[0]), ("C/2 on the -Y side", -part.C / 2, lo[1]),
                            ("C/2 on the +Y side", part.C / 2, hi[1]), ("flat back at z = 0", 0, lo[2]), ("D overall height", part.D, hi[2])):
        rows.num(name, spec, got, TOL, src)
    _channel(rows, part, faces, src)
    _holes(rows, part, faces, edges, src)
    rows.rows.append((GAP, "lead-in slope at both ends of the channel floor", "not printed", "-", "", src, "drawn without a size; left out; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.faces", "params": {"body": "Main"}},
                                  {"command": "model.edges", "params": {"body": "Main"}}], out, "belt-guide")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
