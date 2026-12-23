"""Spec check of an inserted countersunk magnet against the printed 2019 US values, read from data/ (never from the design tables).

The axis is Z: the S face at z = 0 has the plain hole d2, the N face at z = T the 90 degree countersink d1. The two faces are told apart
by their own areas and hole edges, so a magnet with the countersink on the wrong face fails.
"""
from math import dist, pi

from runtime.check import GAP, Rows, run_measure

TOL = .002


def outline_area(part):
    return pi * part.A ** 2 / 4 if part.design == "round-magnet" else part.A ** 2


def volume(part):
    """The outline prism less the through hole and the cone ring around it."""
    R, r, h = part.d1 / 2, part.d2 / 2, part.depth
    cone = pi * h / 3 * (R * R + R * r + r * r)
    return outline_area(part) * part.T - pi * r * r * (part.T - h) - cone


def flat_circle(edge):
    """(z, diameter) of a circular edge about the Z axis, else None."""
    points = [edge.get(k) for k in ("start", "mid", "end")]
    if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
        return None
    radii = [(p[0] ** 2 + p[1] ** 2) ** .5 for p in points]
    levels = [p[2] for p in points]
    if max(levels) - min(levels) > TOL or max(radii) - min(radii) > TOL or dist(points[0], points[1]) < TOL:
        return None
    return round(levels[0], 2) + 0.0, round(2 * radii[0], 2)


def evaluate(part, measurement, faces, edges=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    low, high = (body.get("bbox", {}).get(k) or [None] * 3 for k in ("min", "max"))
    for axis, name in ((0, "A along X"), (1, "A along Y")):
        rows.num(name, part.A, None if low[axis] is None else high[axis] - low[axis], TOL, src)
        rows.num(f"{name}: centered on the hole", 0, None if low[axis] is None else high[axis] + low[axis], TOL, "recipe convention")
    rows.num("S face at z = 0", 0, low[2], TOL, "recipe convention")
    rows.num("T thickness", part.T, high[2], TOL, src)

    def face_area(sign, z):
        found = [f["area"] for f in faces if f.get("plane_normal") and f.get("centroid") and f.get("area") is not None
                 and f["plane_normal"][2] * sign > .999999 and abs(f["centroid"][2] - z) < TOL]
        return found[0] if len(found) == 1 else None

    rows.num("S face: outline less the d2 hole", outline_area(part) - pi * part.d2 ** 2 / 4, face_area(-1, 0), .01, src)
    rows.num("N face: outline less the d1 countersink", outline_area(part) - pi * part.d1 ** 2 / 4, face_area(1, part.T), .01, src)
    if part.design == "square-magnet":
        sides = sorted(round(f["centroid"][i], 2) for f in faces if f.get("plane_normal") and f.get("centroid")
                       for i in (0, 1) if abs(f["plane_normal"][i]) > .999999)
        rows.eq("four flat sides at A / 2", [-part.A / 2, -part.A / 2, part.A / 2, part.A / 2], sides, src)
    want = [(0.0, part.d2), (round(part.T - part.depth, 2), part.d2), (part.T, part.d1)]
    if part.design == "round-magnet":
        want += [(0.0, part.A), (part.T, part.A)]
    got = sorted({c for c in map(flat_circle, edges) if c})
    rows.eq("circle edges: d2 on the S face, 90 degree countersink d1 on the N face", sorted((z, d) for z, d in want), got, src)
    rows.eq("one countersink cone", 1, sum(f.get("surface_type") == "cone" for f in faces), src)
    rows.num("volume", volume(part), body.get("volume_mm3"), .05, src)
    rows.rows.append((GAP, "magnetization, N and S marking", "printed", "-", "", src, "not modeled"))
    rows.rows.append((GAP, f"accessory flat head screw {part.screw}", "printed", "-", "", src, "not modeled"))
    rows.rows.append((GAP, "tolerances and nickel plating", "printed", "-", "", src, "nominal values only"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}},
                {"command": "model.edges", "params": {"body": part.code}}]
    result = run_measure(design, commands, out, "countersunk-magnet")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    edges = result[2]["edges"] if isinstance(result[2], dict) else result[2][0]["edges"]
    return evaluate(part, result[0], faces, edges)
