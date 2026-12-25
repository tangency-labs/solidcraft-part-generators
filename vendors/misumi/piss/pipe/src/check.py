"""Spec check of an inserted pipe against MISUMI 2019 US p.2497, read from data/ (never the design's tables).

The pipe lies along X as the page draws it, its left end at x = 0. L ends at the two end faces, D at the round outside, V at the bore, t between
the bore and the outside. C is on the outside edge of both ends of PIPS; the edges of the bore are drawn sharp there.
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


def turned(profile):
    """Volume of a turned body from its outline [(x, radius), ...], straight between the points."""
    return sum(math.pi * (b[0] - a[0]) * (a[1] ** 2 + a[1] * b[1] + b[1] ** 2) / 3 for a, b in zip(profile, profile[1:]))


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
    L, D, bore, c = part.length, part.outer, part.bore, part.chamfer
    body = envelope(rows, measurement, (("X", 0, L), ("Y", -D / 2, D / 2), ("Z", -D / 2, D / 2)), src)
    outside = [("left end, inner circle of the chamfer", 0, D / 2 - c), ("left end, outer circle of the chamfer", c, D / 2),
               ("right end, outer circle of the chamfer", L - c, D / 2), ("right end, inner circle of the chamfer", L, D / 2 - c)]
    if not c:
        outside = [("left end, outside", 0, D / 2), ("right end, outside", L, D / 2)]
    inside = [("left end, bore", 0, bore / 2), ("right end, bore", L, bore / 2)]
    got = outline_rows(rows, outside + inside, rings(edges), src)
    ring = lambda place: got.get(place[0], (None, None))
    span = lambda a, b: None if ring(a)[0] is None else ring(b)[0] - ring(a)[0]
    wall = outside[1] if c else outside[0]
    outer, inner = ring(wall)[1], ring(inside[0])[1]
    letter(rows, "L end face to end face", L, span(inside[0], inside[1]), src)
    if part.V:
        letter(rows, "D outside, middle of the printed limits -0.1/-0.2", D, None if outer is None else 2 * outer, src)
        letter(rows, "V bore, middle of the printed limits +0.1/+0.3", bore, None if inner is None else 2 * inner, src)
        gap(rows, "edges, C0.5 or less", src, "no size printed, only a limit; drawn sharp")
    else:
        letter(rows, "D outside", D, None if outer is None else 2 * outer, src, "nominal; printed +/-0.5")
        letter(rows, "t wall", part.t, None if outer is None else outer - inner, src)
        letter(rows, "C on the left end", c, span(outside[0], outside[1]), src)
        letter(rows, "C on the right end", c, span(outside[2], outside[3]), src)
    volume = turned([place[1:] for place in outside]) - math.pi * bore * bore / 4 * L
    rows.num("volume from the printed letters", volume, body.get("volume_mm3"), volume * 2e-5, src, "mm3")
    if part.close:
        gap(rows, "LKC length tolerance", src, "stated on the page; the length is drawn nominal")
    gap(rows, "material, surface treatment and roughness", src, "stated on the page, not geometry")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.edges", "params": {"body": BODY}}], out, "pipe")
    return evaluate(part, result[0], _reply(result[1], "edges"))
