"""Spec check of an inserted ball screw against MISUMI 2019 US p.770, read from data/ on its own (never the design's tables).

Directions as the page draws them: the screw lies along X, the support side end face (left, ring groove) at x = 0, the fixed side end face
(right, fine thread and P) at x = L; +Z is up, where the oil inlet is. Every letter is measured on the feature its extension lines end at.
The features are picked by their place, counted from the left end, never by their value, so exchanged letters and a mirrored part fail.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

from .catalogue import LIMITS, RULES, THREADS

TOL = .002
BODIES = ("Collar", "Nut", "Screw")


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


def span_of(thread, axis):
    return sorted(thread["axis_point"][axis] + thread["axis"][axis] * thread[k] for k in ("start", "end"))


def off_axis(faces):
    """The cylinders of a body that lie along X but not on the screw axis."""
    return [c for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) > .01]


def flats(faces):
    """The plane faces; a cone or another curved face is not a flat."""
    return [f for f in faces if f.get("surface_type", "plane") == "plane" and f.get("plane_normal")]


def screw_volume(part):
    """The nominal volume from the printed values: a sum of cylinders and cones."""
    s, end = part.screw, part.length
    step, shoulder = end - part.f, end - part.f - s["seat_l"] - part.collar["length"]
    far, near = s["support_l"] - s["groove_far"], s["support_l"] - s["groove_far"] + s["groove_w"]
    seat, journal = s["seat_d"] / 2, s["support_d"] / 2
    pieces = [(journal - s["c_support"], journal, s["c_support"]), (journal, journal, far - s["c_support"]),
              (s["groove_d"] / 2, s["groove_d"] / 2, near - far), (journal, journal, s["support_l"] - near),
              (part.d / 2 - s["c_shoulder"], part.d / 2, s["c_shoulder"]), (part.d / 2, part.d / 2, shoulder - s["support_l"] - s["c_shoulder"]),
              (seat, seat, step - s["c_thread"] - shoulder), (seat, seat - s["c_thread"], s["c_thread"]),
              (part.p / 2, part.p / 2, part.f - s["c_tip"]), (part.p / 2, part.p / 2 - s["c_tip"], s["c_tip"])]
    return sum(math.pi * h / 3 * (a * a + a * b + b * b) for a, b, h in pieces)


def screw_rows(rows, part, body, faces, edges, threads, src):
    """Eleven stations from the left end; returns the places of the two shoulders of the ball thread."""
    s = part.screw
    rows.num("left end face at x = 0", 0, corner(body, "min", 0), TOL, src)
    rows.num("L, end face to end face, both machined ends included", part.length,
             minus(corner(body, "max", 0), corner(body, "min", 0)), TOL, src)
    found = rings(edges)
    at = uniq([x for _, x in found], tol=.001)
    rows.eq("circles along the screw, places", 11, len(at), src, "end faces, chamfers, ring groove and shoulders")
    ok = len(at) == 11
    x = at if ok else [None] * 11
    radii = [sorted(uniq([r for r, q in found if abs(q - v) < .001], tol=1e-4)) if ok else [] for v in x]
    big = lambda i: radii[i][-1] if radii[i] else None
    small = lambda i: radii[i][0] if radii[i] else None

    rows.num("9: support side journal, left end face to the shoulder", s["support_l"], minus(x[4], x[0]), TOL, src)
    rows.num("6.8: shoulder to the far wall of the ring groove", s["groove_far"], minus(x[4], x[2]), TOL, src, "printed +0.1/0")
    rows.num("0.8: ring groove width, inside the 6.8", s["groove_w"], minus(x[3], x[2]), TOL, src, "printed +0.1/0")
    rows.num("Y: nut motion range, shoulder to shoulder", part.travel, minus(x[6], x[4]), TOL, src, "from the printed formula of Y")
    rows.num("collar and bearing seat, right shoulder to the step at P", part.collar["length"] + s["seat_l"], minus(x[8], x[6]), TOL, src)
    rows.num("F: last journal, right end", part.f, minus(x[10], x[8]), TOL, src)

    rows.num("support side journal diameter, left", s["support_d"], twice(big(1)), TOL, src, "nominal")
    for i, side in ((2, "far"), (3, "near")):
        rows.num(f"5.7: ring groove floor at the {side} wall", s["groove_d"], twice(small(i)) if len(radii[i]) == 2 else None, TOL, src)
        rows.num(f"journal diameter at the {side} wall of the groove", s["support_d"], twice(big(i)), TOL, src)
    for i, side in ((5, "left"), (6, "right")):
        rows.num(f"ball thread outer diameter, {side} end", part.d, twice(big(i)), TOL, src, "a plain cylinder; the groove is left out")
    rows.num("bearing seat diameter, right", s["seat_d"], twice(small(6)) if len(radii[6]) == 2 else None, TOL, src, "nominal")
    rows.num("fine thread outer diameter", s["seat_d"], twice(big(7)), TOL, src)
    rows.num("P: last journal diameter at the step", part.p, twice(small(8)) if len(radii[8]) == 2 else None, TOL, src, "printed 0/-0.009")
    rows.num("P: last journal diameter at the right end", part.p, twice(big(9)), TOL, src)
    chamfers = (("left end face", s["c_support"], minus(x[1], x[0]), minus(big(1), big(0))),
                ("left shoulder of the ball thread", s["c_shoulder"], minus(x[5], x[4]), minus(big(5), big(4))),
                ("fine thread at the step to P", s["c_thread"], minus(x[8], x[7]), minus(big(7), big(8))),
                ("right end face", s["c_tip"], minus(x[10], x[9]), minus(big(9), big(10))))
    for name, size, along, across in chamfers:
        rows.num(f"C {name}, along the axis", size, along, TOL, src)
        rows.num(f"C {name}, across", size, across, TOL, src)
    rows.true("right shoulder of the ball thread is not chamfered", ok and len(radii[6]) == 2 and abs(big(6) - part.d / 2) < TOL, src,
              "no chamfer is printed there")
    rows.eq("cylinders off the axis in the screw", 0, len(off_axis(faces)), src, "no keyway")
    rows.eq("flat faces along the axis in the screw", 0,
            len([f for f in flats(faces) if abs(f["plane_normal"][0]) < 1 - 1e-6]), src, "no flat and no keyway")
    volume = screw_volume(part)
    rows.num("volume of the screw's nominal shape", volume, body.get("volume_mm3"), volume * 1e-5, src, "derived from the printed values; mm3")

    want = THREADS[s["fine_thread"]]["designation"]
    fine = [t for t in threads if abs(t["axis"][0]) > .999999 and math.hypot(*t["axis_point"][1:]) < .01]
    rows.eq("fine thread on the fixed side", want, ", ".join(str(t.get("designation")) for t in fine), src)
    low, high = span_of(fine[0], 0) if len(fine) == 1 else (None, None)
    rows.num("fine thread length, back from the step at P", s["thread_l"], minus(x[8], low), .01, src)
    rows.num("fine thread reaches its chamfer", s["c_thread"], minus(x[8], high), .01, src, "the last part of the printed length is the chamfer")
    return x[4], x[6]


def nut_rows(rows, part, body, faces, edges, threads, shoulders, src):
    n = part.nut
    left, right = corner(body, "min", 0), corner(body, "max", 0)
    rows.num("nut length, barrel face to flange face", n["nut_l"], minus(right, left), TOL, src)
    found = rings(edges)
    at = lambda v: sorted(r for r, q in found if v is not None and abs(q - v) < .001)
    first, last = at(left), at(right)
    rows.num("barrel diameter at the left face of the nut", n["barrel_d"], twice(first[-1]) if first else None, TOL, src,
             "the barrel is on the support side; nominal")
    rows.num("flange at the right face of the nut", n["flange_h"], twice(last[-1]) if last else None, TOL, src, "the flange is on the fixed side")
    top = corner(body, "max", 2)
    rim = uniq([q for r, q in found if top is not None and abs(r - top) < TOL], tol=.001)
    face = rim[0] if len(rim) == 2 else None                       # the barrel side of the flange
    rows.num("barrel length, left face to the flange", n["barrel_l"], minus(face, left), TOL, src)
    rows.num("flange thickness", n["flange_l"], minus(right, face), TOL, src)
    rows.num("flange height (Z)", n["flange_h"], minus(top, corner(body, "min", 2)), TOL, src)
    rows.num("flange width over the flats (Y)", n["flange_w"], minus(corner(body, "max", 1), corner(body, "min", 1)), TOL, src)
    rows.num("flats at equal distances from the axis", n["flange_w"] / 2, corner(body, "max", 1), TOL, src)
    sides = [f for f in flats(faces) if abs(f["plane_normal"][1]) > 1 - 1e-6]
    rows.eq("flats, facing +Y and -Y", 2, len(sides), src)

    angle, reach = math.radians(RULES["hole_angle"]), n["pcd"] / 2
    centers = [(a * reach * math.sin(angle), b * reach * math.cos(angle)) for a in (1, -1) for b in (1, -1)]
    bores = off_axis(faces)
    for y, z in centers:
        name = f"nut hole at y {y:+.2f}, z {z:+.2f}"
        here = sorted(twice(c["radius"]) for c in bores if math.dist(c["origin"][1:], (y, z)) < TOL)
        rows.num(f"{name}: diameter", n["hole_d"], here[0] if here else None, TOL, src, "30 degrees from the oil inlet's axis, on the hole circle")
        circles = rings(edges, y, z)
        level = lambda d: uniq([q for r, q in circles if abs(twice(r) - d) < TOL], tol=.001)
        through = level(n["hole_d"])
        rows.num(f"{name}: opens on the barrel side of the flange", 0, minus(through[0], face) if through else None, TOL, src)
        if n["cb_d"]:
            seat = level(n["cb_d"])
            rows.num(f"{name}: counterbore", n["cb_d"], here[1] if len(here) == 2 else None, TOL, src)
            rows.num(f"{name}: counterbore opens in the right flange face", 0, minus(right, seat[-1]) if seat else None, TOL, src)
            rows.num(f"{name}: counterbore depth", n["cb_depth"], minus(right, seat[0]) if seat else None, TOL, src)
        else:
            rows.eq(f"{name}: no counterbore", 1, len(here), src)
            rows.num(f"{name}: through", 0, minus(right, through[-1]) if through else None, TOL, src)
    rows.eq("cylinders along X off the axis in the nut", len(centers) * (2 if n["cb_d"] else 1), len(bores), src)

    want = THREADS[n["oil_thread"]]
    oil = [t for t in threads if abs(t["axis"][2]) > .999999]
    rows.eq("oil inlet thread, along Z", want["designation"], ", ".join(str(t.get("designation")) for t in oil), src)
    place = oil[0]["axis_point"] if len(oil) == 1 else [None] * 3
    low, high = span_of(oil[0], 2) if len(oil) == 1 else (None, None)
    rows.num("oil inlet on the middle plane between the flats", 0, place[1], TOL, src)
    rows.num("oil inlet opens at the top of the flange", n["flange_h"] / 2, high, .01, src, "up: +Z, the round edge")
    rows.num("oil inlet thread depth from the top", n["oil_depth"], minus(high, low), .01, src)
    upright = [c for c in hole_cylinders(faces) if abs(c["axis"][2]) > .999999]
    rows.eq("bores along Z", 1, len(upright), src)
    rows.true("oil inlet lies inside the flange", place[0] is not None and face is not None and face < place[0] < right, src)
    rows.gap("oil inlet from the barrel side of the flange", part.oil_x, minus(place[0], face), src, "scaled from the drawing; not a printed dimension")
    rows.gap("oil inlet tap drill", want["drill"], twice(upright[0]["radius"]) if upright else None, src, "thread less pitch; not printed")
    rows.gap("nut bore", part.d, twice(first[0]) if first else None, src, "not printed; drawn at the outer diameter of the screw")

    start, stop = shoulders
    rows.gap("nut in the middle of its motion range", 0, minus(minus(left, start), minus(stop, right)), "-", "chosen place; not a catalog dimension, never checked")
    rows.true("nut inside its motion range Y", None not in (left, right, start, stop) and start < left and right < stop, src)


def collar_rows(rows, part, body, edges, shoulder, src):
    c = part.collar
    rows.num("collar against the right shoulder of the ball thread", 0, minus(corner(body, "min", 0), shoulder), TOL, src)
    rows.num("collar length", c["length"], minus(corner(body, "max", 0), corner(body, "min", 0)), TOL, src)
    found = [r for r, _ in rings(edges)]
    rows.num("collar bore", c["bore"], twice(min(found)) if found else None, TOL, src, "printed +0.1/0")
    rows.num("collar outer diameter", c["outer"], twice(max(found)) if found else None, TOL, src, "printed +-0.1")
    volume = math.pi / 4 * (c["outer"] ** 2 - c["bore"] ** 2) * c["length"]
    rows.num("volume of the collar", volume, body.get("volume_mm3"), volume * 1e-5, src, "no chamfer is drawn; mm3")


def evaluate(part, measurement, faces, edges, threads):
    """faces and edges: {body: model.faces / model.edges of it}; threads: model.threads."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(BODIES), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    get = lambda replies, name: replies.get(name, [])
    shoulders = screw_rows(rows, part, bodies.get("Screw", {}), get(faces, "Screw"), get(edges, "Screw"), threads, src)
    nut_rows(rows, part, bodies.get("Nut", {}), get(faces, "Nut"), get(edges, "Nut"), threads, shoulders, src)
    collar_rows(rows, part, bodies.get("Collar", {}), get(edges, "Collar"), shoulders[1], src)
    rows.eq("threads in the part", 2, len(threads), src)
    seat = LIMITS["seat_d_" + part.size]
    limits = "; ".join(f"{name} {row['upper']:g}/{row['lower']:g}" for name, row in (
        ("left journal", LIMITS["support_d"]), ("bearing seat", seat), ("P", LIMITS["P"]), ("barrel", LIMITS["barrel_d"])))
    for name, spec, why in (("ball groove and return path", f"root ({part.root_d:g})", "a plain cylinder; no groove form is printed"),
                            ("printed limits", limits, "every size is nominal"),
                            ("corner radii at the shoulders", "R0.2 or less", "drawn sharp")):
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
