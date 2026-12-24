"""Spec check of an inserted locating pin against MISUMI 2019 US pp.1548-1549, from the sizes of the code alone (never the design's tables).

The pin lies on the X axis, its threaded end at x = 0 and its head toward +X; the lands of a diamond head face +Z and -Z, the wrench flats of SC
face +Y and -Y. Checked: one closed body, its extents and volume, the shoulder, the start and the end of the taper, the edges of the diamond's
lands and side ridges, the wrench flats on both sides, and the thread with its size, place and length.
"""
import math

from runtime.check import GAP, Rows, run_measure

from .catalogue import LIMITS

TOL = .003
TAPER = math.tan(math.radians(LIMITS["taper"]))
SLOPE = math.tan(math.radians(LIMITS["flat_angle"] / 2))        # a flat leans this much from the line between the lands


def land(part):
    """Height of the land edges above the axis."""
    return math.sqrt((part.p / 2) ** 2 - (part.w / 2) ** 2)


def ridge(part):
    """Distance of the side ridges from the axis, where two flats meet."""
    return part.w / 2 + land(part) * SLOPE


def tip_radius(part):
    return part.p / 2 - part.nose * TAPER


def ridge_run(part):
    """How far past the start of the taper a side ridge runs: to the taper, or to the flat tip."""
    return min(part.nose, (part.p / 2 - ridge(part)) / TAPER)


def diamond_area(part, radius):
    """Area of the diamond section where the round part has this radius: the circle less what the lines y = ridge - SLOPE |z| cut off."""
    whole, y0 = math.pi * radius * radius, ridge(part)
    root = (y0 * SLOPE) ** 2 - (1 + SLOPE ** 2) * (y0 * y0 - radius * radius)
    if root <= 0:
        return whole
    z1, z2 = (min(max((y0 * SLOPE + sign * math.sqrt(root)) / (1 + SLOPE ** 2), 0), radius) for sign in (-1, 1))

    def off(z):                                         # what one line cuts off a quarter of the circle, from the axis up to z
        circle = (z * math.sqrt(max(radius * radius - z * z, 0)) + radius * radius * math.asin(min(z / radius, 1))) / 2
        return circle - (y0 * z - SLOPE * z * z / 2)
    return whole - 4 * (off(z2) - off(z1))


def _simpson(f, a, b, n=400):
    step = (b - a) / n
    return step / 3 * (f(a) + f(b) + sum((4 if i % 2 else 2) * f(a + i * step) for i in range(1, n)))


def volume(part):
    r, tip = part.p / 2, tip_radius(part)
    out = math.pi * (part.d / 2) ** 2 * (part.ml + part.l)
    if part.shape == "D":
        out += diamond_area(part, r) * part.b
        # The flats leave the taper where its radius is their distance from the axis; the ridge ends where it is the ridge's.
        bends = sorted({0, part.nose, *(x for x in ((r - ridge(part)) / TAPER, (r - ridge(part) / math.hypot(1, SLOPE)) / TAPER) if 0 < x < part.nose)})
        return out + sum(_simpson(lambda x: diamond_area(part, r - x * TAPER), a, b) for a, b in zip(bends, bends[1:]))
    out += math.pi * r * r * part.b + math.pi * part.nose * (r * r + r * tip + tip * tip) / 3
    if part.sc:
        half = part.sc / 2
        out -= 2 * LIMITS["flat_length"] * (r * r * math.acos(half / r) - half * math.sqrt(r * r - half * half))
    return out


def _points(edge):
    points = [edge.get(k) for k in ("start", "mid", "end")]
    return points if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points) else None


def evaluate(part, measurement, edges, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    lo, hi = body.get("bbox", {}).get("min"), body.get("bbox", {}).get("max")
    d, r = part.d / 2, part.p / 2
    shoulder = part.ml + part.l
    taper, tip = shoulder + part.b, shoulder + part.b + part.nose
    diamond = part.shape == "D"
    wide = max(d, ridge(part)) if diamond else r
    for i, (axis, low, high) in enumerate((("X", 0, tip), ("Y", -wide, wide), ("Z", -r, r))):
        rows.num(f"from {axis}", low, lo[i] if lo else None, .005, src)
        rows.num(f"to {axis}", high, hi[i] if hi else None, .005, src)
    want = volume(part)
    rows.num("volume of the nominal shape", want, body.get("volume_mm3"), want * 2e-5 + .002, src, "derived from the code's sizes; mm3")
    lines = [p for p in map(_points, edges) if p]
    points = [p for line in lines for p in line]

    def ring(x, radius):
        return any(all(abs(p[0] - x) < TOL and abs(math.hypot(p[1], p[2]) - radius) < TOL for p in line) for line in lines)

    def at(x, y, z):
        return any(math.dist(p, (x, y, z)) < TOL for p in points)

    rows.true("shank D at the threaded end", ring(0, d), src)
    if not diamond:
        rows.true("shoulder at ML+L", ring(shoulder, r), src)
        rows.true("taper starts at B from the shoulder, on P", ring(taper, r), src)
        rows.true("flat tip at m from there, 15 degrees to the axis", ring(tip, tip_radius(part)), src)
    else:
        h, y0 = land(part), ridge(part)
        for side_z, z in (("+Z", h), ("-Z", -h)):
            for side_y, y in (("+Y", part.w / 2), ("-Y", -part.w / 2)):
                rows.true(f"land edge {side_z} {side_y} starts at the shoulder", at(shoulder, y, z), src)
                rows.true(f"land edge {side_z} {side_y} ends at the taper", at(taper, y, z), src)
        for side, y in (("+Y", y0), ("-Y", -y0)):
            rows.true(f"side ridge toward {side} starts at the shoulder", at(shoulder, y, 0), src, "60 degrees is a reference value")
            rows.true(f"side ridge toward {side} ends on the taper or the tip", at(taper + ridge_run(part), y, 0), src, "60 degrees is a reference value")
    if part.sc:
        half, end = part.sc / 2, shoulder + LIMITS["flat_length"]
        h = math.sqrt(r * r - half * half)
        for side, y in (("+Y", half), ("-Y", -half)):
            rows.true(f"wrench flat {side} starts at the shoulder", at(shoulder, y, h) and at(shoulder, y, -h), src)
            rows.true(f"wrench flat {side} ends 10 mm from the shoulder", at(end, y, h) and at(end, y, -h), src)
    rows.rows.append((GAP, "relief at the shoulder, end chamfer, center holes, identification groove", "not printed", "-", "", src,
                      "no size on the page: not drawn, never checked"))

    rows.eq("threads", 1, len(threads), src)
    one = threads[0] if len(threads) == 1 else {}
    axis, point = one.get("axis"), one.get("axis_point")
    rows.eq("thread size", part.m, one.get("designation"), src)
    on_axis = bool(axis and point) and abs(abs(axis[0]) - 1) < 1e-9 and math.hypot(point[1], point[2]) < TOL
    rows.true("thread on the pin axis", on_axis, src)
    ends = sorted(point[0] + axis[0] * one[k] for k in ("start", "end")) if on_axis else (None, None)
    rows.num("thread starts at the threaded end", 0, ends[0], .01, src)
    rows.num("end of the complete thread", part.thread, ends[1], .01, src, "ML, less two pitches when L is under two pitches")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


BODY = "Main"            # the recipe's name, whatever spelling of the code was typed


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.edges", "params": {"body": BODY}},
                                  {"command": "model.threads", "params": {}}], out, "locating-pin")
    return evaluate(part, result[0], _reply(result[1], "edges"), _reply(result[2], "threads"))
