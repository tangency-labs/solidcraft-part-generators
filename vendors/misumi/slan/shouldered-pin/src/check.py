"""Spec check of an inserted shouldered pin against MISUMI 2019 US pp.1650-1651, from the sizes of the code alone (never the design's tables).

The pin lies on the X axis: the mounting end at x = 0, the tip toward +X. Seen from the tip with +Z up, +Y is to the right, as in the page's
end view: the lands of a diamond face +Z and -Z and the one flange flat faces -Y (with KC it faces +Z). Checked: one closed body, its
extents and volume, the shank and its step, the neck of the set screw types with its narrow end at the shank, both flange faces, the flange
flats with their side, the start and the end of the tip, the edges of the diamond, the relief inside its printed reference range, and the
thread with its size, start and length.
"""
import math

from runtime.check import GAP, Rows, run_measure

from .catalogue import DRAWING

TOL = .003
HALF = math.radians(DRAWING["diamond_angle"] / 2)
BODY = "Main"            # the recipe's name, whatever spelling of the code was typed


def stations(part):
    """The places along X where the page's dimension lines end."""
    shank = part.l1 * (1 if part.kind == "threaded" else 2)
    flange = shank + part.l
    pin = flange + DRAWING["flange_t"]
    tip = pin + part.b
    return dict(shank=shank, flange=flange, pin=pin, tip=tip, end=tip + tip_length(part))


def tip_length(part):
    """E, or on tip shape B the printed e = P/2/tan(A/2) + R - R/sin(A/2)."""
    if part.tip == "A":
        return part.e
    half = math.radians(part.a / 2)
    return part.p / 2 / math.tan(half) + part.r - part.r / math.sin(half)


def pin_radius(part, x, relief=(0, 0)):
    """Radius of the pin at x, measured from the flange, before the diamond's flats. relief: (length, radius)."""
    if x < relief[0]:
        return relief[1]
    if x <= part.b:
        return part.p / 2
    half = math.radians(part.a / 2)
    cone = part.p / 2 - (x - part.b) * math.tan(half)
    if part.tip == "A":
        return cone
    center = part.b + tip_length(part) - part.r
    return cone if x < center + part.r * math.sin(half) else math.sqrt(max(part.r ** 2 - (x - center) ** 2, 0))


def reach(part, radius):
    """How far from the start of the tip the pin has narrowed to this radius (to the end of the pin if it never does)."""
    half = math.radians(part.a / 2)
    if part.tip == "B" and radius < part.r * math.cos(half):
        return tip_length(part) - part.r + math.sqrt(part.r ** 2 - radius ** 2)
    return min((part.p / 2 - radius) / math.tan(half), tip_length(part))


def _land(part):
    return math.sqrt((part.p / 2) ** 2 - (part.w / 2) ** 2)


def ridge(part):
    """Half the width of the diamond on its middle plane, where two flats meet."""
    return part.w / 2 + _land(part) * math.tan(HALF)


def section(part, radius):
    """Area of the pin's section of this radius (diamond: the circle less what the four flats take off)."""
    whole = math.pi * radius * radius
    if not part.diamond or radius <= 0:
        return whole
    t, y0 = math.tan(HALF), ridge(part)
    disc = radius * radius * (1 + t * t) - y0 * y0
    if disc <= 0:
        return whole
    z1, z2 = (min(max((y0 * t + sign * math.sqrt(disc)) / (1 + t * t), 0), radius) for sign in (-1, 1))

    def over(z):                                          # integral of the circle less that of the flat, from 0 to z
        circle = (z * math.sqrt(max(radius * radius - z * z, 0)) + radius * radius * math.asin(min(z / radius, 1))) / 2
        return circle - (y0 * z - t * z * z / 2)
    return whole - 4 * (over(z2) - over(z1))


def _gauss(n):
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


def _segment(radius, distance):
    """Area a chord at this distance from the center cuts off a circle."""
    return radius * radius * math.acos(distance / radius) - distance * math.sqrt(radius * radius - distance * distance)


def flats(part):
    """The flange flats as (name, axis, sign, distance from the pin axis)."""
    one = part.h / 2 - DRAWING["flat_less"]
    if part.alteration == "SC":
        return [("SC wrench flat toward +Y", 1, 1, part.h1 / 2), ("SC wrench flat toward -Y", 1, -1, part.h1 / 2)]
    if part.alteration == "KC":
        return [("KC flange flat toward +Z", 2, 1, one)]
    return [("flange flat toward -Y", 1, -1, one)] if part.diamond or part.alteration == "KD" else []


