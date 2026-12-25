"""Spec check of an inserted counterbored height adjusting pin against MISUMI 2019 US p.1639, read from data/ (never the design's tables).

The pin lies along X as the page draws it: the counterbored end face at x = 0 (left), the other end face at x = L (right). Each printed
letter is measured on the feature its lines end at:

  L   left end face to right end face        D   outside diameter
  H   left end face to the floor of the counterbore, so the counterbore opens toward -X
  d2  the counterbore (left)                 d1  the through hole, seen in the right end face
  2-C0.5 or less   the two outer edges
"""
import math

from runtime.check import GAP, Rows, run_measure

from .catalogue import DRAWING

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


def evaluate(part, measurement, edges, faces=(), threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    L, D, H, c = part.length, part.outer, part.depth, part.chamfer
    body = envelope(rows, measurement, (("X", 0, L), ("Y", -D / 2, D / 2), ("Z", -D / 2, D / 2)), src)
    found = rings(edges)
    got = outline_rows(rows, [("d2 mouth of the counterbore", 0, part.counterbore / 2), ("left rim, inner circle of the chamfer", 0, D / 2 - c),
                              ("left rim, outer circle of the chamfer", c, D / 2), ("d1 in the counterbore floor", H, part.hole / 2),
                              ("d2 at the counterbore floor", H, part.counterbore / 2), ("right rim, outer circle of the chamfer", L - c, D / 2),
                              ("d1 mouth in the right end face", L, part.hole / 2), ("right rim, inner circle of the chamfer", L, D / 2 - c)],
                       found, src)
    if got:
        left, right = got["left rim, inner circle of the chamfer"], got["right rim, inner circle of the chamfer"]
        wall, end_wall = got["left rim, outer circle of the chamfer"], got["right rim, outer circle of the chamfer"]
        floor, mouth = got["d1 in the counterbore floor"], got["d1 mouth in the right end face"]
    else:
        left = right = wall = end_wall = floor = mouth = (None, None)
    whole = lambda a, b: None if a is None or b is None else b - a
    twice = lambda r: None if r is None else 2 * r
    letter(rows, "L end face to end face", L, whole(left[0], right[0]), src)
    letter(rows, "D outside diameter", D, twice(wall[1]), src)
    letter(rows, "H counterbore depth from the left end face", H, whole(left[0], floor[0]), src)
    letter(rows, "d1 through hole, at the right end face", part.hole, twice(mouth[1]), src)
    letter(rows, "d2 counterbore", part.counterbore, twice(got["d2 mouth of the counterbore"][1]) if got else None, src)
    for name, value in (("left", whole(left[0], wall[0])), ("right", whole(end_wall[0], right[0]))):
        rows.true(f"C0.5 or less on the {name} outer edge", value is not None and 0 < value <= DRAWING["chamfer"] + TOL, src)
    volume = turned([(0, D / 2 - c), (c, D / 2), (L - c, D / 2), (L, D / 2 - c)])
    volume -= math.pi * (H * part.counterbore ** 2 + (L - H) * part.hole ** 2) / 4
    rows.num("volume from the printed letters", volume, body.get("volume_mm3"), volume * 2e-5, src, "mm3; no other material or cut")
    gap(rows, "material, surface treatment, hardness and roughness", src, "stated on the page, not geometry")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.edges", "params": {"body": BODY}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.threads", "params": {}}], out, "jphu")
    return evaluate(part, result[0], _reply(result[1], "edges"), _reply(result[2], "faces"), _reply(result[3], "threads"))
