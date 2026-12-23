"""Spec check of an inserted round support unit against MISUMI 2019 US pp.802, 808-809, read from data/ (never the design's tables).

The axis is X: x = 0 is the end of the pilot D, the flange's mounting face is at x = F and the counterbores are in the face at x = L. The
nut of the fixed side is toward +X. Every letter is measured on the feature its extension lines end at.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 2e-3


def near(a, b, tol=TOL):
    return a is not None and abs(a - b) <= tol


def points(edge):
    found = [edge.get(k) for k in ("start", "mid", "end")]
    return found if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in found) else []


def levels(edges, y, z, radius):
    """x of the circular edges of this radius about the line along X through (y, z)."""
    found = set()
    for edge in edges:
        p = points(edge)
        if p and max(math.dist(p[0], q) for q in p) > TOL and all(near(q[0], p[0][0]) for q in p) \
                and all(near(math.hypot(q[1] - y, q[2] - z), radius) for q in p):
            found.add(round(p[0][0], 3))
    return sorted(found)


def level(*values):
    return [round(v, 3) for v in sorted(values)]


def bodies_of(part):
    """The bodies the code is made of."""
    fixed = ["Bearing", "Collar", "Cover", "Housing", "Nut", "Seal"] if part.fixed else []
    return sorted(fixed + (["Support bearing", "Support housing"] if part.support else []))


def along_x(faces, y=0, z=0):
    """Diameters of the cylinders about the line along X through (y, z)."""
    return sorted({round(2 * c["radius"], 3) for c in hole_cylinders(faces)
                   if abs(c["axis"][0]) > .999999 and near(c["origin"][1], y) and near(c["origin"][2], z)})


def holes(rows, edges, unit, y0, label, src):
    """The four holes on the diagonals: d1 from the mounting face, d2 counterbore ell deep from the far face."""
    q = unit.PCD / 2 / math.sqrt(2)
    for y, z in ((q, q), (-q, q), (q, -q), (-q, -q)):
        name = f"{label}hole at y {'+' if y > 0 else '-'}, z {'+' if z > 0 else '-'}"
        through = levels(edges, y0 + y, z, unit.d1 / 2)
        rows.true(f"{name}: d1 on the P.C.D. diagonal, from the mounting face to the counterbore",
                  bool(through) and [through[0], through[-1]] == level(unit.F, unit.L - unit.ell), src)
        rows.true(f"{name}: d2 counterbore ell deep in the face at L",
                  levels(edges, y0 + y, z, unit.d2 / 2) == level(unit.L - unit.ell, unit.L), src)


def outline(rows, bodies, faces, edges, names, unit, y0, label, src):
    """Pilot D and F, flange H, B and A of one unit; `names` are the bodies that make its housing."""
    def box(name, end, axis):
        return ((bodies.get(name, {}).get("bbox") or {}).get(end) or [None] * 3)[axis]

    every = [e for n in names for e in edges.get(n, [])]
    low = box(names[0], "min", 0)
    high = [box(n, "max", 0) for n in names]
    rows.num(f"{label}pilot end at x = 0", 0, low, TOL, src)
    rows.num(f"{label}L, pilot end to the far face of the flange", unit.L, None if None in high or low is None else max(high) - low, TOL, src)
    rows.true(f"{label}D pilot from x = 0 to F", levels(every, y0, 0, unit.D / 2) == level(0, unit.F), src)
    ring = levels(every, y0, 0, unit.A / 2)
    rows.num(f"{label}F, mounting face of the flange", unit.F, ring[0] if ring else None, TOL, src)
    rows.num(f"{label}H flange", unit.H, ring[-1] - ring[0] if ring else None, TOL, src)
    for axis, way in ((1, "width"), (2, "height")):
        ends = box(names[0], "min", axis), box(names[0], "max", axis)
        rows.num(f"{label}B {way}", unit.B, None if None in ends else ends[1] - ends[0], TOL, src)
        rows.num(f"{label}B/2 about the axis, {way}", (y0 if axis == 1 else 0) - unit.B / 2, ends[0], TOL, src)
    rows.true(f"{label}A corners", any(near(c["radius"], unit.A / 2) for n in names for c in hole_cylinders(faces.get(n, []))), src)
    holes(rows, every, unit, y0, label, src)


def evaluate(part, measurement, faces, edges, threads):
    """faces and edges: {body: model.faces / model.edges of it}; threads: model.threads."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(bodies_of(part)), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)

    def box(name, end, axis):
        return ((bodies.get(name, {}).get("bbox") or {}).get(end) or [None] * 3)[axis]

    def extent(name, axis):
        return None if box(name, "max", axis) is None else box(name, "max", axis) - box(name, "min", axis)

    def first(found):
        return found[0] if found else None

    unit = part.fixed
    if unit:
        outline(rows, bodies, faces, edges, ("Housing", "Cover"), unit, 0, "", src)
        rows.num("T1, pilot end to the bearing face", unit.T1, box("Bearing", "min", 0), TOL, src)
        for name in ("Bearing", "Collar"):
            rows.num(f"d bore of the {name.lower()}", unit.d, first(along_x(faces.get(name, []))), TOL, src)
        rows.num("oil seal shaft diameter", unit.seal, first(along_x(faces.get("Seal", []))), TOL, src)
        rows.num("oil seal at the pilot end", 0, box("Seal", "min", 0), TOL, src)
        end, start = box("Nut", "max", 0), box("Bearing", "min", 0)
        rows.num("E, bearing face to the nut end", unit.E, None if None in (end, start) else end - start, TOL, src)
        rows.num("L1, far face of the flange to the nut end", unit.L1, None if end is None else end - unit.L, TOL, src)
        for axis, way in ((1, "y"), (2, "z")):
            rows.num(f"T nut across the flats, {way}", unit.T, extent("Nut", axis), TOL, src)
        nut = [t for t in threads if near(t["axis_point"][1], 0) and near(t["axis_point"][2], 0) and abs(t["axis"][0]) > .999999]
        rows.eq("nut thread", unit.M, ", ".join(t.get("designation", "") for t in nut), src)
    rows.eq("threads in the part", 1 if unit else 0, len(threads), src)

    unit = part.support
    if unit:
        label = "support unit: " if part.fixed else ""
        y0 = 0
        if part.fixed:
            ends = box("Support housing", "min", 1), box("Support housing", "max", 1)
            y0 = 0 if None in ends else (ends[0] + ends[1]) / 2
            rows.true("support unit: beside the fixed unit, clear of it", y0 - unit.B / 2 > part.fixed.B / 2, src, "place not printed")
        outline(rows, bodies, faces, edges, ("Support housing",), unit, y0, label, src)
        found = levels(edges.get("Support housing", []), y0, 0, unit.V / 2)
        rows.true(f"{label}V bore through the whole length", bool(found) and [found[0], found[-1]] == level(0, unit.L), src)
        rows.eq(f"{label}groove walls in the V bore", 2 if unit.C else 0, max(0, len(found) - 2), src, "a ring groove only where C is listed")
        if unit.C:
            walls = found[1:-1]      # where the groove opens in the bore; its own width and depth are not printed
            rows.num(f"{label}C, face at L to the deeper wall of the ring groove", unit.C, unit.L - walls[0] if walls else None, TOL, src)
        found = along_x(faces.get("Support bearing", []), y0, 0)
        rows.num(f"{label}d bore of the bearing", unit.d, found[0] if found else None, TOL, src)
        rows.num(f"{label}V, outer diameter of the bearing", unit.V, found[-1] if found else None, TOL, src)

    if part.fixed:
        rows.rows.append((GAP, f"nut bore, the tap drill of {part.fixed.M}", "not printed", "-", "", src, "appearance, approximate; never checked"))
    if part.support and part.support.C:
        rows.rows.append((GAP, "width and depth of the ring groove", "not printed", "-", "", src, "appearance, approximate; never checked"))
    for name, spec, why in (("bearing width, seal, cover, collar and nut sizes", "not printed", "appearance, approximate"),
                            ("tolerances and finishes", "g6, H7", "nominal values only"),
                            ("material and surface", f"{part.material}; {part.surface}", "stated as printed")):
        rows.rows.append((GAP, name, spec, "-", "", src, why + "; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    names = bodies_of(part)
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}]
    commands += [{"command": c, "params": {"body": n}} for n in names for c in ("model.faces", "model.edges")]
    result = run_measure(design, commands, out, "support-unit")
    faces = {n: _reply(result[2 + 2 * i], "faces") for i, n in enumerate(names)}
    edges = {n: _reply(result[3 + 2 * i], "edges") for i, n in enumerate(names)}
    return evaluate(part, result[0], faces, edges, _reply(result[1], "threads"))
