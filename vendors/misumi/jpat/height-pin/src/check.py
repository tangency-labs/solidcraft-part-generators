"""Spec check of an inserted press-fit height adjusting pin against MISUMI 2019 US p.1639, read from data/ (never the design's tables).

The pin lies along X as the page draws it: the shank end at x = 0 (left), the head toward +X (right). Each printed letter is measured on
the feature its lines end at:

  l   shank end face to the underside of the head     L   underside of the head to its outer face
  d   shank diameter (left)                           D   head diameter (right)
  3-C0.5 or less   the shank end and both edges of the head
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
    l, L, d, D, c = part.shank_l, part.length, part.shank_d, part.outer, part.chamfer
    body = envelope(rows, measurement, (("X", 0, l + L), ("Y", -D / 2, D / 2), ("Z", -D / 2, D / 2)), src)
    names = ("shank end, inner circle of the chamfer", "shank end, outer circle of the chamfer", "shank at the head",
             "underside of the head, inner circle of the chamfer", "underside of the head, outer circle of the chamfer",
             "outer face of the head, outer circle of the chamfer", "outer face of the head, inner circle of the chamfer")
    places = [(0, d / 2 - c), (c, d / 2), (l, d / 2), (l, D / 2 - c), (l + c, D / 2), (l + L - c, D / 2), (l + L, D / 2 - c)]
    got = outline_rows(rows, [(name, *place) for name, place in zip(names, places)], rings(edges), src)
    end, wall, under, lip, side, edge, top = [got.get(name, (None, None)) for name in names]
    span = lambda a, b: None if a[0] is None else b[0] - a[0]
    twice = lambda ring: None if ring[1] is None else 2 * ring[1]
    letter(rows, "l shank end to the underside of the head", l, span(end, lip), src)
    letter(rows, "L underside of the head to its outer face", L, span(lip, top), src)
    letter(rows, "d shank diameter", d, twice(under), src, f"nominal; the printed {part.grade} limits lie beside it")
    letter(rows, "D head diameter", D, twice(side), src)
    for name, value in (("shank end", span(end, wall)), ("underside of the head", span(lip, side)), ("outer face of the head", span(edge, top))):
        rows.true(f"C0.5 or less, {name}", value is not None and 0 < value <= DRAWING["chamfer"] + TOL, src)
    volume = turned(places)
    rows.num("volume from the printed letters", volume, body.get("volume_mm3"), volume * 2e-5, src, "mm3; no other material or cut")
    gap(rows, "relief groove under the head and center hole in the shank end", src, "drawn without a size, not modeled")
    gap(rows, "material, surface treatment, hardness and roughness", src, "stated on the page, not geometry")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.edges", "params": {"body": BODY}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.threads", "params": {}}], out, "jpat")
    return evaluate(part, result[0], _reply(result[1], "edges"), _reply(result[2], "faces"), _reply(result[3], "threads"))
