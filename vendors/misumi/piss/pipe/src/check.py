"""Spec check of an inserted pipe against MISUMI 2019 US p.2497, read from data/ (never the design's tables).

The pipe lies along X as the page draws it, its left end at x = 0. L ends at the two end faces, D at the round outside, V at the bore, t between
the bore and the outside. C is on the outside edge of both ends of PIPS; the edges of the bore are drawn sharp there.
MC is measured at the left end and WMC at both ends, each 2M deep. Tap drills, bore-end shapes,
flat shoulders and the exact volume depending on them are unprinted GAP values; the volume is held between limits from printed values.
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


def placed(threads):
    """(designation, low x, high x) of every thread on the X axis, by x; None for one that is not on it."""
    out = []
    for t in threads:
        axis, point = t["axis"], t["axis_point"]
        if abs(abs(axis[0]) - 1) > 1e-9 or math.hypot(axis[1], axis[2]) > 1e-9 or math.hypot(point[1], point[2]) > .002:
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
    L, D, bore, c = part.length, part.outer, part.bore, part.chamfer
    body = envelope(rows, measurement, (("X", 0, L), ("Y", -D / 2, D / 2), ("Z", -D / 2, D / 2)), src)
    outside = [("left end, inner circle of the chamfer", 0, D / 2 - c), ("left end, outer circle of the chamfer", c, D / 2),
               ("right end, outer circle of the chamfer", L - c, D / 2), ("right end, inner circle of the chamfer", L, D / 2 - c)]
    if not c:
        outside = [("left end, outside", 0, D / 2), ("right end, outside", L, D / 2)]
    found = rings(edges)
    inside = [("left end, bore", 0, bore / 2), ("right end, bore", L, bore / 2)]
    if part.bores:
        # The outside is printed; the number and positions of bore-end rings are not.
        # Measure V from the smallest inside circle without prescribing its termination.
        outer_radius = max((r for _, r in found), default=None)
        exterior = [ring for ring in found if abs(ring[1] - outer_radius) < .002]
        inner = min((ring[1] for ring in found if ring not in exterior), default=None)
        got = outline_rows(rows, outside, exterior, src)
        for name, _, _ in part.bores:
            gap(rows, f"{name}: bore mouth and shoulder", src, "count and shape are not printed")
        gap(rows, "bore outline edge count and positions", src, "bore-end shape is not printed")
    else:
        got = outline_rows(rows, outside + inside, found, src)
        inner = got.get(inside[0][0], (None, None))[1]
    ring = lambda place: got.get(place[0], (None, None))
    span = lambda a, b: None if ring(a)[0] is None else ring(b)[0] - ring(a)[0]
    wall = outside[1] if c else outside[0]
    outer = ring(wall)[1]
    letter(rows, "L end face to end face", L, span(outside[0], outside[-1]), src)
    if part.V:
        letter(rows, "D outside, middle of the printed limits -0.1/-0.2", D, None if outer is None else 2 * outer, src)
        letter(rows, "V bore, middle of the printed limits +0.1/+0.3", bore, None if inner is None else 2 * inner, src)
        gap(rows, "edges, C0.5 or less", src, "no size printed, only a limit; drawn sharp")
    else:
        letter(rows, "D outside", D, None if outer is None else 2 * outer, src, "nominal; printed +/-0.5")
        letter(rows, "t wall", part.t, None if outer is None else outer - inner, src)
        letter(rows, "C on the left end", c, span(outside[0], outside[1]), src)
        letter(rows, "C on the right end", c, span(outside[2], outside[3]), src)
    thread_rows(rows, [(name, part.thread, low, high) for name, low, high in part.bores], threads, src)
    if part.bores:
        why = "bore-end shape and flat annular shoulders are not printed"
        for name in ("end faces and annular bore shoulders", "flats normal to the pipe axis", "axial flat positions"):
            gap(rows, name, src, why)
        gap(rows, "tap drill diameter and pilot end shape", src, "usual coarse drill, not printed")
        gap(rows, "volume from the printed letters", src, "depends on the unprinted tap drill and bore-end shape")
        # The exact volume is not printed, its limits are: tapping takes away nothing at the least, and at the most a bore of the
        # thread's own diameter M over the printed depth of every tapped end.
        whole = math.pi / 4 * (D * D - bore * bore) * L
        slack = sum(math.pi / 4 * (float(part.thread[1:]) ** 2 - bore * bore) * (high - low) for _, low, high in part.bores)
        rows.num("volume, no more than the untapped pipe and no less than with M bored out", whole - slack / 2, body.get("volume_mm3"),
                 slack / 2 + whole * 2e-5, src, "mm3; limits from the printed D, V, L, M and 2M")
    else:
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
                                  {"command": "model.edges", "params": {"body": BODY}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.threads", "params": {}}], out, "pipe")
    return evaluate(part, result[0], _reply(result[1], "edges"), _reply(result[2], "faces"), _reply(result[3], "threads"))
