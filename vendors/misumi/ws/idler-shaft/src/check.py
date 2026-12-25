"""Spec check of an inserted idler shaft against MISUMI 2019 US p.1429, read from data/ (never the design's tables).

The axis is X. x = 0 is the end with the thread M2; then come the bearing seat D, the hexagon E and, toward +X, the thread M1. The hexagon has two
flats across Y and two corners on Z, as the end view shows.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING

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


def _hexagon(rows, part, faces, low, high, src):
    flat = [f for f in faces if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")]
    sides = {}
    for f in flat:
        if abs(f["plane_normal"][0]) < 1e-6:
            sides[round(math.degrees(math.atan2(f["plane_normal"][2], f["plane_normal"][1]))) % 360] = f["centroid"]
    rows.eq("hexagon: directions of the flats, degrees from +Y", [0, 60, 120, 180, 240, 300], sorted(sides), src)
    for angle in (0, 60, 120):
        a, b = sides.get(angle), sides.get(angle + 180)
        rows.num(f"E across the flats at {angle} degrees", part.E, math.dist(a[1:], b[1:]) if a and b else None, TOL, src)
    middles = {round(c[0], 3) for c in sides.values()}
    rows.eq("middle of the hexagon along the shaft", [round((low + high) / 2, 3)], sorted(middles), src)
    for x, sign, name in ((low, -1, "toward the seat D"), (high, 1, "toward the thread M1")):
        rows.true(f"hexagon ends at x = {x:g}, {name}", any(near(f["centroid"][0], x) and f["plane_normal"][0] * sign > .999999 for f in flat), src)


def _thread(rows, part, name, size, pitch, low, high, threads, src):
    own = [t for t in threads if abs(abs(t["axis"][0]) - 1) < 1e-6 and low - TOL
           <= t["axis_point"][0] + t["axis"][0] * (t["start"] + t["end"]) / 2 <= high + TOL]
    rows.eq(f"{name}: thread", [f"M{size:g}"], [str(t.get("designation")).split("x")[0].strip() for t in own], src, f"printed M{size:g} x {pitch:g}, the coarse pitch")
    ends = sorted(own[0]["axis_point"][0] + own[0]["axis"][0] * own[0][k] for k in ("start", "end")) if len(own) == 1 else [None, None]
    rows.num(f"{name}: thread starts", low, ends[0], TOL, src)
    rows.num(f"{name}: thread ends", high, ends[1], TOL, src)


def evaluate(part, measurement, faces, edges, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    if not lo or not hi:
        rows.true("the body has a size", False, src)
        return rows
    seat, hexagon, right = part.l2, part.l2 + part.A, part.l2 + part.A + part.B
    rows.num("M2 end at x = 0", 0, lo[0], TOL, src)
    rows.num("L overall length", part.L, hi[0], TOL, src)
    found = rings(edges)
    want = {part.M2: {0, seat}}
    want[part.M1] = want.get(part.M1, set()) | {right, part.L}      # M1 and M2 can be the same size
    for size, stops in want.items():
        rows.eq(f"M{size:g} diameter: ends of the threaded sections", places(*sorted(stops)), found.get(round(size, 3)), src)
    collar = [(d, xs) for d, xs in found.items() if xs == places(seat, hexagon)]
    middle, half = part.D + (DRAWING["D_upper"] + DRAWING["D_lower"]) / 2, (DRAWING["D_upper"] - DRAWING["D_lower"]) / 2
    rows.num("D bearing seat, A long after l2, within -0.03 / -0.06", middle, collar[0][0] if len(collar) == 1 else None, half, src)
    rows.eq("cylinders about the axis", len({part.M1, part.M2}) + 1, len(cylinders(faces)), src)
    _hexagon(rows, part, faces, hexagon, right, src)
    rows.eq("threads", 2, len(threads), src)
    _thread(rows, part, "M2 on l2", part.M2, part.P2, 0.0, seat, threads, src)
    _thread(rows, part, "M1 on l1", part.M1, part.P1, right, part.L, threads, src)
    for name, why in (("end chamfers and thread run-out", "drawn without a size; left out"), ("nuts and spring washers", "accessories; not modeled")):
        rows.rows.append((GAP, name, "not printed", "-", "", src, why + "; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}},
                                  {"command": "model.faces", "params": {"body": "Main"}}, {"command": "model.edges", "params": {"body": "Main"}}],
                         out, "idler-shaft")
    return evaluate(part, result[0], _reply(result[2], "faces"), _reply(result[3], "edges"), _reply(result[1], "threads"))
