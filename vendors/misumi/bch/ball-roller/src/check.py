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


def diameter_at(edges, axis, at, where, want):
    """The diameter nearest to `want` of the circular edges about the line through `at` at `where` along `axis`, None without any."""
    others = [i for i in range(3) if i != axis]
    radii = {round(math.hypot(p[0][others[0]] - at[0], p[0][others[1]] - at[1]), 4) for p in map(points, edges) if p and near(p[0][axis], where)}
    return min((2 * r for r in radii if any(near(v, where) for v in levels(edges, axis, at, r))), key=lambda d: abs(d - want), default=None)


def stud_rows(rows, name, edges, threads, axis, at, free, root, size, src):
    """The stud about the line through `at`: M at its free end, and that M and the thread go on to the root. The page prints the length of the
    stud, but draws a turned relief at its root without a size, which we leave out: the rows for the root and for the reach of the thread
    compare with our drawing, GAP rows and never a catalog PASS. A thinner root and a thread that stops short of an end fail them."""
    others = [i for i in range(3) if i != axis]
    rows.num(f"{name}: M diameter at the free end", size, diameter_at(edges, axis, at, free, size), TOL, src)
    why = "our simplification: the relief at the root is drawn without a size and left out; compared with our drawing, not the catalog; "
    shank = diameter_at(edges, axis, at, root, size)
    rows.rows.append((GAP if near(shank, size) else False, f"{name}: M diameter at the root", f"{size:g}", "-" if shank is None else f"{shank:.4f}",
                      f"+-{TOL:g}", src, why + "another diameter fails"))
    spans = [sorted(t["axis_point"][axis] + t["axis"][axis] * t[end] for end in ("start", "end")) for t in threads
             if abs(t["axis"][axis]) > .999999 and all(near(t["axis_point"][i], c) for i, c in zip(others, at))]
    span = spans[0] if len(spans) == 1 else None
    right = span is not None and near(span[0], free, .01) and near(span[1], root, .01)
    rows.rows.append((GAP if right else False, f"{name}: thread from the free end to the root", f"{free:g} to {root:g}",
                      f"{span[0]:.3f} to {span[1]:.3f}" if span else "-", "+-0.01", src, why + "a thread that stops short fails"))


def level(*values):
    return [round(v, 3) for v in sorted(values)]


def planes(faces, axis, way, value):
    """Flat faces at `value` on `axis` whose outward normal points `way` (+1 or -1)."""
    return [f["centroid"] for f in faces if f.get("plane_normal") and f.get("centroid")
            and f["plane_normal"][axis] * way > .999999 and near(f["centroid"][axis], value)]


def box(rows, name, body, low, high, src, note="", skip=()):
    found = (body or {}).get("bbox") or {}
    for i, axis in enumerate("xyz"):
        if axis in skip:
            continue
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
        inner = None if part.part_type == "BCHY" else 0
        found.append(("D, the body" if part.part_type == "BCHW" else "D1, the body", part.core_d, (inner, part.core_len)))
        found.append(("D1, the lip" if part.part_type == "BCHW" else "D2, the lip", part.nose_d, (part.core_len, face)))
    elif part.part_type == "BCHH":
        found.append(("B, the can", part.core_d, (0, None)))
        found.append(("D, the flange", part.flange_d, (None, part.flange_x + part.flange_t)))
        found.append(("D1, the lip", part.nose_d, (part.flange_x + part.flange_t, face)))
    else:
        found.append(("D, the body", part.core_d, (0, None if part.part_type == "BCHT" else part.core_len)))
        if part.nose_len:
            found.append(("D1, the lip", part.nose_d, (None, face)))
    return found


def fits(found, want):
    """The positions of the edges; None stands for one the page does not print, which may lie anywhere."""
    return len(found) == len(want) and all(w is None or near(f, w) for f, w in zip(found, want))


def hole_by_place(edges, y):
    """A round hole opening on the mounting face about (y, 0), whatever its size."""
    radii = {round(math.hypot(p[0][1] - y, p[0][2]), 3) for p in map(points, edges) if p}
    return any(0 in levels(edges, 0, (y, 0), radius) for radius in radii if 0 < radius < abs(y) / 2)


def holes(part):
    """(offset of the hole axis from the middle along Y, diameter, far face) of the two mounting holes; None where not printed."""
    if part.part_type == "BCHY":
        return [(s * part.P / 2, None, None) for s in (-1, 1)]
    if part.design == "flange-roller":
        return [(s * part.hole_pitch / 2, part.hole_d, part.F2) for s in (-1, 1)]
    return []


# Sizes the page does not print (data/scaled.csv): never compared.
SCALED = {"BCHT": ("length of the D body",), "BCHH": ("thickness of the flange",),
          "BCHY": ("flange width", "flange thickness", "diameter of the mounting holes")}


def roller(rows, part, bodies, faces, edges, threads, src):
    low, high = seat_range(part)
    half_y, half_z = half_widths(part)
    half = part.d / 2
    box(rows, "ball d, top at the printed height", bodies.get("Ball"), (part.top - part.d, -half, -half), (part.top, half, half), src)
    box(rows, "body and its stud or dome", bodies.get("Roller"), (low, -half_y, -half_z), (high, half_y, half_z), src,
        skip=("z",) if part.part_type == "BCHY" else ())
    body, sharp = edges.get("Roller", []), faces.get("Roller", [])
    for what, diameter, at in circles(part):
        rows.true(f"{what} {diameter:g}", fits(levels(body, 0, (0, 0), diameter / 2), at), src)
    rows.true("the opening the ball stands out of", levels(body, 0, (0, 0), opening(part)) == level(high), src,
              "the circle of the ball in the lip face")
    wanted = holes(part)
    for y, diameter, far in wanted:
        rows.true(f"mounting hole at y {'+' if y > 0 else '-'}{abs(y):g}",
                  hole_by_place(body, y) if diameter is None else levels(body, 0, (y, 0), diameter / 2) == level(0, far), src)
    for name in SCALED.get(part.part_type, ()):
        rows.rows.append((GAP, name, "not printed", "-", "", src, "scaled from the drawing; never checked"))
    stud = part.design == "stud-roller"
    rows.eq("threads", 1 if stud else 0, len(threads), src)
    if stud:
        rows.eq("stud thread", part.thread, threads[0].get("designation") if len(threads) == 1 else None, src)
        stud_rows(rows, "stud", body, threads, 0, (0, 0), -part.stud_len, 0, float(part.thread[1:]), src)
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
            stud_rows(rows, f"roller {i}, stud", edges.get(f"Roller{i}", []), threads, 2, (x, 0), height - part.stud_len, height, part.stud_d, src)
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
