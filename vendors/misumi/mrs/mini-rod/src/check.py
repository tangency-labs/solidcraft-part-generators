"""Spec check of an inserted mini rod against MISUMI 2019 US p.2493, read from data/ (never the design's tables).

The rod lies along X as the page draws it, its left end at x = 0. L ends at the two end faces, D at the ground outside. AC runs from the left end face
to the start of the full diameter; the right end stays straight.
"""
import math

from runtime.check import GAP, Rows, run_measure

from .catalogue import TAPER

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
    L, D, point = part.length, part.D, part.point
    body = envelope(rows, measurement, (("X", 0, L), ("Y", -D / 2, D / 2), ("Z", -D / 2, D / 2)), src)
    places = [("left end", 0, D / 2), ("right end", L, D / 2)]
    if point:
        places = [("tip, left end", 0, D / 2 - point * math.tan(math.radians(TAPER))), ("start of the full diameter", point, D / 2), ("right end", L, D / 2)]
    got = outline_rows(rows, places, rings(edges), src)
    ring = lambda place: got.get(place[0], (None, None))
    first, last = ring(places[0]), ring(places[-1])
    letter(rows, "L end face to end face", L, None if first[0] is None else last[0] - first[0], src, "nominal")
    letter(rows, "D outside", D, None if last[1] is None else 2 * last[1], src, "nominal; printed 0/-0.005")
    if point:
        full = ring(places[1])
        letter(rows, "AC left end face to the full diameter", point, None if full[0] is None else full[0] - first[0], src)
        angle = None if full[0] is None else math.degrees(math.atan2(full[1] - first[1], full[0] - first[0]))
        rows.num("taper on the left end, degrees a side", TAPER, angle, .05, src)
    volume = turned([place[1:] for place in places])
    rows.num("volume from the printed letters", volume, body.get("volume_mm3"), volume * 1e-4, src, "mm3")
    gap(rows, "deburred ends", src, "no size printed; drawn sharp")
    gap(rows, "material, hardness, surface treatment and roughness", src, "stated on the page, not geometry")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.edges", "params": {"body": BODY}}], out, "mini-rod")
    return evaluate(part, result[0], _reply(result[1], "edges"))
