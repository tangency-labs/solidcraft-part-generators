"""Spec check of an inserted perpendicular post clamp against MISUMI 2019 US pp.2260-2261, read from data/ on its own (never the design's tables).

The first bore (equal and unequal: D with the cap; T-shaped: the bore along B) passes through x = 0, y = 0; A runs along x with the E end at
-x, B along y, C along z. The front of the drawing's A by B view is +z: the d1 (N) clearance holes are in the front, the M1 (M) threads in
the back. Equal and unequal: the first bore runs along z, the second along y at x = F; bodies Cap (left) and Main. T-shaped: the first bore
runs along y, the second along x from the right end; bodies Front and Back.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 2e-3


def bodies_of(part):
    return ("Front", "Back") if part.family == "t" else ("Cap", "Main")


def near(a, b, tol=TOL):
    return a is not None and b is not None and abs(a - b) <= tol


def on_cylinder(edge, axis, at, radius):
    """Whether every measured point of the edge lies on this cylinder along `axis`."""
    u, v = [i for i in range(3) if i != axis]
    points = [edge.get(k) for k in ("start", "mid", "end")]
    return all(isinstance(p, (list, tuple)) and len(p) == 3 and near(math.hypot(p[u] - at[0], p[v] - at[1]), radius) for p in points)


def circles(edges, axis, at, radius):
    """The stations along `axis` (0, 1, 2) of the circular edges of this radius about the line through `at` (the other two coordinates)."""
    u, v = [i for i in range(3) if i != axis]
    found = set()
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(points[0], p) for p in points) <= TOL:
            continue
        if all(near(math.hypot(p[u] - at[0], p[v] - at[1]), radius) and near(p[axis], points[0][axis]) for p in points):
            found.add(round(points[0][axis], 3))
    return sorted(found)


def along(faces, axis, at, radius):
    """The cylinders of this radius along `axis` through `at`."""
    u, v = [i for i in range(3) if i != axis]
    return [c for c in hole_cylinders(faces) if abs(c["axis"][axis]) > .999999 and near(c["origin"][u], at[0])
            and near(c["origin"][v], at[1]) and near(c["radius"], radius)]


def diameter_at(faces, axis, at):
    u, v = [i for i in range(3) if i != axis]
    found = sorted({round(c["radius"], 4) for c in hole_cylinders(faces) if abs(c["axis"][axis]) > .999999
                    and near(c["origin"][u], at[0]) and near(c["origin"][v], at[1])})
    return 2 * found[0] if len(found) == 1 else None


def line_radius(faces, axis, at, but=None):
    """The radius of the one cylinder on this line other than `but` (the printed clearance radius), or None: the tap drill,
    whose diameter the page does not print, is taken from the model and never compared with a value."""
    u, v = [i for i in range(3) if i != axis]
    found = sorted({round(c["radius"], 4) for c in hole_cylinders(faces) if abs(c["axis"][axis]) > .999999
                    and near(c["origin"][u], at[0]) and near(c["origin"][v], at[1]) and not near(c["radius"], but)})
    return found[0] if len(found) == 1 else None


def drills(part, faces):
    """The measured tap drill radii (M, M1) of the model, for the volume; the assumed ISO ones where none is found."""
    if part.family == "t":
        first = line_radius(faces.get("Back", []), 2, (part.f, part.s2 / 2))
        return (first or _tap(part.thread) / 2,) * 2
    main = faces.get("Main", [])
    first = line_radius(main, 0, (part.s / 2, 0))
    second = line_radius(main, 2, (part.f + part.h, part.s1 / 2), part.hole1 / 2)
    return first or _tap(part.thread) / 2, second or _tap(part.thread1) / 2


def strip(radius, half):
    """The area of a circle of this radius within |x| < half."""
    return 2 * (half * math.sqrt(radius**2 - half**2) + radius**2 * math.asin(half / radius))


def to_bore(radius, face, bore, steps=400):
    """The volume of a hole of `radius` from a flat face to a crossing bore of radius `bore` whose axis is `face` away."""
    total = 0.0
    for i in range(steps):                                  # midpoint rule over the angle: z = radius sin(t)
        t = -math.pi / 2 + math.pi * (i + .5) / steps
        z = radius * math.sin(t)
        total += 2 * radius * math.cos(t) * (face - math.sqrt(bore**2 - z**2)) * radius * math.cos(t)
    return total * math.pi / steps


def volumes(part, taps=None):
    """The nominal volume of each body in mm3; `taps` are the tap drill radii (M, M1) of the model."""
    taps = taps or (_tap(part.thread) / 2, _tap(part.thread1 or part.thread) / 2)
    return _t_volumes(part, taps) if part.family == "t" else _perpendicular_volumes(part, taps)


def _perpendicular_volumes(part, taps):
    half, r, r2 = part.gap / 2, part.d / 2, part.d2 / 2
    disc = lambda radius: math.pi * radius**2
    end = (disc(r) - strip(r, half)) / 2 * part.c
    cap = (part.e - half) * part.b * part.c - end - 2 * disc(part.hole / 2) * (part.e - half)
    slit = (part.gap * (part.a - part.e - part.f) - strip(r2, half) / 2) * part.b
    tap, tap1 = taps
    main = (part.a - part.e - half) * part.b * part.c - end - disc(r2) * part.b - slit
    main -= 2 * to_bore(tap, part.f - half, r2)
    main -= 2 * (disc(part.hole1 / 2) + disc(tap1)) * (part.c / 2 - half)
    return {"Cap": cap, "Main": main}


def _t_volumes(part, taps):
    half, r = part.gap / 2, part.d / 2
    disc = lambda radius: math.pi * radius**2
    cross = (disc(r) - strip(r, half)) * part.b
    end = (disc(r) - strip(r, half)) * (part.a - part.e)
    both = 4 * ((r**3 - r**3 / 3) - (r**2 * half - half**3 / 3))       # where the two bores overlap, |z| > half
    screws = 6 if part.s3 else 4
    one = part.a * part.b * part.t - (cross + end - both) / 2
    return {"Front": one - screws * disc(part.hole / 2) * part.t, "Back": one - screws * disc(taps[0]) * part.t}


def _tap(thread):
    from .catalogue import TAP
    return TAP[thread]


def thread_rows(rows, threads, name, size, axis, at, low, high, src):
    """One thread of `size` on the line along `axis` through `at`, from `low` to `high`."""
    u, v = [i for i in range(3) if i != axis]
    mine = [t for t in threads if near(t["axis_point"][u], at[0]) and near(t["axis_point"][v], at[1])
            and abs(t["axis"][axis]) > .999999]
    rows.eq(f"{name}: thread", size, ", ".join(t.get("designation", "") for t in mine), src)
    reach = sorted(t["axis_point"][axis] + t["axis"][axis] * t[k] for t in mine[:1] for k in ("start", "end"))
    rows.num(f"{name}: thread from", low, reach[0] if reach else None, .01, src)
    rows.num(f"{name}: thread to", high, reach[1] if reach else None, .01, src)


def evaluate(part, measurement, faces, edges, threads):
    """faces, edges: {body: model.faces / model.edges}; threads: model.threads."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    names = bodies_of(part)
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(sorted(names)), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    box = lambda name, end, axis: (bodies.get(name, {}).get("bbox") or {}).get(end, [None] * 3)[axis]
    (_t if part.family == "t" else _perpendicular)(rows, part, box, faces, edges, threads, src)
    for name, want in volumes(part, drills(part, faces)).items():
        rows.num(f"{name} volume of the nominal shape", want, bodies.get(name, {}).get("volume_mm3"), want * 2e-4, src,
                 "derived from the values above; mm3")
    for name, spec, why in (("tap drill diameter", "not printed", "appearance, approximate; taken from the model"),
                            ("thread helix", part.thread, "cosmetic thread on a tap drill the page does not print"),
                            ("included screws", part.screws, "not modeled")):
        rows.rows.append((GAP, name, spec, "-", "", src, why + "; never checked"))
    return rows


