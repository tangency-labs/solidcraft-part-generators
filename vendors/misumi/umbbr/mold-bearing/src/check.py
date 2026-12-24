"""Spec check of an inserted mold bearing against MISUMI 2019 US p.1170, read from data/ on its own (never the design's tables).

The part lies along X, one side face of the tire at x = 0 and the other at x = B; its two bodies are the tire and the bearing. Each printed
letter is measured on the feature its extension lines end at: D over the crown, B on the side faces of the tire, D1 on the bearing's outside and
on the tire's bore around it, B1 on the side faces of the bearing, d on the bore wall, r on the rounds at both ends of the bore, R from the top
of the crown and the two circles where it meets the side faces.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 1e-5
FIT = .002         # mm: the model is drawn at the nominal values
BODIES = ("Tire", "Bearing")


def rings(edges):
    """(radius, x) of every circular edge around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < TOL:
            continue                                      # a collapsed edge, not a circle
        middle = [(a + b) / 2 for a, b in zip(points[0], points[2])]
        if math.dist(points[0], points[2]) > TOL and math.dist(points[1], middle) < TOL:
            continue                                      # a straight edge
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def walls(faces):
    """The radii of the cylinders around the X axis, smallest first."""
    return sorted(c["radius"] for c in hole_cylinders(faces, tol=TOL)
                  if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < TOL)


def crown_radius(half, sag):
    """The radius of the arc that rises by `sag` over half its chord."""
    return (half * half + sag * sag) / (2 * sag) if half and sag and sag > TOL else None


def _minus(a, b):
    return None if a is None or b is None else a - b


def _twice(a):
    return None if a is None else 2 * a


def _at(circles, x):
    """The radii of the circles in the plane at x, smallest first."""
    return sorted(r for r, s in circles if x is not None and abs(s - x) < TOL)


def evaluate(part, measurement, faces, edges):
    """`faces` and `edges` are {"Tire": [...], "Bearing": [...]}."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("two closed bodies (tire, bearing)", 2, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    boxes = sorted((b["bbox"] for b in bodies), key=lambda b: b["max"][1] - b["min"][1]) if len(bodies) == 2 else [None, None]
    ring, tire = ((b["min"], b["max"]) if b else ([None] * 3, [None] * 3) for b in boxes)
    limits = f"shape {part.shape}, printed +-"

    rows.num("tire side face at x = 0", 0, tire[0][0], FIT, "recipe convention")
    rows.num("B width of the tire", part.width, _minus(tire[1][0], tire[0][0]), FIT, src, f"{limits}{part.width_tol:g}; side face to side face")
    for axis, name in ((1, "Y"), (2, "Z")):
        rows.num(f"D over the crown ({name})", part.outer, _minus(tire[1][axis], tire[0][axis]), FIT, src, f"{limits}{part.outer_tol:g}")

    inner, outer = walls(faces["Bearing"]), walls(faces["Tire"])
    bore = inner[0] if inner else None
    rows.num("d bore of the bearing", part.d, _twice(bore), FIT, src, "smallest cylinder of the bearing")
    rows.num("D1 outside of the bearing", part.seat, _twice(inner[-1] if len(inner) > 1 else None), FIT, src, "largest cylinder of the bearing")
    rows.num("D1 bore of the tire around the bearing", part.seat, _twice(outer[-1] if outer else None), FIT, src, "largest cylinder of the tire")
    rows.eq("cylinders of the tire", 1 if part.shape == "A" else 2, len(outer), src,
            "the bore D1" if part.shape == "A" else "the bore D1 and the smaller opening in the side faces")

    letter = "B1" if part.shape == "B" else "B"
    note = "between the side faces of the tire" if part.shape == "B" else "the bearing ends in the side faces of the tire"
    gap = (part.width - part.bearing_width) / 2
    rows.num(f"{letter} width of the bearing", part.bearing_width, _minus(ring[1][0], ring[0][0]), FIT, src, note)
    rows.num("tire beyond the bearing, x = 0 side", gap, _minus(ring[0][0], tire[0][0]), FIT, src, "the bearing is centered, as drawn")
    rows.num("tire beyond the bearing, x = B side", gap, _minus(tire[1][0], ring[1][0]), FIT, src, "the bearing is centered, as drawn")
    circles, seat = rings(edges["Tire"]), [x for r, x in rings(edges["Tire"]) if outer and abs(r - outer[-1]) < TOL]
    for name, end, bound in (("x = 0", min(seat, default=None), gap), ("x = B", max(seat, default=None), part.width - gap)):
        rows.num(f"D1 bore of the tire ends at the bearing, {name} side", bound, end, FIT, src)

    top = tire[1][1]
    at_side = [(_at(circles, tire[i][0]) or [None])[-1] for i in (0, 1)]
    for name, radius in zip(("x = 0", "x = B"), at_side):
        # R falls by sag = D/2 - radius from the middle of the width to the side face.
        rows.num(f"R crown, {name} side", part.crown_r, crown_radius(part.width / 2, _minus(top, radius)), .05, src,
                 "from the top in the middle of the width and the circle in the side face")
    beyond = [x for r, x in circles if outer and r > outer[-1] + TOL and min(abs(x - tire[0][0]), abs(x - tire[1][0])) > TOL]
    rows.eq("edges on the crown between the side faces", 0, len(beyond), src, "one arc R from side face to side face")

    holes = rings(edges["Bearing"])
    straight = [x for r, x in holes if bore and abs(r - bore) < TOL]
    for name, face, end in (("x = 0", ring[0][0], min(straight, default=None)), ("x = B", ring[1][0], max(straight, default=None))):
        opening = (_at(holes, face) or [None])[0]
        rows.num(f"r round at the bore, {name} side, radial", part.corner_r, _minus(opening, bore), FIT, src, "printed as a minimum, drawn at it")
        axial = _minus(end, face)
        rows.num(f"r round at the bore, {name} side, axial", part.corner_r, abs(axial) if axial is not None else None, FIT, src,
                 "printed as a minimum, drawn at it")

    # Scaled or not modeled: shown, never counted as a pass.
    if part.shape == "B":
        for name, x in (("x = 0", tire[0][0]), ("x = B", tire[1][0])):
            opening = (_at(circles, x) or [None])[0]
            rows.gap(f"lip of the tire below D1, {name} side", part.lip, _minus(outer[-1] if outer else None, opening), src,
                     "drawn without a size; scaled from the drawing")
    rows.rows.append((GAP, "balls, cage, shields, ring lands", "not printed", "-", "", src, "not modeled; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}]
    commands += [{"command": c, "params": {"body": name}} for name in BODIES for c in ("model.faces", "model.edges")]
    result = run_measure(design, commands, out, "mold-bearing")
    faces = {name: _reply(result[1 + 2 * i], "faces") for i, name in enumerate(BODIES)}
    edges = {name: _reply(result[2 + 2 * i], "edges") for i, name in enumerate(BODIES)}
    return evaluate(part, result[0], faces, edges)