def volume(part, relief):
    at, d = stations(part), part.d / 2
    if part.kind == "threaded":
        out = math.pi * (part.m / 2) ** 2 * at["shank"]                          # the thread is drawn on a cylinder of its outside size
    else:
        n = part.neck / 2
        out = math.pi * part.l1 * (d * d + (d * d + d * n + n * n) / 3)          # the end land and the neck
    out += math.pi * d * d * part.l
    out += DRAWING["flange_t"] * (math.pi * (part.h / 2) ** 2 - sum(_segment(part.h / 2, f[3]) for f in flats(part)))
    stops = {0, relief[0], part.b, part.b + tip_length(part)}
    if part.tip == "B":
        stops.add(part.b + tip_length(part) - part.r * (1 - math.sin(math.radians(part.a / 2))))
    if part.diamond:                                                             # where the flats start and end to cut the tip
        stops |= {part.b + reach(part, ridge(part)), part.b + reach(part, ridge(part) * math.cos(HALF))}
    stops = sorted(stops)
    return out + sum(_integral(lambda x: section(part, pin_radius(part, x, relief)), a, b) for a, b in zip(stops, stops[1:]) if b - a > 1e-9)


def _points(edge):
    points = [edge.get(k) for k in ("start", "mid", "end")]
    return points if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points) else None


def _rings(lines):
    """(x, radius) of every edge that lies on a circle around the pin axis."""
    out = []
    for line in lines:
        x, r = line[0][0], math.hypot(line[0][1], line[0][2])
        if r > TOL and all(abs(p[0] - x) < TOL and abs(math.hypot(p[1], p[2]) - r) < TOL for p in line):
            out.append((x, r))
    return out


def _extents(part):
    """The box of the nominal part in Y and Z."""
    side = {(1, 1): part.h / 2, (1, -1): part.h / 2, (2, 1): part.h / 2, (2, -1): part.h / 2}
    for _, axis, sign, distance in flats(part):
        side[axis, sign] = distance
    wide = ridge(part) if part.diamond else part.p / 2
    return {(axis, sign): max(v, part.d / 2, wide if axis == 1 else part.p / 2) for (axis, sign), v in side.items()}


def _check_flats(rows, part, points, at, src):
    r = part.h / 2
    for name, axis, sign, distance in flats(part):
        half = math.sqrt(r * r - distance * distance)

        def corner(x, end):
            want = [x, 0, 0]
            want[axis], want[3 - axis] = sign * distance, end * half
            return any(math.dist(p, want) < TOL for p in points)
        rows.true(name, all(corner(x, end) for x in (at["flange"], at["pin"]) for end in (-1, 1)), src, "all four corners, over the full 3 mm")


def _check_pin(rows, part, points, ring, at, src):
    r, end = part.p / 2, at["end"]
    if part.diamond:
        for side_z, z in (("+Z", _land(part)), ("-Z", -_land(part))):
            for side_y, y in (("+Y", part.w / 2), ("-Y", -part.w / 2)):
                rows.true(f"land edge {side_z} {side_y} ends at the start of the tip", any(math.dist(p, (at["tip"], y, z)) < TOL for p in points), src)
        stop = at["tip"] + reach(part, ridge(part))
        for side, y in (("+Y", ridge(part)), ("-Y", -ridge(part))):
            rows.true(f"side ridge toward {side} runs out on the tip", any(math.dist(p, (stop, y, 0)) < TOL for p in points), src)
    else:
        rows.true("tip starts at B", ring(at["tip"], r), src)
    half = math.radians(part.a / 2)
    if part.tip == "A":
        rows.true("flat end of P - 2E tan(A/2)", ring(end, r - part.e * math.tan(half)), src)
    else:
        rows.true("ball R meets the taper", ring(end - part.r + part.r * math.sin(half), part.r * math.cos(half)), src, "e is printed as a formula")


