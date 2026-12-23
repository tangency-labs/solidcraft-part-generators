"""Spec check of an inserted hollow shaft against MISUMI 2019 US p.276, read from data/ on its own (never the design's tables).

The shaft lies along X from x = 0 (the tapped end, the page's M side) to x = L. Each letter is measured where its extension lines end:
L between the two end faces, D on the outer cylinder, d on the bore that runs to the far end, 2-C on the outer edge of each end,
M and Mx2 on the thread that starts at x = 0, SC from x = 0 to the near edge of the flats, l1 along the flats, W between them.
"""
from math import acos, hypot, pi, sqrt

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .002


def rings(edges):
    """(radius, x) of every circular edge around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(abs(p[1] - q[1]) + abs(p[2] - q[2]) for p in points for q in points) < TOL:
            continue                                      # a collapsed edge or a line along the axis
        radii, stations = [hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < 1e-6 and max(stations) - min(stations) < 1e-6:
            out.append((radii[0], stations[0]))
    return out


def flat_spans(edges, half):
    """For each side +1 and -1: (first x, last x) of the edges that lie in the plane z = side x W/2, or None."""
    spans = {}
    for side in (1, -1):
        xs = []
        for edge in edges:
            points = [edge.get(k) for k in ("start", "mid", "end")]
            if all(isinstance(p, (list, tuple)) and abs(p[2] - side * half) < TOL for p in points):
                xs += [p[0] for p in points]
        spans[side] = (min(xs), max(xs)) if xs else None
    return spans


def segment(radius, half):
    return radius * radius * acos(half / radius) - half * sqrt(radius * radius - half * half)


def volume(part, at_end):
    """The volume from the printed values; None when the flats cut into an end chamfer."""
    R, c, L = part.D / 2, part.chamfer, part.length
    r = R - c
    total = pi * R * R * (L - 2 * c) + 2 * pi * c / 3 * (R * R + R * r + r * r) - pi * part.d ** 2 / 4 * L
    if part.drill > part.d:
        total -= pi / 4 * (part.drill ** 2 - part.d ** 2) * part.tap_length
    if part.sc is not None:
        if at_end:
            return None
        total -= 2 * part.l1 * segment(R, part.W / 2)
    return total


def _nearest(values, wanted):
    return min(values, key=lambda v: abs(v - wanted), default=None)


def _ends(rows, part, circles, low, high, src):
    """2-C: on each end, the rim on the end face and the edge where the chamfer meets the outer cylinder."""
    R, c = part.D / 2, part.chamfer
    note = f"printed C{c:g} or less; drawn at {c:g}"
    for name, x, sign in (("M end", low, 1), ("far end", high, -1)):
        on_face = [r for r, s in circles if x is not None and abs(s - x) < TOL and r > max(part.drill, part.d) / 2 + TOL]
        walls = [sign * (s - x) for r, s in circles if x is not None and abs(r - R) < TOL and sign * (s - x) > -TOL]
        legs = {"radial": R - max(on_face) if on_face else None, "axial": min(walls) if walls else None}
        for leg, got in legs.items():
            rows.num(f"C chamfer, {name}, {leg} leg", c / 2, got if got is None or got > TOL else None, c / 2, src, note)
        hole = (part.drill if name == "M end" and part.drill > part.d else part.d) / 2
        rows.true(f"no chamfer on the hole, {name}", x is not None and any(abs(r - hole) < TOL and abs(s - x) < TOL for r, s in circles),
                  src, "as drawn: the hole reaches the end face")


def _tap(rows, part, radii, faces, threads, src):
    want_radii = {round(part.d / 2, 3), round(part.D / 2, 3)}
    if part.drill > part.d:
        want_radii.add(round(part.drill / 2, 3))
    rows.eq("coaxial cylinder radii", sorted(want_radii), sorted({round(r, 3) for r in radii}), src)
    if not part.thread:
        rows.eq("no thread", 0, len(threads), src)
        return
    rows.eq("one thread", 1, len(threads), src)
    thread = threads[0] if len(threads) == 1 else None
    rows.eq("M thread size", f"M{part.thread}", thread.get("designation") if thread else None, src)
    span = None
    if thread and abs(abs(thread["axis"][0]) - 1) < 1e-6:
        span = sorted(thread["axis_point"][0] + thread["axis"][0] * thread[k] for k in ("start", "end"))
    rows.num("M thread starts at the M end face", 0, span[0] if span else None, .01, src)
    rows.num("M x 2 thread length", part.tap_length, span[1] - span[0] if span else None, .01, src)
    if part.drill > part.d:
        floor = [f for f in faces if f.get("surface_type", "plane") == "plane" and f.get("plane_normal")
                 and f["plane_normal"][0] < -.999999 and abs(f["centroid"][0] - part.tap_length) < .01]
        area = floor[0]["area"] if len(floor) == 1 else None
        rows.rows.append((GAP, "tap drill and its depth", f"{part.drill:g} x {part.tap_length:g}",
                          "-" if area is None else f"area {area:.3f}", "", src, "not printed; appearance, approximate; never checked"))


def _flats(rows, part, faces, edges, src):
    across = [f for f in faces if f.get("surface_type", "plane") == "plane" and f.get("plane_normal")
              and abs(f["plane_normal"][0]) < 1e-6]
    if part.sc is None:
        rows.eq("no wrench flats", 0, len(across), src)
        return
    half = part.W / 2
    sides = sorted(round(f["plane_normal"][2], 3) for f in across)
    rows.eq("wrench flats: two faces across Z", [-1.0, 1.0], sides, src)
    spans = flat_spans(edges, half)
    R = part.D / 2
    inside = part.sc >= part.chamfer and part.sc + part.l1 <= part.length - part.chamfer
    for face in across:
        side = 1 if face["plane_normal"][2] > 0 else -1
        label = f"flat {'+' if side > 0 else '-'}Z"
        rows.num(f"W/2 {label}", half, side * face["centroid"][2], TOL, src)
        span = spans[side]
        rows.num(f"SC to {label}, from the M end", part.sc, span[0] if span else None, .01, src)
        rows.num(f"l1 of {label}", part.l1, span[1] - span[0] if span else None, .01, src)
        if inside:
            rows.num(f"{label} area", part.l1 * 2 * sqrt(R * R - half * half), face["area"], .01, src, "mm2")


def evaluate(part, measurement, faces, edges, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    low, high = (body.get("bbox", {}).get(k) or [None] * 3 for k in ("min", "max"))
    span = lambda i: None if low[i] is None else high[i] - low[i]
    rows.num("M end face at x", 0, low[0], TOL, "recipe convention")
    rows.num("L length", part.length, span(0), TOL, src)
    rows.num("D outer diameter (Y)", part.D, span(1), TOL, src)
    for i in (1, 2):
        rows.num("axis " + "XYZ"[i], 0, None if low[i] is None else (low[i] + high[i]) / 2, TOL, "recipe convention")
    radii = [c["radius"] for c in hole_cylinders(faces)
             if abs(c["axis"][0]) > .999999 and hypot(c["origin"][1], c["origin"][2]) < TOL]
    bore = _nearest(radii, part.d / 2)
    rows.num("d bore", part.d, None if bore is None else 2 * bore, TOL, src)
    circles = rings(edges)
    far = high[0]
    rows.true("d bore runs out through the far end", far is not None and any(
        abs(r - part.d / 2) < TOL and abs(s - far) < TOL for r, s in circles), src)
    _tap(rows, part, radii, faces, list(threads), src)
    _ends(rows, part, circles, low[0], far, src)
    _flats(rows, part, faces, edges, src)
    at_end = part.sc is not None and not (part.sc >= part.chamfer and part.sc + part.l1 <= part.length - part.chamfer)
    total = volume(part, at_end)
    if total is None:
        rows.rows.append((GAP, "volume", "-", "-", "", src, "the flats cut into an end chamfer; faces and edges are checked instead"))
    else:
        rows.num("volume", total, body.get("volume_mm3"), total * 1e-6, "derived from the printed values", "cosmetic thread")
    low_g6, high_g6 = part.g6
    rows.rows.append((GAP, "D g6 limits" if not part.dkc else "DKC: D h5 limits", f"{high_g6:+g} / {low_g6:+g}" if not part.dkc else "h5",
                      "-", "", src, "the model has the nominal diameter"))
    rows.rows.append((GAP, "d +-0.5, wall thickness deviation, LKC, surface roughness, material", "printed", "-", "", src,
                      "not geometry of the model; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}},
                                  {"command": "model.threads", "params": {}}], out, "hollow-shaft")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"), _reply(result[3], "threads"))
