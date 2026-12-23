"""Spec check of an inserted cable carrier against the printed 2019 US values, read from data/ (never from the design tables).

The carrier is drawn straight: x = 0 is the fixed-end pivot, x = links x P the moving-end pivot, z = 0 the outer circumference face
and z = B the inner one. The fixed bracket (x < 0) has its plate at the bottom, the moving bracket its plate at the top, each with its
countersinks toward the cavity. Holes and slots are compared as whole sets of circle edges, so a mirrored or exchanged bracket fails.
"""
from dataclasses import replace
from math import dist

from runtime.check import GAP, Rows, run_measure

TOL = .002


def span(part):
    """The first and last x of the solid."""
    reach = part.end_len + part.comb_len * bool(part.teeth)
    return -reach, part.links * part.P + reach


def circles(part):
    """{(x, y, z, radius)} of every horizontal circle or arc of the bracket holes."""
    out = set()
    L, t = part.links * part.P, part.plate
    for fixed in (True, False):
        x = lambda d: -d if fixed else L + d
        back, face = (0, t) if fixed else (part.B, part.B - t)
        into = 1 if fixed else -1
        for hole in part.holes:
            d, y = hole
            out.add((x(d), y, back, part.hole_d / 2))
            if hole in part.sinks:
                out.add((x(d), y, face - into * part.sink_depth, part.hole_d / 2))
                out.add((x(d), y, face, part.sink_d / 2))
            else:
                out.add((x(d), y, face, part.hole_d / 2))
        for d, y in part.slots:
            for end in (-1, 1):
                for z in (back, face):
                    out.add((x(d), y + end * part.slot_straight / 2, z, part.slot_w / 2))
    return out


def flat_circle(edge):
    """(x, y, z, radius) of an edge that is a circle or arc in a plane across Z, else None."""
    points = [edge.get(k) for k in ("start", "mid", "end")]
    if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
        return None
    a, b, c = points
    if max(a[2], b[2], c[2]) - min(a[2], b[2], c[2]) > 1e-6 or dist(a, b) < 1e-6:
        return None
    if dist(a, c) < 1e-6:                                   # a whole circle: mid is opposite the start
        return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, a[2], dist(a, b) / 2
    bx, by, cx, cy = b[0] - a[0], b[1] - a[1], c[0] - a[0], c[1] - a[1]
    d = 2 * (bx * cy - by * cx)
    if abs(d) < 1e-6:                                       # a straight edge
        return None
    ux = (cy * (bx * bx + by * by) - by * (cx * cx + cy * cy)) / d
    uy = (bx * (cx * cx + cy * cy) - cx * (bx * bx + by * by)) / d
    return a[0] + ux, a[1] + uy, a[2], (ux * ux + uy * uy) ** .5


def rounded(values):
    return sorted({tuple(round(v, 2) + 0.0 for v in value) if isinstance(value, tuple) else round(value, 2) + 0.0 for value in values})


def planes(faces, axis, sign):
    """[(coordinate, centroid)] of the flat faces that look to +axis (sign 1) or -axis (sign -1)."""
    return [(f["centroid"][axis], f["centroid"]) for f in faces
            if f.get("plane_normal") and f.get("centroid") and f["plane_normal"][axis] * sign > .999999]


