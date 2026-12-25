"""Spec check of an inserted washer for coil springs against MISUMI 2019 US pp.2546 and 2547, read from data/ (never the design's tables).

The part lies along X as the page draws it: the free end of the hub at x = 0, the flange at the right end. Each letter is measured on the feature
its lines end at:

  L  free end of the hub to the outer face of the flange    T  the two faces of the flange    H  outside of the flange    D  outside of the hub
  N  bore, or M  thread through the whole part              B  across the two flats of the flange (SPGMC, SPGMS), which leave the hub round
  C1 on the outside edge of the free end of the hub only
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


def segment(diameter, across):
    """Area a flat cuts off a circle, `across` / 2 from its center."""
    r, b = diameter / 2, across / 2
    return r * r * math.acos(b / r) - b * math.sqrt(r * r - b * b)


def flat_places(faces):
    """{+1: y, -1: y} of the flat faces that look along Y, and how many there are."""
    found = []
    for face in faces:
        normal, center = face.get("plane_normal"), face.get("centroid")
        if face.get("surface_type") == "plane" and normal and center and abs(abs(normal[1]) - 1) < 1e-6:
            found.append((1 if normal[1] > 0 else -1, center[1]))
    return dict(found), len(found)


def evaluate(part, measurement, edges, faces=(), threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    L, T, H, D, c, bore = part.L, part.T, part.disc, part.hub, part.chamfer, part.bore
    half = part.B / 2 if part.B else H / 2
    body = envelope(rows, measurement, (("X", 0, L), ("Y", -half, half), ("Z", -H / 2, H / 2)), src)
    found = rings(edges)
    outside = [("free end of the hub, inner circle of the chamfer", 0, D / 2 - c), ("free end of the hub, outer circle of the chamfer", c, D / 2),
               ("hub at the flange", L - T, D / 2), ("flange, face at the hub", L - T, H / 2), ("flange, outer face", L, H / 2)]
    inside = [] if part.thread else [("bore in the free end of the hub", 0, bore / 2), ("bore in the flange", L, bore / 2)]
    if part.thread:
        found, radius = split_bore(found, part.drill, (0, L))
        rows.true("tapped bore through the whole part", radius is not None, src)
        bore = 2 * (radius or 0)
    got = outline_rows(rows, outside + inside, found, src)
    ring = lambda place: got.get(place[0], (None, None))
    span = lambda a, b: None if ring(a)[0] is None else ring(b)[0] - ring(a)[0]
    twice = lambda place: None if ring(place)[1] is None else 2 * ring(place)[1]
    letter(rows, "L free end of the hub to the outer face of the flange", L, span(outside[0], outside[4]), src)
    letter(rows, "T flange", T, span(outside[3], outside[4]), src)
    letter(rows, "H flange diameter, middle of the printed limits 0/-0.2", H, twice(outside[4]), src)
    letter(rows, "D hub diameter, middle of the printed limits 0/-0.2", D, twice(outside[2]), src)
    letter(rows, "C1 on the free end of the hub", c, span(outside[0], outside[1]), src)
    flats, count = flat_places(faces)
    if part.thread:
        thread_rows(rows, [("M", part.thread, 0, L)], threads, src)
        rows.eq("flats on the flange", 2 if part.B else 0, count, src)
        gap(rows, "tap drill", src, "not printed; a usual drill for the coarse thread")
    else:
        letter(rows, "N bore, middle of the printed limits +0.1/+0.3", bore, twice(inside[0]), src)
    if part.B:
        letter(rows, "B across the flats", part.B, flats[1] - flats[-1] if len(flats) == 2 else None, src)
        letter(rows, "flat on the +Y side", part.B / 2, flats.get(1), src)
    volume = turned([place[1:] for place in outside]) - math.pi * bore * bore / 4 * L - (2 * T * segment(H, part.B) if part.B else 0)
    rows.num("volume from the printed letters", volume, body.get("volume_mm3"), volume * 2e-5, src, "mm3; a tapped bore with its measured radius")
    if part.flange == "knurled":
        gap(rows, "knurling on the flange", src, "no pitch or depth printed; the flange is drawn smooth at H")
    gap(rows, "corner between hub and flange", src, "printed as a limit, R0.5 or less; drawn sharp")
    gap(rows, "material, surface treatment, color and roughness", src, "stated on the page, not geometry")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.edges", "params": {"body": BODY}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.threads", "params": {}}], out, "spring-washer")
    return evaluate(part, result[0], _reply(result[1], "edges"), _reply(result[2], "faces"), _reply(result[3], "threads"))
