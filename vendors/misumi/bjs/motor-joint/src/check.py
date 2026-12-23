"""Spec check of an inserted motor joint unit against MISUMI 2019 US p.811, read from data/ (never the design's tables).

The screw axis is X: x = 0 is the frame face that carries the support unit, x = B1 the motor face; y = 0 is the middle plane, z = 0
the axis and z = -E the underside of the frame. Every letter is measured on the feature its extension lines end at.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING

TOL = 2e-3
FRAME, UNIT = "Bracket", "Support unit"


def near(a, b, tol=TOL):
    return a is not None and abs(a - b) <= tol


def points(edge):
    found = [edge.get(k) for k in ("start", "mid", "end")]
    return [p for p in found if isinstance(p, (list, tuple)) and len(p) == 3]


def levels(edges, axis, at, radius):
    """Positions along `axis` of the circular edges of this radius about the line through `at` (the two other coordinates)."""
    others = [i for i in range(3) if i != axis]
    found = set()
    for edge in edges:
        p = points(edge)
        if len(p) == 3 and max(math.dist(p[0], q) for q in p) > TOL and all(near(q[axis], p[0][axis]) for q in p) \
                and all(near(math.hypot(q[others[0]] - at[0], q[others[1]] - at[1]), radius) for q in p):
            found.add(round(p[0][axis], 3))
    return sorted(found)


def level(*values):
    return [round(v, 3) for v in sorted(values)]


def diameters(faces, y=0, z=0):
    """Diameters of the cylinders about the line along X through (y, z)."""
    return sorted({round(2 * c["radius"], 3) for c in hole_cylinders(faces)
                   if abs(c["axis"][0]) > .999999 and near(c["origin"][1], y) and near(c["origin"][2], z)})


def planes(faces, axis, way, value):
    """Centroids of the flat faces at `value` on `axis` whose outward normal points `way` (+1 or -1)."""
    return [f["centroid"] for f in faces if f.get("plane_normal") and f.get("centroid")
            and f["plane_normal"][axis] * way > .999999 and near(f["centroid"][axis], value)]


def straight(edges, along, at):
    """Is there a straight edge parallel to `along` with the two other coordinates `at`?"""
    others = [i for i in range(3) if i != along]
    for edge in edges:
        p = points(edge)
        if len(p) >= 2 and all(near(q[others[0]], at[0]) and near(q[others[1]], at[1]) for q in p) \
                and abs(p[0][along] - p[-1][along]) > TOL:
            return True
    return False


def frame(rows, part, box, faces, edges, src):
    base, top = -part.E, part.H1 - part.E
    for name, end, axis, want in (("screw-side face at x = 0", "min", 0, 0), ("B1, motor face", "max", 0, part.B1),
                                  ("F side at -y", "min", 1, -part.F / 2), ("F side at +y", "max", 1, part.F / 2),
                                  ("E, underside below the axis", "min", 2, base), ("H1, top of the end walls", "max", 2, top)):
        rows.num(name, want, ((box or {}).get(end) or [None] * 3)[axis], TOL, src)
    deck = base + part.H2
    tops = planes(faces, 2, 1, deck)
    rows.true("H2, top of the base rail at -y", any(c[1] < -part.K / 2 for c in tops), src)
    rows.true("H2, top of the base rail at +y", any(c[1] > part.K / 2 for c in tops), src)
    c1, c2, r = DRAWING["C1"], DRAWING["C2"], DRAWING["R"]
    for side, way in ((-1, "-y"), (1, "+y")):
        for x, end in ((0, "screw"), (part.B1, "motor")):
            inward = x + c1 if x == 0 else x - c1
            rows.true(f"C1 at the {end} end, {way}", straight(edges, 2, (inward, side * part.F / 2))
                      and straight(edges, 2, (x, side * (part.F / 2 - c1))), src)
        rows.true(f"W1 and C2 on the top edge at {way}", straight(edges, 0, (side * (part.W1 / 2 - c2), top))
                  and straight(edges, 0, (side * part.W1 / 2, top - c2)), src)
        rows.true(f"K, window wall at {way}", bool(planes(faces, 1, -side, side * part.K / 2)), src)
    rows.true("J, window from the screw wall (N thick)", bool(planes(faces, 0, 1, part.N)), src)
    rows.true("J, window to the motor wall", bool(planes(faces, 0, -1, part.N + part.J)), src)
    for x, end in ((part.N + r, "screw"), (part.N + part.J - r, "motor")):
        for side, way in ((-1, "-y"), (1, "+y")):
            y = side * (part.K / 2 - r)
            rows.true(f"R5 window corner, {end} end, {way}",
                      any(near(c["radius"], r) and abs(c["axis"][2]) > .999999 and near(c["origin"][0], x) and near(c["origin"][1], y)
                          for c in hole_cylinders(faces)), src)
    for x, end in ((part.L, "screw"), (part.B1 - part.L, "motor")):
        for side, way in ((-1, "-y"), (1, "+y")):
            rows.true(f"d1 hole at L from the {end} end, T2 {way}",
                      levels(edges, 2, (x, side * part.T2 / 2), part.d1 / 2) == level(base, deck), src, "no counterbore")


def spacing(rows, part, edges, src):
    base, deck = -part.E, part.H2 - part.E
    for side, way in ((-1, "-y"), (1, "+y")):
        rows.true(f"T1 from the screw-end d1 hole, T2 {way}",
                  levels(edges, 2, (part.L + part.T1, side * part.T2 / 2), part.d1 / 2) == level(base, deck), src)


def bores(rows, part, faces, edges, src):
    c = DRAWING["C05"]
    rows.true("D2 bore through the screw-side wall", levels(edges, 0, (0, 0), part.D2 / 2) == level(0, part.N), src, "G6 nominal")
    start = part.B1 - part.N + (DRAWING["cbore_depth"] if part.counterbore else c)
    rows.true("D1 pilot bore in the motor wall", levels(edges, 0, (0, 0), part.D1 / 2) == level(start, part.B1 - c), src,
              "G7 nominal")
    mouths = [part.B1] if part.counterbore else [part.B1 - part.N, part.B1]
    rows.true("C 0.5 on the D1 bore", levels(edges, 0, (0, 0), part.D1 / 2 + c) == level(*mouths), src)
    found = levels(edges, 0, (0, 0), DRAWING["cbore"] / 2)
    want = level(part.B1 - part.N, part.B1 - part.N + DRAWING["cbore_depth"]) if part.counterbore else []
    rows.true("56 x 16 counterbore from the screw side (No. 20A only)", found == want, src)


def corner_dip(part, z, radius):
    """How far short of the motor wall's face a tap hole of this radius opens. Under the deck the base's window ends in the
    printed 4-R5 corners; a hole whose outer side reaches past where a corner starts has its mouth on that round."""
    r = DRAWING["R"]
    reach = part.PCD / 2 / math.sqrt(2) + radius - (part.K / 2 - r)
    if z >= part.H2 - part.E or reach <= 0:
        return 0
    return r - math.sqrt(r ** 2 - reach ** 2)


def screws(rows, part, threads, src):
    q = part.PCD / 2 / math.sqrt(2)
    start = part.B1 - part.depth
    for y, z in ((q, q), (-q, q), (q, -q), (-q, -q)):
        name = f"{part.M2} at y {'+' if y > 0 else '-'}, z {'+' if z > 0 else '-'}"
        found = [t for t in threads if near(t["axis_point"][1], y) and near(t["axis_point"][2], z) and abs(t["axis"][0]) > .999999]
        ends = sorted(found[0]["axis_point"][0] + found[0]["axis"][0] * found[0][k] for k in ("start", "end")) if len(found) == 1 else []
        dip = corner_dip(part, z, found[0].get("radius", 0)) if part.through and len(found) == 1 else 0
        rows.eq(f"{name}: thread on the P.C.D. diagonal", part.M2, found[0].get("designation") if len(found) == 1 else None, src)
        rows.true(f"{name}: {'through the motor wall' if part.through else f'{part.depth:g} deep from the motor face'}",
                  len(ends) == 2 and near(ends[0], start - dip, .01) and near(ends[1], part.B1, .01), src)
    rows.eq("threads in the part", 4, len(threads), src)


def support(rows, part, box, faces, edges, src):
    half = part.W2 / 2
    for name, end, axis, want in (("B2, outer face of the support unit", "min", 0, -part.B2), ("W2 at -y", "min", 1, -half), ("W2 at +y", "max", 1, half),
                                  ("W2 at -z", "min", 2, -half), ("W2 at +z", "max", 2, half)):
        rows.num(name, want, ((box or {}).get(end) or [None] * 3)[axis], TOL, src)
    # The spigot's length is not printed: its end is found on the body, never compared.
    tip = ((box or {}).get("max") or [None])[0]
    spigot = levels(edges, 0, (0, 0), part.D2 / 2)
    rows.true("D2 spigot in the screw-side wall", tip is not None and tip > 0 and round(tip, 3) in spigot, src)
    rows.rows.append((GAP, "length of the D2 spigot", "not printed", "-", "", src, "appearance, approximate; never checked"))
    bearing = level(-part.B2 + part.X1, -part.B2 + part.X1 + part.X2)
    rows.true("d bearing bore from X1, X2 long", levels(edges, 0, (0, 0), part.d / 2) == bearing, src)
    rows.true("D3 bores on both sides of the bearing",
              tip is not None and levels(edges, 0, (0, 0), part.D3 / 2) == level(-part.B2, *bearing, tip), src)


def evaluate(part, measurement, faces, edges, threads):
    """faces and edges: {body: model.faces / model.edges of it}; threads: model.threads."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(sorted((FRAME, UNIT))),
            ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    frame(rows, part, bodies.get(FRAME, {}).get("bbox"), faces.get(FRAME, []), edges.get(FRAME, []), src)
    spacing(rows, part, edges.get(FRAME, []), src)
    bores(rows, part, faces.get(FRAME, []), edges.get(FRAME, []), src)
    screws(rows, part, threads, src)
    support(rows, part, bodies.get(UNIT, {}).get("bbox"), faces.get(UNIT, []), edges.get(UNIT, []), src)
    for name, spec, why in (("support unit corners, bearings, seals and screws", "not printed", "appearance, approximate"),
                            ("frame screw holes for the support unit; No. 20A wrench relief", "no size printed", "left out"),
                            ("collar and bearing nut", "supplied loose", "not modeled"),
                            ("material and surface", f"{part.material}; {part.surface}, {part.unit_surface}", "stated as printed")):
        rows.rows.append((GAP, name, spec, "-", "", src, why + "; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    names = [FRAME, UNIT]
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}]
    commands += [{"command": c, "params": {"body": n}} for n in names for c in ("model.faces", "model.edges")]
    result = run_measure(design, commands, out, "motor-joint")
    faces = {n: _reply(result[2 + 2 * i], "faces") for i, n in enumerate(names)}
    edges = {n: _reply(result[3 + 2 * i], "edges") for i, n in enumerate(names)}
    return evaluate(part, result[0], faces, edges, _reply(result[1], "threads"))
