"""Spec check of an inserted bearing with housing against the 2019 US catalog values, read from data/ on their own (never the design's tables).

The shaft axis lies along X at y = 0, z = h; the mounting face (datum A) is z = 0. One-bearing parts: x = 0 is the face with the dh bore,
x = T the face with the retaining ring; the foot of the L-shape reaches from x = 0 to x = T - W. Two-bearing parts: the end faces are
x = 0 and x = T. Printed and checked: h, H, L, T, D, dh, the seat position, B, d, and per type M, its depth M x 1.5, L1, G or T/2,
W, W1, S, d1 and the KKC chamfer. The retaining ring, its groove and the place of loose parts (NA) are appearance and never checked.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .005


def body_names(part):
    return ("Housing", "Bearing 1", "Bearing 2") if part.double else ("Housing", "Bearing", "Retaining ring")


def planes(faces, normal):
    """Centroids of the planar faces with this outward or inward normal."""
    out = []
    for f in faces:
        n = f.get("plane_normal")
        if n and f.get("centroid") and abs(abs(sum(a * b for a, b in zip(n, normal))) - 1) < 1e-4:
            out.append(f["centroid"])
    return out


def shaft_cylinders(faces):
    return [c for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999]


def _extent(box, axis):
    return box["max"][axis] - box["min"][axis] if box else None


def _housing(rows, part, box, faces, src):
    lo = box["min"] if box else [None] * 3
    rows.num("H overall height (h + printed number)", part.H, _extent(box, 2), TOL, src, f"h {part.h} + {part.top:g}")
    rows.num("L housing width", part.L, _extent(box, 1), TOL, src)
    rows.num("mounting face A at z = 0", 0, lo[2], TOL, src)
    rows.num("L centered on the shaft", -part.L / 2, lo[1], TOL, src)
    rows.num("W overall depth" if part.W else "T housing thickness", part.W or part.T, _extent(box, 0), TOL, src)
    rows.num("retaining ring face at x = T" if not part.double else "end face at x = T", part.T, box["max"][0] if box else None, TOL, src)
    round_ = shaft_cylinders(faces)
    for name, value in (("D bearing seat", part.D), ("dh bore", part.dh)):
        found = [c for c in round_ if abs(2 * c["radius"] - value) <= TOL]
        rows.eq(f"{name}: one cylinder of diameter {value:g}", 1, len(found), src)
        rows.num(f"{name}: h above the mounting face", part.h, found[0]["origin"][2] if found else None, TOL, src)
        rows.num(f"{name}: on the center of L", 0, found[0]["origin"][1] if found else None, TOL, src)
    xs = [c[0] for c in planes(faces, (1, 0, 0)) if abs(c[1]) < .05 and abs(c[2] - part.h) < .05]     # rings around the shaft axis
    steps = (("B seat depth from the left end face", part.B), ("B seat depth from the right end face", part.T - part.B)) if part.double \
        else (("2 shoulder: seat face", part.shoulder), ("B from the seat face to the ring groove", part.shoulder + part.B))
    for name, x in steps:
        near = min(xs, key=lambda v: abs(v - x), default=None)
        rows.num(name, x, near, TOL, src, "position along the shaft of the ring-shaped face")
    slopes = [c for sign in (1, -1) for c in planes(faces, (0, sign * math.sqrt(.5), math.sqrt(.5)))]
    rows.eq("45 degree top corner faces", 2 if part.alteration == "KKC" else 0, len(slopes), src, "alteration KKC")
    if part.alteration == "KKC":
        for i, c in enumerate(slopes, 1):
            rows.num(f"KKC chamfer {i}", part.kkc, part.L / 2 + part.H - abs(c[1]) - c[2], TOL, src, "leg of the 45 degree chamfer")


def _mounting(rows, part, faces, src):
    holes = [c for c in hole_cylinders(faces) if abs(c["axis"][2]) > .999]
    if part.W:
        xs, diameter, name = [part.T - part.W1], part.d1, "d1 mounting hole"
        rows.true("S foot thickness", any(abs(c[2] - part.S) <= TOL and c[0] < 0 for c in planes(faces, (0, 0, 1))), src, f"printed {part.S:g}")
        rows.true("T upright: front face at x = 0", any(abs(c[0]) <= TOL for c in planes(faces, (1, 0, 0))), src, f"printed T {part.T:g}, W {part.W:g}")
    else:
        xs, diameter, name = [part.G, part.T - part.G] if part.double else [part.T / 2], part.M, f"M{part.M:g} tapped hole"
    want = sorted((x, y) for x in xs for y in (-part.L1 / 2, part.L1 / 2))
    rows.eq("mounting holes", len(want), len(holes), src)
    got = sorted((c["origin"][0], c["origin"][1], 2 * c["radius"]) for c in holes)
    across = "W1 from the back face" if part.W else "G from the end face" if part.double else "T/2"
    for i, (x, y) in enumerate(want):
        near = min(got, key=lambda c: math.hypot(c[0] - x, c[1] - y), default=(None,) * 3)
        rows.num(f"hole {i + 1}: {across}", x, near[0], TOL, src, "position along the shaft")
        rows.num(f"hole {i + 1}: L1/2 from the center", y, near[1], TOL, src)
        rows.num(f"hole {i + 1}: {name}", diameter, near[2], TOL, src, "" if part.W else "nominal thread diameter, no helix")
        ends = [c for c in planes(faces, (0, 0, 1)) if math.hypot(c[0] - x, c[1] - y) < .05]
        if part.W:
            rows.eq(f"hole {i + 1}: through hole, flat ends inside the foot", 0, len(ends), src)
        if part.tap_depth:
            rows.num(f"hole {i + 1}: M x 1.5 threaded depth", part.tap_depth, ends[0][2] if ends else None, TOL, src)


def _bearing(rows, part, name, box, faces, start, src):
    rows.num(f"{name}: B", part.B, _extent(box, 0), TOL, src)
    rows.num(f"{name}: D", part.D, _extent(box, 1), TOL, src)
    bores = [c for c in shaft_cylinders(faces) if abs(2 * c["radius"] - part.d) <= TOL]
    rows.eq(f"{name}: bore d {part.d:g}", 1, len(bores), src)
    rows.num(f"{name}: shaft height h", part.h, bores[0]["origin"][2] if bores else None, TOL, src)
    at = box["min"][0] if box else None
    if part.alteration == "NA":
        rows.true(f"{name}: not in the housing (NA)", at is not None and (at >= part.T or at + part.B <= 0), src, "where it lies is appearance")
    else:
        rows.num(f"{name}: place in its seat", start, at, TOL, src)


def evaluate(part, measurement, faces):
    """`faces`: body name -> model.faces reply list."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    names = body_names(part)
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(sorted(names)), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    boxes = {n: bodies.get(n, {}).get("bbox") for n in names}
    _housing(rows, part, boxes["Housing"], faces["Housing"], src)
    _mounting(rows, part, faces["Housing"], src)
    if part.double:
        _bearing(rows, part, "Bearing 1", boxes["Bearing 1"], faces["Bearing 1"], 0, src)
        _bearing(rows, part, "Bearing 2", boxes["Bearing 2"], faces["Bearing 2"], part.T - part.B, src)
    else:
        _bearing(rows, part, "Bearing", boxes["Bearing"], faces["Bearing"], part.shoulder, src)
        rows.rows.append((GAP, "retaining ring and depth and width of its groove", "not printed", "-", "", src, "appearance, approximate; never checked"))
    rows.rows.append((GAP, "balls, cage, shields, seals and edge radii of the bearing", "not printed", "-", "", src, "appearance, approximate; never checked"))
    return rows


def check(part, design, out):
    names = body_names(part)
    commands = [{"command": "inspect.measure", "params": {}}] + [{"command": "model.faces", "params": {"body": n}} for n in names]
    result = run_measure(design, commands, out, "bearing-housing")
    faces = {n: (r["faces"] if isinstance(r, dict) else r[0]["faces"]) for n, r in zip(names, result[1:])}
    return evaluate(part, result[0], faces)