def _check_mount(rows, part, ring, at, src):
    d, m = part.d / 2, part.m / 2
    if part.kind == "flat":
        rows.true("free end of D", ring(0, d), src)
        rows.true("end land of D is l1 long", ring(part.l1, d), src)
        rows.true("neck is d at the shank, l1 behind the land", ring(at["shank"], part.neck / 2), src)
        rows.true("neck is not d at the land", not ring(part.l1, part.neck / 2), src)
        rows.true("shank starts with a step to D", ring(at["shank"], d), src)
        return
    rows.true("free end of M", ring(0, m), src)
    if m < d:
        rows.true("MC thread ends at the shank", ring(at["shank"], m) and ring(at["shank"], d), src)


def _check_thread(rows, part, threads, src):
    rows.eq("threads", 1 if part.m else 0, len(threads), src)
    if not part.m:
        return
    one = threads[0] if len(threads) == 1 else {}
    axis, point = one.get("axis"), one.get("axis_point")
    rows.eq("thread size", f"M{part.m}", one.get("designation"), src, "coarse")
    on_axis = bool(axis and point) and abs(abs(axis[0]) - 1) < 1e-9 and math.hypot(point[1], point[2]) < TOL
    rows.true("thread on the pin axis", on_axis, src)
    ends = sorted(point[0] + axis[0] * one[k] for k in ("start", "end")) if on_axis else (None, None)
    rows.num("thread starts at the free end", 0, ends[0], .01, src)
    rows.num("thread end, where the shank starts", part.l1, ends[1], .01, src)


def _relief(part, rings, at):
    """(length, radius) of the relief as built, or (None, None)."""
    r = part.p / 2
    low = [x[1] for x in rings if abs(x[0] - at["pin"]) < TOL and r - .25 < x[1] < r - TOL]
    radius = low[0] if low else None
    ends = [x - at["pin"] for x, near in rings if radius and abs(near - radius) < TOL and TOL < x - at["pin"] < part.b - TOL]
    return (min(ends), radius) if ends else (None, None)


def evaluate(part, measurement, edges, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    lo, hi = body.get("bbox", {}).get("min"), body.get("bbox", {}).get("max")
    at, wide = stations(part), _extents(part)
    rows.num("from X", 0, lo[0] if lo else None, .005, src)
    rows.num("to X", at["end"], hi[0] if hi else None, .005, src)
    for i, axis in ((1, "Y"), (2, "Z")):
        rows.num(f"from {axis}", -wide[i, -1], lo[i] if lo else None, .005, src)
        rows.num(f"to {axis}", wide[i, 1], hi[i] if hi else None, .005, src)
    lines = [p for p in map(_points, edges) if p]
    points = [p for line in lines for p in line]
    rings = _rings(lines)

    def ring(x, radius):
        return any(abs(x - a) < TOL and abs(radius - r) < TOL for a, r in rings)
    _check_mount(rows, part, ring, at, src)
    rows.true("shank meets the flange at L", ring(at["flange"], part.d / 2), src)
    rows.true("flange H starts at L", ring(at["flange"], part.h / 2), src)
    rows.true("flange H is 3 thick", ring(at["pin"], part.h / 2), src)
    _check_flats(rows, part, points, at, src)
    _check_pin(rows, part, points, ring, at, src)

    length, radius = _relief(part, rings, at)
    limits = [DRAWING[k] for k in ("relief_l_min", "relief_l_max", "relief_p_min", "relief_p_max")]
    note = "reference values on the page: anywhere inside the printed range"
    rows.num("relief length", (limits[0] + limits[1]) / 2, length, (limits[1] - limits[0]) / 2 + 1e-6, src, note)
    rows.num("relief under P in diameter", (limits[2] + limits[3]) / 2, None if radius is None else part.p - 2 * radius,
             (limits[3] - limits[2]) / 2 + 1e-6, src, note)
    rows.rows.append((GAP, "place of the relief inside its range", "not printed", "-", "", src, "a place inside it is drawn (chosen); never checked"))
    want = volume(part, (length or 0, radius or 0))
    rows.num("volume of the nominal shape", want, None if length is None else body.get("volume_mm3"), want * 2e-5 + .002, src,
             "derived from the code's sizes; mm3")
    _check_thread(rows, part, threads, src)
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.edges", "params": {"body": BODY}},
                                  {"command": "model.threads", "params": {}}], out, "slan-shouldered-pin")
    return evaluate(part, result[0], _reply(result[1], "edges"), _reply(result[2], "threads"))
