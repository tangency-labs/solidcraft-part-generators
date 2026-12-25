"""Spec check of an inserted tapped height adjusting pin against MISUMI 2019 US p.1640, read from data/ (never the design's tables).

The pin lies along X as the page draws it: the tapped end face at x = 0 (left), the other end face at x = L (right). Each printed letter is
measured on the feature its lines end at:

  L   left end face to right end face                M, l   thread in the left end face and its depth
  B   hex: across the flats, which face +Y and -Y; the corners lie on Z, as in the end view
  D   round body: its diameter                        W   wrench flats: across the two flats, which face +Y and -Y over the whole length
  2-C0.5 or less   both outer edges of the round body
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


def side_planes(faces):
    """(angle around X in degrees, distance from the axis) of every flat face that runs along the pin."""
    out = set()
    for face in faces:
        normal, at = face.get("plane_normal"), face.get("centroid")
        if not normal or not at or abs(normal[0]) > 1e-6:
            continue
        distance = normal[1] * at[1] + normal[2] * at[2]
        sign = -1 if distance < 0 else 1
        out.add((round(math.degrees(math.atan2(sign * normal[2], sign * normal[1])), 3) % 360, round(abs(distance), 6)))
    return sorted(out)


def flats_rows(rows, name, width, angles, faces, src):
    """The flat sides stand at these angles, and each opposite pair is `width` apart."""
    planes = side_planes(faces)
    rows.eq(f"{name}: angles of the flat sides", angles, [plane[0] for plane in planes], src)
    same = [plane[0] for plane in planes] == angles
    for i, angle in enumerate(angles[:len(angles) // 2]):
        got = planes[i][1] + planes[i + len(angles) // 2][1] if same else None
        letter(rows, f"{name}, flats at {angle:g} and {angle + 180:g} degrees", width, got, src)


def slab(radius, half):
    """Area of a circle between two parallel lines `half` from its center."""
    if half >= radius:
        return math.pi * radius ** 2
    return 2 * (half * math.sqrt(radius ** 2 - half ** 2) + radius ** 2 * math.asin(half / radius))


def flattened(length, radius, chamfer, half):
    """Volume of the chamfered round body between its two flats (Simpson's rule over each chamfer)."""
    steps = 200
    end = sum((1 if i in (0, steps) else 4 if i % 2 else 2) * slab(radius - chamfer + chamfer * i / steps, half) for i in range(steps + 1))
    return slab(radius, half) * (length - 2 * chamfer) + 2 * end * chamfer / steps / 3


def evaluate(part, measurement, edges, faces=(), threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    L, D, W, c, depth = part.length, part.outer, part.flats, part.chamfer, part.thread_l
    wide, high = (D, 2 * D / math.sqrt(3)) if part.shape == "hex" else (W or D, D)
    body = envelope(rows, measurement, (("X", 0, L), ("Y", -wide / 2, wide / 2), ("Z", -high / 2, high / 2)), src)
    found, radius = split_bore(rings(edges), part.tap_drill, (0, depth))
    rows.true("tapped bore in the left end face", radius is not None, src)
    if part.shape == "hex":
        outline_rows(rows, [], found, src)
        box = body.get("bbox")
        letter(rows, "L end face to end face", L, box and box["max"][0] - box["min"][0], src)
        flats_rows(rows, "B across the flats", D, [0, 60, 120, 180, 240, 300], faces, src)
        volume = math.sqrt(3) / 2 * D ** 2 * L
    else:
        names = ("left rim, inner circle of the chamfer", "left rim, outer circle of the chamfer", "right rim, outer circle of the chamfer",
                 "right rim, inner circle of the chamfer")
        places = [(0, D / 2 - c), (c, D / 2), (L - c, D / 2), (L, D / 2 - c)]
        got = outline_rows(rows, [(name, *place) for name, place in zip(names, places)], found, src)
        left, wall, end_wall, right = [got.get(name, (None, None)) for name in names]
        span = lambda a, b: None if a[0] is None else b[0] - a[0]
        letter(rows, "L end face to end face", L, span(left, right), src)
        letter(rows, "D diameter", D, None if wall[1] is None else 2 * wall[1], src)
        for name, value in (("left", span(left, wall)), ("right", span(end_wall, right))):
            rows.true(f"C0.5 or less on the {name} outer edge", value is not None and 0 < value <= DRAWING["chamfer"] + TOL, src)
        flats_rows(rows, "W across the wrench flats", W, [0, 180] if W else [], faces, src)
        volume = flattened(L, D / 2, c, W / 2) if W else turned(places)
    thread_rows(rows, [("M thread in the left end face", part.thread, 0, depth)], threads, src)
    volume -= math.pi * (radius or 0) ** 2 * depth
    rows.num("volume from the printed letters", volume, body.get("volume_mm3"), volume * 2e-5, src, "mm3; the bore with its measured radius")
    gap(rows, "tap drill diameter and the end of the pilot hole", src, "not printed; chosen drill with a flat end at the printed thread depth")
    if part.shape == "hex":
        gap(rows, "rounded corners at both ends of the hex", src, "drawn without a size, not modeled")
    gap(rows, "material, surface treatment, hardness and roughness", src, "stated on the page, not geometry")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.edges", "params": {"body": BODY}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.threads", "params": {}}], out, "jprm")
    return evaluate(part, result[0], _reply(result[1], "edges"), _reply(result[2], "faces"), _reply(result[3], "threads"))