def _diff(a, b):
    return None if a is None or b is None else a - b


def _perpendicular(rows, part, box, faces, edges, threads, src):
    half = part.gap / 2
    second = "D" if part.family == "equal" else "D1"
    one = "" if part.family == "equal" else "1"
    rows.num("E left face to the first bore axis", part.e, _diff(0, box("Cap", "min", 0)), TOL, src)
    rows.num(f"A{one} overall length", part.a, _diff(box("Main", "max", 0), box("Cap", "min", 0)), TOL, src)
    rows.num("slit 2 through the first bore: cap face", -half, box("Cap", "max", 0), TOL, src)
    rows.num("slit 2 through the first bore: body face", half, box("Main", "min", 0), TOL, src)
    for name in ("Cap", "Main"):
        rows.num(f"{name}: B width", part.b, _diff(box(name, "max", 1), box(name, "min", 1)), TOL, src)
        rows.num(f"{name}: B centered on the first bore", -part.b / 2, box(name, "min", 1), TOL, src)
        rows.num(f"{name}: C{one} thickness", part.c, _diff(box(name, "max", 2), box(name, "min", 2)), TOL, src)
        rows.num(f"{name}: C{one} centered", -part.c / 2, box(name, "min", 2), TOL, src)
        rows.num(f"{name}: D bore along C", part.d, diameter_at(faces.get(name, []), 2, (0, 0)), TOL, src, "H7, nominal")

    main = faces.get("Main", [])
    other = [c for c in hole_cylinders(main) if abs(c["axis"][1]) > .999999 and near(c["origin"][2], 0)]
    rows.eq("one second bore along B", 1, len(other), src)
    x = other[0]["origin"][0] if len(other) == 1 else None
    rows.num(f"F{one} bore axis to second bore axis", part.f, x, TOL, src, "printed ±0.2; toward the right end")
    rows.num(f"G{one} second bore axis to the right face", part.g, _diff(box("Main", "max", 0), x), TOL, src)
    rows.num(f"{second} second bore", part.d2, 2 * other[0]["radius"] if len(other) == 1 else None, TOL, src, "H7, nominal")
    slits = [f for f in main if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")
             and abs(f["plane_normal"][2]) > .999999 and abs(abs(f["centroid"][2]) - half) <= TOL]
    rows.eq("side slit 2: its two faces", [-half, half], sorted({round(f["centroid"][2], 3) for f in slits}), src)
    rows.true(f"side slit opens from {second} toward the right face", slits and all(f["centroid"][0] > part.f for f in slits), src)

    body_edges, cap_edges = edges.get("Main", []), edges.get("Cap", [])
    for side, sign in (("-B side", -1), ("+B side", 1)):
        at = (sign * part.s / 2, 0)
        name = f"clamp screw, {side}"
        rows.eq(f"{name}: S place, d through the cap", [-part.e, -half], circles(cap_edges, 0, at, part.hole / 2), src)
        tap = line_radius(main, 0, at)
        rows.true(f"{name}: a hole narrower than {part.thread} in the body", tap and tap < float(part.thread[1:]) / 2, src)
        # The drill ends in the second bore on a curved edge. A closed edge is measured at two opposite points, which share one x there.
        flat = [e for e in body_edges if not (x is not None and on_cylinder(e, 1, (x, 0), part.d2 / 2))]
        rows.eq(f"{name}: tap drill from the slit face", [half], circles(flat, 0, at, tap), src)
        rows.eq(f"{name}: tap drill reaches the second bore", 1, len(along(main, 0, at, tap)), src)
        thread_rows(rows, threads, f"{name} (M, Mx2 deep)", part.thread, 0, at, half, half + 2 * float(part.thread[1:]), src)

        at = (part.f + part.h, sign * part.s1 / 2)
        name = f"slit screw, {side}"
        letter = "H" if part.family == "equal" else "K"
        rows.eq(f"{name}: {letter} and S1 place, d1 in the front half", [half, part.c / 2],
                circles(body_edges, 2, at, part.hole1 / 2), src)
        tap = line_radius(main, 2, at, part.hole1 / 2)
        rows.true(f"{name}: a hole narrower than {part.thread1} in the back half", tap and tap < float(part.thread1[1:]) / 2, src)
        rows.eq(f"{name}: tap drill in the back half", [-part.c / 2, -half], circles(body_edges, 2, at, tap), src)
        thread_rows(rows, threads, f"{name} (M1, back half)", part.thread1, 2, at, -part.c / 2, -half, src)
    rows.eq("threads in the part", 4, len(threads), src)


