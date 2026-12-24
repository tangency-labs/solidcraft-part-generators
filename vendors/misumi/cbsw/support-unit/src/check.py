"""Spec check of an inserted square support unit against MISUMI 2019 US pp.804-805, read from data/ (never the design's tables).

The shaft is the X axis: x = 0 is the screw-side housing face of the fixed unit (of the support unit when it is alone) and the nut is toward +X.
The mounting face is at z = -h. In a SET the support unit stands on the screw side, at negative x, on the same axis. Every letter is measured
on the feature its extension lines end at. Values scaled from the drawing, chosen or never printed are GAP rows, never PASS.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import SET_GAP

TOL = 2e-3


def near(a, b, tol=TOL):
    return a is not None and b is not None and abs(a - b) <= tol


def points(edge):
    found = [edge.get(k) for k in ("start", "mid", "end")]
    return found if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in found) else []


def circles(edges, axis, center, radius):
    """Positions along `axis` of the circular edges of this radius about the line through `center` (the other two coordinates, in order).

    Only edges whose whole curve lies in one plane across the axis count, so the seam of a bore and the curve where two bores meet do not."""
    across = [i for i in range(3) if i != axis]
    found = set()
    for edge in edges:
        p = points(edge)
        if p and max(math.dist(p[0], q) for q in p) > TOL and all(near(q[axis], p[0][axis]) for q in p) \
                and all(near(math.hypot(q[across[0]] - center[0], q[across[1]] - center[1]), radius) for q in p):
            found.add(round(p[0][axis], 3) + 0.0)
    return sorted(found)


def level(*values):
    return [round(v, 3) + 0.0 for v in sorted(values)]


def minus(a, b):
    return None if a is None or b is None else a - b


def first(found):
    return found[0] if found else None


def bodies_of(part):
    """The bodies the code is made of."""
    fixed = ["Bearing", "Cover", "Housing", "Nut", "Seal"] if part.fixed else []
    return sorted(fixed + (["Support bearing", "Support housing"] if part.support else []))


def along_x(faces):
    """Diameters of the cylinders about the X axis."""
    return sorted({round(2 * c["radius"], 3) for c in hole_cylinders(faces)
                   if abs(c["axis"][0]) > .999999 and near(c["origin"][1], 0) and near(c["origin"][2], 0)})


def housing(rows, box, faces, edges, unit, x0, label, src):
    """Outline and mounting holes of one housing; x0 is its low end along X."""
    bottom, top, ears = -unit.h, unit.H - unit.h, unit.H1 - unit.h
    rows.num(f"{label}L housing along the shaft", unit.L, minus(box("max", 0), box("min", 0)), TOL, src)
    rows.num(f"{label}B width of the wide part", unit.B, minus(box("max", 1), box("min", 1)), TOL, src)
    rows.num(f"{label}B/2, side face to the bore axis", -unit.B / 2, box("min", 1), TOL, src)
    rows.num(f"{label}h, mounting face to the bore axis", bottom, box("min", 2), TOL, src)
    rows.num(f"{label}H, mounting face to the top", unit.H, minus(box("max", 2), box("min", 2)), TOL, src)
    corners = [p for e in edges for p in (e.get("start"), e.get("end")) if p]
    upper = [p[1] for p in corners if near(p[2], top)]
    for side, sign, pick in (("-Y", -1, min), ("+Y", 1, max)):
        rows.num(f"{label}B1 raised middle, {side} side face", sign * unit.B1 / 2, pick(upper) if upper else None, TOL, src)
        at = [p[2] for p in corners if near(p[1], sign * unit.B / 2)]
        rows.num(f"{label}H1, mounting face to the top of the wide part, {side} side", unit.H1, max(at) - bottom if at else None, TOL, src)

    upright = [c for c in hole_cylinders(faces) if abs(c["axis"][2]) > .999999]

    def one(x, y, r):
        return sum(near(c["origin"][0], x) and near(c["origin"][1], y) and near(c["radius"], r) for c in upright) == 1

    x = x0 + unit.L / 2
    for side, sign in (("+Y", 1), ("-Y", -1)):
        y = sign * unit.P / 2
        name = f"{label}mounting hole {side}, at L/2 and P/2"
        ends = lambda r: circles(edges, 2, (x, y), r)
        if unit.d2:
            floor = ears - unit.ell
            rows.true(f"{name}: d1 through from the mounting face to the counterbore",
                      one(x, y, unit.d1 / 2) and ends(unit.d1 / 2) == level(bottom, floor), src)
            rows.true(f"{name}: d2 counterbore, its depth from the top of the wide part",
                      one(x, y, unit.d2 / 2) and ends(unit.d2 / 2) == level(floor, ears), src)
        else:
            rows.true(f"{name}: d1 through, not counterbored", one(x, y, unit.d1 / 2) and ends(unit.d1 / 2) == level(bottom, ears), src)
    rows.eq(f"{label}upright cylinders in the housing", 4 if unit.d2 else 2, len(upright), src)


def fixed_side(rows, box, faces, edges, threads, unit, src):
    rows.num("screw-side housing face at x = 0", 0, box("Housing", "min", 0), TOL, src)
    housing(rows, lambda end, axis: box("Housing", end, axis), faces.get("Housing", []), edges.get("Housing", []), unit, 0, "", src)
    start, end = box("Bearing", "min", 0), box("Nut", "max", 0)
    rows.num("L3, screw-side face to the bearing face", unit.L3, start, TOL, src)
    rows.num("d bore of the bearing", unit.d, first(along_x(faces.get("Bearing", []))), TOL, src)
    rows.num("L2, bearing face to the nut end", unit.L2, minus(end, start), TOL, src)
    rows.num("oil seal shaft diameter", unit.seal, first(along_x(faces.get("Seal", []))), TOL, src)
    rows.num("oil seal at the screw-side face", 0, box("Seal", "min", 0), TOL, src)
    past = minus(end, unit.L)
    if unit.flush:
        rows.num("L1, nut-side face to the nut end", unit.L1, past, TOL, src)
        rows.num("cover flush with the nut-side face, as drawn", unit.L, box("Cover", "max", 0), TOL, src)
    else:
        rows.num("cover on the nut-side face, as drawn", unit.L, box("Cover", "min", 0), TOL, src)
        rows.gap("L1 to the nut end, as p.804 draws it", unit.L1, past, src,
                 "L + L1 is not L3 + L2 in this row, so L1 cannot end at the nut")
        rows.gap("L1 to the outer face of the cover", unit.L1, minus(box("Cover", "max", 0), unit.L), src,
                 "read from the drawing of the same numbers on p.797, not from p.804")
    for axis, way in ((1, "Y"), (2, "Z")):
        rows.num(f"T nut across the flats, {way}", unit.T, minus(box("Nut", "max", axis), box("Nut", "min", axis)), TOL, src)
    nut = [t for t in threads if near(t["axis_point"][1], 0) and near(t["axis_point"][2], 0) and abs(t["axis"][0]) > .999999]
    rows.eq("M nut thread", unit.M, ", ".join(t.get("designation", "") for t in nut), src)
    reach = sorted(t["axis_point"][0] + t["axis"][0] * t[k] for t in nut[:1] for k in ("start", "end"))
    rows.num("nut thread to the nut end", unit.L3 + unit.L2, reach[1] if reach else None, .01, src)


def support_side(rows, box, faces, edges, unit, x0, label, src):
    housing(rows, lambda end, axis: box("Support housing", end, axis), faces.get("Support housing", []), edges.get("Support housing", []),
            unit, x0, label, src)
    rows.true(f"{label}V bore through the whole length",
              circles(edges.get("Support housing", []), 0, (0, 0), unit.V / 2) == level(x0, x0 + unit.L), src)
    found = along_x(faces.get("Support bearing", []))
    rows.num(f"{label}d bore of the bearing", unit.d, first(found), TOL, src)
    rows.num(f"{label}V, outer diameter of the bearing", unit.V, found[-1] if found else None, TOL, src)


def evaluate(part, measurement, faces, edges, threads):
    """faces and edges: {body: model.faces / model.edges of it}; threads: model.threads."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(bodies_of(part)), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)

    def box(name, end, axis):
        return ((bodies.get(name, {}).get("bbox") or {}).get(end) or [None] * 3)[axis]

    fixed, support = part.fixed, part.support
    if fixed:
        fixed_side(rows, box, faces, edges, threads, fixed, src)
    rows.eq("threads in the part", 1 if fixed else 0, len(threads), src)
    if support and not fixed:
        rows.num("housing face at x = 0", 0, box("Support housing", "min", 0), TOL, src)
        support_side(rows, box, faces, edges, support, 0, "", src)
    elif support:
        low, high = box("Support housing", "min", 0), box("Support housing", "max", 0)
        rows.true("support unit: on the screw side of the fixed unit, clear of it", high is not None and high < 0, src, "the length between them is chosen")
        rows.true("SET: both units stand on one mounting plane with their bores in line",
                  near(box("Support housing", "min", 2), box("Housing", "min", 2)) and fixed.h == support.h, src)
        support_side(rows, box, faces, edges, support, low if low is not None else 0, "support unit: ", src)
        rows.gap("SET: length between the two housings", SET_GAP, minus(box("Housing", "min", 0), high), src, "chosen; the page prints none")

    unprinted = []
    if fixed:
        unprinted += [("bearing pair outer diameter and length, seal, cover and nut outline", "scaled", "scaled from the drawing, approximate"),
                      (f"nut bore, the tap drill of {fixed.M}", "chosen", "not printed")]
    if support:
        unprinted += [("length of the support bearing and its place in V", "scaled", "scaled from the drawing, approximate")]
    unprinted += [("tolerances and finishes", "h, B/2, V H7", "nominal values only"),
                  ("material and surface", f"{part.material}; {part.surface}", "stated as printed")]
    for name, spec, why in unprinted:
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
