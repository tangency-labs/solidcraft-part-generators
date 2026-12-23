"""Spec check of an inserted ball roller or unit against MISUMI 2019 US pp.1200-1201 (and p.1198), read from data/.

Rollers: the axis is X, x = 0 is the mounting face, the ball points to +x. Units: the frame underside is z = 0, its length is X.
Every letter is measured on the feature its extension lines end at.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING, opening

TOL = 2e-3


def near(a, b, tol=TOL):
    return a is not None and abs(a - b) <= tol


def points(edge):
    found = [edge.get(k) for k in ("start", "mid", "end")]
    return [p for p in found if isinstance(p, (list, tuple)) and len(p) == 3]


def levels(edges, axis, at, radius):
    """Positions along `axis` of the circular edges of this radius about the line through `at` (the two other coordinates)."""
    others = [i for i in range(3) if i != axis]
    found = set()
    for edge in edges:
        p = points(edge)
        if len(p) == 3 and max(math.dist(p[0], q) for q in p) > TOL and all(near(q[axis], p[0][axis]) for q in p) \
                and all(near(math.hypot(q[others[0]] - at[0], q[others[1]] - at[1]), radius) for q in p):
            found.add(round(p[0][axis], 3))
    return sorted(found)


def level(*values):
    return [round(v, 3) for v in sorted(values)]


def planes(faces, axis, way, value):
    """Flat faces at `value` on `axis` whose outward normal points `way` (+1 or -1)."""
    return [f["centroid"] for f in faces if f.get("plane_normal") and f.get("centroid")
            and f["plane_normal"][axis] * way > .999999 and near(f["centroid"][axis], value)]


def box(rows, name, body, low, high, src, note=""):
    found = (body or {}).get("bbox") or {}
    for i, axis in enumerate("xyz"):
        for end, want, way in (("min", low[i], "-"), ("max", high[i], "+")):
            rows.num(f"{name}: {way}{axis} end", want, (found.get(end) or [None] * 3)[i], TOL, src, note)


def seat_range(part):
    """Where the roller body starts and ends along X."""
    face = part.top - part.values.get("stand", part.values.get("F1"))
    if part.design == "stud-roller":
        return -part.stud_len, face
    if part.design == "flange-roller":
        return -part.dome_h, face
    return 0.0, face


def half_widths(part):
    if part.part_type == "BCHY":
        return part.flange_d / 2, part.flange_w / 2
    if part.design == "press-roller":
        half = part.core_d / 2
    elif part.design == "flange-roller":
        half = part.flange_d / 2
    else:
        half = max(part.core_d, part.flange_d) / 2
    return half, half


def circles(part):
    """(what, diameter, where its edges are along X) of the roller body."""
    face = seat_range(part)[1]
    if part.design == "flange-roller":
        return [("D, the flange", part.flange_d, (0, part.F2)), ("D1, the lip", part.nose_d, (part.F2, face)),
                ("B, the dome", part.B, (0,))]
    found = []
    if part.design == "press-roller":
        inner = part.flange_t if part.part_type == "BCHY" else 0
        found.append(("D, the body" if part.part_type == "BCHW" else "D1, the body", part.core_d, (inner, part.core_len)))
        found.append(("D1, the lip" if part.part_type == "BCHW" else "D2, the lip", part.nose_d, (part.core_len, face)))
    elif part.part_type == "BCHH":
        found.append(("B, the can", part.core_d, (0, part.flange_x)))
        found.append(("D, the flange", part.flange_d, (part.flange_x, part.flange_x + part.flange_t)))
        found.append(("D1, the lip", part.nose_d, (part.flange_x + part.flange_t, face)))
    else:
        found.append(("D, the body", part.core_d, (0, part.core_len)))
        if part.nose_len:
            found.append(("D1, the lip", part.nose_d, (part.core_len, face)))
    return found


def holes(part):
    """(offset of the hole axis from the middle along Y, diameter, far face) of the two mounting holes."""
    if part.part_type == "BCHY":
        return [(s * part.P / 2, part.hole_d, part.flange_t) for s in (-1, 1)]
    if part.design == "flange-roller":
        return [(s * part.hole_pitch / 2, part.hole_d, part.F2) for s in (-1, 1)]
    return []


# Sizes the page does not print, scaled from its drawing (data/scaled.csv): the rows that rest on one say so.
SCALED_IN = {"BCHT": " (body length scaled)", "BCHH": " (flange thickness scaled)",
             "BCHY": " (flange width, flange thickness and hole diameter scaled)"}


def roller(rows, part, bodies, faces, edges, threads, src):
    mark = SCALED_IN.get(part.part_type, "")
    low, high = seat_range(part)
    half_y, half_z = half_widths(part)
    half = part.d / 2
    box(rows, "ball d, top at the printed height", bodies.get("Ball"), (part.top - part.d, -half, -half), (part.top, half, half), src)
    box(rows, "body and its stud or dome" + mark, bodies.get("Roller"), (low, -half_y, -half_z), (high, half_y, half_z), src)
    body, sharp = edges.get("Roller", []), faces.get("Roller", [])
    for what, diameter, at in circles(part):
        rows.true(f"{what} {diameter:g}{mark}", levels(body, 0, (0, 0), diameter / 2) == level(*at), src)
    rows.true("the opening the ball stands out of", levels(body, 0, (0, 0), opening(part)) == level(high), src,
              "the circle of the ball in the lip face")
    wanted = holes(part)
    for y, diameter, far in wanted:
        rows.true(f"mounting hole at y {'+' if y > 0 else '-'}{abs(y):g}{mark}",
                  levels(body, 0, (y, 0), diameter / 2) == level(0, far), src)
    stud = part.design == "stud-roller"
    rows.eq("threads", 1 if stud else 0, len(threads), src)
    if stud:
        rows.eq("stud thread", part.thread, threads[0].get("designation") if len(threads) == 1 else None, src)
        bottom = -part.stud_len + DRAWING["slot_depth"]
        width = DRAWING["slot_w"] / 2
        found = bool(planes(sharp, 0, -1, bottom)) and bool(planes(sharp, 1, 1, -width)) and bool(planes(sharp, 1, -1, width))
        rows.eq("slot in the stud end", bool(part.slot), found, src)


def unit(rows, part, bodies, faces, edges, threads, src):
    width, height = part.width, part.height
    frame = edges.get("Frame", [])
    box(rows, "frame", bodies.get("Frame"), (0, -width / 2, 0), (part.L, width / 2, height), src)
    xs = [part.end + part.pitch * i for i in range(part.rollers)]
    for x in xs:
        rows.true(f"roller bore at x {x:g}", levels(frame, 2, (x, 0), part.bore / 2) == level(0, height), src)
    step = height - part.cbore_depth
    for x in part.holes:
        for way, y in (("-", -part.hole_span / 2), ("+", part.hole_span / 2)):
            rows.true(f"6 hole at x {x:g}, y {way}", levels(frame, 2, (x, y), part.hole_d / 2) == level(0, step), src)
            rows.true(f"9.5 counterbore 15 deep from the top at x {x:g}, y {way}",
                      levels(frame, 2, (x, y), part.cbore_d / 2) == level(step, height), src)
    cylinders = hole_cylinders(faces.get("Frame", []))
    rows.eq("mounting holes", 2 * len(part.holes), sum(near(c["radius"], part.hole_d / 2) for c in cylinders), src)
    rows.eq("roller bores", part.rollers, sum(near(c["radius"], part.bore / 2) for c in cylinders), src)
    if part.part_type == "BUHL":
        rows.eq("stud threads", ", ".join([f"M{part.stud_d:g}"] * part.rollers),
                ", ".join(str(t.get("designation")) for t in threads), src, "M of BCHL16, p.1198")
    else:
        rows.eq("threads", 0, len(threads), src)
    half = part.d / 2
    for i, x in enumerate(xs, 1):
        box(rows, f"ball {i}", bodies.get(f"Ball{i}"), (x - half, -half, part.overall - part.d), (x + half, half, part.overall), src)
        body = bodies.get(f"Roller{i}")
        ball = (bodies.get(f"Ball{i}") or {}).get("bbox") or {}
        tops = [((b.get("max") or [None] * 3)[2]) for b in (ball, (body or {}).get("bbox") or {})]
        rows.num(f"roller {i}, ball stands L1 out", part.stand, None if None in tops else tops[0] - tops[1], TOL, src)
        if part.part_type == "BUHL":
            corner = part.S / math.sqrt(3)
            box(rows, f"roller {i}, hex S and H with stud L", body, (x - part.S / 2, -corner, height - part.stud_len),
                (x + part.S / 2, corner, height + part.H), src)
            rows.true(f"roller {i}, stud M", level(height - part.stud_len) == levels(edges.get(f"Roller{i}", []), 2, (x, 0),
                                                                                part.stud_d / 2)[:1], src)
        else:
            wide = part.flange_d / 2
            box(rows, f"roller {i}, flange D H and body L", body, (x - wide, -wide, height - part.body_len),
                (x + wide, wide, height + part.flange_t), src)
            rows.true(f"roller {i}, body D1",
                      levels(edges.get(f"Roller{i}", []), 2, (x, 0), part.body_d / 2) == level(height - part.body_len, height), src)


def names(part):
    if part.design.startswith("unit"):
        return ["Frame"] + [f"{kind}{i}" for i in range(1, part.rollers + 1) for kind in ("Roller", "Ball")]
    return ["Roller", "Ball"]


def evaluate(part, measurement, faces, edges, threads):
    """faces and edges: {body: model.faces / model.edges of it}; threads: model.threads."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(sorted(names(part))),
            ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    if part.design.startswith("unit"):
        unit(rows, part, bodies, faces, edges, threads, src)
    else:
        roller(rows, part, bodies, faces, edges, threads, src)
    for name, spec, why in (("sub balls, spacer, spring, rounded edges and seams", "no size printed", "appearance, approximate"),
                            ("material and allowable load", f"{part.material}; {part.load:g} N", "stated as printed")):
        rows.rows.append((GAP, name, spec, "-", "", src, why + "; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    bodies = names(part)
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}]
    commands += [{"command": c, "params": {"body": n}} for n in bodies for c in ("model.faces", "model.edges")]
    result = run_measure(design, commands, out, part.design)
    faces = {n: _reply(result[2 + 2 * i], "faces") for i, n in enumerate(bodies)}
    edges = {n: _reply(result[3 + 2 * i], "edges") for i, n in enumerate(bodies)}
    return evaluate(part, result[0], faces, edges, _reply(result[1], "threads"))
