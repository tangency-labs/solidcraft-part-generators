"""Spec check of an inserted centering tool against MISUMI 2019 US pp.528-540, read from data/ on its own (never the design's tables).

The tool lies along X: the thick end (D, T long) from x = 0, the thin end (D1) up to x = L. Checked: one closed body; L; D and D1; T; the bore d from
the thick end up to l before the thin end; the hole d1, l deep from the thin end; the four cylinders share the X axis.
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


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    rows.num("thick end at x = 0", 0, lo[0] if lo else None, NEAR, src)
    rows.num("L overall length", part.length, hi[0] - lo[0] if lo and hi else None, NEAR, src)
    radii = [c["radius"] for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999 and math.hypot(*c["origin"][1:]) < NEAR]
    rows.eq("cylinders on the axis (d1, d, D1, D)", 4, len(radii), src)
    rows.eq("cylinders in all", 4, len(hole_cylinders(faces)), src)
    rings = circles(edges)
    end = part.length
    for name, diameter, first, last in (("D thick end", part.head, 0, part.head_length), ("D1 thin end", part.neck, part.head_length, end),
                                        ("d bore", part.bore, 0, end - part.pin_length), ("d1 hole", part.pin, end - part.pin_length, end)):
        here = [r for r in radii if abs(2 * r - diameter) < NEAR]
        rows.num(name, diameter, 2 * here[0] if len(here) == 1 else None, NEAR, src)
        at = sorted(x for x, r in rings if abs(2 * r - diameter) < NEAR)
        rows.num(f"{name}: begins at x", first, at[0] if len(at) == 2 else None, NEAR, src)
        rows.num(f"{name}: ends at x", last, at[1] if len(at) == 2 else None, NEAR, src)
    for name, value in (("tolerance classes of D and d1", "drawn at nominal size"), ("edge breaks", "sizes not printed"), ("material", part.material)):
        rows.rows.append((GAP, name, value, "-", "", src, "DECLARED GAP: never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "centering-tool")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
