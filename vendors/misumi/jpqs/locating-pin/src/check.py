"""Spec check of an inserted locating pin against MISUMI 2019 US pp.1580-1581, from the sizes of the code alone (never the design's tables).

The pin lies on the X axis, its tapped end at x = 0 and its head toward +X; the lands of a diamond head face +Z and -Z. Checked: one closed
body, its extents and volume, the end chamfer, the shoulder, the relief or the R0.5 radius, the start of the sphere, the edges of the
diamond's lands and side ridges, the wrench hole on both sides, and the thread with its size, end and depth.
"""
import math

from runtime.check import GAP, Rows, run_measure

from .catalogue import LIMITS

TOL = .003


def _land(part):
    r = part.p / 2
    return math.sqrt(r * r - (part.w / 2) ** 2)


def _half_width(part, z):
    """Half the width along Y that the diamond's flats leave at height z."""
    return part.w / 2 + (_land(part) - abs(z)) * math.tan(math.radians(LIMITS["angle"] / 2))


def _chord(part, radius, z):
    """Half the width of the head's section of this radius at height z."""
    out = math.sqrt(max(radius * radius - z * z, 0))
    return min(out, _half_width(part, z)) if part.shape == "TD" else out


def _area(part, radius):
    """Area of the head section of this radius (diamond: the circle less what the flats y = y0 - t|z| take off)."""
    whole = math.pi * radius * radius
    if part.shape != "TD" or radius <= 0:
        return whole
    t, y0 = math.tan(math.radians(LIMITS["angle"] / 2)), _half_width(part, 0)
    disc = (y0 * t) ** 2 - (1 + t * t) * (y0 * y0 - radius * radius)
    if disc <= 0:
        return whole
    z1, z2 = (min(max((y0 * t + sign * math.sqrt(disc)) / (1 + t * t), 0), radius) for sign in (-1, 1))

    def under(z):                                         # integral of the circle minus that of the line, from 0 to z
        circle = (z * math.sqrt(max(radius * radius - z * z, 0)) + radius * radius * math.asin(min(z / radius, 1))) / 2
        return circle - (y0 * z - t * z * z / 2)
    return whole - 4 * (under(z2) - under(z1))


def head_radius(part, x):
    """Radius of the head at x (measured from the shoulder), before the flats and the wrench hole."""
    r = part.p / 2
    if x > part.b:
        return math.sqrt(max(r * r - (x - part.b) ** 2, 0))
    if part.alteration == "RC":
        c = LIMITS["rc_radius"]
        return r + c - math.sqrt(c * c - (x - c) ** 2) if x < c else r
    return r - LIMITS["relief_less"] / 2 if x < LIMITS["relief_width"] else r


def _gauss(n):
    """Nodes and weights of Gauss-Legendre quadrature on [0, 1]."""
    out = []
    for i in range(n):
        x = math.cos(math.pi * (i + .75) / (n + .5))
        for _ in range(8):
            last, this = 1, x
            for k in range(2, n + 1):
                last, this = this, ((2 * k - 1) * x * this - (k - 1) * last) / k
            slope = n * (x * this - last) / (x * x - 1)
            x -= this / slope
        out.append(((x + 1) / 2, 1 / ((1 - x * x) * slope * slope)))
    return out


GAUSS = _gauss(48)


def _integral(f, a, b):
    """Gauss quadrature over [a, b] with the ends eased, for square-root ends."""
    return sum(w * f(a + (b - a) * (3 * t * t - 2 * t * t * t)) * (b - a) * 6 * t * (1 - t) for t, w in GAUSS)


