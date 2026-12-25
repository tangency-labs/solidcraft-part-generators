"""Spec check of an inserted height adjusting spacer against MISUMI 2019 US p.384, read from data/ on its own (never the design's tables).

The spacer is a plate across the X axis, from x = 0 to x = T, with the axis of the bushing on X. The flats of the square flange lie across
the Y and Z axes, those of the compact flange across the Y axis, so its long side and its holes run along Z.
Checked: one closed body; T; the bore D; the overall size over Y and Z, centered on the bore; the number, the centers, the diameter and both
ends of every mounting hole; the area of the end face of the round and the compact flange. The form of the rounded corners of the square
flange is not printed, so the area of that face is a declared gap.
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


def segment(radius, half):
    """The area a flat at the distance `half` from the center cuts off a disc."""
    return radius ** 2 * math.acos(half / radius) - half * math.sqrt(radius ** 2 - half ** 2)


def face_area(part):
    radius = part.flange / 2
    area = math.pi * (radius ** 2 - (part.bore / 2) ** 2 - len(part.holes) * (part.hole / 2) ** 2)
    return area - {"round": 0, "compact": 2, "square": 4}[part.shape] * segment(radius, part.across[0] / 2)


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    size = [hi[i] - lo[i] for i in range(3)] if lo and hi else [None] * 3
    middle = [(hi[i] + lo[i]) / 2 for i in range(3)] if lo and hi else [None] * 3
    rows.num("T thickness", part.thickness, size[0], NEAR, src, f"printed limits {part.thickness_limits[0]:g} to {part.thickness_limits[1]:g} mm")
    names = {"round": ("H outside diameter over Y", "H outside diameter over Z"), "square": ("W over the flats, Y", "W over the flats, Z"),
             "compact": ("D+5.9 over the flats, Y", "H over the round ends, Z")}[part.shape]
    for axis, name in enumerate(names, 1):
        rows.num(name, part.across[axis - 1], size[axis], NEAR, src)
        rows.num(name + ": centered on the bore", 0, middle[axis], NEAR, src)

    cylinders = [c for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999]
    coaxial = sorted(c["radius"] for c in cylinders if math.hypot(*c["origin"][1:]) < NEAR)
    rows.eq("coaxial cylinders (bore and rim)", 2, len(coaxial), src)
    rows.num("D bore", part.bore, 2 * coaxial[0] if len(coaxial) == 2 else None, NEAR, src,
             f"printed limits {part.bore_limits[0]:g} to {part.bore_limits[1]:g} mm")
    rim = 2 * coaxial[1] if len(coaxial) == 2 else None
    if part.shape == "square":
        rows.gap("H across the rounded corners", part.flange, rim, src,
                 "H is printed; the form of the corner round is not, and is drawn as one cylinder about the axis")
    else:
        rows.num("H outside diameter", part.flange, rim, NEAR, src)

    walls = [c for c in cylinders if math.hypot(*c["origin"][1:]) >= NEAR]
    rows.eq("mounting holes", len(part.holes), len(walls), src)
    rings = circles(edges)
    for number, center in enumerate(part.holes, 1):
        name = f"hole {number} at y {center[0]:+.4g} z {center[1]:+.4g}"
        here = [c for c in walls if math.dist(c["origin"][1:], center) < NEAR]
        rows.num(f"{name}: d", part.hole, 2 * here[0]["radius"] if len(here) == 1 else None, NEAR, src)
        ends = sorted(x for x, at, r in rings if math.dist(at, center) < NEAR and abs(r - part.hole / 2) < NEAR)
        rows.true(f"{name}: through", len(ends) == 2 and abs(ends[0]) < NEAR and abs(ends[1] - part.thickness) < NEAR, src)

    for name, sign, x in (("face at x = 0", -1, 0), ("face at x = T", 1, part.thickness)):
        areas = [f["area"] for f in faces if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("area")
                 and f["plane_normal"][0] * sign > .999999 and abs(f["centroid"][0] - x) < NEAR]
        got = sum(areas) if areas else None
        if part.shape == "square":
            rows.gap(f"area of the {name}", face_area(part), got, src, "it depends on the corner round, whose form is not printed")
        else:
            rows.num(f"area of the {name}", face_area(part), got, .05, src, "worked out from the printed sizes")
    for name, value in (("parallelism of the faces", "0.01"), ("material", part.material)):
        rows.rows.append((GAP, name, value, "-", "", src, "DECLARED GAP: not geometry; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "flange-spacer")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
