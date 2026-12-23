"""Spec check of an inserted L-shaped cast shaft support against MISUMI 2019 US pp.314 and 315, read from data/ (never the design's tables).

x runs from the left face of the printed front view (x = 0, the machined face A is measured from) to the right. The back face is y = 0 and the
flange points to -y, where the front view is seen from. The mounting face is z = 0. Each printed letter is measured on the feature its lines end at:

  L left face to right face      A left face to the bore axis        H mounting face to the bore axis    H1 mounting face to the top face
  T back face to the upright's front face    S mounting face to the flange top    W back face to the flange edge    W1 back face to the mounting holes
  L1 mounting hole to mounting hole          d the mounting holes                 D the shaft bore
  M the tapped hole: on the bore axis seen from above (standard), in the left half (slit), below the slit (side slit, split)
  C the width of the slit or gap             E bore axis to screw axis (slit: up; side slit: right), screw to screw (split)
  d2 the clearance hole, d1 and l the counterbore: from the right face (slit) or from the top face (side slit, split)
  R1 is drawn on the right hand edges only; the left face is machined and its edges are sharp.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure


TOL = .005
CORNER = 1 - math.pi / 4            # what an R1 takes from, or adds to, a square corner of a section
AXES = "XYZ"


def body_names(part):
    return ("Base", "Cap") if part.design == "split" else ("Main",)


def shown(value):
    return f"{round(value, 3) + 0.0:g}"


def planes(faces, axis, sign):
    """(centroid, area) of the flat faces whose outward normal is this axis direction."""
    return [(f["centroid"], f.get("area")) for f in faces
            if f.get("surface_type") == "plane" and f.get("plane_normal") and f["plane_normal"][axis] * sign > .9999]


def levels(found, axis):
    return ", ".join(sorted({shown(c[axis]) for c, _ in found}, key=float))


def rounds_of(cylinders):
    """The R1 surfaces: axis direction and where the axis stands."""
    out = []
    for c in cylinders:
        if abs(c["radius"] - 1) > TOL:
            continue
        axis = max(range(3), key=lambda i: abs(c["axis"][i]))
        where = [shown(c["origin"][i]) for i in range(3) if i != axis]
        out.append(f"{AXES[axis]}({where[0]},{where[1]})")
    return " ".join(sorted(out))


def holes(cylinders, axis):
    """(origin, diameter) of every hole surface along this axis; the R1 surfaces are not holes."""
    return [(c["origin"], 2 * c["radius"]) for c in cylinders if abs(c["axis"][axis]) > .999 and abs(c["radius"] - 1) > TOL]


def at(found, point, axis):
    """The diameters of the holes along `axis` whose line passes through the point, and the closest line."""
    others = [i for i in range(3) if i != axis]
    gap = lambda h: math.hypot(*(h[0][i] - point[i] for i in others))
    near = min(found, key=gap, default=None)
    if near is None:
        return None, []
    return near[0], sorted(d for origin, d in found if math.hypot(*(origin[i] - near[0][i] for i in others)) < .02)


def placed_threads(threads):
    """(designation, axis index, axis point, low, high) along the axis."""
    out = []
    for t in threads:
        direction, point = t["axis"], t["axis_point"]
        axis = max(range(3), key=lambda i: abs(direction[i]))
        low, high = sorted(point[axis] + direction[axis] * t[k] for k in ("start", "end"))
        out.append((t.get("designation"), axis, point, low, high))
    return out


def thread_at(threads, point, axis):
    others = [i for i in range(3) if i != axis]
    found = [t for t in threads if t[1] == axis and math.hypot(*(t[2][i] - point[i] for i in others)) < .02]
    return found[0] if len(found) == 1 else None


def expected_rounds(part, body):
    s = part.spec
    L, H1, T, S, W = (s[k] for k in ("L", "H1", "T", "S", "W"))
    flange = [f"X({shown(-W + 1)},{shown(S - 1)})", f"X({shown(-T - 1)},{shown(S + 1)})", f"Y({shown(L - 1)},{shown(S - 1)})",
              f"Z({shown(L - 1)},-1)", f"Z({shown(L - 1)},{shown(-W + 1)})"]
    top = [f"X(-1,{shown(H1 - 1)})", f"X({shown(-T + 1)},{shown(H1 - 1)})", f"Y({shown(L - 1)},{shown(H1 - 1)})"]
    if body == "Base":
        return " ".join(sorted(flange))
    if body == "Cap":
        return " ".join(sorted(top + [f"Z({shown(L - 1)},-1)"]))
    return " ".join(sorted(flange + top))


def evaluate(part, measurement, faces, threads=()):
    """`faces`: body name -> model.faces reply list; `threads`: the model.threads reply list."""
    rows, s, design = Rows(), part.spec, part.design
    src = f"S1 2019 US p.{part.page}"
    split = design == "split"
    names = body_names(part)
    L, A, H, H1, T, S, W, W1, L1, d = (s[k] for k in ("L", "A", "H", "H1", "T", "S", "W", "W1", "L1", "d"))
    D = float(part.size)
    C = s.get("C", 0)
    found = measurement.get("bodies", [])
    bodies = {b.get("name"): b for b in found}
    rows.eq("closed bodies", ", ".join(names), ", ".join(sorted(str(b.get("name")) for b in found if b.get("closed"))), src)
    cylinders = {n: hole_cylinders(faces.get(n, [])) for n in names}
    boxes = {n: bodies.get(n, {}).get("bbox") or {"min": [None] * 3, "max": [None] * 3} for n in names}
    placed = placed_threads(threads)

    for n in names:
        f, box, tag = faces.get(n, []), boxes[n], f"{n}: " if split else ""
        cap, base = n == "Cap", n == "Base"
        low_z = H + C / 2 if cap else 0
        high_z = H - C / 2 if base else H1
        rows.num(f"{tag}left face at x = 0", 0, box["min"][0], TOL, src)
        rows.num(f"{tag}L right face", L, box["max"][0], TOL, src)
        rows.num(f"{tag}back face at y = 0", 0, box["max"][1], TOL, src)
        rows.num(f"{tag}{'T upright front face' if cap else 'W flange edge'}", -(T if cap else W), box["min"][1], TOL, src, "from the back face")
        rows.num(f"{tag}lowest face", low_z, box["min"][2], TOL, src)
        rows.num(f"{tag}{'H1 top face' if not base else 'top of the lower half'}", high_z, box["max"][2], TOL, src)
        front = [p for p in planes(f, 1, -1) if p[0][2] > (low_z if cap else S + .5)]
        rows.eq(f"{tag}T upright front face from the back face", shown(-T), levels(front, 1), src)
        if not cap:
            flange = [p for p in planes(f, 2, 1) if p[0][1] < -T - .5]
            rows.eq(f"{tag}S flange top", shown(S), levels(flange, 2), src)

        # The left face is machined: sharp edges, so its area is the plain L section with the R1 of the other edges.
        left = [p for p in planes(f, 0, -1) if abs(p[0][0]) < TOL]
        area = T * (high_z - low_z) - 2 * CORNER if cap else W * S + T * (high_z - S) - (0 if base else 2 * CORNER)
        got = sum(p[1] or 0 for p in left) if left else None
        if design == "slit":                # the tapped hole opens here: add its measured opening back, the tap drill is not a printed size
            _, dias = at(holes(cylinders[n], 0), (0, -T / 2, H + s["E"]), 0)
            got = got + math.pi / 4 * dias[0] ** 2 if got is not None and len(dias) == 3 else None
        rows.num(f"{tag}left face area, its edges sharp", area, got, .02, src, "R1 is drawn on the right only")
        rows.eq(f"{tag}R1 edges, on the right and along L", expected_rounds(part, n), rounds_of(cylinders[n]), src)

        bore = [h for h in holes(cylinders[n], 1)]
        rows.eq(f"{tag}one shaft bore along y", 1, len(bore), src)
        origin, dia = bore[0] if len(bore) == 1 else (None, None)
        rows.num(f"{tag}D shaft bore", D, dia, TOL, src)
        rows.num(f"{tag}A left face to the bore axis", A, origin[0] if origin else None, TOL, src)
        rows.num(f"{tag}H mounting face to the bore axis", H, origin[2] if origin else None, TOL, src)
        rows.at_least(f"{tag}C1 cones, both ends of the bore", 2, sum(x.get("surface_type") == "cone" for x in f), src)

    main = names[0]
    vertical = holes(cylinders[main], 2)
    for side, x in (("left", A - L1 / 2), ("right", A + L1 / 2)):
        origin, dias = at(vertical, (x, -W1, 0), 2)
        rows.num(f"{side} mounting hole: L1 / 2 from the bore axis", x, origin[0] if origin else None, TOL, src)
        rows.num(f"{side} mounting hole: W1 from the back face", -W1, origin[1] if origin else None, TOL, src)
        rows.num(f"{side} mounting hole: d", d, dias[0] if len(dias) == 1 else None, TOL, src)

    M = f"M{s['M']:g}"
    want_axes = {"standard": [4], "slit": [6], "side-slit": [6], "split": [5, 5]}[design]
    rows.eq("hole surfaces, no others", want_axes, [sum(abs(c["radius"] - 1) > TOL for c in cylinders[n]) for n in names], src)
    rows.eq("threads in all", 2 if split else 1, len(threads), src)

    def tapped(tag, thread, end_name, end, got):
        rows.eq(f"{tag}: M", M, thread[0] if thread else None, src)
        rows.num(f"{tag}: {end_name}", end, got, .01, src)

    def depth_gap(tag, thread):
        for name, value in (("thread depth", s["thread_depth"]), ("tap drill depth and diameter", s["pilot_depth"])):
            got = "-" if thread is None or name != "thread depth" else f"{thread[4] - thread[3]:.2f}"
            rows.rows.append((GAP, f"{tag}: {name}", value, got, "", src, "scaled from the drawing, appearance, approximate; never checked"))

    if design == "standard":
        t = thread_at(placed, (A, -T / 2, 0), 2)
        origin, dias = at(vertical, (A, -T / 2, 0), 2)
        rows.num("set screw hole: on the bore axis seen from above", A, origin[0] if origin else None, TOL, src)
        rows.num("set screw hole: T / 2 from the back face", -T / 2, origin[1] if origin else None, TOL, src)
        tapped("set screw thread", t, "opens at the top face", H1, t[4] if t else None)
        rows.true("set screw thread: ends at the bore, above the bore axis", t and H < t[3] <= H + D / 2 + .01, src)
    elif design == "slit":
        walls = {-1: [p for p in planes(faces.get("Main", []), 0, 1) if p[0][0] < A], 1: planes(faces.get("Main", []), 0, -1)}
        walls[1] = [p for p in walls[1] if TOL < p[0][0] < L - TOL]
        x = {side: walls[side][0][0][0] if len(walls[side]) == 1 else None for side in walls}
        rows.num("C width of the slit", C, None if None in x.values() else x[1] - x[-1], TOL, src)
        rows.num("slit centered on the bore axis", A, None if None in x.values() else (x[1] + x[-1]) / 2, TOL, src)
        rows.true("slit opens upward from the bore", all(w and w[0][0][2] > H for w in walls.values()), src)
        z = H + s["E"]
        origin, dias = at(holes(cylinders["Main"], 0), (0, -T / 2, z), 0)
        rows.num("clamp screw: E above the bore axis", z, origin[2] if origin else None, TOL, src)
        rows.num("clamp screw: T / 2 from the back face", -T / 2, origin[1] if origin else None, TOL, src)
        rows.num("clamp screw: d2 clearance hole", s["d2"], dias[1] if len(dias) == 3 else None, TOL, src)
        rows.num("clamp screw: d1 counterbore", s["d1"], dias[2] if len(dias) == 3 else None, TOL, src)
        floor = [p for p in planes(faces.get("Main", []), 0, 1) if p[0][0] > A and p[0][0] < L - TOL]
        rows.num("clamp screw: l counterbore depth from the right face", s["l"], L - floor[0][0][0] if len(floor) == 1 else None, TOL, src)
        t = thread_at(placed, (0, -T / 2, z), 0)
        tapped("clamp screw thread in the left half", t, "opens at the left face", 0, t[3] if t else None)
        rows.num("clamp screw thread in the left half: ends at the slit", A - C / 2, t[4] if t else None, .01, src)
    else:
        upper = names[-1]
        f_up = faces.get(upper, [])
        if split:
            floor_z, roof_z = boxes["Base"]["max"][2], boxes["Cap"]["min"][2]
            screws = [("left", A - s["E"] / 2), ("right", A + s["E"] / 2)]
            letter = "E / 2 from the bore axis"
        else:
            roof = [p for p in planes(f_up, 2, -1) if .1 < p[0][2] < H1 - .1]
            under = [p for p in planes(f_up, 2, 1) if S + .5 < p[0][2] < H1 - s["l"] - .1 and (p[1] or 0) > 40]
            floor_z = under[0][0][2] if len(under) == 1 else None
            roof_z = roof[0][0][2] if len(roof) == 1 else None
            rows.true("slit runs from the bore to the right face", under and roof and under[0][0][0] > A and roof[0][0][0] > A, src)
            screws = [("right", A + s["E"])]
            letter = "E right of the bore axis"
        both = None not in (floor_z, roof_z)
        rows.num("C width of the gap", C, roof_z - floor_z if both else None, TOL, src)
        rows.num("gap centered on the bore axis", H, (roof_z + floor_z) / 2 if both else None, TOL, src)
        floors = [p for p in planes(f_up, 2, 1) if H + C / 2 + .2 < p[0][2] < H1 - .1]
        rows.eq("counterbore floors", len(screws), len(floors), src)
        for side, x in screws:
            tag = f"{side} clamp screw"
            origin, dias = at(holes(cylinders[upper], 2), (x, -T / 2, 0), 2)
            rows.num(f"{tag}: {letter}", x, origin[0] if origin else None, TOL, src)
            rows.num(f"{tag}: T / 2 from the back face", -T / 2, origin[1] if origin else None, TOL, src)
            want = 2 if split else 3        # one body: the tap drill hole below the slit is on the same line
            rows.num(f"{tag}: d2 clearance hole", s["d2"], dias[-2] if len(dias) == want else None, TOL, src)
            rows.num(f"{tag}: d1 counterbore", s["d1"], dias[-1] if len(dias) == want else None, TOL, src)
            floor = min(floors, key=lambda p: math.hypot(p[0][0] - x, p[0][1] + T / 2), default=None)
            rows.num(f"{tag}: l counterbore depth from the top face", s["l"], H1 - floor[0][2] if floor else None, TOL, src)
            t = thread_at(placed, (x, -T / 2, 0), 2)
            tapped(f"{tag}: thread below the gap", t, "opens at the lower face of the gap", H - C / 2, t[4] if t else None)
            depth_gap(tag, t)

    fit = "+0.1/0" if split else "H7" + ("; may become H8 depending on the machining condition" if design != "standard" else "")
    for name, value in (("D tolerance", fit), ("H tolerance", "+-0.02 mm"), ("A tolerance", "+-0.05 mm"), ("surface roughness", "6.3 / 25"),
                        ("cast characters on the back, B1 x B2 at B3", f"{s['B1']:g} x {s['B2']:g} at {s['B3']:g}; no depth printed"),
                        ("mass", f"{s['mass']:g} g"), ("material", part.kind["material"]), ("surface treatment", part.kind["surface"]),
                        ("accessories", part.kind["accessories"])):
        rows.rows.append((GAP, name, value, "-", "", src, "DECLARED GAP: printed, not modeled or not compared"))
    return rows


def check(part, design, out):
    names = body_names(part)
    commands = [{"command": "inspect.measure", "params": {}}] + [{"command": "model.faces", "params": {"body": n}} for n in names]
    result = run_measure(design, commands + [{"command": "model.threads", "params": {}}], out, "l-shaft-support")
    faces = {n: (r["faces"] if isinstance(r, dict) else r[0]["faces"]) for n, r in zip(names, result[1:])}
    return evaluate(part, result[0], faces, result[-1]["threads"])
