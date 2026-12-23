"""Spec check of an inserted round magnet against the printed 2019 US p.2474 values, read from data/ (never from the design tables).

The axis is Z, from z = 0 to z = L. Checked: one closed cylinder, its diameter and length inside their printed limits, both end faces
and both sharp edge circles. The magnet is symmetric: it has no side to mirror, and its poles are not modeled.
"""
from math import dist, pi

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .002


def flat_circle(edge):
    """(z, diameter) of a circular edge about the Z axis, else None."""
    points = [edge.get(k) for k in ("start", "mid", "end")]
    if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
        return None
    radii = [(p[0] ** 2 + p[1] ** 2) ** .5 for p in points]
    levels = [p[2] for p in points]
    if max(levels) - min(levels) > TOL or max(radii) - min(radii) > TOL or dist(points[0], points[1]) < TOL:
        return None
    return round(levels[0], 3) + 0.0, round(2 * radii[0], 3)


def limits(rows, name, bounds, got, src, note=""):
    low, high = bounds
    text = f"printed limits {low:.6g} to {high:.6g} mm"
    rows.num(name, (low + high) / 2, got, (high - low) / 2 + 1e-6, src, text + ("; " + note if note else ""))


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    low, high = (body.get("bbox", {}).get(k) or [None] * 3 for k in ("min", "max"))
    size = [None if low[i] is None else high[i] - low[i] for i in range(3)]
    limits(rows, "D outer diameter (X)", part.d_limits, size[0], src)
    limits(rows, "D outer diameter (Y)", part.d_limits, size[1], src)
    limits(rows, "L length", part.l_limits, size[2], src, "end face to end face")
    rows.num("one end face at z = 0", 0, low[2], TOL, "recipe convention")
    for axis, name in ((0, "X"), (1, "Y")):
        rows.num(f"axis at {name} = 0", 0, None if low[axis] is None else high[axis] + low[axis], TOL, "recipe convention")
    walls = [c for c in hole_cylinders(faces) if abs(c["axis"][2]) > .999999]
    diameters = sorted({round(2 * c["radius"], 6) for c in walls})
    limits(rows, "D outer diameter (cylinder)", part.d_limits, diameters[0] if len(diameters) == 1 else None, src)
    rows.eq("faces: one cylinder and two ends", 3, len(faces), src)
    ends = sorted(round(f["centroid"][2], 3) + 0.0 for f in faces if f.get("plane_normal") and f.get("centroid")
                  and abs(f["plane_normal"][2]) > .999999)
    rows.eq("two flat end faces at z = 0 and z = L", [0.0, round(part.L, 3)], ends, src)
    circles = sorted({c for c in map(flat_circle, edges) if c})
    rows.eq("sharp edge circles of D at both ends", [(0.0, round(part.D, 3)), (round(part.L, 3), round(part.D, 3))], circles,
            "drawn outline; the page sizes no chamfer")
    volume = body.get("volume")
    rows.num("volume of the plain cylinder", pi * part.D ** 2 / 4 * part.L, volume, .01 + .001 * part.D * part.L, src)
    for name, why in (("magnetization direction and pole marking", "not modeled; never checked"),
                      ("material, surface treatment and heat resistant temperature", "not geometry; never checked"),
                      ("attraction force and surface flux density", "reference values; never checked")):
        rows.rows.append((GAP, name, "printed", "-", "", src, why))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "round-magnet")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
