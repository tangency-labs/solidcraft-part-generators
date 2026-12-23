"""Spec check of an inserted Oldham coupling against MISUMI 2019 US pp.1110 and 1111, read from data/ (never the design's tables).

The shaft axis is X: x = 0 is the outer end of the d1 hub (Hub1), x = L the outer end of the d2 hub (Hub2). Seen as the page draws
them: the d1 hub's tongue runs along Y and the d2 hub's along Z; set screws point +Y and +Z on both hubs; the d1 keyway is at +Z and
the d2 keyway at +Y; the d1 clamp slit is at +Z with the screw along Y and its head at +Y; the d2 slit is at -Y with the screw along Z
and its head at -Z. Sides are measured with signs, so a mirrored or turned part fails.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = 5e-3
AXES = "XYZ"


def near(a, b, tol=TOL):
    return a is not None and abs(a - b) <= tol


def planes(faces, axis):
    """(coordinate along the axis, centroid) of every plane face normal to it."""
    i = AXES.index(axis)
    return [(f["centroid"][i], f["centroid"]) for f in faces
            if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][i]) > .999]


def cylinders(faces, axis):
    """(diameter, origin, centroid) of every cylinder face along the axis."""
    i = AXES.index(axis)
    return [(2 * f["cylinder"]["radius"], f["cylinder"]["origin"], f.get("centroid")) for f in faces
            if f.get("cylinder") and abs(f["cylinder"]["axis"][i]) > .999999]


def flat(rows, name, faces, axis, at, src, want=None, note=""):
    """A plane face normal to `axis` at coordinate `at`; want(centroid) tells its side."""
    found = [c for x, c in planes(faces, axis) if near(x, at) and (want is None or want(c))]
    rows.true(name, bool(found), src, f"a face at {axis.lower()} = {at:g}" + (f"; {note}" if note else ""))


def evaluate(part, measurement, faces):
    """faces: {body: model.faces of it}."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", "Hub1, Hub2, Spacer", ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)

    def box(name, end, axis):
        return ((bodies.get(name, {}).get("bbox") or {}).get(end) or [None] * 3)[axis]

    def extent(name, axis):
        return None if box(name, "max", axis) is None else box(name, "max", axis) - box(name, "min", axis)

    rows.num("outer end of the d1 hub at x = 0", 0, box("Hub1", "min", 0), TOL, src)
    rows.num("L overall length", part.L, box("Hub2", "max", 0), TOL, src)
    rows.num("d1 hub: tongue tip (l and the tongue)", part.l + part.th, box("Hub1", "max", 0), TOL, src)
    rows.num("d2 hub: tongue tip (l and the tongue)", part.L - part.l - part.th, box("Hub2", "min", 0), TOL, src)
    hubs = (("Hub1", "d1", part.d1, 0.0, 1, part.b1, part.t1), ("Hub2", "d2", part.d2, part.L, -1, part.b2, part.t2))
    for name, letter, d, outer, into, b, t in hubs:
        hub = faces.get(name, [])
        for axis, label in ((1, "Y"), (2, "Z")):
            spec = part.D
            if part.family == "clamp" and axis == (2 if name == "Hub1" else 1):     # the slit takes the outermost line away
                spec = part.D / 2 + math.sqrt((part.D / 2) ** 2 - (part.slit / 2) ** 2)
            rows.num(f"{name}: D outer diameter ({label})", spec, extent(name, axis), TOL, src)
        inner = sorted({round(v, 3) for v, o, c in cylinders(hub, "X") if math.hypot(o[1], o[2]) < TOL})
        wanted = sorted({round(part.D, 3), round(d, 3), round(part.d3, 3)})
        rows.true(f"{name}: D, {letter} bore and d3 about the shaft axis",
                  len(inner) == len(wanted) and all(near(a, v) for a, v in zip(inner, wanted)), src,
                  f"measured {inner}, wanted {wanted}")
        # The bore must end at the hub face l, the d3 bore must go on from there.
        flat(rows, f"{name}: l hub face", hub, "X", outer + into * part.l, src)
        # The hub's tongue: d1 along Y (its sides face Z), d2 along Z (its sides face Y).
        side = "Z" if name == "Hub1" else "Y"
        x_in = lambda c, lo=outer + into * part.l, hi=outer + into * (part.l + part.th): min(lo, hi) < c[0] < max(lo, hi)
        for sign in (1, -1):
            flat(rows, f"{name}: tongue side {side}{'+' if sign > 0 else '-'}", hub, side, sign * part.tw / 2, src, x_in,
                 "scaled from the drawing, approximate")
        x_hub = lambda c, o=outer, n=into: 0 < n * (c[0] - o) < part.l
        if part.family == "clamp":
            clamp_rows(rows, part, name, hub, outer + into * part.F, src, x_hub)
        else:
            for axis, i in (("Y", 1), ("Z", 2)):
                got = [c for v, o, c in cylinders(hub, axis)
                       if near(v, part.M) and near(o[0], outer + into * part.F) and c and c[i] > d / 2]
                rows.true(f"{name}: M set screw hole at F, toward +{axis}", bool(got), src,
                          "a plain cylinder at the thread's major diameter")
        if part.keyed:
            up = "Z" if name == "Hub1" else "Y"
            across = "Y" if name == "Hub1" else "Z"
            i = AXES.index(up)
            flat(rows, f"{name}: keyway depth t, floor toward +{up}", hub, up, d / 2 + t, src, x_hub)
            for sign in (1, -1):
                flat(rows, f"{name}: keyway width b, wall {across}{'+' if sign > 0 else '-'}", hub, across, sign * b / 2, src,
                     lambda c, o=outer, n=into, k=i: 0 < n * (c[0] - o) < part.l and c[k] > 0)

    spacer = faces.get("Spacer", [])
    near_face, far_face = part.l + part.gap, part.l + part.gap + part.T
    rows.num("spacer: first face", near_face, box("Spacer", "min", 0), TOL, src)
    rows.num("spacer: T thickness", part.T, extent("Spacer", 0), TOL, src)
    for axis, label in ((1, "Y"), (2, "Z")):
        rows.num(f"spacer: D1 ({label})", part.D1, extent("Spacer", axis), TOL, src)
    rows.true("spacer: d3 bore", any(near(v, part.d3) for v, o, c in cylinders(spacer, "X")), src)
    flat(rows, "spacer: G, floor of the slot on the d1 side", spacer, "X", near_face + part.G, src)
    flat(rows, "spacer: G, floor of the slot on the d2 side", spacer, "X", far_face - part.G, src)
    for sign in (1, -1):
        flat(rows, f"spacer: W, d1 slot wall Z{'+' if sign > 0 else '-'}", spacer, "Z", sign * part.W / 2, src,
             lambda c: near_face < c[0] < near_face + part.G)
        flat(rows, f"spacer: W, d2 slot wall Y{'+' if sign > 0 else '-'}", spacer, "Y", sign * part.W / 2, src,
             lambda c: far_face - part.G < c[0] < far_face)
    rows.rows.append((GAP, "hub end chamfers, thread helix and pitch", "not printed", "-", "", src, "not modeled; never checked"))
    return rows


