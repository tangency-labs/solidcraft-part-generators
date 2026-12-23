"""Spec check of an inserted spacer, collar or washer against MISUMI 2019 US pp.2320 and 2321, read from data/ on its own (never the
design's tables).

Tubes (SMKB, TASC, SGP, STPG) lie along X from x = 0 to x = L. Washers (WL, KWS) lie on z = 0 with their axis along Z; the front view of
p.2320 is the XY view: K runs along Y, W and the V of a slot along X, the flat of shape B and the hole of shape E are toward -X, the slot
of shape A opens toward -Y. Checked: one closed body, its extents, every cylinder with its radius and place, every flat wall with its
place, the flat faces across the axis, and the circular edges that show a chamfer or a sharp corner.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

TOL = 1e-6
FIT = .005


def has_circle(edges, center, radius, level, axis):
    """A circular edge (or arc) of `radius` about the line along `axis` through `center`, in the plane at `level` on that axis."""
    u, v = [i for i in range(3) if i != axis]
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if math.dist(points[0], points[1]) < TOL:
            continue
        if all(abs(p[axis] - level) < FIT and abs(math.hypot(p[u] - center[0], p[v] - center[1]) - radius) < FIT for p in points):
            return True
    return False


def cylinders(faces, axis):
    """Sorted (radius, place across the axis) of every cylinder along `axis`."""
    u, v = [i for i in range(3) if i != axis]
    return sorted((round(c["radius"], 3) + 0.0, round(c["origin"][u], 3) + 0.0, round(c["origin"][v], 3) + 0.0)
                  for c in hole_cylinders(faces) if abs(c["axis"][axis]) > .999999)


def planes(faces, axis):
    """Sorted places along `axis` of the flat faces whose normal is that axis."""
    out = []
    for face in faces:
        normal, centroid = face.get("plane_normal"), face.get("centroid")
        if face.get("surface_type", "plane") == "plane" and normal and centroid and abs(normal[axis]) > .999999:
            out.append(centroid[axis])
    return [round(v, 3) + 0.0 for v in uniq(out, tol=FIT)]


def _shown(items):
    return "; ".join(f"{v:g}" if isinstance(v, float) else "r%g at (%g, %g)" % v for v in items) or "none"


def same(rows, name, want, got, src, note=""):
    want = sorted(tuple(round(x, 3) + 0.0 for x in v) if isinstance(v, tuple) else round(v, 3) + 0.0 for v in want)
    ok = len(want) == len(got) and all(
        all(abs(a - b) < FIT for a, b in zip(w if isinstance(w, tuple) else (w,), g if isinstance(g, tuple) else (g,)))
        for w, g in zip(want, got))
    rows.true(name, ok, src, f"printed {_shown(want)}; found {_shown(got)}" + (f"; {note}" if note else ""))


def body_box(rows, measurement, src):
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    return box.get("min"), box.get("max")


def extents(rows, lo, hi, want_lo, want_hi, src):
    for i, axis in enumerate("XYZ"):
        rows.num(f"from {axis}", want_lo[i], lo[i] if lo else None, FIT, src)
        rows.num(f"to {axis}", want_hi[i], hi[i] if hi else None, FIT, src)


def tube(rows, part, measurement, faces, edges, src):
    d = part.dims
    outer, bore, length = d["outer"] / 2, d["bore"] / 2, d["length"]
    lo, hi = body_box(rows, measurement, src)
    extents(rows, lo, hi, (0, -outer, -outer), (length, outer, outer), src)
    same(rows, "bore and outside, both on the X axis", [(bore, 0, 0), (outer, 0, 0)], cylinders(faces, 0), src)
    same(rows, "two end faces", [0, length], planes(faces, 0), src)
    c = d.get("chamfer", 0)
    for end, x, sign in (("start", 0, 1), ("far", length, -1)):
        if c:
            for side, rim, wall in (("outer", outer - c, outer), ("bore", bore + c, bore)):
                rows.true(f"C{c:g} on the {side} edge, {end} end, radial leg", has_circle(edges, (0, 0), rim, x, 0), src)
                rows.true(f"C{c:g} on the {side} edge, {end} end, axial leg", has_circle(edges, (0, 0), wall, x + sign * c, 0), src)
        else:
            for side, radius in (("outer", outer), ("bore", bore)):
                rows.true(f"sharp {side} edge, {end} end", has_circle(edges, (0, 0), radius, x, 0), src)
    if part.family == "tasc":
        rows.rows.append((GAP, "C0.2 or less on the outer edges", "C0.2 or less", "0", "", src, "drawn sharp, which the printed limit allows"))
        rows.gap("t wall", d["wall"], (d["outer"] - d["bore"]) / 2, src,
                 "the wall between the drawn D and V is less than t because D and V are drawn inside their limits")
    if part.family == "hollow":
        rise = "a rise of 0.5 to 1 mm, narrower than d there" if part.part_type.startswith("SGP") else "no rise is printed for this type"
        rows.rows.append((GAP, "weld seam inside the bore", "printed", "-", "", src, f"{rise}; place and width not printed; not drawn"))


def washer(rows, part, measurement, faces, edges, src):
    d = part.dims
    outer, w, k, t = d["outer"] / 2, d["width"] / 2, d["centers"] / 2, d["thickness"]
    pilot, h, c = d["pilot"] / 2, d["pilot_h"], d["chamfer"]
    lo, hi = body_box(rows, measurement, src)
    extents(rows, lo, hi, (-outer, -outer, 0), (outer, outer, t + h), src)
    want = [(outer, 0, 0), (w, 0, k), (w, 0, -k)] + ([(pilot, 0, 0)] if pilot else [])
    same(rows, "D, D1 and the slot ends (K along Y)", want, cylinders(faces, 2), src)
    same(rows, "slot walls W apart, across X", [-w, w], planes(faces, 0), src)
    same(rows, "no flat wall across Y", [], planes(faces, 1), src)
    same(rows, "faces across the axis (0, T and the pilot end)", [0, t] + ([t + h] if pilot else []), planes(faces, 2), src)
    for face, z, sign in (("back face", 0, 1), ("front face of D", t, -1)):
        rows.true(f"C{c:g} on D, {face}, radial leg", has_circle(edges, (0, 0), outer - c, z, 2), src)
        rows.true(f"C{c:g} on D, {face}, axial leg", has_circle(edges, (0, 0), outer, z + sign * c, 2), src)
    if pilot:
        rows.true("sharp root of the pilot D1", has_circle(edges, (0, 0), pilot, t, 2), src)
        rows.true("sharp end of the pilot D1", has_circle(edges, (0, 0), pilot, t + h, 2), src)


def shaped(rows, part, measurement, faces, edges, src):
    d, shape = part.dims, part.shape
    outer, hole, x, t = d["outer"] / 2, d["hole"] / 2, d["x"], d["thickness"]
    centers = {"A": [0], "B": [0], "C": [0], "D": [-x / 2, x / 2], "E": [-x]}[shape]
    walls = {"A": [-hole, hole], "B": [-x], "C": [-x / 2, x / 2], "D": [], "E": []}[shape]
    low_x = {"B": -x, "C": -x / 2}.get(shape, -outer)
    high_x = x / 2 if shape == "C" else outer
    low_y = -math.sqrt(outer ** 2 - hole ** 2) if shape == "A" else -outer
    lo, hi = body_box(rows, measurement, src)
    extents(rows, lo, hi, (low_x, low_y, 0), (high_x, outer, t), src)
    want = [(outer, 0, 0)] + [(hole, cx, 0) for cx in centers]
    same(rows, "D and the V holes or slot end, with their places", want, cylinders(faces, 2), src)
    same(rows, "flat walls across X (slot sides or flats)", walls, planes(faces, 0), src)
    same(rows, "no flat wall across Y", [], planes(faces, 1), src)
    same(rows, "faces across the axis", [0, t], planes(faces, 2), src)
    for face, z in (("back face", 0), ("front face", t)):
        rows.true(f"sharp edge of D, {face}", has_circle(edges, (0, 0), outer, z, 2), src)
        rows.true(f"sharp edge of V, {face}", all(has_circle(edges, (cx, 0), hole, z, 2) for cx in centers), src)
    rows.rows.append((GAP, "chamfers C0.5 or less", "C0.5 or less", "0", "", src, "drawn sharp, which the printed limit allows"))
    if d["hard"]:
        rows.rows.append((GAP, "HH hardness 45 to 50 HRC", "printed", "-", "", src, "not geometry; never checked"))


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    draw = tube if part.family in ("smkb", "tasc", "hollow") else washer if part.family in ("flat", "pilot") else shaped
    draw(rows, part, measurement, faces, edges, src)
    rows.rows.append((GAP, "surface roughness, material, finish and tolerances", "printed", "-", "", src, "not geometry; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "spacer-washer")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
