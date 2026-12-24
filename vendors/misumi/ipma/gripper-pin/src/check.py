"""Spec check of an inserted locating pin for grippers against MISUMI 2019 US p.1634, read from data/ (never the design's tables).

The pin lies along X as the page draws it, its left end at x = 0. Each printed letter is measured on the feature its lines end at:

  stepped        L shank end (left) to the underside of the head, B underside to the outer face of the head (right), D shank, P head;
                 C0.5 on the shank end, C0.2 on the outer edge of the head only
  counterbored   L end face to end face, D outside; d2 the counterbore, open to the right end, H its depth from there; d1 the through hole,
                 seen in the left end face; C1 on the left end, C0.2 on the right one
  tapped         L and D the same; M in the left end face, depth Mx2; C1 on the left end, C0.2 on the right one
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
    L, D, total = part.length, part.outer, part.length + part.head_b
    body = envelope(rows, measurement, (("X", 0, total), ("Y", -D / 2, D / 2), ("Z", -D / 2, D / 2)), src)
    found, radius = rings(edges), 0
    if part.thread:
        found, radius = split_bore(found, part.tap_drill, (0, part.thread_l))
        rows.true("tapped bore in the left end face", radius is not None, src)
    stepped = part.shape == "stepped"
    first = part.shank_d if stepped else D                # the diameter at the left end
    c, e = (DRAWING["shank_c"], DRAWING["head_c"]) if stepped else (DRAWING["left_c"], DRAWING["right_c"])
    outside = [("left end, inner circle of the chamfer", 0, first / 2 - c), ("left end, outer circle of the chamfer", c, first / 2)]
    if stepped:
        outside += [("shank at the head", L, first / 2), ("underside of the head, outer edge", L, D / 2)]
    outside += [("right end, outer circle of the chamfer", total - e, D / 2), ("right end, inner circle of the chamfer", total, D / 2 - e)]
    inside = [("d1 mouth in the left end face", 0, part.hole / 2), ("d1 in the counterbore floor", L - part.depth, part.hole / 2),
              ("d2 at the counterbore floor", L - part.depth, part.counterbore / 2),
              ("d2 mouth of the counterbore", L, part.counterbore / 2)] if part.shape == "counterbored" else []
    got = outline_rows(rows, outside + inside, found, src)
    ring = lambda name: got.get(name, (None, None))
    span = lambda a, b: None if ring(a)[0] is None else ring(b)[0] - ring(a)[0]
    twice = lambda name: None if ring(name)[1] is None else 2 * ring(name)[1]
    left, wall, end_wall, right = outside[0][0], outside[1][0], outside[-2][0], outside[-1][0]
    if stepped:
        letter(rows, "L shank end to the underside of the head", L, span(left, "underside of the head, outer edge"), src)
        letter(rows, "B underside of the head to its outer face", part.head_b, span("underside of the head, outer edge", right), src)
        letter(rows, "D shank diameter", part.shank_d, twice("shank at the head"), src, "nominal; the printed m6 limits lie above it")
        letter(rows, "P head diameter", D, twice("underside of the head, outer edge"), src, "nominal; the printed g6 limits lie below it")
    else:
        letter(rows, "L end face to end face", L, span(left, right), src)
        letter(rows, "D outside diameter", D, twice(wall), src, "nominal; the printed g6 limits lie below it")
    letter(rows, f"C{c:g} on the left end", c, span(left, wall), src)
    letter(rows, f"C{e:g} on the right end", e, span(end_wall, right), src)
    if inside:
        letter(rows, "H counterbore depth from the right end face", part.depth, span("d1 in the counterbore floor", right), src)
        letter(rows, "d1 through hole, at the left end face", part.hole, twice("d1 mouth in the left end face"), src)
        letter(rows, "d2 counterbore, at the right end face", part.counterbore, twice("d2 mouth of the counterbore"), src)
    thread_rows(rows, [("M thread in the left end face", part.thread, 0, part.thread_l)] if part.thread else [], threads, src)
    volume = turned([place[1:] for place in outside]) - turned([place[1:] for place in inside])
    volume -= math.pi * (radius or 0) ** 2 * part.thread_l
    rows.num("volume from the printed letters", volume, body.get("volume_mm3"), volume * 2e-5, src, "mm3; a tapped bore with its measured radius")
    if part.thread:
        gap(rows, "tap drill diameter and the end of the pilot hole", src, "not printed; chosen drill with a flat end at the printed thread depth")
    if stepped:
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
                                  {"command": "model.threads", "params": {}}], out, "ipma")
    return evaluate(part, result[0], _reply(result[1], "edges"), _reply(result[2], "faces"), _reply(result[3], "threads"))
