"""Spec check of an inserted support unit against MISUMI 2019 US pp.796-797, read from data/ (never the design's tables).

The axis is X: x = 0 is the housing face on the screw side and the nut is toward +X. The mounting face is at z = -h. Seen from the nut end,
+Y is on the right. Every letter is measured on the feature its extension lines end at.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING, TAP, holes, thread

TOL = 2e-3


def near(a, b, tol=TOL):
    return a is not None and abs(a - b) <= tol


def points(edge):
    found = [edge.get(k) for k in ("start", "mid", "end")]
    return found if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in found) else []


def straight(edge):
    p = points(edge)
    return bool(p) and math.dist(p[0], p[2]) > TOL and math.dist([(a + b) / 2 for a, b in zip(p[0], p[2])], p[1]) <= TOL


def circles(edges, axis, center, radius):
    """Positions along `axis` of the circular edges of this radius about the line through `center` (the other two coordinates, in order)."""
    across = [i for i in range(3) if i != axis]
    found = set()
    for edge in edges:
        p = points(edge)
        if p and max(math.dist(p[0], q) for q in p) > TOL and all(near(q[axis], p[0][axis]) for q in p) \
                and all(near(math.hypot(q[across[0]] - center[0], q[across[1]] - center[1]), radius) for q in p):
            found.add(round(p[0][axis], 3))
    return sorted(found)


def bodies_of(part):
    """The bodies the unit is made of."""
    return sorted(["Bearing", "Collar", "Cover", "Housing", "Nut"] + (["Seal"] if part.seal else []) + (["Damper"] if part.damper else []))


def on_axis(faces):
    """Diameters of the cylinders about the X axis."""
    return sorted({round(2 * c["radius"], 3) for c in hole_cylinders(faces)
                   if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < TOL})


def level(*values):
    return [round(v, 3) for v in sorted(values)]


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

    # Housing outline.
    bottom, top, ears = -part.h, part.H - part.h, part.H1 - part.h
    rows.num("screw-side housing face at x = 0", 0, box("Housing", "min", 0), TOL, src)
    rows.num("L housing along the axis", part.L, extent("Housing", 0), TOL, src)
    rows.num("B width", part.B, extent("Housing", 1), TOL, src)
    rows.num("B/2 axis from the side face", -part.B / 2, box("Housing", "min", 1), TOL, src)
    rows.num("h axis above the mounting face", bottom, box("Housing", "min", 2), TOL, src)
    rows.num("H height", part.H, extent("Housing", 2), TOL, src)
    corners = [p for e in edges.get("Housing", []) for p in (e.get("start"), e.get("end")) if p]
    upper = [p[1] for p in corners if near(p[2], top)]
    rows.num("B1 width of the top face", part.B1, max(upper) - min(upper) if upper else None, TOL, src)
    for side, sign in (("-Y", -1), ("+Y", 1)):
        at = [p[2] for p in corners if near(p[1], sign * part.B / 2)]
        rows.num(f"H1 height of the full-width part, {side} side", part.H1, max(at) - bottom if at else None, TOL, src)

    # Rotating parts, cover and seal.
    rows.num("bearing face from the screw-side face", part.face, box("Bearing", "min", 0), TOL, src, "L3; BSQ L2")
    for name in ("Bearing", "Collar"):
        found = on_axis(faces.get(name, []))
        rows.num(f"d bore of the {name.lower()}", part.d, found[0] if found else None, TOL, src)
    end = box("Nut", "max", 0)
    start = box("Bearing", "min", 0)
    rows.num("bearing face to the nut end", part.reach, None if end is None or start is None else end - start, TOL, src, "L2; BSQ L1")
    proud = DRAWING["screw_head"] if part.series == "bsa" else 0
    # The square cover's own edges, those in a plane across the axis. A screw head's seam is a straight line too, but runs along X.
    flat = [q[0] for e in edges.get("Cover", []) if straight(e) and near(points(e)[0][0], points(e)[2][0]) for q in points(e)]
    if part.boss:
        rows.num("L1 cover beyond the housing", part.L + part.boss, max(flat) if flat else None, TOL, src)
    rows.num("outer end of the cover" + (" with its screw heads" if proud else ""), part.L + part.boss + proud,
             box("Cover", "max", 0), TOL, src)
    if part.seal:
        found = on_axis(faces.get("Seal", []))
        rows.num("oil seal shaft diameter", part.seal, found[0] if found else None, TOL, src)
        rows.num("seal at the screw-side face", 0, box("Seal", "min", 0), TOL, src)

    # Nut.
    tap = TAP[{thread(k): k for k in TAP}[part.M]]
    found = on_axis(faces.get("Nut", []))
    rows.true(f"nut bore is the tap drill of {part.M}", any(near(v, tap) for v in found), src, "tap drill not printed")
    if part.T:
        rows.num("T nut across the flats", part.T, extent("Nut", 2), TOL, src)
    nut = [t for t in threads if near(t["axis_point"][1], 0) and near(t["axis_point"][2], 0) and abs(t["axis"][0]) > .999999]
    rows.eq("nut thread", part.M, ", ".join(t.get("designation", "") for t in nut), src)

    # Mounting holes.
    housing = hole_cylinders(faces.get("Housing", []))
    upright = [c for c in housing if abs(c["axis"][2]) > .999999]
    outline = edges.get("Housing", [])

    def at(x, y, radius):
        return [c for c in upright if near(c["origin"][0], x) and near(c["origin"][1], y) and near(c["radius"], radius)]

    wanted = 0
    for x, y in holes(part):
        name = f"mounting hole x {x:g}, y {y:+g}"
        levels = lambda r: circles(outline, 2, (x, y), r)
        if part.tapped:
            r = TAP[part.tapped] / 2
            wanted += 1
            rows.true(f"{name}: P and C place, tap drill", len(at(x, y, r)) == 1, src, "tap drill not printed")
            rows.true(f"{name}: ell deep from the mounting face", levels(r) == level(bottom, bottom + part.ell), src)
            own = [t for t in threads if near(t["axis_point"][0], x) and near(t["axis_point"][1], y) and abs(t["axis"][2]) > .999999]
            rows.eq(f"{name}: thread", part.tapped, ", ".join(t.get("designation", "") for t in own), src)
            reach = sorted(t["axis_point"][2] + t["axis"][2] * t[k] for t in own[:1] for k in ("start", "end"))
            rows.num(f"{name}: thread from the mounting face", bottom, reach[0] if reach else None, .01, src)
            rows.num(f"{name}: thread ell deep", part.ell, reach[1] - reach[0] if reach else None, .01, src)
        elif part.d2:
            wanted += 2
            rows.true(f"{name}: d1 through", len(at(x, y, part.d1 / 2)) == 1 and levels(part.d1 / 2) == level(bottom, ears - part.ell), src)
            rows.true(f"{name}: d2 counterbore ell deep from the top", len(at(x, y, part.d2 / 2)) == 1
                      and levels(part.d2 / 2) == level(ears - part.ell, ears), src)
        else:
            wanted += 1
            rows.true(f"{name}: d1 through, not counterbored", len(at(x, y, part.d1 / 2)) == 1 and levels(part.d1 / 2) == level(bottom, ears), src)

    if part.Y:
        r, deep = DRAWING["dowel_d"] / 2, DRAWING["dowel_depth"]
        half = (DRAWING["slot_length"] - DRAWING["dowel_d"]) / 2
        x = part.L / 2
        rows.true("round dowel hole on the right seen from the nut end (+Y), diameter and depth",
                  len(at(x, part.Y / 2, r)) == 1 and circles(outline, 2, (x, part.Y / 2), r) == level(bottom, bottom + deep), src)
        rows.true("dowel slot on the left (-Y), 6 wide and 7 long across the unit",
                  all(len(at(x, -part.Y / 2 + s * half, r)) == 1 for s in (-1, 1)), src)
        floor = [p for p in corners if near(p[2], bottom + deep) and near(p[1], -part.Y / 2, half + TOL) and near(abs(p[0] - x), r)]
        rows.true("dowel slot depth", len(floor) >= 4, src)
        wanted += 3
    rows.eq("holes square to the mounting face", wanted, len(upright), src)
    rows.eq("threads in the part", 1 + (len(holes(part)) if part.tapped else 0), len(threads), src)

    if part.damper:
        a, b, c, r, t = part.damper
        rows.num("damper t beyond the screw-side face", -t, box("Damper", "min", 0), TOL, src)
        rows.num("damper against the screw-side face", 0, box("Damper", "max", 0), TOL, src)
        rows.num("damper a wide", a, extent("Damper", 1), TOL, src)
        rows.num("damper a centered", -a / 2, box("Damper", "min", 1), TOL, src)
        rows.num("damper c below the axis", -c, box("Damper", "max", 2), TOL, src)
        rows.num("damper b high", b, extent("Damper", 2), TOL, src)
        relief = on_axis(faces.get("Damper", []))
        rows.num("damper r about the axis", r, relief[0] / 2 if relief else None, TOL, src)

    for name, spec, why in (("bearing, cover, collar and nut sizes", "not printed", "appearance, approximate"),
                            ("tolerances and finishes", "h, B/2, dowel holes", "nominal values only"),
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