def clamp_rows(rows, part, name, hub, x, src, x_hub):
    """One clamp screw per hub. d1: slit +Z, screw along Y at z = +A, head +Y. d2: slit -Y, screw along Z at y = -A, head -Z."""
    if name == "Hub1":
        along, offset, value, head, slit, up = "Y", 2, part.A, 1, "Y", (lambda c: c[2] > 0)
    else:
        along, offset, value, head, slit, up = "Z", 1, -part.A, -1, "Z", (lambda c: c[1] < 0)
    for sign in (1, -1):
        flat(rows, f"{name}: slit wall {slit}{'+' if sign > 0 else '-'}", hub, slit, sign * part.slit / 2, src,
             lambda c: x_hub(c) and up(c), "width scaled from the drawing, approximate")
    i = AXES.index(along)
    screw = [(v, c) for v, o, c in cylinders(hub, along) if near(o[0], x) and near(o[offset], value) and c]
    for label, diameter, where in (("M thread side", part.M, lambda c: head * c[i] < 0),
                                   ("clearance", part.clear_d, lambda c: 0 < head * c[i] < part.seat),
                                   ("head bore", part.cbore_d, lambda c: head * c[i] > part.seat)):
        rows.true(f"{name}: {label} at F and A", any(near(v, diameter) and where(c) for v, c in screw), src,
                  f"diameter {diameter:g}; measured {[round(v, 3) for v, c in screw]}")
    flat(rows, f"{name}: head seat", hub, along, head * part.seat, src, x_hub, "scaled from the drawing, approximate")


def _reply(result):
    reply = result[0] if isinstance(result, list) else result
    return reply.get("faces", [])


def check(part, design, out):
    names = ("Hub1", "Hub2", "Spacer")
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}] +
                         [{"command": "model.faces", "params": {"body": n}} for n in names], out, "oldham")
    return evaluate(part, result[0], {n: _reply(r) for n, r in zip(names, result[1:])})
