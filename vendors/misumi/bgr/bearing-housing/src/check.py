"""Spec check of an inserted bearing with housing against MISUMI 2019 US pp.966-967, read from data/ on its own (never the design's tables).

The shaft axis lies along X. x = 0 is the end of the pilot, x = T is the counterbore face; the retaining ring is at that end. Hole distances A lie along Z, the
flats W face -Y and +Y, F lies along Y. Every cylinder is checked by the stations of its end circles, so a part that is mirrored along the
shaft, or has two letters exchanged, fails. What the page does not print (the inside of the bearing, the retaining ring and its groove
width and diameter, which are scaled from the drawing or appearance) is a declared gap, never a pass. So is the tap drill d2.
"""
import math

from runtime.check import GAP, Rows, run_measure


TOL = .002


def circle(edge):
    """(center, radius, three points) of a circular edge; None for a straight one."""
    points = [edge.get(k) for k in ("start", "mid", "end")]
    if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
        return None
    a, b, c = points
    if math.dist(a, c) < TOL:                     # one full circle: the middle point lies opposite the start
        if math.dist(a, b) < TOL:
            return None
        return [(p + q) / 2 for p, q in zip(a, b)], math.dist(a, b) / 2, points
    u, v = [q - p for p, q in zip(a, b)], [q - p for p, q in zip(a, c)]
    n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
    size = sum(x * x for x in n)
    if size < 1e-8:
        return None
    nu = [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]]
    vn = [v[1] * n[2] - v[2] * n[1], v[2] * n[0] - v[0] * n[2], v[0] * n[1] - v[1] * n[0]]
    uu, vv = sum(x * x for x in u), sum(x * x for x in v)
    offset = [(vv * nu[i] + uu * vn[i]) / (2 * size) for i in range(3)]
    return [a[i] + offset[i] for i in range(3)], math.hypot(*offset), points


def circles_of(edges):
    return [c for c in map(circle, edges) if c]


def around(circles, axis, at):
    """The circles around a line along `axis` through `at` (its coordinate on `axis` is ignored), each as (station, radius)."""
    out = []
    for center, radius, points in circles:
        if all(abs(p[axis] - center[axis]) < TOL for p in points) and all(abs(center[i] - at[i]) < TOL for i in range(3) if i != axis):
            out.append((center[axis], radius))
    return out


def stations(found, radius):
    return text(x for x, r in found if abs(r - radius) < TOL)


def text(values):
    out = []
    for v in sorted(values):
        if not out or v - out[-1] > TOL:
            out.append(v)
    return ", ".join(f"{round(v, 3) + 0:g}" for v in out) or "none"


def walls(rows, found, expected, what, src):
    """`expected`: (name, diameter, stations). Two names with one diameter are one row. No circle of another diameter may be on the line."""
    merged = {}
    for name, diameter, xs in expected:
        entry = merged.setdefault(round(diameter, 4), ([], []))
        entry[0].append(name)
        entry[1].extend(xs)
    for diameter, (names, xs) in merged.items():
        rows.eq(f"{what}{' and '.join(names)}: diameter {diameter:g}, ends at x", text(xs), stations(found, diameter / 2), src)
    other = sorted({round(2 * r, 3) for _, r in found if all(abs(2 * r - d) > 2 * TOL for d in merged)})
    rows.eq(f"{what}no other diameter on this line", "none", ", ".join(f"{d:g}" for d in other) or "none", src)


def ring_at(rows, found, x, outside, bore, what, src):
    """The end of a plain bearing body at x: its outside and its bore are not exchanged."""
    radii = [r for station, r in found if abs(station - x) < TOL]
    rows.num(f"{what}: outside diameter at x = {x:g}", outside, 2 * max(radii) if radii else None, TOL, src)
    rows.num(f"{what}: bore at x = {x:g}", bore, 2 * min(radii) if radii else None, TOL, src)


