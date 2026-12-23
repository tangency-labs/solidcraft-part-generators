"""Spec check of an inserted ATP pulley against the values of 2019 US p.1360.

The pulley lies along X: the near end at x = 0, the toothed body to x = W, the hub of the B and D shapes from W to the far end L.
Every surface is expected at its own place and side: the plane faces across the axis by position and the side they face, the coaxial
cylinders by diameter and the middle of their length, the tapped holes by position and the angle between them. The teeth, the slant of
the flange rim, the end of the shoulder E inside W and the drill diameter of the tapped holes are appearance and are never checked.
"""
import math

from runtime.check import GAP, Rows, run_measure, uniq

TOL = .005


def expected_cylinders(part):
    """(name, diameter, x from, x to, position checked) of every coaxial surface."""
    w, end, out = part.width_w, part.overall, []
    start = max(part.near_h, part.near2_h)
    pierced = bool(part.thread)         # a tapped hole takes an off-center piece out of the surface it opens through
    out.append(("d shaft bore", part.bore, start, end - part.far_h, not pierced))
    if part.near_d:
        out.append(("near end step diameter" + (" (Q)" if part.spec in ("Y", "WB") else " (Z)"), part.near_d, 0, part.near_h, True))
    if part.near2_d:
        out.append(("second step diameter from the near end (R)", part.near2_d, part.near_h, part.near2_h, True))
    if part.far_d:
        out.append(("far end step diameter" + (" (R)" if part.spec == "Y" else " (Z)"), part.far_d, end - part.far_h, end, True))
    if part.shape == "D":
        h = part.recess_h
        out.append(("O.D. outside diameter", part.od, 0, w, True))
        out.append(("E recess diameter, near face", part.shoulder_e, 0, h, True))
        out.append(("E recess diameter, far face", part.shoulder_e, w - h, w, True))
        out.append(("D hub in the near recess", part.hub_d, 0, h, True))
        out.append(("D hub, far recess and hub to L", part.hub_d, w - h, end, not pierced))
        return out
    m, t = 2.5, part.flange_t
    out.append(("O.D. outside diameter", part.od, m, w - m, not pierced or part.shape != "A"))
    out.append(("F near flange diameter", part.flange_f, m - t, m, True))
    out.append(("F far flange diameter", part.flange_f, w - m, w - m + t, True))
    out.append(("E near shoulder diameter", part.shoulder_e, 0, m - t, True))
    out.append(("E far shoulder diameter", part.shoulder_e, w - m + t, w, True))
    if part.shape == "B":
        out.append(("D hub diameter, on the far side", part.hub_d, w, end, not pierced))
    return out


def expected_planes(part):
    """(name, x, the side it faces) of every plane face across the axis."""
    w, end = part.width_w, part.overall
    out = [("near end", 0, -1), ("far end (W, or L past the hub)", end, 1)]
    if part.near_h:
        out.append(("floor of the near step, at J or S from the near end", part.near_h, -1))
    if part.near2_h:
        out.append(("floor of the second step, at S + T from the near end", part.near2_h, -1))
    if part.far_h:
        out.append(("floor of the far step, at J or T from the far end", end - part.far_h, 1))
    if part.shape == "D":
        out += [("near recess floor, H deep", part.recess_h, -1), ("far recess floor, H deep", w - part.recess_h, 1),
                ("far face of the toothed body at W", w, 1)]
    else:
        m, t = 2.5, part.flange_t
        out += [("near flange outer face", m - t, -1), ("near flange inner face, 2.5 in", m, 1),
                ("far flange inner face, 2.5 in from W", w - m, -1), ("far flange outer face", w - m + t, 1)]
        if part.shape == "B":
            out.append(("face of the toothed body where the hub starts, at W", w, 1))
    return out


def surfaces(faces):
    """The coaxial cylinders, the radial cylinders and the planes across X of a model.faces reply."""
    coaxial, radial, planes = [], [], []
    for face in faces:
        cylinder, normal, at = face.get("cylinder"), face.get("plane_normal"), face.get("centroid")
        if cylinder and at:
            along = abs(cylinder["axis"][0]) / math.hypot(*cylinder["axis"])
            (coaxial if along > .999 else radial).append((2 * cylinder["radius"], at, cylinder["axis"]))
        elif normal and at and abs(normal[0]) > .999:
            planes.append((at[0], 1 if normal[0] > 0 else -1))
    return coaxial, radial, planes


