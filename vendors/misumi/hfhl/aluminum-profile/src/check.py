"""Spec check of an inserted aluminum angle, channel, flat bar or rectangular tube against MISUMI 2019 US pp.2884 and 2885, read from data/
(never the design's tables).

The bar lies along +X from x = 0, the end the page measures the holes from. Plane X is the underside (z = 0), plane Y the back of the web (y = 0), plane Z
the top (z = B) and plane Q the far side (y = -A), so the leg of an angle and the flanges of a channel point to -Y. That is the hand of the page: its side
view looks at the open side with the first end on the left. A flat bar stands on edge: its thickness T runs along Y, its width along Z.
Every hole is looked up in its own wall, so a hole in the wrong plane, holes counted from the other end and a mirrored bar fail.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 0.005


def flats(faces):
    """(unit normal, centroid) of every flat face."""
    out = []
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        if n and c and f.get("surface_type", "plane") == "plane":
            size = math.hypot(*n)
            out.append(([v / size for v in n], c))
    return out


def has_face(faces, axis, center):
    """A flat face square to an axis whose centroid is `center`."""
    return any(abs(abs(n[axis]) - 1) < 1e-6 and math.dist(c, center) < TOL for n, c in flats(faces))


def has_plane(faces, axis, value):
    """A flat face in the plane at `value` along an axis; for faces whose centroid the holes move."""
    return any(abs(abs(n[axis]) - 1) < 1e-6 and abs(c[axis] - value) < TOL for n, c in flats(faces))


def bounds(rows, measurement, part, source):
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, source)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    ends = box.get("min") or [None] * 3, box.get("max") or [None] * 3
    a, b = ("T, far side at y", "A, top at z") if part.design == "flat" else ("A, far side at y", "B, top at z")
    for name, end, axis, value in (("first end at x", 0, 0, 0), ("L, other end at x", 1, 0, part.length), (a, 0, 1, -part.side_a),
                                   ("back at y", 1, 1, 0), ("underside at z", 0, 2, 0), (b, 1, 2, part.side_b)):
        rows.num(name, value, ends[end][axis], TOL, source)


def inner_planes(part):
    """{name: (axis, value)} of the flat inner sides of the walls."""
    a, b, t = part.side_a, part.side_b, part.wall_t
    leg, web, top, far = ("T, inside of the leg at z", (2, t)), ("T, inside of the web at y", (1, -t)), ("T, inside of the upper wall at z", (2, b - t)), \
        ("T, inside of the far wall at y", (1, t - a))
    return dict({"angle": (leg, web), "channel": (leg, web, top), "flat": (), "tube": (leg, web, top, far)}[part.design])


def tips(part):
    """{name: (axis, centroid)} of the narrow end faces of the legs."""
    a, b, t, x = part.side_a, part.side_b, part.wall_t, part.length / 2
    low, up = ("end of the lower leg", (1, (x, -a, t / 2))), ("end of the upright", (2, (x, -t / 2, b)))
    high, foot = ("end of the upper leg", (1, (x, -a, b - t / 2))), ("lower edge", (2, (x, -t / 2, 0)))
    return dict({"angle": (low, up), "channel": (low, high), "flat": (up, foot), "tube": ()}[part.design])


def corners(part):
    """Centers (y, z) of the printed corner rounds."""
    a, b, t, r = part.side_a, part.side_b, part.wall_t, part.corner_r
    box = lambda y0, y1, z0, z1: [(y0 + r, z0 + r), (y1 - r, z0 + r), (y0 + r, z1 - r), (y1 - r, z1 - r)]
    if part.design == "angle":
        return [(-r, r), (-r, b - r), (r - t, b - r), (-t - r, t + r), (r - a, t - r), (r - a, r)]
    if part.design == "channel":
        return [*box(-a, 0, 0, b), (r - a, t - r), (r - a, b - t + r), (-t - r, t + r), (-t - r, b - t - r)]
    return box(-a, 0, 0, b) + (box(t - a, -t, t, b - t) if part.design == "tube" else [])


def section(rows, faces, part, source):
    for name, (axis, value) in inner_planes(part).items():
        rows.true(name, has_plane(faces, axis, value), source, f"{'xyz'[axis]} = {value:g}")
    for name, (axis, center) in tips(part).items():
        rows.true(name, has_face(faces, axis, center), source)
    want = corners(part)
    have = [h["origin"][1:] for h in hole_cylinders(faces) if abs(h["axis"][0]) > .999999 and abs(h["radius"] - part.corner_r) < TOL]
    rows.eq(f"{len(want)}-R{part.corner_r:g}: count", len(want), len(have), source)
    for y, z in want:
        rows.true(f"corner round at ({y:g}, {z:g})", any(math.dist(p, (y, z)) < TOL for p in have), source)


def wall_of(part, plane):
    """(axis of the holes, place across the bar, low and high side of the wall along the axis)."""
    a, b, t = part.side_a, part.side_b, part.wall_t
    return {"X": (2, -a / 2, 0, t), "Z": (2, -a / 2, b - t, b), "Y": (1, b / 2, -t, 0), "Q": (1, b / 2, -a, t - a)}[plane]


def in_wall(faces, axis, low, high):
    """The round faces along an axis that lie inside one wall."""
    return [f for f in faces if f.get("cylinder") and f.get("centroid") and abs(f["cylinder"]["axis"][axis]) > .999999 and low < f["centroid"][axis] < high]


def holes(rows, faces, part, source):
    for plane in part.planes:
        axis, across, low, high = wall_of(part, plane)
        want = [(name, place) for p, name, place in part.holes if p == plane]
        found = hole_cylinders(in_wall(faces, axis, low, high))
        rows.eq(f"plane {plane}, holes: count", len(want), len(found), source)
        for name, place in want:
            near = min(found, key=lambda h: abs(h["origin"][0] - place), default=None)
            side = near["origin"][3 - axis] if near else None
            rows.num(f"{plane}{name} from the first end", place, near["origin"][0] if near else None, TOL, source)
            rows.num(f"{plane}{name} in the middle of the side", across, side, TOL, source)
            rows.num(f"{plane}{name} diameter d for N{part.screw}", part.hole_d, 2 * near["radius"] if near else None, TOL, source)
        floors = [c for n, c in flats(faces) if abs(abs(n[axis]) - 1) < 1e-6 and low + TOL < c[axis] < high - TOL
                  and any(math.hypot(c[0] - place, c[3 - axis] - across) < 1 for _, place in want)]
        rows.eq(f"plane {plane}, holes go through the wall: floors found", 0, len(floors), source)
    across = [h for h in hole_cylinders(faces) if abs(h["axis"][0]) < 1e-6]
    lines = {(p if p in "XY" else {"Z": "X", "Q": "Y"}[p], place) for p, _, place in part.holes}      # two walls may share one hole axis
    rows.eq("holes on their axes, whole bar: count", len(lines), len(across), source)


def evaluate(part, measurement, faces):
    rows = Rows()
    source = f"{part.source} 2019 US p.{part.page}"
    bounds(rows, measurement, part, source)
    section(rows, faces, part, source)
    holes(rows, faces, part, source)
    rows.rows.append((GAP, "mass", "per meter", "-", "", source, "printed for the bar without holes, and the page gives no density; never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}}], out, "aluminum-profile")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
