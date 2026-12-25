"""Spec check of an inserted rubber foot against MISUMI 2019 US p.1537, read from data/ (never the design's tables).

The axis is X. x = 0 is the narrow end, where the large hole d1 opens; the wide end D, which goes against the equipment, is at x = H.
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
    rows.num("narrow end at x = 0", 0, lo[0], TOL, src)
    rows.num("H height", part.H, hi[0], TOL, src)
    for axis, name in ((1, "Y"), (2, "Z")):
        rows.num(f"D wide end ({name})", part.D, hi[axis] - lo[axis], TOL, src)
    found = rings(edges)
    straight = part.D == part.D1
    if straight:
        rows.eq("D and D1 are equal: straight outside from end to end", places(0, part.H), found.get(round(part.D, 3)), src)
    else:
        rows.eq("D at the wide end x = H", places(part.H), found.get(round(part.D, 3)), src)
        faces_d = [d for d, at in found.items() if at == places(0) and d > part.d1 + TOL]
        at_edge = faces_d[0] + (part.D - faces_d[0]) * part.edge_x / part.H if len(faces_d) == 1 else None
        rows.num("D1 on the slanted side, where the rounded edge starts", part.D1, at_edge, TOL, src)
    floor = part.h - part.washer_t
    rows.eq("d1 large hole from the narrow end to " + ("the near side of the washer" if part.washer_t else "h"), places(0, floor), found.get(round(part.d1, 3)), src)
    rows.eq("d hole from there to the wide end", places(floor, part.H), found.get(round(part.d, 3)), src)
    rows.eq("cylinders: d, d1" + (" and the outside" if straight else ""), places(part.d, part.d1, *([part.D] if straight else [])), cylinders(faces), src)
    for name, value in (("place of D1 from the narrow face", part.edge_x), ("thickness of the washer inside h", part.washer_t)):
        if value:
            rows.rows.append((GAP, name, f"{value:g}", "-", "", src, "not printed; scaled from the section drawing, rounded down to 0.1 mm; never checked"))
    for name, why in (("rounded edge at the narrow end", "drawn without a size; left out"),
                      ("collar" if part.type == "ECRKC" else "washer", "flange and wall drawn without a size; not a separate body")):
        rows.rows.append((GAP, name, "not printed", "-", "", src, why + "; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.faces", "params": {"body": "Main"}},
                                  {"command": "model.edges", "params": {"body": "Main"}}], out, "rubber-foot")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
