"""Spec check of an inserted rigid coupling against MISUMI 2019 US p.1125, read from data/ (never the design's tables).

The shaft axis is X: x = 0 is the left end face of the side view (bore d1), x = L the right one (bore d2). +Z is up and -Y is toward the
viewer of the side view. Set screw types have at each end one screw up (+Z) and one toward the viewer (-Y). Clamping types have the
lengthwise slit toward -Y, the groove opposite it toward +Y, the cut across the middle in the upper half (+Z), the screw holes above
and the tapped holes below, both at A toward -Y. Sides are measured with signs, so a mirrored or turned part fails.

Not checked, because p.1125 does not give them: the chamfers, where along L the two bores meet and the middle cut sits, the widths and
depths scaled from the drawing and the width of the hole above the slit. The counterbores for the screw heads are not modeled.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = 5e-3
BODY = "Coupling"


def near(a, b, tol=TOL):
    return a is not None and abs(a - b) <= tol


def cylinders(faces, axis):
    """(diameter, origin, centroid) of every cylinder face along the axis (0, 1 or 2)."""
    return [(2 * f["cylinder"]["radius"], f["cylinder"]["origin"], f.get("centroid")) for f in faces
            if f.get("cylinder") and abs(f["cylinder"]["axis"][axis]) > .999999 and f.get("centroid")]


def planes(faces, axis):
    """Centroids of the plane faces across the axis."""
    return [f["centroid"] for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][axis]) > .999999]


def thread_rows(rows, part, threads, spots, src):
    """spots: {label: (axis index, point on the axis, outer end, lowest and highest inner end along that axis)}."""
    rows.eq(f"{len(spots)} threads", len(spots), len(threads), src)
    for label, (axis, at, outer, low, high) in spots.items():
        found = [t for t in threads if abs(abs(t["axis"][axis]) - 1) < 1e-6
                 and all(near(t["axis_point"][i], at[i]) for i in range(3) if i != axis)
                 and (t["axis_point"][axis] + t["axis"][axis] * t["start"]) * outer >= 0]
        rows.eq(f"{label}: one {part.M} thread", [part.M], [t.get("designation") for t in found], src)
        ends = sorted(abs(found[0]["axis_point"][axis] + found[0]["axis"][axis] * found[0][k]) for k in ("start", "end")) \
            if len(found) == 1 else [None, None]
        rows.true(f"{label}: thread reaches the outer surface", near(ends[1], abs(outer), 1.0), src, f"near {abs(outer):g}: {ends[1]}")
        rows.true(f"{label}: thread runs through to the inside", ends[0] is not None and low - .5 <= ends[0] <= high + .5, src,
                  f"between {low:g} and {high:g}: {ends[0]}")


def common(rows, part, found, faces, src):
    box = (found.get(BODY, {}).get("bbox") or {})
    lo, hi = box.get("min") or [None] * 3, box.get("max") or [None] * 3
    rows.eq("one closed body", [BODY], sorted(str(n) for n, b in found.items() if b.get("closed")), src)
    rows.num("left end face at x = 0", 0, lo[0], TOL, src)
    rows.num("L overall length", part.L, hi[0], TOL, src)
    rows.num("D to the top (+Z)", part.D / 2, hi[2], TOL, src)
    rows.num("D to the bottom (-Z)", -part.D / 2, lo[2], TOL, src)
    rows.num("D to the back (+Y)", part.D / 2, hi[1], TOL, src)
    about = [(d, c[0]) for d, o, c in cylinders(faces, 0) if math.hypot(o[1], o[2]) < TOL]
    rows.true("D outside", any(near(d, part.D) for d, x in about), src, f"diameter {part.D:g}: {about}")
    inside = [(d, x) for d, x in about if d < part.D - TOL]
    if part.d1 == part.d2:
        rows.true("d1 = d2 bore", bool(inside) and all(near(d, part.d1) for d, x in inside), src, f"diameter {part.d1:g}: {inside}")
    else:
        for letter, d, left in (("d1", part.d1, True), ("d2", part.d2, False)):
            at = [x for v, x in inside if near(v, d)]
            rows.true(f"{letter} bore at the {'left' if left else 'right'} end",
                      bool(at) and all((x < part.L / 2) == left for x in at), src, f"diameter {d:g}: {inside}")
        rows.true("no bore other than d1 and d2", all(near(v, part.d1) or near(v, part.d2) for v, x in inside), src, f"{inside}")
    return lo, hi


def set_screws(rows, part, faces, threads, src):
    radial = {axis: cylinders(faces, axis) for axis in (1, 2)}
    spots = {}
    for end, x, d in (("left", part.F, part.d1), ("right", part.L - part.F, part.d2)):
        for axis, sense, label in ((2, 1, "+Z, up"), (1, -1, "-Y, toward the viewer")):
            name = f"{end} end, set screw at F toward {label}"
            holes = [dia for dia, o, c in radial[axis] if near(o[0], x) and near(o[3 - axis], 0) and sense * c[axis] > 0]
            rows.true(name, bool(holes), src, f"a hole at x = {x:g}")
            r = max(holes, default=0) / 2
            spots[name] = (axis, [x, 0, 0], sense * part.D / 2, math.sqrt(max((d / 2) ** 2 - r * r, 0)), d / 2)
    wanted = (part.F, part.L - part.F)
    stray = [(o, c) for axis, sense in ((2, 1), (1, -1)) for dia, o, c in radial[axis]
             if not (any(near(o[0], x) for x in wanted) and sense * c[axis] > 0)]
    rows.true("no other radial hole", not stray, src, f"{stray}")
    thread_rows(rows, part, threads, spots, src)


def clamp(rows, part, lo, faces, threads, src):
    R = part.D / 2
    rows.true("lengthwise slit opens toward -Y", lo[1] is not None and -R + TOL < lo[1] < -R / 2, src, f"min y {lo[1]}")
    ends = planes(faces, 1)
    rows.true("groove opposite the slit ends toward +Y", bool(ends) and all(c[1] > 0 for c in ends), src, f"{ends}")
    cut = sorted(c[0] for c in planes(faces, 0) if TOL < c[0] < part.L - TOL and c[2] > TOL)
    rows.num("t width of the middle cut, in the upper half (+Z)", part.t, cut[-1] - cut[0] if cut else None, TOL, src)
    holes = cylinders(faces, 2)
    spots = {}
    for end, x in (("left", part.F), ("right", part.L - part.F)):
        here = [(dia, c) for dia, o, c in holes if near(o[0], x) and near(o[1], -part.A)]
        above = [dia for dia, c in here if c[2] > 0]
        below = [dia for dia, c in here if c[2] < 0]
        rows.true(f"{end} end: clamp screw hole at F and A above (+Z)", len(above) == 1, src, f"x = {x:g}, y = {-part.A:g}: {above}")
        rows.true(f"{end} end: tapped hole at F and A below (-Z)", len(below) == 1, src, f"x = {x:g}, y = {-part.A:g}: {below}")
        r = max(below, default=0) / 2
        surface = math.sqrt(max(R * R - part.A ** 2, 0))
        # the slit width is scaled, so only the inner end's side of the axis is asked
        spots[f"{end} end clamp thread"] = (2, [x, -part.A, 0], -surface, 0, part.D * .05 + .5)
    stray = [(o, c) for dia, o, c in holes if not (near(o[1], -part.A) and any(near(o[0], x) for x in (part.F, part.L - part.F)))]
    rows.true("no other hole across the slit", not stray, src, f"{stray}")
    thread_rows(rows, part, threads, spots, src)


def evaluate(part, measurement, faces, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    found = {b.get("name"): b for b in measurement.get("bodies", [])}
    lo, hi = common(rows, part, found, faces, src)
    gaps = ["end chamfers", "where along L the two bores meet", "thread helix and pitch"]
    if part.design == "set-screw":
        set_screws(rows, part, faces, threads, src)
    else:
        clamp(rows, part, lo, faces, threads, src)
        gaps += ["where along L the middle cut sits and how deep it goes", "lengthwise slit width and groove depth",
                 "counterbores for the screw heads (not modeled)", "hole above the slit"]
    for name in gaps:
        rows.rows.append((GAP, name, "not printed", "-", "", src, "appearance, approximate; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.threads", "params": {}}], out, "rigid-coupling")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "threads"))