def side_planes(faces):
    """(normal direction, distance from the shaft axis) of every planar face along the shaft."""
    out = []
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        # SolidCraft gives a normal for a piece of a cylinder too (the round corners between the sides); a side is a plane.
        if f.get("surface_type", "plane") == "plane" and n and c and abs(n[0]) < 1e-4:
            sign = 1 if n[1] * c[1] + n[2] * c[2] >= 0 else -1
            ny, nz = sign * n[1], sign * n[2]
            out.append(((round(ny, 3) + 0, round(nz, 3) + 0), ny * c[1] + nz * c[2]))
    return sorted(set((d, round(v, 3)) for d, v in out))


def flange_sides(rows, part, faces, src):
    """The flats W, the four sides of the square flange, or none on the round one."""
    got = side_planes(faces)
    if part.shape == "square":
        s = round(math.sqrt(.5), 3)
        want = [(n, part.v("K") / 2) for n in ((-s, -s), (-s, s), (s, -s), (s, s))]
        name = "K: four sides at 45 degrees to the hole axes"
    elif part.shape == "round":
        want, name = [], "round flange: no flat"
    else:
        want = [((-1, 0), part.v("W") / 2), ((1, 0), part.v("W") / 2)]
        name = "W: flats facing -Y and +Y"
    rows.eq(f"{name}, count", len(want), len(got), src)
    for i, (normal, distance) in enumerate(want):
        near = min((v for n, v in got if math.dist(n, normal) < .01), key=lambda v: abs(v - distance), default=None)
        rows.num(f"{name}, side {i + 1}", distance, near, TOL, src, "from the shaft axis")


def box_rows(rows, part, box, src):
    T, H = part.v("T"), part.v("H")
    half_y = part.v("W") / 2 if part.shape == "compact" else H / 2
    for name, value, got in (("T: end of the pilot at x = 0", 0, box["min"][0] if box else None),
                             ("T: counterbore face at x = T", T, box["max"][0] if box else None),
                             ("lowest Y", -half_y, box["min"][1] if box else None), ("highest Y", half_y, box["max"][1] if box else None),
                             ("H: lowest Z", -H / 2, box["min"][2] if box else None), ("H: highest Z", H / 2, box["max"][2] if box else None)):
        rows.num(name, value, got, TOL, src)


def hole_places(part):
    """(y, z) of the mounting holes."""
    a, f = part.v("A"), part.v("F")
    if part.shape in ("round", "square"):
        r = part.v("PCD") / 2
        return [(0, r), (0, -r), (r, 0), (-r, 0)]
    if f is None:
        return [(0, a / 2), (0, -a / 2)]
    return [(y * f / 2, z * a / 2) for y in (-1, 1) for z in (-1, 1)]


def mounting(rows, part, circles, threads, start, src):
    """Holes from the flange face at x = start, counterbored from the face at x = T."""
    floor = part.v("T") - part.v("H1")
    size = part.row["M"]
    places = hole_places(part)
    for i, (y, z) in enumerate(places, 1):
        found = around(circles, 0, (0, y, z))
        # inside the counterbore is the tapped hole: its ends and place are checked, never its diameter (the tap drill d2)
        hole = [(x, r) for x, r in found if r < part.v("d1") / 2 - TOL]
        name = f"hole {i} at y {y:g}, z {z:g}: "
        rows.eq(f"{name}tapped hole from the flange face to the counterbore floor, ends at x", text([start, floor]),
                text(x for x, _ in hole), src)
        rows.eq(f"{name}tapped hole has one diameter", 1, len({round(r, 3) for _, r in hole}), src)
        walls(rows, [f for f in found if f not in hole], [("d1 counterbore", part.v("d1"), [floor, part.v("T")])], name, src)
        on = [t for t in threads if abs(t["axis"][0]) > .999 and math.dist(t["axis_point"][1:], (y, z)) < TOL]
        rows.eq(f"hole {i}: M thread", size, ", ".join(sorted(str(t.get("designation")) for t in on)) or "none", src)
    others = [c for c in circles if all(abs(p[0] - c[0][0]) < TOL for p in c[2])
              and min(math.hypot(c[0][1] - y, c[0][2] - z) for y, z in places) > TOL and math.hypot(*c[0][1:]) > TOL]
    rows.eq("no further mounting hole", 0, len(others), src)
    rows.rows.append((GAP, "diameter of the tapped mounting holes (tap drill d2)", "not checked", "-", "", src,
                      "tap drill of the thread; never checked"))


