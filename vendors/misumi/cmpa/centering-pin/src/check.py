"""Spec check of an inserted flanged centering pin against MISUMI 2019 US p.1634, read from data/ (never the design's tables).

The pin lies along X as the page draws it: the shank to the left (-X), the head to the right with its outer face at x = 0. Each printed
letter is measured on the feature its lines end at:

  L   shank end face to the underside of the head      B   underside of the head to its outer face
  D   shank diameter (left)                             P   head diameter (right)
  C   the shank end, and the outer edge of the head only; the edge at the underside is drawn sharp
  NTP coarse thread in the outer face of the head, depth Mx3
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


def split_bore(found, tap, ends):
    """(the outline's circles, those of a tapped bore, the bore's radius). The tap drill is not printed: circles near its radius at the two
    ends of the hole belong to the bore."""
    bore = [ring for ring in found if abs(ring[1] - tap / 2) < .1 and any(abs(ring[0] - x) < .02 for x in ends)]
    radius = bore[0][1] if len(bore) == 2 and abs(bore[0][1] - bore[1][1]) < .002 else None
    return [ring for ring in found if ring not in bore], radius


def placed(threads):
    """(designation, low x, high x) of every thread on the X axis, by x; None for one that is not on it."""
    out = []
    for t in threads:
        axis, point = t["axis"], t["axis_point"]
        if abs(abs(axis[0]) - 1) > 1e-9 or math.hypot(point[1], point[2]) > .002:
            return None
        ends = sorted(point[0] + axis[0] * t[k] for k in ("start", "end"))
        out.append((t.get("designation"), *ends))
    return sorted(out, key=lambda t: t[1])


def thread_rows(rows, expected, threads, src):
    """`expected`: (name, designation, low x, high x) by x."""
    found = placed(threads)
    rows.eq("threads", len(expected), None if found is None else len(found), src)
    same = found is not None and len(found) == len(expected)
    for i, (name, designation, low, high) in enumerate(expected):
        one = found[i] if same else (None, None, None)
        rows.eq(f"{name}: size", designation, one[0], src)
        rows.num(f"{name}: from x", low, one[1], .01, src)
        rows.num(f"{name}: to x", high, one[2], .01, src)


def evaluate(part, measurement, edges, faces=(), threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    L, B, D, P, c, depth = part.shank_l, part.head_b, part.shank_d, part.head_d, part.chamfer, part.tap_depth
    body = envelope(rows, measurement, (("X", -(L + B), 0), ("Y", -P / 2, P / 2), ("Z", -P / 2, P / 2)), src)
    found, radius = rings(edges), 0
    if part.thread:
        found, radius = split_bore(found, part.tap_drill, (-depth, 0))
        rows.true("tapped bore in the outer face of the head", radius is not None, src)
    names = ("shank end, inner circle of the chamfer", "shank end, outer circle of the chamfer", "shank at the head", "underside of the head, outer edge",
             "outer face of the head, outer circle of the chamfer", "outer face of the head, inner circle of the chamfer")
    places = [(-(L + B), D / 2 - c), (c - L - B, D / 2), (-B, D / 2), (-B, P / 2), (-c, P / 2), (0, P / 2 - c)]
    got = outline_rows(rows, [(name, *place) for name, place in zip(names, places)], found, src)
    end, wall, under, lip, side, top = [got.get(name, (None, None)) for name in names]
    span = lambda a, b: None if a[0] is None else b[0] - a[0]
    twice = lambda ring: None if ring[1] is None else 2 * ring[1]
    letter(rows, "L shank end to the underside of the head", L, span(end, lip), src)
    letter(rows, "B underside of the head to its outer face", B, span(lip, top), src)
    letter(rows, "D shank diameter", D, twice(under), src, "nominal; the printed g6 limits lie below it")
    letter(rows, "P head diameter", P, twice(lip), src, "nominal; the printed g6 limits lie below it")
    letter(rows, "C on the shank end", c, span(end, wall), src)
    letter(rows, "C on the outer edge of the head", c, span(side, top), src)
    thread_rows(rows, [("NTP thread, open to the outer face of the head", part.thread, -depth, 0)] if part.thread else [], threads, src)
    volume = turned(places) - math.pi * (radius or 0) ** 2 * depth
    rows.num("volume from the printed letters", volume, body.get("volume_mm3"), volume * 2e-5, src, "mm3; the bore with its measured radius")
    if part.thread:
        gap(rows, "tap drill diameter and the end of the pilot hole", src, "not printed; chosen drill with a flat end at the printed thread depth")
    gap(rows, "relief groove under the head and center holes", src, "drawn without a size, not modeled")
    gap(rows, "material, surface treatment and roughness", src, "stated on the page, not geometry")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.edges", "params": {"body": BODY}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.threads", "params": {}}], out, "cmpa")
    return evaluate(part, result[0], _reply(result[1], "edges"), _reply(result[2], "faces"), _reply(result[3], "threads"))
