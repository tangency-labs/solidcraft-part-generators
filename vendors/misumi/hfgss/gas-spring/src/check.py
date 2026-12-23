"""Spec check of an inserted gas spring or bracket against MISUMI 2019 US p.2560, read from data/ on its own (never the design's tables).

Springs: x along the axis, 0 at the base face of the rod-end tip, lmax at the base face of the cylinder-end tip; studs point down (-z); eye
holes run along y. HFBRA: x along the pin from the mounting face, z up from the lower edge of the plate. HFBRB: x along the plate, y along
the pin (screw head at -y, nut at +y), z up from the mounting face. Every value comes from faces and bounding boxes of the inserted bodies,
never from the parameters given to the recipe. No size of data/appearance.csv is compared: a round face of such a size is only allowed on its
axis, with any diameter, and each is listed as a GAP row, shown and not counted.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .005
AXES = "xyz"
X, Y, Z = 0, 1, 2


def _round(out, body, name, axis, point, diameter):
    """A round face: its axis and the two coordinates of that axis, in x y z order."""
    out[body][name] = (axis, tuple(v for i, v in enumerate(point) if i != axis), diameter / 2)


def _free(free, body, label, axis, point):
    """A round face with an unprinted diameter: its axis only, so the diameter is never compared."""
    free[body].append((label, axis, tuple(v for i, v in enumerate(point) if i != axis)))


def _tip(part, body, u, holes, planes, boxes, free):
    """`u(value)`: x of a distance from the tip's base face, away from the spring."""
    s = part.size

    def box(u0, u1, y, z_low, z_high):
        low, high = sorted((u(u0), u(u1)))
        boxes[body] = ([low, -y, z_low], [high, y, z_high])

    def flat(name, axis, at):
        planes[body][name] = (axis, at)

    _free(free, body, "thread bore diameter", X, (0, 0, 0))
    flat("base face", X, u(0))
    flat("bottom of the thread bore", X, u(s["tap_depth"]))
    if part.tip == "A":
        r = s["body_d"] / 2
        box(0, s["tip_total"], r if part.series == "HFGSS" else s["eye_w"] / 2, -r, r)
        _round(holes, body, "eye hole", Y, (u(s["eye_x"]), 0, 0), s["hole_d"])
        past = s["tip_total"] - s["eye_x"]                                  # the round end passes the two corners and the far point
        end = (past * past + r * r) / (2 * past)
        _round(holes, body, "rounded end", Y, (u(s["tip_total"] - end), 0, 0), 2 * end)
        if part.series == "HFGSS":
            _round(holes, body, "shank", X, (0, 0, 0), s["body_d"])
        for side, sign in (("left", -1), ("right", 1)):
            flat(f"{side} flat of the eye", Y, sign * s["eye_w"] / 2)
            flat(f"{'lower' if sign < 0 else 'upper'} face of the eye", Z, sign * r)
    elif part.tip == "B":
        r, bottom = s["ball_d"] / 2, -s["stud_drop"] - s["stud_l"]
        box(0, s["ball_x"] + r, r, bottom, r)
        _free(free, body, "socket shank diameter", X, (0, 0, 0))
        _round(holes, body, "stud", Z, (u(s["ball_x"]), 0, 0), s["stud_d"])
        _free(free, body, "neck diameter", Z, (u(s["ball_x"]), 0, 0))
        _free(free, body, "flange diameter and thickness", Z, (u(s["ball_x"]), 0, 0))
        flat("underside of the flange", Z, -s["stud_drop"])
        flat("end of the stud", Z, bottom)
    else:
        corner = s["hex_af"] / math.sqrt(3)
        box(0, s["hex_end"] + s["stud_l"], corner, -s["hex_af"] / 2, s["hex_af"] / 2)
        _free(free, body, "socket end diameter and length", X, (0, 0, 0))
        _free(free, body, "neck diameter and hex length", X, (0, 0, 0))
        _round(holes, body, "stud", X, (0, 0, 0), s["stud_d"])
        flat("end of the hex", X, u(s["hex_end"]))
        flat("end of the stud", X, u(s["hex_end"] + s["stud_l"]))
        flat("hex flat below", Z, -s["hex_af"] / 2)
        flat("hex flat above", Z, s["hex_af"] / 2)