def side_planes(faces):
    """(axis 1 = Y or 2 = Z, centroid) of the flat faces whose normal is across the pulley axis."""
    out = []
    for face in faces:
        normal, at = face.get("plane_normal"), face.get("centroid")
        if normal and at:
            out += [(axis, at) for axis in (1, 2) if abs(normal[axis]) > .999]
    return out


def keyway(rows, part, faces, holes, src):
    """The keyway of the N bore: toward +Z, under one of the tapped holes."""
    flat = side_planes(faces)
    if not part.key_b:
        rows.eq("no keyway", 0, len(flat), src)
        return
    floor = [at[2] for axis, at in flat if axis == 2]
    walls = sorted(at[1] for axis, at in flat if axis == 1 and at[2] > 0)
    rows.eq("keyway floor and two walls", 3, len(flat), src)
    rows.num("t keyway floor above the bore center line (+Z)", part.bore / 2 + part.key_t, floor[0] if len(floor) == 1 else None, TOL,
             "European p.1498")
    rows.num("b keyway width", part.key_b, walls[-1] - walls[0] if len(walls) == 2 else None, TOL, "European p.1498")
    rows.num("middle of the keyway", 0, (walls[-1] + walls[0]) / 2 if len(walls) == 2 else None, TOL, src)
    rows.num("angle of the tapped hole over the keyway", 0, min((abs((h + 180) % 360 - 180) for h in holes), default=None), .1, src)


def nearest(values, want):
    return min(values, key=lambda v: abs(v - want), default=None)


def evaluate(part, measurement, faces):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed pulley body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    largest = max(part.od, part.flange_f, part.hub_d)
    rows.num("x of the near end", 0, lo[0] if lo else None, TOL, src)
    rows.num("overall length (W, or L with the hub on the far side)", part.overall, hi[0] - lo[0] if lo and hi else None, TOL, src)
    for axis, name in ((1, "largest diameter (Y)"), (2, "largest diameter (Z)")):
        rows.num(name, largest, hi[axis] - lo[axis] if lo and hi else None, TOL, src)
    coaxial, radial, planes = surfaces(faces)
    wanted = expected_cylinders(part)
    for name, diameter, start, stop, placed in wanted:
        same = [at[0] for d, at, _ in coaxial if abs(d - diameter) <= TOL]
        rows.num(name, diameter, diameter if same else nearest([d for d, *_ in coaxial], diameter), TOL, src)
        if placed:
            rows.num("x of the middle of: " + name, (start + stop) / 2, nearest(same, (start + stop) / 2), TOL, src)
    printed = [d for _, d, *_ in wanted]

    def shown(d):
        # an inch bore such as 47.625 is halfway between two roundings: take the expected diameter it matches before rounding
        same = nearest(printed, d)
        return round(same if abs(same - d) <= TOL else d, 2)
    rows.eq("coaxial diameters", sorted({shown(d) for d in printed}), sorted({shown(d) for d, *_ in coaxial}), src)
    for name, x, side in expected_planes(part):
        rows.num("x of the " + name, x, nearest([p for p, s in planes if s == side], x), TOL, src, "faces %+d X" % side)
    rows.eq("plane faces across the axis (position, side)", sorted({(round(x, 2) + 0, s) for _, x, s in expected_planes(part)}),
            sorted({(round(x, 2) + 0, s) for x, s in planes}), src)
    holes = uniq([math.degrees(math.atan2(at[1], at[2])) for _, at, _ in radial], tol=1)
    rows.eq("tapped holes" + (f" ({part.thread})" if part.thread else ""), 2 if part.thread else 0, len(holes), src)
    if part.thread:
        side = {"A": "W / 2", "B": "8 from the far end", "D": "15 from the far end"}[part.shape]
        for index, (_, at, _axis) in enumerate(radial):
            rows.num(f"x of tapped hole face {index + 1} ({side})", part.screw_x, at[0], TOL, src)
        gap = abs(holes[1] - holes[0]) if len(holes) == 2 else None
        rows.num("angle between the two tapped holes", 120, min(gap, 360 - gap) if gap is not None else None, .1, src)
    keyway(rows, part, faces, holes, src)
    rows.rows.append((GAP, "teeth, flange rim slant, shoulder end, drill of the tapped holes", "not printed", "-", "", src,
                      "appearance, approximate; never checked"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}}]
    result = run_measure(design, commands, out, "timing-pulley")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
