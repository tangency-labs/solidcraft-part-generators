"""Spec check of an inserted fixing plate against MISUMI 2019 US p.384, read from data/ on its own (never the design's tables).

The bushing axis is the X axis. The plate lies across it from x = 0 to x = t, above the axis: the far edge at z = H, the arc D1 at the lower
edge about the axis, the holes at y = +-P/2, z = h. Checked: one closed body; t, W, H and B from the outline; the arc and its center; both
holes; both corner chamfers; the area of each face, worked out from the printed sizes.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

NEAR = .005


def circles(edges):
    """(x, (y, z), radius) of every full circle in a plane across X."""
    out = []
    for edge in edges:
        a, b, c = (edge.get(k) for k in ("start", "mid", "end"))
        if a is None or b is None or c is None or math.dist(a, c) > NEAR or math.dist(a, b) < NEAR or abs(a[0] - b[0]) > NEAR:
            continue
        out.append((a[0], ((a[1] + b[1]) / 2, (a[2] + b[2]) / 2), math.dist(a, b) / 2))
    return out


def face_area(part):
    """The rectangle W by B less two chamfers, two holes and the part of the D1 disc above its lower edge at H - B."""
    radius, low = part.groove_d / 2, part.top - part.side
    bite = radius ** 2 * math.acos(low / radius) - low * math.sqrt(radius ** 2 - low ** 2)
    return part.width * part.side - part.corner ** 2 - math.pi * part.hole ** 2 / 2 - bite


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min") or [None] * 3, box.get("max") or [None] * 3
    known = None not in lo and None not in hi
    rows.num("t thickness", part.thickness, hi[0] - lo[0] if known else None, NEAR, src, "printed limits +-0.05 mm")
    rows.num("W width", part.width, hi[1] - lo[1] if known else None, NEAR, src)
    rows.num("W centered on the bushing axis", 0, (hi[1] + lo[1]) / 2 if known else None, NEAR, src)
    rows.num("H bushing axis to the far edge", part.top, hi[2], NEAR, src)
    rows.num("B side edge, from the lower corner to the far edge", part.side, hi[2] - lo[2] if known else None, NEAR, src)

    cylinders = [c for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999]
    arcs = [c for c in cylinders if math.hypot(*c["origin"][1:]) < NEAR]
    rows.num("D1 arc about the bushing axis", part.groove_d, 2 * arcs[0]["radius"] if len(arcs) == 1 else None, NEAR, src,
             f"printed limits {part.groove_limits[0]:g} to {part.groove_limits[1]:g} mm")
    walls = [c for c in cylinders if math.hypot(*c["origin"][1:]) >= NEAR]
    rows.eq("holes", 2, len(walls), src)
    rings = circles(edges)
    for side, y in (("+Y", part.pitch / 2), ("-Y", -part.pitch / 2)):
        here = [c for c in walls if math.dist(c["origin"][1:], (y, part.hole_h)) < NEAR]
        rows.num(f"d hole, {side} side, at P/2 and h", part.hole, 2 * here[0]["radius"] if len(here) == 1 else None, NEAR, src)
        ends = sorted(x for x, at, r in rings if math.dist(at, (y, part.hole_h)) < NEAR and abs(r - part.hole / 2) < NEAR)
        rows.true(f"d hole, {side} side: through", len(ends) == 2 and abs(ends[0]) < NEAR and abs(ends[1] - part.thickness) < NEAR, src)

    flats = [f for f in faces if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid") and f.get("area")]
    for side, sign in (("+Y", 1), ("-Y", -1)):
        slant = [f for f in flats if f["plane_normal"][1] * sign > .01 and f["plane_normal"][2] > .01]
        one = slant[0] if len(slant) == 1 else None
        rows.num(f"C1 corner, {side} side: angle", 45, math.degrees(math.atan2(one["plane_normal"][2], one["plane_normal"][1] * sign)) if one else None,
                 .01, src)
        rows.num(f"C1 corner, {side} side: leg", part.corner, one["area"] / part.thickness / math.sqrt(2) if one else None, NEAR, src)
        rows.true(f"C1 corner, {side} side: at the far edge", one and math.dist(one["centroid"][1:], (
            sign * (part.width - part.corner) / 2, part.top - part.corner / 2)) < NEAR, src)
    for name, sign, x in (("face at x = 0", -1, 0), ("face at x = t", 1, part.thickness)):
        areas = [f["area"] for f in flats if f["plane_normal"][0] * sign > .999999 and abs(f["centroid"][0] - x) < NEAR]
        rows.num(f"area of the {name}", face_area(part), sum(areas) if areas else None, .02, src, "worked out from the printed sizes")
    why = "DECLARED GAP: reference dimension of the bushing in its housing; not on the plate"
    for name in ("D", "F", "G"):
        rows.rows.append((GAP, f"{name} (reference)", f"{part.reference[name]:g}", "-", "", src, why))
    rows.rows.append((GAP, "mass", f"{part.reference['mass']:g} g", "-", "", src, "DECLARED GAP: printed once for several sizes; never checked"))
    rows.rows.append((GAP, "material and surface roughness", "304 stainless steel, 6.3", "-", "", src, "DECLARED GAP: not geometry; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "fixing-plate")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
