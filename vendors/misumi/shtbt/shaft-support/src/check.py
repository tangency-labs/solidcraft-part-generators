"""Spec check of an inserted T-shaped cast shaft support against MISUMI 2019 US pp.304 and 305, read from data/ (never the design's tables).

The shaft lies along Y. The mounting face is z = 0, the flange is centered on x = 0 and the thickness T on y = 0. The front view of the page
is seen from -Y, so its right side is +X. Each printed letter is measured on the feature its lines end at on the page:

  D the shaft bore    H mounting face to the bore axis    H1 mounting face to the top face    T front face to back face
  L end to end of the flange    L2 side to side of the upright    S thickness of the flange    A left end of the flange to the bore axis
  L1 base hole to base hole, across the shaft    T1 base hole to base hole, along the shaft    d the base holes
  C the slit, or the gap between the blocks    E bore axis to the screw axis (side slit), screw axis to screw axis (split)
  d2 clearance hole    d1 and l counterbore from the top face    M set screw from the top face, or the screw thread from the slit down
  R1 rounds of the top edges of the upright and of the flange    C1 chamfer at both ends of the bore
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure


TOL = .005
ROUND = 1.0         # R1
CHAMFER = 1.0       # C1


def body_names(part):
    return ("Lower block", "Upper block") if part.split else ("Support",)


def disk(diameter):
    return math.pi * diameter ** 2 / 4


def bore_x(part):
    return 0.0 if part.wide else part.spec["A"] - part.spec["L"] / 2


def integral(function, steps=4000):
    """Over 0 to 1, by midpoints in an angle, so that a square root at an end does no harm."""
    total = 0.0
    for i in range(steps):
        a = math.pi * (i + .5) / steps
        total += function((1 - math.cos(a)) / 2) * math.sin(a)
    return total * math.pi / steps / 2


def chord_area(radius, half):
    """The area of a disk of this radius between its center line and one side of a band +-half: half of what lies inside the band."""
    return half * math.sqrt(radius * radius - half * half) + radius * radius * math.asin(half / radius)


def body_volumes(part, screw_bores):
    """The volume of each body from the printed letters. `screw_bores`: per screw or set screw (radius of the tapped bore, its depth)."""
    s = part.spec
    D, H, L, H1, T, L2, S = (s[k] for k in ("D", "H", "L", "H1", "T", "L2", "S"))
    R, notch = D / 2, (1 - math.pi / 4) * ROUND ** 2
    tower_round = 2 * notch * T + 2 * notch * L2 - 4 * ROUND ** 3 * (5 / 3 - math.pi / 2)
    flange_round = 4 * notch * (L - L2) / 2
    bore = math.pi * R * R * T + 2 * math.pi * CHAMFER ** 2 * (R + CHAMFER / 3)
    holes = (4 if part.wide and s["T1"] is not None else 2) * disk(s["d"]) * S
    if not part.wide:
        (rm, _), = screw_bores
        screw = math.pi * rm * rm * (H1 - H) - integral(
            lambda t: 2 * math.sqrt(rm * rm - (rm * (2 * t - 1)) ** 2) * math.sqrt(R * R - (rm * (2 * t - 1)) ** 2)) * 2 * rm
        return [L * T * S + L2 * T * (H1 - S) - tower_round - flange_round - bore - holes - screw]
    h = s["C"] / 2
    # the band +-h through the bore with its chamfers, summed along the shaft
    band = chord_area(R, h) * (T - 2 * CHAMFER) + 2 * CHAMFER * integral(lambda t: chord_area(R + CHAMFER * t, h))
    upper = len(screw_bores) * (disk(s["d2"]) * (H1 - H - h) + (disk(s["d1"]) - disk(s["d2"])) * s["l"])
    lower = sum(math.pi * r * r * depth for r, depth in screw_bores)
    if not part.split:
        slit = h * L2 * T - band
        return [L * T * S + L2 * T * (H1 - S) - tower_round - flange_round - bore - slit - holes - upper - lower]
    half = (bore - 2 * band) / 2
    return [L * T * S + L2 * T * (H - h - S) - flange_round - half - holes - lower, L2 * T * (H1 - H - h) - tower_round - half - upper]


def planes(faces, axis, sign):
    """(centroid, area) of the flat faces that look this way out of the solid."""
    return [(f["centroid"], f.get("area") or 0) for f in faces
            if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid") and f["plane_normal"][axis] * sign > .9999]


def along(faces, axis):
    return [c for c in hole_cylinders(faces) if abs(c["axis"][axis]) > .999]


def vertical_axes(cylinders):
    """The vertical hole axes, each with its radii: [(x, y, [r, ...])]."""
    out = []
    for c in cylinders:
        x, y = c["origin"][:2]
        for known in out:
            if math.hypot(known[0] - x, known[1] - y) < TOL:
                known[2].append(c["radius"])
                break
        else:
            out.append((x, y, [c["radius"]]))
    return out


def at_axis(axes, x, y):
    found = min(axes, key=lambda a: math.hypot(a[0] - x, a[1] - y), default=None)
    return found if found and math.hypot(found[0] - x, found[1] - y) < .5 else (None, None, [])


def on_axis(found, x, y):
    return sorted((f for f in found if math.hypot(f[0][0] - x, f[0][1] - y) < .02), key=lambda f: f[0][2])


def single(values):
    """The one value they all have, or None."""
    return values[0] if values and max(values) - min(values) < TOL else None


def less(a, b):
    return None if a is None or b is None else a - b


def placed_threads(threads):
    """(designation, x, y, lower z, upper z). SolidCraft gives start and end along the thread's own axis, counted from its axis point."""
    out = []
    for t in threads:
        axis, at = t["axis"], t["axis_point"]
        if abs(axis[2]) > .999:
            low, high = sorted(at[2] + axis[2] * t[k] for k in ("start", "end"))
            out.append((t.get("designation"), at[0], at[1], low, high))
    return out


