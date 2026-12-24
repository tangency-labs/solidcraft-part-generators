"""Spec check of an inserted idler sprocket against MISUMI 2019 US p.1527 or p.1528, read from data/ (never the design's tables).

The axis is X. x = 0 is the end with the toothed plate, the hub is toward +X and ends at x = L. A tooth stands on +Y. The form of the teeth is
appearance; their number, the pitch circle through the roller seats, the outside and the width of the plate are checked.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

TOL = 1e-3


def near(a, b, tol=TOL):
    return a is not None and b is not None and abs(a - b) <= tol


def rings(edges):
    """{diameter: sorted x} of the circular edges around the X axis."""
    out = {}
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points) or math.dist(points[0], points[1]) < TOL:
            continue
        radii = [math.hypot(p[1], p[2]) for p in points]
        if max(radii) - min(radii) < TOL and all(near(p[0], points[0][0]) for p in points):
            out.setdefault(round(2 * radii[0], 3), set()).add(round(points[0][0], 3) + 0.0)
    return {d: sorted(places) for d, places in out.items()}


def places(*values):
    return [round(v, 3) + 0.0 for v in values]


def cylinders(faces):
    """Diameters of the cylinders about the X axis."""
    return sorted(round(2 * c["radius"], 3) for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999 and math.hypot(*c["origin"][1:]) < TOL)


BODIES = ["Bearing 1", "Bearing 2", "Main"]


def _teeth(rows, part, faces, src):
    seats = [c for f in faces if (c := f.get("cylinder")) and abs(c["axis"][0]) > .999999 and math.hypot(*c["origin"][1:]) > 1]
    circles = uniq([2 * math.hypot(*c["origin"][1:]) for c in seats], tol=TOL)
    rows.num("Dp circle through the centers of the roller seats", part.Dp, circles[0] if len(circles) == 1 else None, TOL, src)
    pitch = 2 * math.pi / part.teeth
    places_ = {round(math.atan2(c["origin"][2], c["origin"][1]) % (2 * math.pi), 4) for c in seats}      # counted where they stand, whatever the pitch should be
    even = all(near(math.remainder(math.atan2(c["origin"][2], c["origin"][1]) - pitch / 2, pitch), 0, 1e-5) for c in seats)
    rows.eq("number of teeth", part.teeth, len(places_), src)
    rows.true("the teeth are evenly spaced", even and bool(seats), src)


def evaluate(part, measurement, faces, edges):
    """faces, edges: body name -> list of the model.faces and model.edges reply."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    boxes = {str(b.get("name")): b["bbox"] for b in measurement.get("bodies", []) if b.get("closed") and b.get("bbox")}
    rows.eq("closed bodies", BODIES, sorted(boxes), src)
    if sorted(boxes) != BODIES:
        return rows
    box = boxes["Main"]
    rows.num("plate end at x = 0", 0, box["min"][0], TOL, src)
    rows.num("L overall length", part.L, box["max"][0], TOL, src)
    rows.num("Do/2 at the tooth on +Y", part.Do / 2, box["max"][1], TOL, src)
    found = rings(edges["Main"])
    rows.eq("Do tooth tips across the plate, from x = 0 to T", places(0, part.T), found.get(round(part.Do, 3)), src)
    _teeth(rows, part, faces["Main"], src)
    rows.eq("H hub from the plate to the +X end", places(part.T, part.L), found.get(round(part.H, 3)), src)
    rows.eq("D1 bearing seats, b deep from both ends", places(0, part.b, part.L - part.b, part.L), found.get(round(part.D1, 3)), src)
    rows.eq("Dh bore between the bearings", places(part.b, part.L - part.b), found.get(round(part.Dh, 3)), src)
    rows.eq("cylinders about the axis: Dh, D1, H, Do", places(part.Dh, part.D1, part.H, part.Do), cylinders(faces["Main"]), src)
    flat = sorted({(round(f["centroid"][0], 3) + 0.0, 1 if f["plane_normal"][0] > 0 else -1) for f in faces["Main"]
                   if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) > .999999})
    want = [(0.0, -1), (part.b, -1), (part.L - part.b, 1), (part.T, 1), (part.L, 1)]
    rows.eq("flat faces across the axis (x, side they look to)", sorted((round(x, 3) + 0.0, side) for x, side in want), flat, src)
    for name, start in (("Bearing 1", 0.0), ("Bearing 2", part.L - part.b)):
        rows.eq(f"{name}: b wide, flush with the {'x = 0' if not start else '+X'} end", places(start, start + part.b),
                places(boxes[name]["min"][0], boxes[name]["max"][0]), src, f"bearing {part.bearing}")
        rows.eq(f"{name}: bore d and outside D1", places(part.d, part.D1), cylinders(faces[name]), src)
    gaps = [("tooth form", "appearance: roller seats of the chain and flanks at 30 degrees"), ("fillet between plate and hub", "drawn without a size; left out"),
            ("balls, shields and edge radii of the bearings", "left out; the bearings are plain rings")]
    if part.groove:
        gaps.append(("groove on the hub", "the page marks this size with a groove and gives no size; left out"))
    for name, why in gaps:
        rows.rows.append((GAP, name, "not printed", "-", "", src, why + "; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}]
    commands += [{"command": f"model.{what}", "params": {"body": n}} for what in ("faces", "edges") for n in BODIES]
    result = run_measure(design, commands, out, "idler-sprocket")
    faces = {n: _reply(r, "faces") for n, r in zip(BODIES, result[1:])}
    edges = {n: _reply(r, "edges") for n, r in zip(BODIES, result[1 + len(BODIES):])}
    return evaluate(part, result[0], faces, edges)