def volume(part):
    d, c = part.d / 2, LIMITS["chamfer"]
    out = math.pi * d * d * part.l - math.pi * c * c * (d - c / 3)          # the chamfer: a triangle turned about the axis
    out -= math.pi * (part.pilot / 2) ** 2 * part.depth
    r = part.p / 2
    first = LIMITS["rc_radius"] if part.alteration == "RC" else LIMITS["relief_width"]
    for a, b in ((0, first), (first, part.b), (part.b, part.b + r)):
        if b > a:
            out += _integral(lambda x: _area(part, head_radius(part, x)), a, b)
    if part.alteration == "LAC":
        q, center = part.q / 2, part.b / 2

        def removed(x):
            half = math.sqrt(max(q * q - (x - center) ** 2, 0))
            radius = head_radius(part, x)
            return 2 * _integral(lambda z: 2 * _chord(part, radius, z), 0, min(half, radius))
        cut = sorted({center - q, center + q, min(max(LIMITS["relief_width"], center - q), center + q)})
        for a, b in zip(cut, cut[1:]):
            out -= _integral(removed, a, b)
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
    d, r, shoulder = part.d / 2, part.p / 2, part.l
    tip = part.l + part.b + r
    for i, (axis, low, high) in enumerate((("X", 0, tip), ("Y", -d, d), ("Z", -d, d))):
        rows.num(f"from {axis}", low, lo[i] if lo else None, .005, src)
        rows.num(f"to {axis}", high, hi[i] if hi else None, .005, src)
    lines = [p for p in map(_points, edges) if p]
    # The bore under the thread (tap drill) is not printed: it is found at the bottom of the hole and only taken off the volume.
    bottom = [math.hypot(line[0][1], line[0][2]) for line in lines
              if all(abs(p[0] - part.depth) < TOL and abs(math.hypot(p[1], p[2]) - math.hypot(line[0][1], line[0][2])) < TOL for p in line)]
    bore = min((radius for radius in bottom if radius < float(part.m[1:]) / 2), default=None)
    want = None if bore is None else volume(part) + math.pi * ((part.pilot / 2) ** 2 - bore ** 2) * part.depth
    rows.num("volume of the nominal shape", volume(part) if want is None else want, None if want is None else body.get("volume_mm3"),
             volume(part) * 2e-5 + .002, src, "derived from the code's sizes; mm3")
    rows.rows.append((GAP, "bore of the tapped hole (tap drill)", "not printed", "-", "", src, "appearance, approximate; never checked"))
    points = [p for line in lines for p in line]

    def ring(x, radius):
        return any(all(abs(p[0] - x) < TOL and abs(math.hypot(p[1], p[2]) - radius) < TOL for p in line) for line in lines)

    def at(x, y, z):
        return any(math.dist(p, (x, y, z)) < TOL for p in points)

    c = LIMITS["chamfer"]
    rows.true("end chamfer on the tapped end", ring(0, d - c) and ring(c, d), src)
    rows.true("shoulder at L", ring(shoulder, d), src)
    diamond = part.shape == "TD"
    h = _land(part) if diamond else 0
    if not diamond:
        rows.true("sphere starts at L+B", ring(shoulder + part.b, r), src)
    if part.alteration == "RC":
        if not diamond:
            rows.true("R0.5 meets the shoulder", ring(shoulder, r + LIMITS["rc_radius"]), src)
            rows.true("R0.5 meets the head", ring(shoulder + LIMITS["rc_radius"], r), src)
    elif not diamond:
        rows.true("relief bottom", ring(shoulder, r - LIMITS["relief_less"] / 2), src)
        rows.true("relief width", ring(shoulder + LIMITS["relief_width"], r), src)
    if diamond:
        for side_z, z in (("+Z", h), ("-Z", -h)):
            for side_y, y in (("+Y", part.w / 2), ("-Y", -part.w / 2)):
                rows.true(f"land edge {side_z} {side_y} ends at the sphere", at(shoulder + part.b, y, z), src)
        ridge = _half_width(part, 0)
        end = shoulder + part.b + math.sqrt(r * r - ridge * ridge)
        for side, y in (("+Y", ridge), ("-Y", -ridge)):
            rows.true(f"side ridge toward {side} runs into the sphere", at(end, y, 0), src, "60 degrees is a reference value")
    if part.alteration == "LAC":
        x0, q = shoulder + part.b / 2, part.q / 2
        for side, sign in (("+Y", 1), ("-Y", -1)):
            found = any(all(abs(math.hypot(p[0] - x0, p[2]) - q) < TOL and sign * p[1] > 0 for p in line) for line in lines)
            rows.true(f"wrench hole Q at B/2, toward {side}", found, src)

    rows.eq("threads", 1, len(threads), src)
    one = threads[0] if len(threads) == 1 else {}
    axis, point = one.get("axis"), one.get("axis_point")
    # M2.6 is in no thread series SolidCraft reads by its size alone, so the recipe gives its pitch.
    rows.eq("thread size", "M2.6x0.45" if part.m == "M2.6" else part.m, one.get("designation"), src)
    on_axis = bool(axis and point) and abs(abs(axis[0]) - 1) < 1e-9 and math.hypot(point[1], point[2]) < TOL
    rows.true("thread on the pin axis", on_axis, src)
    ends = sorted(point[0] + axis[0] * one[k] for k in ("start", "end")) if on_axis else (None, None)
    rows.num("thread opens in the tapped end", 0, ends[0], .01, src)
    rows.num("thread depth", part.depth, None if ends[0] is None else ends[1] - ends[0], .01, src)
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


BODY = "Pin"            # the recipe's name, whatever spelling of the code was typed


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.edges", "params": {"body": BODY}},
                                  {"command": "model.threads", "params": {}}], out, "locating-pin")
    return evaluate(part, result[0], _reply(result[1], "edges"), _reply(result[2], "threads"))
