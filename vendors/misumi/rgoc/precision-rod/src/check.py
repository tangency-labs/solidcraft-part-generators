"""Spec check of an inserted precision rod against MISUMI 2019 US p.2492, read from data/ (never the design's tables).

The rod lies along X as the page draws it, its left end at x = 0. L ends at the two end faces, D at the round outside, C at the edge of both
ends. MC is drawn in the left end, WMC in both ends, each M x 2 deep from its end face.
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
    """(the outline's circles, the radius of the tapped bores). The tap drill is not printed: circles near its radius at the ends of the
    tapped holes belong to the bores, one at each end."""
    bore = [ring for ring in found if abs(ring[1] - tap / 2) < .1 and any(abs(ring[0] - x) < .02 for x in ends)]
    same = len(bore) == len(ends) and max(r for _, r in bore) - min(r for _, r in bore) < .002
    return [ring for ring in found if ring not in bore], bore[0][1] if same else None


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
    L, D, c = part.length, part.D, part.chamfer
    body = envelope(rows, measurement, (("X", 0, L), ("Y", -D / 2, D / 2), ("Z", -D / 2, D / 2)), src)
    found, radius = rings(edges), 0
    if part.bores:
        found, radius = split_bore(found, part.drill, [x for _, low, high in part.bores for x in (low, high)])
        rows.true("tapped bores where the code puts them", radius is not None, src)
    outside = [("left end, inner circle of the chamfer", 0, D / 2 - c), ("left end, outer circle of the chamfer", c, D / 2),
               ("right end, outer circle of the chamfer", L - c, D / 2), ("right end, inner circle of the chamfer", L, D / 2 - c)]
    got = outline_rows(rows, outside, found, src)
    ring = lambda i: got.get(outside[i][0], (None, None))
    span = lambda a, b: None if ring(a)[0] is None else ring(b)[0] - ring(a)[0]
    letter(rows, "L end face to end face", L, span(0, 3), src)
    letter(rows, "D outside diameter", D, None if ring(1)[1] is None else 2 * ring(1)[1], src, "nominal; h7 or g6 as printed for the type")
    letter(rows, "C on the left end", c, span(0, 1), src)
    letter(rows, "C on the right end", c, span(2, 3), src)
    thread_rows(rows, [(name, part.thread, low, high) for name, low, high in part.bores], threads, src)
    volume = turned([place[1:] for place in outside]) - sum(math.pi * (radius or 0) ** 2 * (high - low) for _, low, high in part.bores)
    rows.num("volume from the printed letters", volume, body.get("volume_mm3"), volume * 2e-5, src, "mm3; a tapped bore with its measured radius")
    if part.close:
        gap(rows, "LKC, L within 0.05 mm", src, "stated on the page; the length is drawn nominal")
    if part.bores:
        gap(rows, "tap drill and the end of the pilot hole", src, "not printed; a usual drill with a flat end at the printed thread depth")
    gap(rows, "material, surface treatment and roughness", src, "stated on the page, not geometry")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.edges", "params": {"body": BODY}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.threads", "params": {}}], out, "precision-rod")
    return evaluate(part, result[0], _reply(result[1], "edges"), _reply(result[2], "faces"), _reply(result[3], "threads"))
