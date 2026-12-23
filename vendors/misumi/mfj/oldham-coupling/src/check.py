"""Spec check of an inserted Oldham coupling against MISUMI 2019 US pp.1110 and 1111, read from data/ (never the design's tables).

The shaft axis is X: x = 0 is the outer end of the d1 hub (Hub1), x = L the outer end of the d2 hub (Hub2). Seen as the page draws
them: the d1 hub's tongue runs along Y and the d2 hub's along Z; set screws point +Y and +Z on both hubs; the d1 keyway is at +Z and
the d2 keyway at +Y (the clamping types: the d1 keyway at -Z, away from the slit); the d1 clamp slit is at +Z with the screw along Y and
its head at +Y; the d2 slit is at -Y with the screw along Z and its head at -Z. MFJCGWK has both slits of each hub (the second screw turned
half around the shaft) and both keyways 45 degrees between -Y and +Z. Sides are measured with signs, so a mirrored or turned part fails.
A size the page does not print (data/scaled.csv) is never compared: its faces are found by their type and side, and it is a GAP row.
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


def gap(rows, name, src):
    rows.rows.append((GAP, name, "not printed", "-", "", src, "scaled from the drawing; never checked"))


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
    for name in ("length of the hub tongues", "width of the hub tongues"):
        gap(rows, name, src)
    hubs = (("Hub1", "d1", part.d1, 0.0, 1, part.b1, part.t1), ("Hub2", "d2", part.d2, part.L, -1, part.b2, part.t2))
    for name, letter, d, outer, into, b, t in hubs:
        hub = faces.get(name, [])
        for axis, label in ((1, "Y"), (2, "Z")):
            if part.family == "clamp" and axis == (2 if name == "Hub1" else 1):     # the slit takes the outermost line away
                away = box(name, "min" if name == "Hub1" else "max", axis)
                rows.num(f"{name}: D/2 away from the slit ({label})", part.D / 2, None if away is None else abs(away), TOL, src)
                continue
            rows.num(f"{name}: D outer diameter ({label})", part.D, extent(name, axis), TOL, src)
        inner = sorted({round(v, 3) for v, o, c in cylinders(hub, "X") if math.hypot(o[1], o[2]) < TOL})
        wanted = sorted({round(part.D, 3), round(d, 3), round(part.d3, 3)})
        groove = 1 if part.family == "rigidclamp" else 0                   # the bottom of the ring groove, of a size not printed
        rows.true(f"{name}: D, {letter} bore and d3 about the shaft axis" + (", and the ring groove" if groove else ""),
                  len(inner) == len(wanted) + groove and all(any(near(a, v) for a in inner) for v in wanted), src,
                  f"measured {inner}, wanted {wanted}")
        # The bore must end at the hub face l, the d3 bore must go on from there.
        flat(rows, f"{name}: l hub face", hub, "X", outer + into * part.l, src)
        # The hub's tongue: d1 along Y (its sides face Z), d2 along Z (its sides face Y).
        side = "Z" if name == "Hub1" else "Y"
        for sign in (1, -1):
            rows.true(f"{name}: tongue side toward {side}{'+' if sign > 0 else '-'}",
                      any(into * (c[0] - outer - into * part.l) > 0 and sign * c[AXES.index(side)] > 0 for x, c in planes(hub, side)),
                      src, "a flat face past the hub face")
        x_hub = lambda c, o=outer, n=into: 0 < n * (c[0] - o) < part.l
        if part.family in ("clamp", "rigidclamp"):
            clamp_rows(rows, part, name, hub, outer + into * part.F, src, x_hub)
            if part.family == "rigidclamp":
                groove_rows(rows, part, name, hub, outer, into, src)
        else:
            for axis, i in (("Y", 1), ("Z", 2)):
                got = [c for v, o, c in cylinders(hub, axis)
                       if near(v, part.M) and near(o[0], outer + into * part.F) and c and c[i] > d / 2]
                rows.true(f"{name}: M set screw hole at F, toward +{axis}", bool(got), src,
                          "a plain cylinder at the thread's major diameter")
        if part.k1 if name == "Hub1" else part.k2:
            if part.family == "rigidclamp":
                turned_keyway(rows, name, hub, d, b, t, x_hub, src)
                continue
            up, sense = ("Z", -1 if part.family == "clamp" else 1) if name == "Hub1" else ("Y", 1)
            across = "Y" if name == "Hub1" else "Z"
            i = AXES.index(up)
            flat(rows, f"{name}: keyway depth t, floor toward {'+' if sense > 0 else '-'}{up}", hub, up, sense * (d / 2 + t), src, x_hub)
            for sign in (1, -1):
                flat(rows, f"{name}: keyway width b, wall {across}{'+' if sign > 0 else '-'}", hub, across, sign * b / 2, src,
                     lambda c, o=outer, n=into, k=i, q=sense: 0 < n * (c[0] - o) < part.l and q * c[k] > 0)
        else:
            x_in_hub = [c for f in hub if f.get("plane_normal") and f.get("centroid") and x_hub(c := f["centroid"])
                        and abs(f["plane_normal"][0]) < .5 and d / 2 - .5 < math.hypot(c[1], c[2]) < d / 2 + 4 and on_no_slit(part, name, f)]
            rows.true(f"{name}: no keyway in the {letter} bore", not x_in_hub, src, f"flat faces beside the bore: {len(x_in_hub)}")

    spacer = faces.get("Spacer", [])
    near_face, far_face = part.l + part.gap, part.l + part.gap + part.T
    rows.num("spacer: first face", near_face, box("Spacer", "min", 0), TOL, src)
    rows.num("spacer: T thickness", part.T, extent("Spacer", 0), TOL, src)
    for axis, label in ((1, "Y"), (2, "Z")):
        rows.num(f"spacer: D1 ({label})", part.D1, extent("Spacer", axis), TOL, src)
    rows.true("spacer: d3 bore", any(near(v, part.d3) for v, o, c in cylinders(spacer, "X")), src)
    if part.family.startswith("rigid"):                                    # no W or G is printed: the slots by type and side
        # Slots as deep as half the spacer or more cross each other, so the two floors are told apart only by their places.
        floors = {round(x, 3) for x, c in planes(spacer, "X") if near_face + TOL < x < far_face - TOL}
        rows.true("spacer: floors of the two slots, one from each face", len(floors) >= 2, src)
        for end, wall in (("d1", "Z"), ("d2", "Y")):
            for sign in (1, -1):
                rows.true(f"spacer: {end} slot wall {wall}{'+' if sign > 0 else '-'}",
                          any(near_face < c[0] < far_face and sign * c[AXES.index(wall)] > 0 for x, c in planes(spacer, wall)), src)
        for name in ("width W of the spacer slots", "depth G of the spacer slots"):
            gap(rows, name, src)
    else:
        flat(rows, "spacer: G, floor of the slot on the d1 side", spacer, "X", near_face + part.G, src)
        flat(rows, "spacer: G, floor of the slot on the d2 side", spacer, "X", far_face - part.G, src)
        for sign in (1, -1):
            flat(rows, f"spacer: W, d1 slot wall Z{'+' if sign > 0 else '-'}", spacer, "Z", sign * part.W / 2, src,
                 lambda c: near_face < c[0] < near_face + part.G)
            flat(rows, f"spacer: W, d2 slot wall Y{'+' if sign > 0 else '-'}", spacer, "Y", sign * part.W / 2, src,
                 lambda c: far_face - part.G < c[0] < far_face)
    rows.rows.append((GAP, "hub end chamfers, thread helix and pitch", "not printed", "-", "", src, "not modeled; never checked"))
    return rows


def on_no_slit(part, name, face):
    """False for the walls of a clamp slit, which are flat faces beside the bore too: square across the slit, on its side."""
    if part.family not in ("clamp", "rigidclamp"):
        return True
    across, side, sense = (1, 2, 1) if name == "Hub1" else (2, 1, -1)
    if abs(face["plane_normal"][across]) <= .999:
        return True
    return part.family == "clamp" and sense * face["centroid"][side] < 0


def turned_keyway(rows, name, hub, d, b, t, x_hub, src):
    """The MFJCGWK keyway: floor and walls 45 degrees between -Y and +Z."""
    k = math.sqrt(.5)
    out, side = (0.0, -k, k), (0.0, k, k)
    dot = lambda u, v: sum(x * y for x, y in zip(u, v))

    def found(normal, at):
        return any(f.get("plane_normal") and f.get("centroid") and x_hub(f["centroid"]) and abs(dot(f["plane_normal"], normal)) > .999
                   and near(dot(f["centroid"], normal), at) and dot(f["centroid"], out) > 0 for f in hub)

    rows.true(f"{name}: keyway depth t, floor at 45 degrees between -Y and +Z", found(out, d / 2 + t), src, f"{d / 2 + t:g} from the axis")
    for sign in (1, -1):
        rows.true(f"{name}: keyway width b, wall {'+Y +Z' if sign > 0 else '-Y -Z'}", found(side, sign * b / 2), src, f"{b / 2:g} from its middle")


def groove_rows(rows, part, name, hub, outer, into, src):
    """The ring groove and the round hole at the slit end have no printed size: only that the hole is there."""
    axis = "Z" if name == "Hub1" else "Y"
    rows.true(f"{name}: round hole at the slit end, along {axis}",
              any(0 < into * (o[0] - outer) < part.l for v, o, c in cylinders(hub, axis)), src)
    for what in ("ring groove, place, width and diameter", "round hole at the slit end, size and place"):
        gap(rows, f"{name}: {what}", src)


def clamp_rows(rows, part, name, hub, x, src, x_hub):
    """One clamp screw per hub, two on MFJCGWK. d1: slit +Z, screw along Y at z = +A, head +Y. d2: slit -Y, screw along Z at y = -A,
    head -Z. The second MFJCGWK screw is the first turned half around the shaft axis."""
    for turn in ((1, -1) if part.family == "rigidclamp" else (1,)):
        if name == "Hub1":
            along, offset, value, head, slit, up = "Y", 2, turn * part.A, turn, "Y", (lambda c, q=turn: q * c[2] > 0)
        else:
            along, offset, value, head, slit, up = "Z", 1, -turn * part.A, -turn, "Z", (lambda c, q=turn: -q * c[1] > 0)
        where_slit = "" if turn > 0 else " (second slit)"
        for sign in (1, -1):
            rows.true(f"{name}: slit wall {slit}{'+' if sign > 0 else '-'}{where_slit}",
                      any(x_hub(c) and up(c) and sign * c[AXES.index(slit)] > 0 for at, c in planes(hub, slit)), src)
        which = "" if turn > 0 else " (second screw)"
        i = AXES.index(along)
        screw = [(v, c) for v, o, c in cylinders(hub, along) if near(o[0], x) and near(o[offset], value) and c]
        rows.true(f"{name}: M thread side at F and A{which}", any(near(v, part.M) and head * c[i] < 0 for v, c in screw), src,
                  f"diameter {part.M:g}; measured {[round(v, 3) for v, c in screw]}")
        rows.true(f"{name}: clearance and head bore on the other side{which}",
                  len({round(v, 3) for v, c in screw if head * c[i] > 0}) == 2, src, "two round faces on the screw axis")
        for what in ("width of the slit", "clearance, head bore and head seat of the clamp screw"):
            gap(rows, f"{name}: {what}{which}", src)


def _reply(result):
    reply = result[0] if isinstance(result, list) else result
    return reply.get("faces", [])


def check(part, design, out):
    names = ("Hub1", "Hub2", "Spacer")
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}] +
                         [{"command": "model.faces", "params": {"body": n}} for n in names], out, "oldham")
    return evaluate(part, result[0], {n: _reply(r) for n, r in zip(names, result[1:])})
