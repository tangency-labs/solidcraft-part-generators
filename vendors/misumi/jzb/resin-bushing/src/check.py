"""Spec check of an inserted polyacetal bushing against MISUMI 2019 US p.463, read from data/ on its own (never the design's tables).

The bushing lies along X. JZB runs from x = 0 to x = L. JZF has the free face of its shoulder at x = 0, the shoulder T thick and the sleeve
L long behind it, so it ends at x = T + L. Checked: one closed body; L; the bore inside its limits after press-fit (the only ones the page
prints) and the outside diameter inside its own; the shoulder F and T; b at the first end of the bore; the smaller far end, a long and 0.3 mm (JZB)
or c (JZF) smaller per side; the other edges are sharp.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

NEAR = .005


def circles(edges):
    """(x, radius) of every full circle about the X axis."""
    out = []
    for edge in edges:
        a, b, c = (edge.get(k) for k in ("start", "mid", "end"))
        if a is None or b is None or c is None or math.dist(a, c) > NEAR or math.dist(a, b) < NEAR or abs(a[0] - b[0]) > NEAR:
            continue
        if math.hypot(a[1] + b[1], a[2] + b[2]) / 2 < NEAR:
            out.append((a[0], math.dist(a, b) / 2))
    return out


def limits(rows, name, bounds, got, src):
    low, high = bounds
    rows.num(name, (low + high) / 2, got, (high - low) / 2, src, f"printed limits {low:.6g} to {high:.6g} mm")


def legs(rings, x, into, wall, inside):
    """Both legs of the chamfer between the end face at x and the cylinder of radius `wall`: (radial, axial). `into` points into the part."""
    face = [r for at, r in rings if abs(at - x) < NEAR]
    walls = [(at - x) * into for at, r in rings if abs(r - wall) < NEAR and (at - x) * into > -NEAR]
    if not face or not walls:
        return None, None
    return (min(face) - wall if inside else wall - max(face)), min(walls)


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    x0, x1 = (lo[0], hi[0]) if lo and hi else (None, None)
    rows.num("first end face at x = 0", 0, x0, NEAR, src)
    cylinders = [c for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999 and math.hypot(*c["origin"][1:]) < NEAR]
    radii = sorted(c["radius"] for c in cylinders)
    count = 3 if part.shoulder else 2
    rows.eq("coaxial cylinders" + (" (bore, outside, shoulder)" if part.shoulder else " (bore, outside)"), count, len(radii), src)
    known = len(radii) == count
    bore, outside = (radii[0], radii[1]) if known else (None, None)
    limits(rows, "d bore, limits after press-fit", part.inner_limits, 2 * bore if known else None, src)
    limits(rows, "D outside diameter", part.outer_limits, 2 * outside if known else None, src)
    rings = circles(edges)
    start = x0
    if part.shoulder:
        rows.num("F shoulder diameter", part.flange_d, 2 * radii[2] if known else None, NEAR, src)
        for axis, name in ((1, "Y"), (2, "Z")):
            rows.num(f"F over {name}", part.flange_d, hi[axis] - lo[axis] if lo and hi else None, NEAR, src)
        rim = sorted(at for at, r in rings if known and abs(r - radii[2]) < NEAR)
        rows.true("shoulder at the first end, with sharp edges", rim and x0 is not None and abs(rim[0] - x0) < NEAR, src)
        limits(rows, "T thickness of the shoulder", part.flange_t_limits, rim[-1] - rim[0] if rim else None, src)
        start = rim[-1] if rim else None
        meets = any(known and abs(r - outside) < NEAR and start is not None and abs(at - start) < NEAR for at, r in rings)
        rows.true("the sleeve meets the shoulder without a chamfer", meets, src, "as drawn")
    got = x1 - start if x1 is not None and start is not None else None
    limits(rows, "L length" + (", without the shoulder" if part.shoulder else ""), part.length_limits, got, src)
    ends = [("b, first end of the bore", x0, 1, bore, True, part.mouth, part.mouth),
            ("a and c, far end outside" if part.shoulder else "a and 0.3, far end outside", x1, -1, outside, False, part.tip, part.lead),
            ("sharp edge, far end of the bore", x1, -1, bore, True, 0, 0)]
    if not part.shoulder:
        ends.append(("sharp edge, first end outside", x0, 1, outside, False, 0, 0))
    for name, x, into, wall, inside, radial, axial in ends:
        found = legs(rings, x, into, wall, inside) if known and x is not None else (None, None)
        for leg, want, value in zip(("radial", "axial"), (radial, axial), found):
            rows.num(f"{name}, {leg}", want, value, NEAR, src)
    gaps = [("diameter of the bore before press-fit", "not printed"), ("material", part.material)]
    if part.mouth_form == "R":
        gaps.append(("round form of b", f"R{part.mouth:g}, drawn as a flat chamfer with the same legs"))
    if part.shoulder:
        gaps.append(("round form of the far end", "drawn round on the page with a and c unequal; modeled as a cone with these legs"))
    for name, value in gaps:
        rows.rows.append((GAP, name, value, "-", "", src, "DECLARED GAP: never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "resin-bushing")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
