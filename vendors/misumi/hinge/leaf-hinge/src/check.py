"""Spec check of an inserted hinge against MISUMI 2019 US pp.2940 and 2941, read from data/ on their own (never the design's tables).

Seen from the front, as on the page: x to the right, y up, z toward you; hinge axis x = 0, lower ends of the leaves y = 0, back face z = 0.
Every row that has a side measures it with its sign, on the body it belongs to, so a mirrored hinge, swapped halves or two swapped letters
fail. Everything is read from faces, edges and volumes of the inserted bodies, never from the parameters given to the recipe.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

from .catalogue import SIDES

TOL = .005


def _middle(p, q, r):
    """Center of the arc from p over q to r; p = r is a full circle. None for a straight line."""
    if math.dist(p, r) < 1e-6:
        return (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    d = 2 * (p[0] * (q[1] - r[1]) + q[0] * (r[1] - p[1]) + r[0] * (p[1] - q[1]))
    if abs(d) < 1e-9:
        return None
    s, t, u = (v[0] ** 2 + v[1] ** 2 for v in (p, q, r))
    return (s * (q[1] - r[1]) + t * (r[1] - p[1]) + u * (p[1] - q[1])) / d, (s * (r[0] - q[0]) + t * (p[0] - r[0]) + u * (q[0] - p[0])) / d


def circles(edges, axis, center):
    """(radius, station) of every circular edge or arc around a line along Y or Z, from its start, middle and end points.

    center: the two other coordinates, (x, z) for Y and (x, y) for Z. The center is computed from the points: those of a full circle are
    also equally far from the axis of the other hole of the leaf."""
    a, b, c = (0, 2, 1) if axis == "y" else (0, 1, 2)
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points) or math.dist(points[0], points[1]) < 1e-6:
            continue
        if max(p[c] for p in points) - min(p[c] for p in points) > 1e-5:
            continue
        flat = [(p[a], p[b]) for p in points]
        middle = _middle(*flat)
        if middle and math.dist(middle, center) <= TOL:
            out.append((math.dist(middle, flat[0]), points[0][c]))
    return out


def at_radius(rings, r):
    return uniq([s for radius, s in rings if abs(radius - r) <= TOL], tol=TOL)


def nearest(values, want):
    return min(values, key=lambda v: abs(v - want), default=None)


def _outside_circle(r, s):
    """The part of a circle of radius r beyond a straight line at the distance s from its center."""
    return r * r * math.acos(s / r) - s * math.sqrt(r * r - s * s) if r > s else 0


def _round(r):
    return (1 - math.pi / 4) * r * r


def hole_volume(hole, leaf_t, clear):
    """What a hole takes out of a leaf; `clear`: the leaf ends there, at this distance from the hinge axis, or None where the knuckle is."""
    edge = abs(hole.x) - clear if clear else math.inf
    area = lambda r: math.pi * r * r - _outside_circle(r, edge)
    if hole.kind == "slot":
        return leaf_t * (hole.d * (hole.wide - hole.d) + math.pi * hole.d ** 2 / 4)
    through = area(hole.d / 2) * (leaf_t - hole.depth)
    if hole.kind == "countersink":                       # Simpson over the depth of the cone
        n = 2000
        step = hole.depth / n
        radius = lambda i: (hole.d + (hole.wide - hole.d) * i / n) / 2
        return through + step / 3 * sum((1 if i in (0, n) else 4 if i % 2 else 2) * area(radius(i)) for i in range(n + 1))
    return through + (area(hole.wide / 2) * hole.depth if hole.depth else 0)


def volume(part, half):
    """The exact volume of a half: leaf and knuckle over its knuckles, leaf alone beside the knuckles of the other half."""
    T, E, R, L, r, c = part.leaf_t, part.axis_h, part.knuckle_r, part.L, part.edge_r, part.corner_r
    along = sum(b - a for a, b in half.knuckles)
    low = T - (E - R)                                    # how far the leaf reaches up beside the circle of the knuckle
    below = R * R * math.acos((R - low) / R) - (R - low) * math.sqrt(2 * R * low - low * low)
    section = math.pi * R * R + half.reach * T - below / 2 - _round(r) - part.recess * (E - R)
    total = section * along + ((half.reach - half.clear) * T - _round(r)) * (L - along)
    if c:                                                # where r is not 0 it equals c, and the rounded front edge has taken a part already
        total -= 2 * (_round(c) * T - r ** 3 * (5 / 3 - math.pi / 2))
    for hole in half.holes:
        beside = any(a < hole.y < b for a, b in half.knuckles)
        total -= hole_volume(hole, T, None if beside else half.clear)
    pin = math.pi * part.pin_d ** 2 / 4
    if half.bore:
        total -= pin * along
    if half.pin:
        total += pin * (part.pin_span[1] - half.knuckles[-1][1] - part.pin_span[0])
        total += sum((math.pi * d * d / 4 - pin) * (b - a) for d, a, b in part.below)
    elif part.cap:
        total += math.pi * R * R * part.cap
    return total


def _outline(rows, part, half, box, edges, src):
    sign, name = SIDES[half.side], half.name
    lo, hi = (box["min"], box["max"]) if box else ([None] * 3, [None] * 3)
    outer, inner = (lo, hi) if sign < 0 else (hi, lo)
    rows.num(f"{name}: on the {half.side}, hinge axis to its outer edge", sign * half.reach, outer[0], TOL, src, "half of W, or J1 + F1 / F2 + J2")
    rows.num(f"{name}: its knuckle reaches R beyond the axis", -sign * part.knuckle_r, inner[0], TOL, src)
    rows.num(f"{name}: back face at z = 0", 0, lo[2], TOL, src)
    rows.num(f"{name}: top of the knuckle above the back face", part.axis_h + part.knuckle_r, hi[2], TOL, src, "E + R, or C1")
    ends = [p[1] for e in edges for p in (e.get("start"), e.get("end")) if p and sign * p[0] > max(half.clear, part.knuckle_r) + .05]
    rows.num(f"{name}: lower end of the leaf", 0, min(ends, default=None), TOL, src)
    rows.num(f"{name}: L, upper end of the leaf", part.L, max(ends, default=None), TOL, src)
    low = part.pin_span[0] if half.pin else half.knuckles[0][0] if half.knuckles[0][0] < 0 else 0
    rows.num(f"{name}: lowest point", low, lo[1], TOL, src, "pin end as drawn" if low else "")
    high = part.L + (0 if half.pin else part.cap)
    rows.num(f"{name}: highest point", high, hi[1], TOL, src, "cap (1.5) above the leaf" if high > part.L else "")


def _knuckles(rows, part, half, faces, edges, src):
    name, axis = half.name, (0, part.axis_h)
    around = [c for c in hole_cylinders(faces) if abs(c["axis"][1]) > .999999 and math.hypot(c["origin"][0], c["origin"][2] - part.axis_h) < TOL]
    radii = [c["radius"] for c in around]
    rows.num(f"{name}: R outside of the knuckle, around the axis at E", part.knuckle_r, nearest(radii, part.knuckle_r), TOL, src)
    rows.num(f"{name}: pin or bore diameter around the same axis", part.pin_d, 2 * nearest(radii, part.pin_d / 2) if radii else None, TOL, src)
    rings = circles(edges, "y", axis)
    capped = part.cap and not half.pin                   # the cap continues the knuckle; an edge left between them does not count
    want = sorted(y + part.cap if capped and y == part.L else y for span in half.knuckles for y in span)
    got = [y for y in at_radius(rings, part.knuckle_r) if not (capped and abs(y - part.L) <= TOL)]
    rows.eq(f"{name}: ends of its knuckles along the axis", len(want), len(got), src, "which half has the lower knuckle")
    for i, y in enumerate(want):
        rows.num(f"{name}: knuckle end {i + 1}", y, got[i] if len(got) == len(want) else nearest(got, y), TOL, src, "position as drawn")
    pins = at_radius(rings, part.pin_d / 2)
    if half.pin:
        end, top = half.knuckles[-1][1], part.pin_span[1]
        rows.num(f"{name}: carries the pin, which leaves its knuckle here", end, nearest(pins, end), TOL, src, "the pin points up")
        rows.num(f"{name}: upper end of the pin", top, nearest(pins, top), TOL, src, "as drawn")
        for d, a, _ in part.below:
            rows.num(f"{name}: part of diameter {d:g} below the knuckle", a, nearest(at_radius(rings, d / 2), a), TOL, src, "appearance, as drawn")
    else:
        for y in (half.knuckles[0][0], half.knuckles[-1][1]):
            rows.num(f"{name}: bore for the pin open at y = {y:g}", y, nearest(pins, y), TOL, src)
        inside = [y for y in pins if y < half.knuckles[0][0] - TOL or y > half.knuckles[-1][1] + TOL]
        rows.eq(f"{name}: no pin standing out of it", 0, len(inside), src)


def _holes(rows, part, half, faces, edges, src):
    name, sign, T = half.name, SIDES[half.side], part.leaf_t
    upright = [c for c in hole_cylinders(faces) if abs(c["axis"][2]) > .999999]
    corners = [(sign * (half.reach - part.corner_r), y) for y in (part.corner_r, part.L - part.corner_r)] if part.corner_r else []
    if corners:
        for text, (x, y) in zip(("lower", "upper"), corners):
            here = [c for c in upright if math.hypot(c["origin"][0] - x, c["origin"][1] - y) < TOL]
            rows.num(f"{name}: {text} corner radius ({part.corner_text})", part.corner_r, here[0]["radius"] if len(here) == 1 else None, TOL, src)
    walls = [c for c in upright if all(math.hypot(c["origin"][0] - x, c["origin"][1] - y) >= TOL for x, y in corners)]
    each = {"plain": 1, "slot": 2, "countersink": 1, "counterbore": 2}[half.holes[0].kind]
    rows.eq(f"{name}: hole walls", each * len(half.holes), len(walls), src, f"two holes, {half.holes[0].kind}")
    for text, hole in zip(("lower", "upper"), half.holes):
        label = f"{name}: {text} {'slot' if hole.kind == 'slot' else 'hole'}"
        if hole.kind == "slot":
            near = sorted((c for c in walls if abs(c["origin"][1] - hole.y) < 2), key=lambda c: c["origin"][0])
            two = len(near) == 2
            a, b = near if two else (None, None)
            rows.num(f"{label}, center across", hole.x, (a["origin"][0] + b["origin"][0]) / 2 if two else None, TOL, src, "J + S from the left edge")
            rows.num(f"{label}, height", hole.y, a["origin"][1] if two else None, TOL, src, "K, or K + P")
            rows.num(f"{label}, width", hole.d, 2 * a["radius"] if two else None, TOL, src, "Z, first number")
            rows.num(f"{label}, overall length across", hole.wide, b["origin"][0] - a["origin"][0] + 2 * a["radius"] if two else None, TOL, src,
                     "Z, second number")
            tops = [p[2] for e in edges for p in (e.get("start"), e.get("end")) if p and two and abs(math.dist(p[:2], a["origin"][:2]) - a["radius"]) < TOL]
            rows.num(f"{label}, T leaf thickness", T, max(tops, default=None), TOL, src)
            continue
        near = min(walls, key=lambda c: (round(math.hypot(c["origin"][0] - hole.x, c["origin"][1] - hole.y), 3), c["radius"]), default=None)
        x, y = near["origin"][:2] if near else (None, None)
        rows.num(f"{label}, across from the hinge axis", hole.x, x, TOL, src, "J and S, or F1 / F2, with its side")
        rows.num(f"{label}, height", hole.y, y, TOL, src, "K or 18.5, plus P or 43 for the upper one")
        rows.num(f"{label}, through diameter", hole.d, 2 * near["radius"] if near else None, TOL, src)
        rings = circles(edges, "z", (x, y)) if near else []
        rows.num(f"{label}, open at the back face", 0, min(at_radius(rings, hole.d / 2), default=None), TOL, src)
        if hole.kind == "plain":
            rows.num(f"{label}, T leaf thickness", T, max(at_radius(rings, hole.d / 2), default=None), TOL, src)
            continue
        wide = max((r for r, _ in rings), default=None)
        level = at_radius(rings, wide) if wide else []
        rows.num(f"{label}, {hole.kind} diameter", hole.wide, 2 * wide if wide else None, TOL, src)
        rows.num(f"{label}, T: it opens at the front face", T, max(level, default=None), TOL, src)
        floor = min(level, default=None) if hole.kind == "counterbore" else max(at_radius(rings, hole.d / 2), default=None)
        depth = max(level) - floor if level and floor is not None else None
        note = {"countersink": "90 degrees as drawn: (countersunk - through) / 2"}.get(hole.kind, "h, or as drawn in the J1 leaf")
        rows.num(f"{label}, {hole.kind} depth", hole.depth, depth, TOL, src, note)


def _pin(rows, part, box, faces, src):
    walls = [c for c in hole_cylinders(faces) if abs(c["axis"][1]) > .999999]
    pin = walls[0] if len(walls) == 1 else None
    rows.num("Pin: diameter", part.pin_d, 2 * pin["radius"] if pin else None, TOL, src, "D or C")
    rows.num("Pin: on the hinge axis, across", 0, pin["origin"][0] if pin else None, TOL, src)
    rows.num("Pin: E above the back face", part.axis_h, pin["origin"][2] if pin else None, TOL, src, "C1 / 2 for SHHPSZ")
    for text, i, want in (("lower", "min", part.pin_span[0]), ("upper", "max", part.pin_span[1])):
        rows.num(f"Pin: {text} end", want, box[i][1] if box else None, TOL, src, "level with the leaves, as drawn")


def evaluate(part, measurement, faces, edges):
    """`faces`, `edges`: body name -> reply list of model.faces and model.edges."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(sorted(part.bodies)), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    boxes = {n: bodies.get(n, {}).get("bbox") for n in part.bodies}
    leaves = [boxes[h.name] for h in part.halves]
    rows.num("W overall width, open flat", part.W, max(b["max"][0] for b in leaves) - min(b["min"][0] for b in leaves) if all(leaves) else None, TOL, src)
    for half in part.halves:
        name = half.name
        _outline(rows, part, half, boxes[name], edges.get(name, []), src)
        _knuckles(rows, part, half, faces.get(name, []), edges.get(name, []), src)
        _holes(rows, part, half, faces.get(name, []), edges.get(name, []), src)
        if part.edge_r:
            x, z = SIDES[half.side] * (half.reach - part.edge_r), part.leaf_t - part.edge_r
            found = [c["radius"] for c in hole_cylinders(faces.get(name, [])) if abs(c["axis"][1]) > .999999
                     and math.hypot(c["origin"][0] - x, c["origin"][2] - z) < TOL]
            rows.num(f"{name}: radius of the front edge along its outer side ({part.edge_text})", part.edge_r, found[0] if len(found) == 1 else None, TOL, src)
        want = volume(part, half)
        rows.num(f"{name}: volume", want, bodies.get(name, {}).get("volume_mm3"), want / 1000, src, "of all printed and drawn dimensions together, mm3")
    if "Pin" in part.bodies:
        _pin(rows, part, boxes["Pin"], faces.get("Pin", []), src)
    for what, why in (("clearance between pin and bore, bushings", "not printed; drawn without a gap"),
                      ("mass and allowable load", "no density is printed; stated as printed, never checked")):
        rows.rows.append((GAP, what, "-", "-", "", src, why))
    return rows


def _reply(result, key):
    return (result[0] if isinstance(result, list) else result).get(key, [])


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}]
    commands += [{"command": f"model.{what}", "params": {"body": n}} for n in part.bodies for what in ("faces", "edges")]
    result = run_measure(design, commands, out, "leaf-hinge")
    faces = {n: _reply(result[1 + 2 * i], "faces") for i, n in enumerate(part.bodies)}
    edges = {n: _reply(result[2 + 2 * i], "edges") for i, n in enumerate(part.bodies)}
    return evaluate(part, result[0], faces, edges)