def expected(part):
    """(round faces, planes, bounding boxes, round faces of unprinted diameter), each by body."""
    s = part.size
    holes, planes, boxes = ({body: {} for body in part.bodies} for _ in range(3))
    free = {body: [] for body in part.bodies}

    def cylinder_box(body, x0, x1, d):
        boxes[body] = ([x0, -d / 2, -d / 2], [x1, d / 2, d / 2])

    if part.tip:
        lmax, start = s["lmax"], s["lmax"] - s["body_l"]
        cylinder_box("Rod", 0, start, s["rod_d"])
        cylinder_box("Cylinder", start, lmax, s["cyl_d"])
        _round(holes, "Rod", "rod", X, (0, 0, 0), s["rod_d"])
        _round(holes, "Cylinder", "tube", X, (0, 0, 0), s["cyl_d"])
        planes["Rod"]["end at the rod tip"] = (X, 0)
        planes["Rod"]["end in the cylinder"] = (X, start)
        planes["Cylinder"]["rod end of the cylinder"] = (X, start)
        planes["Cylinder"]["closed end of the cylinder"] = (X, lmax)
        _tip(part, "Rod end tip", lambda u: -u, holes, planes, boxes, free)
        _tip(part, "Cylinder end tip", lambda u: lmax + u, holes, planes, boxes, free)
    elif part.series == "HFBRA":
        b, z = "Bracket", s["edge"] + s["hole_rise"]
        tip = s["face"] + s["pin_seat"] + s["pin_end"]
        boxes[b] = ([0, -s["width"] / 2, 0], [tip, s["width"] / 2, s["height"]])
        for side, sign in (("left", -1), ("right", 1)):
            y = sign * s["hole_pitch"] / 2
            _round(holes, b, f"{side} mounting hole", X, (0, y, s["edge"]), s["hole_d"])
            _round(holes, b, f"{side} lower corner", X, (0, y, s["edge"]), 2 * s["edge"])
        _round(holes, b, "top of the plate", X, (0, 0, z), 2 * s["edge"])
        _round(holes, b, "boss", X, (0, 0, z), s["boss_d"])
        _round(holes, b, "pin", X, (0, 0, z), s["pin_d"])
        _free(free, b, "retaining ring diameter and thickness", X, (0, 0, z))
        for name, x in (("mounting face", 0), ("front of the lower plate", s["sheet"]), ("back of the upper plate", s["joggle"]),
                        ("face of the boss", s["face"]), ("inner side of the ring", s["face"] + s["pin_seat"]), ("end of the pin", tip)):
            planes[b][name] = (X, x)
        planes[b]["lower edge"] = (Z, 0)
    else:
        b, h = "Bracket", s["axis_h"]
        half = s["width"] / 2
        boxes[b] = ([-s["length"] / 2, -half - s["head_t"], 0], [s["length"] / 2, -half + s["overall"] - s["head_t"], h + s["top_r"]])
        for side, sign in (("left", -1), ("right", 1)):
            _round(holes, b, f"{side} mounting hole", Z, (sign * s["hole_pitch"] / 2, 0, 0), s["hole_d"])
        for name, d in (("pin", s["pin_d"]), ("top of the walls", 2 * s["top_r"]), ("screw head", s["head_d"])):
            _round(holes, b, name, Y, (0, 0, h), d)
        for name in ("spacer diameter", "washer diameter", "nut height and screw slot depth"):
            _free(free, b, name, Y, (0, 0, h))
        for name, y in (("outer face of the head-side wall", -half), ("inner face of the head-side wall", -s["inner"] / 2),
                        ("inner face of the nut-side wall", s["inner"] / 2), ("outer face of the nut-side wall", half),
                        ("head-side spacer", -s["inner"] / 2 + s["spacer_t"]), ("nut-side spacer", s["inner"] / 2 - s["spacer_t"]),
                        ("under the nut", half + s["collar_t"]), ("face of the screw head", -half - s["head_t"]),
                        ("end of the pin", -half + s["overall"] - s["head_t"])):
            planes[b][name] = (Y, y)
        planes[b]["mounting face"] = (Z, 0)
        planes[b]["top of the plate"] = (Z, s["sheet"])
        for side, sign in (("left", -1), ("right", 1)):
            planes[b][f"{side} side of the screw slot"] = (X, sign * s["slot_w"] / 2)
    return holes, planes, boxes, free


def _same_plane(face, axis, offset):
    n, c = face.get("plane_normal"), face.get("centroid")
    return bool(n and c) and abs(abs(n[axis]) - 1) < 1e-6 and abs(c[axis] - offset) <= TOL


def _cylinder(c):
    axis = max(range(3), key=lambda i: abs(c["axis"][i]))
    return axis, tuple(c["origin"][i] for i in range(3) if i != axis), c["radius"]


def _matches(a, b):
    return a[0] == b[0] and abs(a[2] - b[2]) <= TOL and math.dist(a[1], b[1]) <= TOL


def evaluate(part, measurement, faces):
    """`faces`: body name -> reply list of model.faces."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(sorted(part.bodies)), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    holes, planes, boxes, free = expected(part)
    for name, (low, high) in boxes.items():
        box = bodies.get(name, {}).get("bbox") or {"min": [None] * 3, "max": [None] * 3}
        for i, axis in enumerate(AXES):
            rows.num(f"{name}: lowest {axis}", low[i], box["min"][i], TOL, src)
            rows.num(f"{name}: highest {axis}", high[i], box["max"][i], TOL, src)
        found = [_cylinder(c) for c in hole_cylinders(faces.get(name, []))]
        for label, want in holes[name].items():
            rows.true(f"{name}: {label}", any(_matches(c, want) for c in found), src,
                      f"radius {want[2]:g} along {AXES[want[0]]} at {want[1][0]:g}, {want[1][1]:g}")
        other = [c for c in found if not any(_matches(c, w) for w in holes[name].values())
                 and not any(c[0] == axis and math.dist(c[1], point) <= TOL for _, axis, point in free[name])]
        rows.eq(f"{name}: no other round face", 0, len(other), src)
        for label, (axis, offset) in planes[name].items():
            rows.true(f"{name}: {label}", any(_same_plane(f, axis, offset) for f in faces.get(name, [])), src, f"{AXES[axis]} = {offset:g}")
    unprinted = [f"{name}: {label}" for name in part.bodies for label, _, _ in free[name]]
    if part.series == "HFGSS" and part.tip == "A":
        unprinted.append("tip eyes: where the flats begin")
    for label in unprinted:
        rows.rows.append((GAP, label, "not printed", "-", "", src, "appearance, approximate; never checked"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}]
    commands += [{"command": "model.faces", "params": {"body": n}} for n in part.bodies]
    result = run_measure(design, commands, out, "gas-spring")
    faces = {}
    for i, name in enumerate(part.bodies):
        reply = result[1 + i]
        faces[name] = (reply[0] if isinstance(reply, list) else reply).get("faces", [])
    return evaluate(part, result[0], faces)
