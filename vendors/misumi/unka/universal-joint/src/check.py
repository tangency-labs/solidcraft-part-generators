"""Spec check of an inserted universal joint against MISUMI 2019 US p.1130, read from data/ (never the design's tables).

The joint axis is X: x = 0 is the left end face of the drawing, x = L (LD) the right one, +Z up on the page and -Y toward the
reader of the front view. Every letter is measured on the feature its extension lines end at. Yokes and cross pins have no printed
size: only the position of the pin axes (the joint centers) is checked, never their shape.
"""
from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 2e-3
BODY = "Joint"
WAY = {(1, 1): "+y", (1, -1): "-y", (2, 1): "+z", (2, -1): "-z"}     # (coordinate, sign) of a side


def near(a, b, tol=TOL):
    return a is not None and abs(a - b) <= tol


def planes(faces, axis, way, value):
    """Centroids of the flat faces at `value` on `axis` whose outward normal points `way` (+1 or -1)."""
    return [f["centroid"] for f in faces if f.get("plane_normal") and f.get("centroid")
            and f["plane_normal"][axis] * way > .999999 and near(f["centroid"][axis], value)]


def cylinders(faces, axis):
    return [c for c in hole_cylinders(faces) if abs(c["axis"][axis]) > .999999]


def keyways(part):
    """(hub name, start and end along X, side of the keyway, side of the second screw)."""
    double = part.joints == 2
    return [("left", 0.0, part.C, (2, 1), (1, 1)),
            ("right", part.length - part.C, part.length, (2, 1) if double else (1, -1), (1, -1) if double else (2, -1))]


def hubs(rows, part, box, faces, src):
    half = part.D / 2
    length = "LD" if part.joints == 2 else "L"
    for name, end, axis, want in (("left end face at x = 0", "min", 0, 0), (f"{length}, right end face", "max", 0, part.length),
                                  ("D at -y", "min", 1, -half), ("D at +y", "max", 1, half),
                                  ("D at -z", "min", 2, -half), ("D at +z", "max", 2, half)):
        rows.num(name, want, ((box or {}).get(end) or [None] * 3)[axis], TOL, src)
    along = [c for c in cylinders(faces, 0) if near(c["origin"][1], 0) and near(c["origin"][2], 0)]
    for name, diameter in (("D, hub diameter", part.D), ("d, bore diameter", part.d)):
        rows.true(name, any(near(2 * c["radius"], diameter) for c in along), src, "H7 nominal" if diameter == part.d else "")
    for hub, x, way in (("left", part.C, -1), ("right", part.length - part.C, 1)):
        bottom = [p for p in planes(faces, 0, way, x) if (p[1] ** 2 + p[2] ** 2) ** .5 < part.d / 2]
        rows.true(f"C, bore depth of the {hub} hub", bool(bottom), src)


def keyway(rows, part, faces, src):
    floor = part.floor
    for hub, a, b, (axis, way), _ in keyways(part):
        where = f"{hub} keyway on {WAY[axis, way]}"
        across = 3 - axis

        def inside(found):
            return [p for p in found if a - TOL <= p[0] <= b + TOL and p[axis] * way > 0]

        rows.true(f"{where}: floor, t above the corner", bool(inside(planes(faces, axis, -way, way * floor))), src)
        for side in (-1, 1):
            wall = inside(planes(faces, across, -side, side * part.b / 2))
            rows.true(f"{where}: b wall at {WAY[across, side]}", bool(wall), src, "JS9 nominal")


def screws(rows, part, threads, src):
    for (hub, a, b, over, other) in keyways(part):
        x = part.E if hub == "left" else part.length - part.E
        for (axis, way), place in ((over, "over the keyway"), (other, "second")):
            name = f"{part.M} of the {hub} hub on {WAY[axis, way]} ({place})"
            found = []
            for t in threads:
                if abs(t["axis"][axis]) > .999999 and near(t["axis_point"][0], x) and near(t["axis_point"][3 - axis], 0):
                    middle = t["axis_point"][axis] + t["axis"][axis] * (t["start"] + t["end"]) / 2
                    if middle * way > 0:
                        found.append(t)
            rows.eq(f"{name}: tapped E from the end face", part.M, found[0].get("designation") if len(found) == 1 else None, src)
    rows.eq("tapped holes in the part", 4, len(threads), src)


def centers(rows, part, faces, src):
    """The pin axes, not their diameter: the screw holes along Y are told apart by their place, E from an end face."""
    found = sorted({round(c["origin"][0], 3) for c in cylinders(faces, 1)
                    if near(c["origin"][2], 0) and not near(c["origin"][0], part.E) and not near(c["origin"][0], part.length - part.E)})
    want = [part.ell] + ([part.ell + part.A] if part.joints == 2 else [])
    rows.eq("joint centers: l from the left end" + (", A apart" if part.joints == 2 else ""),
            ", ".join(f"{v:g}" for v in (round(w, 3) for w in want)), ", ".join(f"{v:g}" for v in found), src)
    rows.num("l, from the right end face to its joint center", part.ell,
             part.length - found[-1] if found else None, TOL, src)


def evaluate(part, measurement, faces, threads):
    """faces: model.faces of the body; threads: model.threads."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", BODY, ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    hubs(rows, part, bodies.get(BODY, {}).get("bbox"), faces, src)
    keyway(rows, part, faces, src)
    screws(rows, part, threads, src)
    centers(rows, part, faces, src)
    rows.rows.append((GAP, "bore of the tapped holes (tap drill)", "not printed", "-", "", src, "appearance, approximate; never checked"))
    for name, spec, why in (("yokes, cross pins and middle body", "not printed", "appearance, approximate"),
                            ("set pins, snap pins, set screws, grooves, chamfers", "no size printed", "left out"),
                            ("angle between the shafts", "0 degrees", "drawn straight"),
                            ("material", part.material, "stated as printed")):
        rows.rows.append((GAP, name, spec, "-", "", src, why + "; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}},
                {"command": "model.faces", "params": {"body": BODY}}]
    result = run_measure(design, commands, out, "universal-joint")
    return evaluate(part, result[0], _reply(result[2], "faces"), _reply(result[1], "threads"))