def _t(rows, part, box, faces, edges, threads, src):
    half = part.gap / 2
    for name, low, high in (("Front", half, half + part.t), ("Back", -half - part.t, -half)):
        rows.num(f"{name}: E left face to the through bore axis", part.e, _diff(0, box(name, "min", 0)), TOL, src)
        rows.num(f"{name}: A overall length", part.a, _diff(box(name, "max", 0), box(name, "min", 0)), TOL, src)
        rows.num(f"{name}: B width", part.b, _diff(box(name, "max", 1), box(name, "min", 1)), TOL, src)
        rows.num(f"{name}: B centered", -part.b / 2, box(name, "min", 1), TOL, src)
        rows.num(f"{name}: slit W face and T, lower", low, box(name, "min", 2), TOL, src)
        rows.num(f"{name}: slit W face and T, upper", high, box(name, "max", 2), TOL, src)
        rows.num(f"{name}: D bore along B", part.d, diameter_at(faces.get(name, []), 1, (0, 0)), TOL, src)
        rows.num(f"{name}: D bore along A, on the right", part.d, diameter_at(faces.get(name, []), 0, (0, 0)), TOL, src)
    rows.num("C overall thickness", part.c, _diff(box("Front", "max", 2), box("Back", "min", 2)), TOL, src)
    through = [c for c in hole_cylinders(faces.get("Back", [])) if abs(c["axis"][1]) > .999999 and near(c["origin"][2], 0)]
    side = through[0]["origin"][0] + through[0]["radius"] if len(through) == 1 else None
    rows.num("K right face to the side of the through bore", part.k, _diff(box("Back", "max", 0), side), TOL, src)

    stations = [(-part.h, part.s1, "H pair (S1)"), (part.f, part.s2, "F pair (S2)")]
    if part.s3:
        stations.append((part.f - part.s3, part.s2, "S3 pair (S2)"))
    for x, pitch, label in stations:
        for side, sign in (("-B side", -1), ("+B side", 1)):
            at = (x, sign * pitch / 2)
            name = f"{label}, {side}"
            rows.eq(f"{name}: N through the front half", [half, half + part.t], circles(edges.get("Front", []), 2, at, part.hole / 2), src)
            tap = line_radius(faces.get("Back", []), 2, at)
            rows.true(f"{name}: a hole narrower than {part.thread} in the back half", tap and tap < float(part.thread[1:]) / 2, src)
            rows.eq(f"{name}: tap drill through the back half", [-half - part.t, -half], circles(edges.get("Back", []), 2, at, tap), src)
            thread_rows(rows, threads, name, part.thread, 2, at, -half - part.t, -half, src)
    count = 2 * len(stations)
    rows.eq("threads in the part", count, len(threads), src)
    for name, radius in (("Front", part.hole / 2), ("Back", None)):
        found = [c for c in hole_cylinders(faces.get(name, [])) if abs(c["axis"][2]) > .999999
                 and (radius is None or near(c["radius"], radius))]
        rows.eq(f"{name}: number of screw holes", count, len(found), src)


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    names = bodies_of(part)
    commands = [{"command": "inspect.measure", "params": {}}]
    commands += [{"command": "model.faces", "params": {"body": n}} for n in names]
    commands += [{"command": "model.edges", "params": {"body": n}} for n in names]
    commands.append({"command": "model.threads", "params": {}})
    result = run_measure(design, commands, out, "post-clamp")
    faces = {n: _reply(r, "faces") for n, r in zip(names, result[1:3])}
    edges = {n: _reply(r, "edges") for n, r in zip(names, result[3:5])}
    return evaluate(part, result[0], faces, edges, _reply(result[5], "threads"))