def rounds(rows, label, cylinders, places, first, second, src):
    """R1: a cylinder of radius 1 on each of these edge lines. `places`: the two coordinates across the edge."""
    found = sum(1 for p, q in places if any(abs(c["radius"] - ROUND) < TOL and abs(c["origin"][first] - p) < TOL
                                            and abs(c["origin"][second] - q) < TOL for c in cylinders))
    rows.eq(f"R1 {label}: rounded edges", len(places), found, src)


def evaluate(part, measurement, faces, threads=()):
    """`faces`: body name -> model.faces reply list; `threads`: the model.threads reply list."""
    rows, s = Rows(), part.spec
    src = f"{s['source']} 2019 US p.{s['page']}"
    names = body_names(part)
    found = measurement.get("bodies", [])
    bodies = {b.get("name"): b for b in found}
    rows.eq("closed bodies", ", ".join(names), ", ".join(sorted(str(b.get("name")) for b in found if b.get("closed"))), src)
    boxes = {n: bodies.get(n, {}).get("bbox") or {"min": [None] * 3, "max": [None] * 3} for n in names}
    D, H, L, H1, T, L2, S, L1 = (s[k] for k in ("D", "H", "L", "H1", "T", "L2", "S", "L1"))
    lower, upper = boxes[names[0]], boxes[names[-1]]
    low, high = faces.get(names[0], []), faces.get(names[-1], [])
    bx = bore_x(part)

    rows.num("mounting face at z = 0", 0, lower["min"][2], TOL, src)
    rows.num("H1 mounting face to the top face", H1, less(upper["max"][2], lower["min"][2]), TOL, src)
    rows.num("L left end of the flange", -L / 2, lower["min"][0], TOL, src)
    rows.num("L right end of the flange", L / 2, lower["max"][0], TOL, src)
    for n in names:
        tag = f"{n}: " if part.split else ""
        rows.num(f"{tag}T front face", -T / 2, boxes[n]["min"][1], TOL, src)
        rows.num(f"{tag}T back face", T / 2, boxes[n]["max"][1], TOL, src)
        for sign, side in ((-1, "left"), (1, "right")):
            xs = [f[0][0] for f in planes(faces.get(n, []), 0, sign) if abs(f[0][0] - sign * L / 2) > .01]
            rows.num(f"{tag}L2 {side} side of the upright", sign * L2 / 2, single(xs), TOL, src)
        bores = [c for c in along(faces.get(n, []), 1) if c["radius"] > 1.5]
        bore = bores[0] if len(bores) == 1 else None
        rows.num(f"{tag}D shaft bore", D, 2 * bore["radius"] if bore else None, TOL, src)
        rows.num(f"{tag}H mounting face to the bore axis", H, less(bore["origin"][2] if bore else None, lower["min"][2]), TOL, src)
        if part.wide:
            rows.num(f"{tag}bore axis on the middle of L", 0, bore["origin"][0] if bore else None, TOL, src)
        else:
            rows.num("A left end of the flange to the bore axis", s["A"], less(bore["origin"][0] if bore else None, lower["min"][0]), TOL, src)
    for sign, side in ((-1, "left"), (1, "right")):
        tops = [f[0][2] for f in planes(low, 2, 1) if f[0][0] * sign > L2 / 2]
        rows.num(f"S {side} flange", S, single(tops), TOL, src)

    rounds(rows, "upright top corners seen from the front", along(high, 1), [(-(L2 / 2 - 1), H1 - 1), (L2 / 2 - 1, H1 - 1)], 0, 2, src)
    rounds(rows, "upright top edges seen from the side", along(high, 0), [(-(T / 2 - 1), H1 - 1), (T / 2 - 1, H1 - 1)], 1, 2, src)
    rounds(rows, "flange top edges seen from the side", along(low, 0), [(-(T / 2 - 1), S - 1), (T / 2 - 1, S - 1)], 1, 2, src)

    screws = [(0, bx)] if not part.wide else [(-1, -s["E"] / 2), (1, s["E"] / 2)] if part.split else [(1, s["E"])]
    stations = [0.0] if not part.wide or s["T1"] is None else [-s["T1"] / 2, s["T1"] / 2]
    upper_axes, lower_axes = vertical_axes(along(high, 2)), vertical_axes(along(low, 2))

    # The base holes.
    for y in stations:
        for sign, side in ((-1, "left"), (1, "right")):
            place = side if len(stations) == 1 else ("front " if y < 0 else "back ") + side
            x, at_y, radii = at_axis(lower_axes, sign * L1 / 2, y)
            rows.num(f"{place} base hole: L1 / 2", sign * L1 / 2, x, TOL, src)
            rows.num(f"{place} base hole: {'on the middle of T' if len(stations) == 1 else 'T1 / 2'}", y, at_y, TOL, src)
            rows.num(f"{place} base hole: d", s["d"], 2 * radii[0] if len(radii) == 1 else None, TOL, src)
    rows.eq("vertical hole axes in the lower part", len(stations) * 2 + len(screws), len(lower_axes), src)

    placed = placed_threads(threads)
    pilots = []
    if part.wide:
        h = s["C"] / 2
        if part.split:
            floor, ceiling = lower["max"][2], upper["min"][2]
        else:
            def walls(up):
                return [f for f in planes(high, 2, up) if S + .01 < f[0][2] < H1 - .01 and abs(f[0][0]) < L2 / 2 and f[1] > disk(s["d1"])]
            under, over = walls(1), walls(-1)
            floor = under[0][0][2] if len(under) == 1 else None
            ceiling = over[0][0][2] if len(over) == 1 else None
            for name, wall in (("lower", under), ("upper", over)):
                side = "right" if wall and wall[0][0][0] > 0 else "left" if wall else None
                rows.eq(f"slit on the right side only, {name} wall", "right", side if len(wall) == 1 else None, src)
        rows.num("C height of the gap" if part.split else "C height of the slit", s["C"], less(ceiling, floor), TOL, src)
        rows.num("C centered on the bore axis", H, None if None in (floor, ceiling) else (floor + ceiling) / 2, TOL, src)
        axis_x = []
        for sign, sx in screws:
            tag = f"{'left' if sign < 0 else 'right'} clamp screw"
            x, y, radii = at_axis(upper_axes, sx, 0)
            axis_x.append(x)
            rows.num(f"{tag}: {'E / 2' if part.split else 'E'} from the bore axis", sx, x, TOL, src, "+ is the right side of the printed front view")
            rows.num(f"{tag}: on the middle of T", 0, y, TOL, src)
            wide_radii = sorted(radii)[-2:]
            d2, d1 = wide_radii if len(wide_radii) == 2 else (None, None)
            rows.num(f"{tag}: d2 clearance hole", s["d2"], 2 * d2 if d2 else None, TOL, src)
            rows.num(f"{tag}: d1 counterbore", s["d1"], 2 * d1 if d1 else None, TOL, src)
            ups = [f for f in on_axis(planes(high, 2, 1), sx, 0) if f[0][2] < H1 - .01]
            rows.num(f"{tag}: l counterbore depth from the top face", s["l"], less(upper["max"][2], ups[-1][0][2] if ups else None), TOL, src)
            mine = [t for t in placed if math.hypot(t[1] - sx, t[2]) < .02]
            rows.eq(f"{tag}: M thread", f"M{s['M']}", ", ".join(str(t[0]) for t in mine), src)
            rows.num(f"{tag}: thread opens at the lower face of the {'gap' if part.split else 'slit'}", H - h, mine[0][4] if len(mine) == 1 else None, .01, src)
            _, _, inner = at_axis(lower_axes, sx, 0)
            pilot = min(inner) if inner else None
            floors = [f for f in on_axis(planes(low, 2, 1), sx, 0) if f[0][2] < H - h - .01]
            depth = H - h - floors[0][0][2] if floors else None
            rows.true(f"{tag}: tapped hole below the lower face", pilot is not None and depth is not None and pilot < s["d2"] / 2, src)
            pilots.append((pilot or 0, depth or 0))
            rows.rows.append((GAP, f"{tag}: M thread depth", "not printed", f"{mine[0][4] - mine[0][3]:.3f}" if len(mine) == 1 else "-", "", src,
                              f"scaled from the drawing to {part.depths['thread_depth']} mm; never checked"))
            rows.rows.append((GAP, f"{tag}: tap drill, diameter and depth", "not printed", "-" if depth is None else f"{depth + 0.0:.3f}", "", src,
                              "scaled from the drawing and a tap drill size; never checked"))
        if part.split:
            rows.num("E screw axis to screw axis", s["E"], less(axis_x[1], axis_x[0]), TOL, src)
    else:
        x, y, radii = at_axis(lower_axes, bx, 0)
        rows.num("set screw on the bore axis, across", bx, x, TOL, src)
        rows.num("set screw on the middle of T", 0, y, TOL, src)
        pilot = radii[0] if len(radii) == 1 else None
        mine = [t for t in placed if math.hypot(t[1] - bx, t[2]) < .02]
        rows.eq("M set screw thread", f"M{s['M']}", ", ".join(str(t[0]) for t in mine), src)
        rows.num("set screw thread opens at the top face", H1, mine[0][4] if len(mine) == 1 else None, .01, src)
        rows.true("set screw thread reaches the bore", len(mine) == 1 and mine[0][3] <= H + D / 2 + .01, src)
        rows.true("set screw hole is smaller than its thread", pilot is not None and 2 * pilot < s["M"], src)
        rows.rows.append((GAP, "set screw tap drill diameter", "not printed", "-" if pilot is None else f"{2 * pilot:.3f}", "", src,
                          "a tap drill size; never checked"))
        pilots.append((pilot or 0, 0))
    rows.eq("threads in all", len(screws), len(threads), src)

    if all(r for r, _ in pilots):
        volumes = body_volumes(part, pilots)
        for n, volume in zip(names, volumes):
            rows.num(f"{n}: volume with R1 and C1", volume, bodies.get(n, {}).get("volume_mm3"), volume * 2e-5, src,
                     "from the printed letters and the tapped bores as measured: no other material or cut")
    else:
        rows.true("volume can be worked out", False, src)

    for name, value in (("D tolerance", part.kind["fit"]), ("H tolerance", "+-0.02 mm"), ("mass", f"{s['mass']} g, aluminum {s['mass_al']} g"),
                        ("cast lettering", "drawn on the set screw and narrow types, size not dimensioned for it"), ("cast draft", "not printed"),
                        ("surface roughness", "6.3 / 25"), ("material", part.kind["material"]), ("surface treatment", part.kind["surface"]),
                        ("accessories", part.kind["accessories"])):
        rows.rows.append((GAP, name, value, "-", "", src, "DECLARED GAP: printed, stated or left out, not modeled or not checked"))
    return rows


def check(part, design, out):
    names = body_names(part)
    commands = [{"command": "inspect.measure", "params": {}}] + [{"command": "model.faces", "params": {"body": n}} for n in names]
    result = run_measure(design, commands + [{"command": "model.threads", "params": {}}], out, "t-shaft-support")
    faces = {n: (r["faces"] if isinstance(r, dict) else r[0]["faces"]) for n, r in zip(names, result[1:])}
    return evaluate(part, result[0], faces, result[-1]["threads"])
