"""Spec check of an inserted rubber washer against MISUMI 2019 US p.2572, read from data/ (never the design's tables).

The washer lies on the X axis, one flat face at x = 0. D ends at the outside, V at the hole, T at the two flat faces of the rubber. V0 is a disc without a hole.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = .005
BODY = "Main"            # the recipe's name, whatever spelling of the code was typed


def rings(edges):
    """(x, radius) of every circular edge around the X axis, once each, by x and then by radius. Seam lines run along X and drop out."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < 1e-6:
            continue                                      # a collapsed edge, not a circle
        radii, places = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) > 1e-5 or max(places) - min(places) > 1e-5:
            continue
        if not any(abs(x - places[0]) < .002 and abs(r - radii[0]) < .002 for x, r in out):
            out.append((places[0], radii[0]))
    return sorted(out, key=lambda ring: (round(ring[0], 3) + 0.0, ring[1]))


def envelope(rows, measurement, limits, src):
    """One closed body and its six limits, each with its sign."""
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    box = body.get("bbox") or {"min": [None] * 3, "max": [None] * 3}
    for i, (axis, low, high) in enumerate(limits):
        rows.num(f"from {axis}", low, box["min"][i], TOL, src)
        rows.num(f"to {axis}", high, box["max"][i], TOL, src)
    return body


def outline_rows(rows, expected, found, src):
    """Every circular edge of the outline by its place, first end to last: an extra, a missing or a moved one fails. -> {name: (x, radius)}"""
    ordered = sorted(expected, key=lambda ring: (round(ring[1], 3) + 0.0, ring[2]))
    rows.eq("circular edges of the outline", len(ordered), len(found), src)
    got = dict(zip([ring[0] for ring in ordered], found)) if len(ordered) == len(found) else {}
    for name, x, radius in ordered:
        rows.num(f"{name}: x", x, got[name][0] if got else None, TOL, src)
        rows.num(f"{name}: radius", radius, got[name][1] if got else None, TOL, src)
    return got


def letter(rows, name, spec, got, src, note=""):
    rows.num(name, spec, got, TOL, src, note)


def gap(rows, name, src, why):
    rows.rows.append((GAP, name, "not checked", "-", "", src, why))


def evaluate(part, measurement, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    D, V, T = part.D, part.V, part.T
    body = envelope(rows, measurement, (("X", 0, T), ("Y", -D / 2, D / 2), ("Z", -D / 2, D / 2)), src)
    places = [("outside, face at x = 0", 0, D / 2), ("outside, far face", T, D / 2)]
    if V:
        places += [("hole, face at x = 0", 0, V / 2), ("hole, far face", T, V / 2)]
    got = outline_rows(rows, places, rings(edges), src)
    ring = lambda i: got.get(places[i][0], (None, None))
    letter(rows, "D outside", D, None if ring(0)[1] is None else 2 * ring(0)[1], src, "nominal")
    if V:
        letter(rows, "V hole", V, None if ring(2)[1] is None else 2 * ring(2)[1], src, "nominal; printed +0.5/0, low elasticity rubber +/-0.5")
    letter(rows, "T between the flat faces", T, None if ring(0)[0] is None else ring(1)[0] - ring(0)[0], src, "nominal")
    volume = math.pi * (D * D - V * V) / 4 * T
    rows.num("volume from the printed letters", volume, body.get("volume_mm3"), volume * 2e-5, src, "mm3")
    if part.adhesive:
        gap(rows, "adhesive film on one face", src, "0.14 to 0.2 mm, outside T; not modeled")
    gap(rows, "material, hardness and color", src, "stated on the page, not geometry")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.edges", "params": {"body": BODY}}], out, "rubber-washer")
    return evaluate(part, result[0], _reply(result[1], "edges"))
