"""Spec check of an inserted sleeved set screw coupling against MISUMI 2019 US p.1120, read from data/ (never the design's tables).

The shaft axis is X: x = 0 is the outer end of the d1 casing (Casing1), x = L the outer end of the d2 casing (Casing2). Seen as the side
view draws them, +Z is up and -Y is toward the viewer: each casing has a set screw up (+Z) and one toward the viewer (-Y), the second only
when its bore is over 4 mm. The larger sleeve bore of D 32 is at the d1 end, as the sleeve view draws it. Sides are measured with signs,
so a mirrored or turned part fails.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = 5e-3
BODIES = ("Casing1", "Casing2", "Sleeve")


def near(a, b, tol=TOL):
    return a is not None and abs(a - b) <= tol


def cylinders(faces, axis):
    """(diameter, origin, centroid) of every cylinder face along the axis (0, 1 or 2)."""
    return [(2 * f["cylinder"]["radius"], f["cylinder"]["origin"], f.get("centroid")) for f in faces
            if f.get("cylinder") and abs(f["cylinder"]["axis"][axis]) > .999999]


def stations(faces):
    """x of every plane face across the shaft axis."""
    return [f["centroid"][0] for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) > .999]


def bores(faces):
    """(diameter, centroid x) of the cylinder faces about the shaft axis."""
    return [(d, c[0]) for d, o, c in cylinders(faces, 0) if c and math.hypot(o[1], o[2]) < TOL]


def evaluate(part, measurement, faces):
    """faces: {body: model.faces of it}."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    approx = "scaled from the drawing, approximate"
    found = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(BODIES), ", ".join(sorted(str(n) for n, b in found.items() if b.get("closed"))), src)

    def box(name, end, axis):
        return ((found.get(name, {}).get("bbox") or {}).get(end) or [None] * 3)[axis]

    def extent(name, axis):
        return None if box(name, "max", axis) is None else box(name, "max", axis) - box(name, "min", axis)

    rows.num("outer end of the d1 casing at x = 0", 0, box("Casing1", "min", 0), TOL, src)
    rows.num("L overall length", part.L, box("Casing2", "max", 0), TOL, src)
    rows.num("B length of the d1 casing", part.B, extent("Casing1", 0), TOL, src)
    rows.num("B length of the d2 casing", part.B, extent("Casing2", 0), TOL, src)
    gap = None if box("Casing1", "max", 0) is None or box("Casing2", "min", 0) is None \
        else box("Casing2", "min", 0) - box("Casing1", "max", 0)
    rows.num("t gap between the casings", part.t, gap, TOL, src)

    casings = (("Casing1", "d1", part.d1, 0.0, 1, part.screws[0]), ("Casing2", "d2", part.d2, part.L, -1, part.screws[1]))
    for name, letter, d, outer, into, count in casings:
        casing = faces.get(name, [])
        for axis, label in ((1, "Y"), (2, "Z")):
            rows.num(f"{name}: D outer diameter ({label})", part.D, extent(name, axis), TOL, src)
        about = bores(casing)
        floor = outer + into * part.l
        rows.true(f"{name}: D outside", any(near(v, part.D) for v, x in about), src)
        bore = [x for v, x in about if near(v, d)]
        rows.true(f"{name}: {letter} bore from the outer end, l long",
                  bool(bore) and all(near(x, outer + into * part.l / 2, .05) for x in bore), src,
                  f"diameter {d:g}, middle at x = {outer + into * part.l / 2:g}; measured {about}")
        rows.true(f"{name}: l to the sleeve pocket floor", any(near(x, floor) for x in stations(casing)), src, f"a face at x = {floor:g}")
        at = outer + into * part.F
        for axis, sense, label, wanted in ((2, 1, "+Z, up", True), (1, -1, "-Y, toward the viewer", count == 2),
                                           (2, -1, "-Z", False), (1, 1, "+Y", False)):
            holes = [c for v, o, c in cylinders(casing, axis) if near(v, part.thread) and near(o[0], at) and c and sense * c[axis] > 0]
            if wanted:
                rows.true(f"{name}: {part.M} set screw hole at F, toward {label}", bool(holes), src, "a plain cylinder at the thread size M")
            else:
                rows.true(f"{name}: no set screw hole toward {label}", not holes, src)
        others = [o[0] for axis in (1, 2) for v, o, c in cylinders(casing, axis) if not near(o[0], at)]
        rows.true(f"{name}: no other radial hole", not others, src, f"at x = {others}")

    sleeve = faces.get("Sleeve", [])
    rows.num("sleeve: first end at x = l", part.l, box("Sleeve", "min", 0), TOL, src)
    rows.num("sleeve: C length", part.C, extent("Sleeve", 0), TOL, src)
    for axis, label in ((1, "Y"), (2, "Z")):
        rows.num(f"sleeve: K over the teeth ({label})", part.K, extent("Sleeve", axis), TOL, src)
    about = bores(sleeve)
    if part.Hs == part.Hl:
        rows.true("sleeve: H bore", bool(about) and all(near(v, part.Hs) for v, x in about), src, f"diameter {part.Hs:g}: {about}")
    else:
        step = part.l + part.hs
        for label, size, a, b in (("d1", part.Hl, part.l, step), ("d2", part.Hs, step, part.l + part.C)):
            rows.true(f"sleeve: H bore {size:g} at the {label} end", any(near(v, size) and near(x, (a + b) / 2, .05) for v, x in about),
                      src, f"middle at x = {(a + b) / 2:g}; measured {about}")
        rows.true("sleeve: step between the two H bores", any(near(x, step) for x in stations(sleeve)), src, f"at x = {step:g}; {approx}")
    rows.rows.append((GAP, "tooth outline, thread helix and pitch, edge chamfers", "not printed", "-", "", src, "appearance; never checked"))
    return rows


def _reply(result):
    reply = result[0] if isinstance(result, list) else result
    return reply.get("faces", [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}] +
                         [{"command": "model.faces", "params": {"body": n}} for n in BODIES], out, "set-screw-coupling")
    return evaluate(part, result[0], {n: _reply(r) for n, r in zip(BODIES, result[1:])})
