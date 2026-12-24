"""Spec check of an inserted idler pin against MISUMI 2019 US p.1526, read from data/ (never the design's tables).

The axis is X. x = 0 is the end with the bearing seat V, the thicker part D is toward +X and ends at x = L, where the pin stands on the machine base.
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
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    if not lo or not hi:
        rows.true("the body has a size", False, src)
        return rows
    rows.num("bearing end at x = 0", 0, lo[0], TOL, src)
    rows.num("L overall length", part.L, hi[0], TOL, src, f"A {part.A:g} + {part.L - part.A:g}")
    for axis, name in ((1, "Y"), (2, "Z")):
        rows.num(f"D outside ({name})", part.D, hi[axis] - lo[axis], TOL, src)
    found = rings(edges)
    seat, thick = found.get(round(part.V, 3)), found.get(round(part.D, 3))
    rows.eq("V bearing seat from the x = 0 end to F", places(0, part.F), seat, src)
    rows.eq("D from F to the +X end", places(part.F, part.L), thick, src)
    rows.eq("d bore from end to end", places(0, part.L), found.get(round(part.d, 3)), src)
    rows.eq("cylinders: d, V, D", places(part.d, part.V, part.D), cylinders(faces), src)
    rows.num("A from the middle of the bearing at the shoulder to the +X end", part.A,
             thick[1] - thick[0] + part.b / 2 if thick and len(thick) == 2 else None, TOL, src, f"bearing width b = {part.b:g}")
    for name, why in (("chamfers of the bore and the outer edges", "drawn without a size; left out"),
                      (f"screw {part.M} x {part.B}, washers, spring washer and nut", "accessories; not modeled")):
        rows.rows.append((GAP, name, "not modeled", "-", "", src, why + "; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.faces", "params": {"body": "Main"}},
                                  {"command": "model.edges", "params": {"body": "Main"}}], out, "idler-pin")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
