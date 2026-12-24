"""Spec check of an inserted small idler against MISUMI 2019 US p.1528, read from data/ (never the design's tables).

The axis is X. x = 0 is the end the bearing goes in from (retaining ring side); the opening dh is at the +X end. The shoulders are H below the
land on the radius. Sides are measured with signs, so a mirrored part fails.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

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


def evaluate(part, measurement, faces, edges):
    """faces, edges: body name -> list of the model.faces and model.edges reply."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b["bbox"] for b in measurement.get("bodies", []) if b.get("closed") and b.get("bbox")}
    rows.eq("closed bodies", ["Bearing", "Main"], sorted(map(str, bodies)), src)
    if sorted(map(str, bodies)) != ["Bearing", "Main"]:
        return rows
    box, ring = bodies["Main"], bodies["Bearing"]
    rows.num("open end at x = 0", 0, box["min"][0], TOL, src)
    rows.num("L overall length", part.L, box["max"][0], TOL, src)
    for axis, name in ((1, "Y"), (2, "Z")):
        rows.num(f"D outside of the land ({name})", part.D, box["max"][axis] - box["min"][axis], TOL, src)
    found = rings(edges["Main"])
    land = found.get(round(part.D, 3), [])
    rows.eq("land: two edges at D", 2, len(land), src)
    low, high = land if len(land) == 2 else (None, None)
    rows.num("T width of the land", part.T, high - low if land and low is not None else None, TOL, src)
    rows.gap("middle of the land along L", part.L / 2, (low + high) / 2 if low is not None else None, src, "drawn in the middle, no printed number; never checked")
    rows.eq("H step on both sides: shoulders of the diameter D - 2H from the land to both ends",
            places(0, low, high, part.L) if low is not None else None, found.get(round(part.D - 2 * part.H, 3)), src)
    seat = part.S + part.B
    rows.eq("D1 bearing seat from the x = 0 end to S + B", places(0, seat), found.get(round(part.D1, 3)), src)
    rows.eq("dh opening from S + B to the +X end", places(seat, part.L), found.get(round(part.dh, 3)), src)
    rows.eq("cylinders of the body: dh, D1, shoulders, land", places(*sorted((part.dh, part.D1, part.D - 2 * part.H, part.D))), cylinders(faces["Main"]), src)
    rows.num("S from the x = 0 end to the bearing", part.S, ring["min"][0], TOL, src)
    rows.num("S from the bearing to the +X end", part.S, box["max"][0] - ring["max"][0], TOL, src)
    rows.num("B bearing width", part.B, ring["max"][0] - ring["min"][0], TOL, src, f"bearing {part.bearing}")
    rows.eq("bearing: bore d and outside D1", places(part.d, part.D1), cylinders(faces["Bearing"]), src)
    for name, why in ((f"retaining ring {part.ring} and its groove", "drawn without a size; left out"),
                      ("balls, cage, shields and edge radii of the bearing", "left out; the bearing is a plain ring")):
        rows.rows.append((GAP, name, "not printed", "-", "", src, why + "; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    names = ("Main", "Bearing")
    commands = [{"command": "inspect.measure", "params": {}}]
    commands += [{"command": f"model.{what}", "params": {"body": n}} for what in ("faces", "edges") for n in names]
    result = run_measure(design, commands, out, "small-idler")
    faces = {n: _reply(r, "faces") for n, r in zip(names, result[1:])}
    edges = {n: _reply(r, "edges") for n, r in zip(names, result[3:])}
    return evaluate(part, result[0], faces, edges)
