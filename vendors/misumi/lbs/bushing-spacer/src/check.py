"""Spec check of an inserted linear bushing spacer against MISUMI 2019 US p.384, read from data/ on its own (never the design's tables).

The sleeve lies along X, its first end face at x = 0. Checked: one closed body; L, D and d inside their printed limits; the end faces reach
from the bore to the outside, without a chamfer, as drawn. With MC: the groove around the outside (width A, depth B, centered on the length)
and the two holes d1 at its middle, one on each side. Without MC: no groove and no hole.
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


def limits(rows, name, bounds, got, src, note=""):
    low, high = bounds
    rows.num(name, (low + high) / 2, got, (high - low) / 2, src, f"printed limits {low:.6g} to {high:.6g} mm" + ("; " + note if note else ""))


def stations(rings, radius):
    out = []
    for x, r in sorted(rings):
        if radius is not None and abs(r - radius) < NEAR and not any(abs(x - y) < NEAR for y in out):
            out.append(x)
    return out


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    size = [hi[i] - lo[i] for i in range(3)] if lo and hi else [None] * 3
    limits(rows, "L length", part.length_limits, size[0], src)
    limits(rows, "D outside diameter (Y)", part.outer_limits, size[1], src)
    limits(rows, "D outside diameter (Z)", part.outer_limits, size[2], src)
    cylinders = hole_cylinders(faces)
    radii = sorted(c["radius"] for c in cylinders if abs(c["axis"][0]) > .999999 and math.hypot(*c["origin"][1:]) < NEAR)
    rows.eq("coaxial cylinders" + (" (bore, groove, outside)" if part.oil_groove else " (bore, outside)"), 3 if part.oil_groove else 2, len(radii), src)
    bore, outside = (radii[0], radii[-1]) if len(radii) > 1 else (None, None)
    limits(rows, "d bore", part.inner_limits, 2 * bore if bore else None, src)
    limits(rows, "D outside diameter (cylinder)", part.outer_limits, 2 * outside if outside else None, src)
    rings = circles(edges)
    for name, x in (("start", lo[0] if lo else None), ("far", hi[0] if hi else None)):
        here = [r for at, r in rings if x is not None and abs(at - x) < NEAR]
        rows.true(f"sharp edges, {name} end", bore and all(any(abs(r - want) < NEAR for r in here) for want in (bore, outside)), src,
                  "as drawn: the end face reaches from the bore to the outside")
    cross = [f for f in faces if f.get("cylinder") and abs(f["cylinder"]["axis"][0]) < 1e-6]
    if not part.oil_groove:
        rows.eq("oil holes", 0, len(cross), src, "ordered with MC only")
    else:
        center = (lo[0] + hi[0]) / 2 if lo and hi else None
        groove = radii[1] if len(radii) == 3 else None
        rows.num("B depth of the oil groove", part.groove_t, outside - groove if groove else None, NEAR, src, "from the outside of the drawn sleeve")
        walls = stations(rings, groove)
        rows.num("A width of the oil groove", part.groove_w, walls[-1] - walls[0] if len(walls) == 2 else None, NEAR, src)
        rows.num("L/2: middle of the oil groove", center, sum(walls) / 2 if len(walls) == 2 else None, NEAR, src)
        rows.eq("walls of the oil holes", 2, len(cross), src, "2-d1, through")
        for side, sign in (("+Z", 1), ("-Z", -1)):
            here = [f["cylinder"] for f in cross if f["centroid"][2] * sign > 0]
            one = here[0] if len(here) == 1 else None
            rows.num(f"d1 oil hole, {side} side", part.oil_hole, 2 * one["radius"] if one else None, NEAR, src)
            rows.true(f"oil hole, {side} side: at the middle of the groove, toward the axis",
                      one and center is not None and abs(one["origin"][0] - center) < NEAR and abs(one["origin"][1]) < NEAR
                      and abs(one["axis"][2]) > .999999, src)
    for name, value in (("surface roughness", "6.3 and 25"), ("material", part.material), ("surface", part.surface)):
        rows.rows.append((GAP, name, value, "-", "", src, "DECLARED GAP: not geometry; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "bushing-spacer")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
