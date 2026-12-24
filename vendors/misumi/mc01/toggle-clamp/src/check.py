"""Spec check of an inserted toggle clamp against MISUMI 2019 US p.1780-1781 and p.1790-1791, read from data/ on its own.

Z up from the underside of the base, X along the arm: the arm tip at the lowest X, the handle toward +X. Every row measures signed
positions of faces, round faces and bounding boxes of the inserted bodies, so a mirrored clamp or swapped letters fail. A flat or a round
face counts only inside the region of its feature. Sizes named in the column `scaled` are readings of the drawing and sizes in `reference`
are printed in parentheses: both are GAP rows, shown and never counted.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .005


class Out:
    """The rows of one clamp: a value that hangs on a scaled or reference column becomes a GAP row."""

    def __init__(self, part, src):
        s = part.size
        self.rows, self.src = Rows(), src
        self.soft = {n: "read from the drawing, not printed; never checked" for n in str(s["scaled"] or "").split(";") if n}
        self.soft |= {n: "printed in parentheses, a reference dimension; never checked" for n in str(s["reference"] or "").split(";") if n}

    def why(self, columns):
        return next((self.soft[c] for c in columns if c in self.soft), None)

    def num(self, name, spec, got, columns, note=""):
        if why := self.why(columns):
            self.rows.rows.append((GAP, name, f"{spec:g}", "-" if got is None else f"{got:g}", "", self.src, why))
        else:
            self.rows.num(name, spec, got, TOL, self.src, note)

    def true(self, name, cond, columns, note=""):
        if why := self.why(columns):
            self.rows.rows.append((GAP, name, "yes", "yes" if cond else "no", "", self.src, why))
        else:
            self.rows.true(name, cond, self.src, note)


def flat(faces, axis, at, region=None):
    """A plane face normal to `axis` at coordinate `at` whose centroid lies in `region`: {axis index: (low, high)}."""
    for face in faces:
        n, c = face.get("plane_normal"), face.get("centroid")
        if not (n and c) or abs(abs(n[axis]) - 1) > 1e-6 or abs(c[axis] - at) > TOL:
            continue
        if all(low - TOL <= c[i] <= high + TOL for i, (low, high) in (region or {}).items()):
            return True
    return False


def rounds(faces):
    """(axis index, the two other coordinates of the axis, radius) of every cylindrical face."""
    out = []
    for c in hole_cylinders(faces):
        axis = max(range(3), key=lambda i: abs(c["axis"][i]))
        out.append((axis, tuple(c["origin"][i] for i in range(3) if i != axis), c["radius"]))
    return out


def has_round(found, axis, at, radius):
    return any(a == axis and abs(r - radius) <= TOL and math.dist(p, at) <= TOL for a, p, r in found)


def box_of(bodies, name):
    return bodies.get(name, {}).get("bbox") or {"min": [None] * 3, "max": [None] * 3}


def arm_rows(out, part, faces, found, tip, half):
    """The arm ahead of the base: its two faces, its sides, the slot or the hole."""
    s = part.size
    ahead = {0: (tip, 0)}
    out.true("arm underside at its printed height", flat(faces, 2, s["arm_z"], ahead), ["arm_z"], f"z = {s['arm_z']:g}")
    out.true("arm top face, thickness above the underside", flat(faces, 2, s["arm_z"] + s["arm_t"], ahead), ["arm_z", "arm_t"],
             f"z = {s['arm_z'] + s['arm_t']:g}")
    out.true("arm tip end face", flat(faces, 0, tip, {2: (s["arm_z"], s["arm_z"] + s["arm_t"])}), ["reach"], f"x = {tip:g}")
    for text, side in (("near", -1), ("far", 1)):
        out.true(f"arm width, {text} side", flat(faces, 1, side * s["arm_w"] / 2, ahead), ["arm_w"])


def slot_rows(out, part, faces, found, ends, columns):
    """`ends`: the X of the outer and of the inner slot end center; one value for a round hole."""
    s = part.size
    r = s["slot_w"] / 2
    if len(ends) == 1:
        out.true("arm hole for the spindle", has_round(found, 2, (ends[0], 0), r), ["slot_w", "spindle_x"],
                 f"diameter {s['slot_w']:g} at x = {ends[0]:g}")
        return
    for name, x, extra in (("outer", ends[0], columns[0]), ("inner", ends[1], columns[1])):
        out.true(f"arm slot, {name} end", has_round(found, 2, (x, 0), r), ["slot_w"] + extra, f"center x = {x:g}, radius {r:g}")
    out.num("arm slot, distance between the end centers", s["slot_len"], _between(found, r, ends), ["slot_len"])
    for text, side in (("near", -1), ("far", 1)):
        out.true(f"arm slot width, {text} wall", flat(faces, 1, side * r, {0: (ends[0] - r, ends[1] + r), 2: (s["arm_z"], s["arm_z"] + s["arm_t"])}),
                 ["slot_w"])


def _between(found, r, ends):
    """Distance between the two vertical arm round faces of the slot radius on the center line."""
    xs = sorted(p[0] for a, p, radius in found if a == 2 and abs(radius - r) <= TOL and abs(p[1]) <= TOL and ends[0] - TOL <= p[0] <= ends[1] + TOL)
    return xs[-1] - xs[0] if len(xs) > 1 else None


def flange_rows(out, part, bodies, faces):
    s = part.size
    found = rounds(faces)
    half, half_y, t = s["base_w"] / 2, s["base_d"] / 2, s["base_t"]
    tip = -(half + s["reach"])
    box = box_of(bodies, "Main")
    top = s["grip_z1"] if s["style"] == "vertical" else s["block_top"]
    out.num("underside of the base", 0, box["min"][2], [])
    out.num("handle top height" if s["style"] == "vertical" else "pivot height, top of the linkage", top, box["max"][2],
            ["grip_z1"] if s["style"] == "vertical" else ["block_top"])
    out.num("arm tip, reach ahead of the base edge", tip, box["min"][0], ["reach"])
    out.num("base depth, lowest y", -half_y, box["min"][1], [])
    out.num("base depth, highest y", half_y, box["max"][1], [])
    if s["style"] == "horizontal":
        out.num("overall length from the arm tip", s["overall"], None if box["max"][0] is None else box["max"][0] - box["min"][0], ["overall"])
    plate = {2: (0, t)}
    for name, x in (("base edge on the arm side", -half), ("base edge on the far side", half)):
        out.true(name, flat(faces, 0, x, plate), ["base_w"], f"x = {x:g}")
    out.true("base top face, plate thickness", flat(faces, 2, t), ["base_t"], f"z = {t:g}")
    r = s["hole_w"] / 2
    for row, sy in (("near", -1), ("far", 1)):
        y = sy * s["py"] / 2
        for column, sx in (("arm side", -1), ("handle side", 1)):
            name = f"base {'slot' if s['holes'] == 'slot' else 'hole'}, {row} row, {column}"
            outer = sx * s["px_out"] / 2
            out.true(f"{name}: outer round end" if s["holes"] == "slot" else name, has_round(found, 2, (outer, y), r), ["px_out", "py", "hole_w"],
                     f"center {outer:g}, {y:g}, radius {r:g}")
            if s["holes"] != "slot":
                continue
            inner = sx * s["px_in"] / 2
            out.true(f"{name}: inner round end", has_round(found, 2, (inner, y), r), ["px_in", "py", "hole_w"], f"center {inner:g}, {y:g}")
            region = {0: tuple(sorted((inner, outer))), 2: (0, t)}
            for text, side in (("lower", -1), ("upper", 1)):
                out.true(f"{name}: {text} wall", flat(faces, 1, y + side * r, region), ["hole_w", "py"])
    arm_rows(out, part, faces, found, tip, half)
    if s["slot_len"]:
        inner = -(half + s["slot_in"])
        slot_rows(out, part, faces, found, [inner - s["slot_len"], inner], [["slot_in", "slot_len"], ["slot_in"]])
    else:
        slot_rows(out, part, faces, found, [-(half + s["spindle_x"])], [])


def straight_rows(out, part, bodies, faces):
    s = part.size
    found = rounds(faces)
    half, t, gap = s["base_w"] / 2, s["plate_t"], s["gap"]
    tip = -(half + s["reach"])
    box = box_of(bodies, "Main")
    out.num("underside of the side plates", 0, box["min"][2], [])
    out.num("handle top height", s["grip_z1"], box["max"][2], ["grip_z1"])
    out.num("arm tip, reach ahead of the plate edge", tip, box["min"][0], ["reach"])
    if s["to_right"]:
        out.num("arm tip to the far end of the side plate tab", tip + s["to_right"], box["max"][0], [])
    else:
        out.num("plate edge on the far side", half, box["max"][0], [])
    if s["to_left"]:
        out.true("tab end, its printed distance from the far plate edge", flat(faces, 0, half - s["to_left"], {2: (s["tab_z0"], s["tab_z1"])}), [])
    low = {2: (0, s["arm_z"])}
    for name, x in (("side plate edge on the arm side", -half), ("side plate edge on the far side", half)):
        out.true(name, flat(faces, 0, x, low), ["base_w"], f"x = {x:g}")
    for text, side in (("near", -1), ("far", 1)):
        for face, y in (("inner", side * gap / 2), ("outer", side * (gap / 2 + t))):
            out.true(f"{text} side plate, {face} face", flat(faces, 1, y, low), ["gap", "plate_t"], f"y = {y:g}")
    for name, sx in (("arm side", -1), ("handle side", 1)):
        x = sx * s["hole_px"] / 2
        out.true(f"mounting hole, {name}", has_round(found, 1, (x, s["hole_z"]), s["hole_d"] / 2), ["hole_px", "hole_z", "hole_d"],
                 f"x = {x:g}, z = {s['hole_z']:g}, diameter {s['hole_d']:g}")
    arm_rows(out, part, faces, found, tip, half)
    outer = tip + s["slot_out"]
    slot_rows(out, part, faces, found, [outer, outer + s["slot_len"]], [["slot_out"], ["slot_out", "slot_len"]])


def spindle_rows(out, part, bodies, faces, threads):
    s = part.size
    x = -(s["base_w"] / 2 + s["spindle_x"])
    d = s["thread_d"]
    box = box_of(bodies, "Spindle")
    out.true("spindle axis", has_round(rounds(faces), 2, (x, 0), d / 2), ["spindle_x"], f"x = {x:g}, y = 0")
    out.num("spindle stud top", s["stud_top"], box["max"][2], ["stud_top"])
    low = None if box["min"][2] is None else box["min"][2]
    if s.get("tip") == "none":
        out.num("spindle lower end, no pad", s["tip_bottom"] + s["tip_h"], low, ["tip_h"])
    elif s["spindle_len"]:
        out.num("spindle length, pad or head to stud top", s["spindle_len"], None if low is None else box["max"][2] - low, [])
        out.num("spindle lower end above the base", s["tip_bottom"], low, ["tip_bottom"])
    else:
        out.num("spindle head or pad bottom above the base", s["tip_bottom"], low, ["tip_bottom"])
    name = str(threads[0].get("designation", "")).replace(" ", "").upper() if len(threads) == 1 else ""
    pitch = {4: "0.7", 5: "0.8", 6: "1", 8: "1.25", 10: "1.5"}[d]
    out.true(f"one thread M{d} x {pitch} on the spindle", name.split("-")[0] in (f"M{d}", f"M{d}X{pitch}"), [], f"the thread reads {name or '-'}")


def evaluate(part, measurement, faces, threads):
    """`faces`: body name -> reply list of model.faces; `threads`: the reply list of model.threads."""
    out = Out(part, f"{part.source} 2019 US p.{part.page}")
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    out.rows.eq("closed bodies", "Main, Spindle", ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), out.src)
    (straight_rows if part.straight else flange_rows)(out, part, bodies, faces.get("Main", []))
    spindle_rows(out, part, bodies, faces.get("Spindle", []), threads)
    for label in ("uprights, pivot block and handle grip", "spindle head or rubber pad", "plate corners and bends"):
        out.rows.rows.append((GAP, label, "not printed", "-", "", out.src, "appearance, approximate; never checked"))
    return out.rows


def _reply(result, key):
    return (result[0] if isinstance(result, list) else result).get(key, [])


def check(part, design, out):
    bodies = ("Main", "Spindle")
    commands = [{"command": "inspect.measure", "params": {}}]
    commands += [{"command": "model.faces", "params": {"body": n}} for n in bodies]
    commands += [{"command": "model.threads", "params": {}}]
    result = run_measure(design, commands, out, "toggle-clamp")
    faces = {n: _reply(result[1 + i], "faces") for i, n in enumerate(bodies)}
    return evaluate(part, result[0], faces, _reply(result[-1], "threads"))
