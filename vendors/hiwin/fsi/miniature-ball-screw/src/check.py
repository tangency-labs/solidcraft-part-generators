"""Spec check of an inserted miniature ball screw against HIWIN S99TE22-2009 pp.88-97, read from data/ on its own (never the design's tables).

Directions as the pages draw them: the screw lies along X, the end with the fine thread and the collar is on the left (x = 0), the end with the
ring groove (or, on 6-1.0T3, with the tapped center hole) on the right (x = L3); the flange is on the left end of the nut. The features are
picked by their place, counted from the left end, never by their value, so exchanged letters and a mirrored part fail.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

from .catalogue import RULES, THREADS

TOL = .002
BODIES = ("Nut", "Screw")


def points(edge):
    found = [edge.get(k) for k in ("start", "mid", "end")]
    return found if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in found) else []


def rings(edges, y=0.0, z=0.0):
    """(radius, x) of every circular edge or arc around the line along X through y, z."""
    out = []
    for edge in edges:
        p = points(edge)
        if not p or max(math.dist(a, b) for a in p for b in p) < 1e-6:
            continue                                               # not a curve, or a collapsed one
        radii, stations = [math.hypot(q[1] - y, q[2] - z) for q in p], [q[0] for q in p]
        if max(radii) - min(radii) < 1e-4 and max(stations) - min(stations) < 1e-4:
            out.append((radii[0], stations[0]))
    return out


def minus(a, b):
    return None if a is None or b is None else a - b


def twice(value):
    return None if value is None else 2 * value


def corner(body, end, axis):
    return ((body.get("bbox") or {}).get(end) or [None] * 3)[axis]


def span_of(thread):
    return sorted(thread["axis_point"][0] + thread["axis"][0] * thread[k] for k in ("start", "end"))


def off_axis(faces):
    """The cylinders of a body that lie along X but not on the screw axis."""
    return [c for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) > .01]


def sides(faces):
    """The plane faces along the axis; a cone or another curved face is not a flat."""
    return [f for f in faces if f.get("surface_type", "plane") == "plane" and f.get("plane_normal") and abs(f["plane_normal"][0]) < 1 - 1e-6]


def collar_across(s):
    """How far the chamfer of the collar goes in from its outer diameter: 0.5 mm at 30 degrees to the axis on 14-4T3, else 45 degrees."""
    return s["collar_c"] * math.tan(math.radians(s["collar_angle"]))


def places(part):
    """The stations along the screw where the printed drawing has a circle, from the left end."""
    s = part.screw
    out = ["left end"] + ["left end chamfer"] * bool(s["left_c"]) + ["thread step"] + ["thread chamfer"] * bool(s["fine_c"])
    out += ["collar face", "collar chamfer", "flats", "collar end"] + ["ball thread"] * bool(s["neck_d"])
    out += ["center hole floor"] * bool(s["end_depth"]) + ["shoulder chamfer"] * bool(s["right_c"]) + ["shoulder"]
    return out + ["groove near", "groove far", "right end"] * bool(s["right_l"])


def screw_volume(part):
    """The nominal volume from the printed values: cylinders and cones, less the two flats, the ring groove and the center hole."""
    s, ball = part.screw, part.d / 2
    left, seat, collar, across = s["left_d"] / 2, s["seat_d"] / 2, s["collar_d"] / 2, collar_across(s)
    c1, c2, c3 = s["left_c"] or 0, s["fine_c"] or 0, s["right_c"] or 0
    neck_l, neck = (s["neck_l"], s["neck_d"] / 2) if s["neck_d"] else (s["collar_l"], ball)
    pieces = [(left - c1, left, c1), (left, left, s["left_l"] - c1), (seat - c2, seat, c2), (seat, seat, s["seat_l"] - c2),
              (collar - across, collar, s["collar_c"]), (collar, collar, s["collar_l"] - s["collar_c"]), (neck, neck, neck_l - s["collar_l"]),
              (ball, ball, part.l2 - neck_l - c3), (ball, ball - c3, c3)]
    if s["right_l"]:
        pieces += [(s["right_d"] / 2,) * 2 + (s["right_l"] - s["groove_w"],), (s["groove_d"] / 2,) * 2 + (s["groove_w"],)]
    solid = sum(math.pi * h / 3 * (a * a + a * b + b * b) for a, b, h in pieces)
    half = s["flats_w"] / 2
    solid -= 2 * s["flats_l"] * (collar ** 2 * math.acos(half / collar) - half * math.sqrt(collar ** 2 - half ** 2))
    if s["end_depth"]:
        solid -= math.pi / 4 * THREADS[s["end_thread"]]["drill"] ** 2 * s["end_depth"]
    return solid


def screw_rows(rows, part, body, faces, edges, threads, src):
    """Returns the places of the left end and the right end of the ball thread."""
    s = part.screw
    rows.num("left end face at x = 0", 0, corner(body, "min", 0), TOL, src)
    rows.num("L3: end face to end face", part.length, minus(corner(body, "max", 0), corner(body, "min", 0)), TOL, src)
    found, names = rings(edges), places(part)
    at = uniq([x for _, x in found], tol=.001)
    rows.eq("circles along the screw, places", len(names), len(at), src, ", ".join(names))
    x = dict(zip(names, at)) if len(at) == len(names) else {}
    radii = {n: sorted(uniq([r for r, q in found if abs(q - v) < .001], tol=1e-4)) for n, v in x.items()}
    big = lambda *options: next((radii[n][-1] for n in options if n in radii), None)
    small = lambda name: radii[name][0] if len(radii.get(name, ())) > 1 else None
    far = lambda a, b: minus(x.get(a), x.get(b))

    rows.num("left journal, end face to the thread step", s["left_l"], far("thread step", "left end"), TOL, src)
    rows.num("bearing seat with the fine thread, step to the collar", s["seat_l"], far("collar face", "thread step"), TOL, src)
    rows.num("collar length", s["collar_l"], far("collar end", "collar face"), TOL, src)
    rows.num("flats of the collar, length back from its right face", s["flats_l"], far("collar end", "flats"), TOL, src)
    rows.num("L2: collar face to the right shoulder", part.l2, far("shoulder", "collar face"), TOL, src)
    if s["neck_d"]:
        rows.num("collar face to the start of the ball thread", s["neck_l"], far("ball thread", "collar face"), TOL, src, "printed in parentheses")
        rows.num("L1: ball thread, start to the right shoulder", part.thread_l, far("shoulder", "ball thread"), TOL, src)
    else:
        rows.rows.append((GAP, "L1: ball thread", f"{part.thread_l}", "-", "", src, "the shaft has the same diameter before it, so no edge marks the start"))
    if s["right_l"]:
        rows.num("right journal, shoulder to the end face", s["right_l"], far("right end", "shoulder"), TOL, src)
        rows.num("ring groove, shoulder to its far wall", s["groove_far"], far("groove far", "shoulder"), TOL, src, "printed +0.1/0")
        rows.num("ring groove width, inside that length", s["groove_w"], far("groove far", "groove near"), TOL, src, "nominal")
    else:
        rows.num("no right journal: the shoulder is the end face", part.length, x.get("shoulder"), TOL, src)

    rows.num("left journal diameter at the end face, less its chamfer", s["left_d"] - 2 * (s["left_c"] or 0), twice(big("left end")), TOL, src, "nominal")
    rows.num("left journal diameter at the thread step", s["left_d"], twice(small("thread step")), TOL, src, "nominal")
    rows.num("fine thread outer diameter", s["seat_d"], twice(big("thread chamfer", "thread step")), TOL, src)
    rows.num("bearing seat diameter at the collar", s["seat_d"], twice(small("collar face")), TOL, src, "nominal")
    rows.num("collar diameter", s["collar_d"], twice(big("flats")), TOL, src)
    rows.num("shaft diameter right of the collar", s["neck_d"] or part.d, twice(small("collar end")), TOL, src)
    if s["neck_d"]:
        rows.num("ball thread outer diameter at its start", part.d, twice(big("ball thread")), TOL, src, "a plain cylinder; the groove is left out")
    rows.num("ball thread outer diameter at the right shoulder", part.d, twice(big("shoulder chamfer", "shoulder")), TOL, src)
    if s["right_l"]:
        rows.num("right journal diameter at the shoulder", s["right_d"], twice(small("shoulder")), TOL, src, "nominal")
        for side in ("near", "far"):
            rows.num(f"ring groove floor at its {side} wall", s["groove_d"], twice(small(f"groove {side}")), TOL, src)
            rows.num(f"right journal diameter at the {side} wall of the groove", s["right_d"], twice(big(f"groove {side}")), TOL, src)
        rows.num("right journal diameter at the end face", s["right_d"], twice(big("right end")), TOL, src)

    chamfers = [("left end face", s["left_c"], s["left_c"], "left end chamfer", "left end"),
                ("fine thread at the step", s["fine_c"], s["fine_c"], "thread chamfer", "thread step"),
                ("left face of the collar", s["collar_c"], collar_across(s), "collar chamfer", "collar face"),
                ("right shoulder", s["right_c"], s["right_c"], "shoulder chamfer", "shoulder")]
    for name, along, across, inner, outer in chamfers:
        if along:
            length = far(inner, outer)
            rows.num(f"chamfer, {name}, along the axis", along, None if length is None else abs(length), TOL, src)
            rows.num(f"chamfer, {name}, across", across, minus(big(inner), big(outer)), TOL, src)

    planes = sides(faces)
    rows.eq("flats of the collar, facing +Y and -Y", 2, len([f for f in planes if abs(f["plane_normal"][1]) > 1 - 1e-6]), src, "the section shows two")
    rows.eq("other flat faces along the axis", 0, len([f for f in planes if abs(f["plane_normal"][1]) <= 1 - 1e-6]), src)
    # The long edges of the flats: straight, at one y, inside the length of the flats and inside the collar's diameter.
    low, high = x.get("flats"), x.get("collar end")
    level = [p[0][1] for e in edges for p in [points(e)] if p and low is not None and max(q[1] for q in p) - min(q[1] for q in p) < 1e-4
             and all(low - .001 < q[0] < high + .001 for q in p) and abs(p[0][1]) > .01 and abs(p[0][1]) < s["collar_d"] / 2 - .01]
    rows.num("width across the flats of the collar", s["flats_w"], minus(max(level), min(level)) if level else None, TOL, src, "nominal")
    rows.num("flats of the collar at equal distances from the axis", s["flats_w"] / 2, max(level) if level else None, TOL, src)
    rows.eq("cylinders off the axis in the screw", 0, len(off_axis(faces)), src, "no keyway")
    volume = screw_volume(part)
    rows.num("volume of the screw's nominal shape", volume, body.get("volume_mm3"), volume * 1e-5, src, "derived from the printed values; mm3")

    want = [THREADS[s["fine_thread"]]["designation"]] + ([THREADS[s["end_thread"]]["designation"]] if s["end_thread"] else [])
    along = sorted((t for t in threads if abs(t["axis"][0]) > .999999 and math.hypot(*t["axis_point"][1:]) < .01), key=lambda t: span_of(t)[0])
    rows.eq("threads, from the left", ", ".join(want), ", ".join(str(t.get("designation")) for t in along), src)
    fine = span_of(along[0]) if along else (None, None)
    rows.num("fine thread, step to its right end", s["fine_l"], minus(fine[1], x.get("thread step")), .01, src)
    rows.num("fine thread starts at its chamfer or at the step", s["fine_c"] or 0, minus(fine[0], x.get("thread step")), .01, src)
    if s["end_thread"]:
        end = span_of(along[1]) if len(along) == 2 else (None, None)
        rows.num("center hole thread opens in the right end face", part.length, end[1], .01, src)
        rows.num("center hole thread depth", s["end_depth"], minus(end[1], end[0]), .01, src)
        rows.gap("center hole tap drill", THREADS[s["end_thread"]]["drill"], twice(radii["center hole floor"][0]) if x else None, src, "thread less pitch; not printed")
        rows.gap("center hole depth", s["end_depth"], far("shoulder", "center hole floor"), src, "drawn as deep as its thread; the deeper drill point has no size")
    return minus(x.get("shoulder"), part.thread_l), x.get("shoulder")


def nut_rows(rows, part, body, faces, edges, ball, src):
    n = part.nut
    left, right = corner(body, "min", 0), corner(body, "max", 0)
    rows.num("nut length, flange face to barrel end", n["nut_l"], minus(right, left), TOL, src)
    found = rings(edges)
    at = lambda v: sorted(r for r, q in found if v is not None and abs(q - v) < .001)
    first, last = at(left), at(right)
    rows.num("flange at the left face of the nut", n["flange_d"], twice(first[-1]) if first else None, TOL, src, "the flange is on the collar side")
    rows.num("barrel diameter at the right face of the nut", n["nut_d"], twice(last[-1]) if last else None, TOL, src, "nominal")
    top = corner(body, "max", 2)
    rim = uniq([q for r, q in found if top is not None and abs(r - top) < TOL], tol=.001)
    back = rim[-1] if len(rim) == 2 else None                      # the barrel side of the flange
    rows.num("flange thickness", n["flange_t"], minus(back, left), TOL, src)
    rows.num("flange diameter (Z)", n["flange_d"], minus(top, corner(body, "min", 2)), TOL, src)
    rows.num("flange width over the flats (Y)", n["flange_w"], minus(corner(body, "max", 1), corner(body, "min", 1)), TOL, src)
    rows.num("flats of the flange at equal distances from the axis", n["flange_w"] / 2, corner(body, "max", 1), TOL, src)
    rows.eq("flats of the flange, facing +Y and -Y", 2, len([f for f in sides(faces) if abs(f["plane_normal"][1]) > 1 - 1e-6]), src)
    angle, reach = math.radians(RULES["hole_angle"]), n["pcd"] / 2
    centers = [(a * reach * math.sin(angle), b * reach * math.cos(angle)) for a in (1, -1) for b in (1, -1)]
    bores = off_axis(faces)
    for y, z in centers:
        name = f"bolt hole at y {y:+.2f}, z {z:+.2f}"
        here = sorted(twice(c["radius"]) for c in bores if math.dist(c["origin"][1:], (y, z)) < TOL)
        rows.num(f"{name}: diameter", n["hole_d"], here[0] if len(here) == 1 else None, TOL, src, "30 degrees from the vertical axis, on the hole circle")
        ends = uniq([q for r, q in rings(edges, y, z) if abs(twice(r) - n["hole_d"]) < TOL], tol=.001)
        rows.num(f"{name}: opens in the left flange face", 0, minus(ends[0], left) if ends else None, TOL, src)
        rows.num(f"{name}: goes through the flange", 0, minus(ends[-1], back) if ends else None, TOL, src)
    rows.eq("cylinders along X off the axis in the nut", len(centers), len(bores), src)
    rows.gap("nut bore", part.d, twice(first[0]) if first else None, src, "not printed; drawn at the outer diameter of the shaft")
    start, stop = ball
    rows.true("nut on the ball thread", None not in (left, right, start, stop) and start - TOL <= left and right <= stop + TOL, src)
    rows.gap("nut in the middle of the ball thread", 0, minus(minus(left, start), minus(stop, right)), "-", "a chosen place; not a catalog dimension")


def evaluate(part, measurement, faces, edges, threads):
    """faces and edges: {body: model.faces / model.edges of it}; threads: model.threads."""
    rows = Rows()
    src = f"{part.source} p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(BODIES), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    get = lambda replies, name: replies.get(name, [])
    ball = screw_rows(rows, part, bodies.get("Screw", {}), get(faces, "Screw"), get(edges, "Screw"), threads, src)
    nut_rows(rows, part, bodies.get("Nut", {}), get(faces, "Nut"), get(edges, "Nut"), ball, src)
    rows.eq("threads in the part", 2 if part.screw["end_thread"] else 1, len(threads), src, "no oil hole is drawn")
    for name, spec, why in (("ball groove, balls and ball return", "appearance", "left out; screw and nut meet in a plain cylinder"),
                            ("neck behind the flange, chamfers without a size, wipers", "drawn without a size", "left out"),
                            ("corner radii at the steps", "R0.4, and R0.2 or less", "drawn sharp"),
                            ("printed limits", "h, g and thread limits", "every size is nominal")):
        rows.rows.append((GAP, name, spec, "-", "", src, why))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}]
    commands += [{"command": c, "params": {"body": n}} for n in BODIES for c in ("model.faces", "model.edges")]
    result = run_measure(design, commands, out, "ball-screw")
    faces = {n: _reply(result[2 + 2 * i], "faces") for i, n in enumerate(BODIES)}
    edges = {n: _reply(result[3 + 2 * i], "edges") for i, n in enumerate(BODIES)}
    return evaluate(part, result[0], faces, edges, _reply(result[1], "threads"))
