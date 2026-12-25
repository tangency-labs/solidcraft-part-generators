"""Spec check of an inserted disk spring against MISUMI 2019 US p.2523, read from data/ (never the design's tables or data/tilt.csv).

The spring lies on its wide side at x = 0 and narrows towards +X, as the page draws it with the wide side down. Its section is a rectangle, tilted.
Each letter is measured between the corners its lines end at:

  D  upper corner of the outer edge (the largest diameter)    d  lower corner of the inner edge (the smallest)    H  lowest to highest corner
  t  along both edges, square to the slanted faces            h  lowest corner to the lower corner of the inner edge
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


def letter(rows, name, spec, got, src, note=""):
    rows.num(name, spec, got, TOL, src, note)


def gap(rows, name, src, why):
    rows.rows.append((GAP, name, "not checked", "-", "", src, why))


def evaluate(part, measurement, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    D, d, H, t = part.D, part.d, part.H, part.t
    body = envelope(rows, measurement, (("X", 0, H), ("Y", -D / 2, D / 2), ("Z", -D / 2, D / 2)), src)
    found = rings(edges)
    rows.eq("circular edges, one at each corner of the section", 4, len(found), src)
    if len(found) != 4:
        return rows
    foot, top = found[0], found[-1]                       # by x
    wide, narrow = max(found, key=lambda ring: ring[1]), min(found, key=lambda ring: ring[1])
    rows.eq("the four corners are different ones", 4, len({foot, top, wide, narrow}), src)
    rows.true("the wide side is at x = 0", wide[0] < narrow[0] and foot[1] > top[1], src)
    letter(rows, "D upper corner of the outer edge", D, 2 * wide[1], src, "nominal")
    letter(rows, "d lower corner of the inner edge", d, 2 * narrow[1], src, "nominal")
    letter(rows, "H free height", H, top[0] - foot[0], src, "nominal")
    letter(rows, "t along the outer edge", t, math.dist(foot, wide), src)
    letter(rows, "t along the inner edge", t, math.dist(narrow, top), src)
    along, across = [b - a for a, b in zip(wide, top)], [b - a for a, b in zip(foot, wide)]
    turn = math.degrees(math.acos(max(-1, min(1, sum(a * b for a, b in zip(along, across)) / (math.hypot(*along) * math.hypot(*across) or 1)))))
    rows.num("angle between the outer edge and the slanted face", 90, turn, .05, src, "degrees; the section is drawn as a rectangle")
    rows.num("h lowest corner to the lower corner of the inner edge", part.h, narrow[0] - foot[0], .02, src,
             "the page rounds H = h + t, which leaves out the tilt of the edge")
    outline = [foot, wide, top, narrow, foot]
    volume = abs(turned(outline))
    rows.num("volume from the four corners", volume, body.get("volume_mm3"), volume * 1e-4, src, "mm3")
    gap(rows, "material, hardness, surface treatment and load", src, "stated on the page, not geometry")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.edges", "params": {"body": BODY}}], out, "disk-spring")
    return evaluate(part, result[0], _reply(result[1], "edges"))