def retained(rows, part, body, threads, src):
    v = part.v
    T, T1, S, B, D = v("T"), v("T1"), v("S"), v("B"), v("D")
    lip = v("l1")
    groove = lip + B
    circles = circles_of(body["Housing"]["edges"])
    on_axis = around(circles, 0, (0, 0, 0))
    wide = [(x, r) for x, r in on_axis if D / 2 + TOL < r < v("D1") / 2 - TOL]   # the groove: its width and diameter are not printed
    rows.num("retaining ring groove begins at l1 + B from x = 0", groove, min((x for x, _ in wide), default=None), TOL, src)
    rows.rows.append((GAP, "width and diameter of the retaining ring groove", "not printed", "-", "", src,
                      "scaled from the drawing; never checked"))
    rest = [(x, r) for x, r in on_axis if (x, r) not in wide and not (abs(r - D / 2) < TOL and groove + TOL < x < T - TOL)]
    walls(rows, rest, [("D H7 bearing seat from l1 to x = T", D, [lip, groove, T]), ("dh bore, l1 deep", v("dh"), [0, lip]),
                       ("D1 pilot at x = 0, S long", v("D1"), [0, S]), ("H flange, T1 thick", v("H"), [T - T1, T])], "", src)
    mounting(rows, part, circles, threads, S, src)
    na = part.alteration == "NA"
    found = around(circles_of(body["Bearing"]["edges"]), 0, (0, 0, 0))
    xs = sorted({round(x, 3) for x, _ in found})
    rows.num("Bearing: B", B, xs[-1] - xs[0] if xs else None, TOL, src)
    if na:
        rows.true("Bearing: beside the housing (NA)", bool(xs) and xs[0] >= T - TOL, src, "where it lies is appearance")
    else:
        rows.num("Bearing: l1 from the end of the pilot", lip, xs[0] if xs else None, TOL, src)
    walls(rows, found, [("D", D, xs), ("d bore", v("d"), xs)], "Bearing: ", src)
    if xs:
        ring_at(rows, found, xs[0], D, v("d"), "Bearing", src)
    ring = around(circles_of(body["Retaining ring"]["edges"]), 0, (0, 0, 0))
    first = min((x for x, _ in ring), default=None)
    if na:
        rows.true("retaining ring beside the housing (NA)", first is not None and first >= T - TOL, src, "where it lies is appearance")
    else:
        rows.num("retaining ring in the groove at l1 + B", groove, first, TOL, src)
    rows.rows.append((GAP, "retaining ring: width, diameters and opening", "not printed", "-", "", src,
                      "scaled or appearance; never checked"))
    rows.rows.append((GAP, "balls, cage, shields, seals and edge radii of the bearing", "not printed", "-", "", src, "appearance; never checked"))


BODIES = ("Housing", "Bearing", "Retaining ring")


def evaluate(part, measurement, body, threads):
    """`body`: name -> {"faces": [...], "edges": [...]}; `threads`: model.threads."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(sorted(BODIES)), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    box_rows(rows, part, bodies.get("Housing", {}).get("bbox"), src)
    flange_sides(rows, part, body["Housing"]["faces"], src)
    retained(rows, part, body, threads, src)
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}]
    for name in BODIES:
        commands += [{"command": f"model.{what}", "params": {"body": name}} for what in ("faces", "edges")]
    result = run_measure(design, commands, out, "bearing-housing")
    body = {name: {"faces": _reply(result[2 + 2 * i], "faces"), "edges": _reply(result[3 + 2 * i], "edges")} for i, name in enumerate(BODIES)}
    return evaluate(part, result[0], body, _reply(result[1], "threads"))
