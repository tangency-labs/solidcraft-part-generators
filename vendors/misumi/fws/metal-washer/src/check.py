"""Spec check of an inserted metal washer against MISUMI 2019 US pp.2310-2311, on the sizes of the code alone (never the design's tables).

The washer lies on z = 0 with its axis along Z. Checked: one closed body, its extents and volume, the circles of the outer diameter and of the
hole on each face (a chamfer is on the face the model says), the straight edges of a flat or a keyway and the side they are on.
"""
import math

from runtime.check import Rows, run_measure

TOL = .002


def segment(radius, distance):
    """Area of a circle beyond a straight line this far from its center."""
    return radius * radius * math.acos(distance / radius) - distance * math.sqrt(radius * radius - distance * distance)


def chamfers(part):
    """(outer top, outer bottom, hole top, hole bottom) chamfer sizes."""
    c, s = part.value, part.shape
    return (c if s in ("CC", "WCC") else 0, c if s == "WCC" else 0, c if s in ("CV", "WCV") else 0, c if s == "WCV" else 0)


def volume(part):
    outer, hole, t = part.d / 2, part.bore / 2, part.t
    out = math.pi * (outer ** 2 - hole ** 2) * t
    top, bottom, in_top, in_bottom = chamfers(part)
    for c in (top, bottom):                           # a triangle turned about the axis: area times the path of its centroid
        out -= c * c / 2 * 2 * math.pi * (outer - c / 3)
    for c in (in_top, in_bottom):
        out -= c * c / 2 * 2 * math.pi * (hole + c / 3)
    if part.shape == "SC":
        out -= segment(outer, part.value) * t
    if part.shape == "WSC":
        out -= 2 * segment(outer, part.value / 2) * t
    if part.shape == "KC":
        half = part.key_b / 2
        inside = half * math.sqrt(hole ** 2 - half ** 2) + hole ** 2 * math.asin(half / hole)
        out -= (part.key_b * (hole + part.key_t) - inside) * t
    return out


def circle(edge):
    """(radius, z) of a circular edge about the Z axis, from its start, middle and end points, or None."""
    points = [edge.get(k) for k in ("start", "mid", "end")]
    if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
        return None
    if max(p[2] for p in points) - min(p[2] for p in points) > TOL:
        return None
    radii = [math.hypot(p[0], p[1]) for p in points]
    if max(radii) - min(radii) > TOL or math.dist(points[0], points[1]) < TOL:
        return None
    return radii[0], points[0][2]


def upright(edges):
    """[(x, y)] of the straight edges along Z."""
    out = []
    for edge in edges:
        a, m, b = (edge.get(k) for k in ("start", "mid", "end"))
        if a and b and abs(a[2] - b[2]) > TOL and math.dist(a[:2], b[:2]) < TOL and (not m or math.dist(a[:2], m[:2]) < TOL):
            out.append((a[0], a[1]))
    return out


def evaluate(part, measurement, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    lo, hi = body.get("bbox", {}).get("min"), body.get("bbox", {}).get("max")
    outer, hole, t = part.d / 2, part.bore / 2, part.t
    flat = part.value if part.shape == "SC" else part.value / 2 if part.shape == "WSC" else None
    want_lo = [-flat if flat is not None else -outer, -outer, 0]
    want_hi = [flat if part.shape == "WSC" else outer, outer, t]
    for i, axis in enumerate("XYZ"):
        rows.num(f"from {axis}", want_lo[i], lo[i] if lo else None, .005, src)
        rows.num(f"to {axis}", want_hi[i], hi[i] if hi else None, .005, src)
    want = volume(part)
    rows.num("volume of the nominal shape", want, body.get("volume_mm3"), want * 1e-5, src, "derived from the code's sizes; mm3")
    found = [c for c in map(circle, edges) if c]

    def has(radius, z):
        return any(abs(r - radius) < TOL and abs(s - z) < TOL for r, s in found)

    top, bottom, in_top, in_bottom = chamfers(part)
    for face, z, c, inner, sign in (("top face", t, top, in_top, -1), ("bottom face", 0, bottom, in_bottom, 1)):
        rows.true(f"outer diameter on the {face}", has(outer - c, z), src)
        if c:
            rows.true(f"chamfer depth on the outer diameter, {face}", has(outer, z + sign * c), src)
        if hole:
            rows.true(f"hole on the {face}", has(hole + inner, z), src)
        if inner:
            rows.true(f"chamfer depth in the hole, {face}", has(hole, z + sign * inner), src)
    if not hole:
        rows.true("no hole", all(r > outer - max(top, bottom) - TOL for r, z in found), src, "V0 is no hole machining")
    lines = upright(edges)

    def line(x, y):
        return any(math.dist((x, y), p) < TOL for p in lines)

    if flat is not None:
        half = math.sqrt(outer * outer - flat * flat)
        for side, x in (("-X", -flat), ("+X", flat))[: 1 if part.shape == "SC" else 2]:
            rows.true(f"flat toward {side}", line(x, half) and line(x, -half), src, "the side is a convention of the model")
    if part.shape == "KC":
        half = part.key_b / 2
        for side, x in (("-X", -half), ("+X", half)):
            rows.true(f"keyway corner at the hole, {side}", line(x, math.sqrt(hole * hole - half * half)), src)
            rows.true(f"keyway floor at V/2+t, {side}", line(x, hole + part.key_t), src, "toward +Y by convention")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


BODY = "Washer"            # the recipe's name, whatever spelling of the code was typed


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.edges", "params": {"body": BODY}}], out, "metal-washer")
    return evaluate(part, result[0], _reply(result[1], "edges"))