def evaluate(part, measurement, faces, edges=()):
    rows = Rows()
    src = f"{part.source} 2019 US pp.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    low, high = (body.get("bbox", {}).get(k) or [None] * 3 for k in ("min", "max"))
    first, last = span(part)
    length = part.links * part.P
    width = max(part.W, part.G)
    rows.num("fixed end of the solid (l, and the comb)", first, low[0], TOL, src, "x = 0 is the fixed-end pivot")
    rows.num("moving end of the solid (links x P, l, comb)", last, high[0], TOL, src)
    rows.num("overall width (the larger of W and G)", width, None if low[1] is None else high[1] - low[1], TOL, src)
    rows.num("centered on the carrier axis", 0, None if low[1] is None else (high[1] + low[1]) / 2, TOL, "recipe convention")
    rows.num("outer circumference face", 0, low[2], TOL, src)
    rows.num("B: inner circumference face", part.B, high[2], TOL, src)

    B, A = part.B, part.A
    if not part.plate_printed:          # the plate is appearance: take the model's own, so the rows below never compare a chosen thickness
        own = [z for z in rounded(c for c, _ in planes(faces, 2, 1)) if min(abs(z - (B - A) / 2), abs(z - B)) > .01]
        part = replace(part, plate=own[0] if len(own) == 1 else (B - A) / 2)
    t = part.plate
    rows.eq("A, B, plate: levels of the faces that look up", rounded([(B - A) / 2, t, B]), rounded(c for c, _ in planes(faces, 2, 1)), src)
    rows.eq("A, B, plate: levels of the faces that look down", rounded([0, B - t, (B + A) / 2]),
            rounded(c for c, _ in planes(faces, 2, -1)), src)
    if not part.plate_printed:
        rows.rows.append((GAP, "bracket plate thickness", "not printed", "-", "", src, "appearance, approximate; never checked"))

    def sides(looking, inside=None):
        """|y| of the faces across y that look away from the axis (1) or toward it (-1); over the links (inside True), over a bracket
        (False) or both (None)."""
        return rounded(abs(c) for sign in (1, -1) for c, at in planes(faces, 1, sign)
                       if c * sign * looking > 0 and (inside is None or (0 <= at[0] <= length) == inside))

    apart = part.W != part.G                                # equal ones are one face from end to end
    rows.eq("W: link side faces", True, round(part.W / 2, 2) in sides(1, True if apart else None), src)
    rows.eq("G: bracket side faces", True, round(part.G / 2, 2) in sides(1, False if apart else None), src)
    rows.eq("C: cavity side faces", True, round(part.C / 2, 2) in sides(-1), src)
    for x, name in ((first if not part.teeth else -part.end_len, "l: fixed bracket end"),
                    (last if not part.teeth else length + part.end_len, "l: moving bracket end")):
        sign = -1 if x < 0 else 1
        rows.eq(name, True, round(x, 2) in rounded(c for c, _ in planes(faces, 0, sign)), src)
    # The two walls of the slit, whatever its width (not printed). Compared to TOL, not as rounded sets: the middle of a 1.55 wall is
    # x.xx5, which rounds either way.
    walls = [(sign, c[2]) for sign in (1, -1) for _, c in planes(faces, 1, sign) if abs(c[1]) < part.C / 4 and 0 < c[0] < length]
    wall = (B - A) / 2
    level = wall / 2 if part.slit == "outer" else B - wall / 2
    got = max((z for _, z in walls), key=lambda z: abs(z - level)) if {sign for sign, _ in walls} == {1, -1} else None
    rows.num(f"slit in the {part.slit} circumference wall", level, got, TOL, src)
    if part.teeth:
        for sign, x, level, end in ((-1, first, t / 2, "fixed"), (1, last, B - t / 2, "moving")):
            tips = [(c[1], c[2]) for at, c in planes(faces, 0, sign) if abs(at - x) < TOL]
            want = [((i - (part.teeth - 1) / 2) * part.comb_pitch, level) for i in range(part.teeth)]
            rows.eq(f"{end} comb: {part.teeth} teeth at {part.comb_pitch:g} pitch, 17 long, in the plate", rounded(want), rounded(tips), src)

    pivots = [f["cylinder"] for f in faces if f.get("cylinder") and abs(f["cylinder"]["axis"][1]) > .999999]
    rows.eq(f"P: {part.links} links, pivot marks at every pitch", rounded(i * part.P for i in range(part.links + 1)),
            rounded(c["origin"][0] for c in pivots), src)
    got = [c for c in map(flat_circle, edges) if c]
    rows.eq("bracket holes and slots: place, side, diameter, countersink", rounded(circles(part)), rounded(got), src,)
    cones = sum(f.get("surface_type") == "cone" for f in faces)
    rows.eq("countersinks", 2 * len(part.sinks), cones, src)
    rows.rows.append((GAP, "bending radius R", f"{part.radius}", "-", "", src, "the carrier is drawn straight"))
    rows.rows.append((GAP, "link and bracket outlines, slit width, pivot marks, tooth width", "not printed", "-", "", src, "appearance"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}},
                {"command": "model.edges", "params": {"body": part.code}}]
    result = run_measure(design, commands, out, "cable-carrier")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    edges = result[2]["edges"] if isinstance(result[2], dict) else result[2][0]["edges"]
    return evaluate(part, result[0], faces, edges)
