"""Spec check of an inserted leveling part against MISUMI 2019 US pp.1714 and 1715, read from data/ on its own (never the design's tables).

Every part lies along X. Screw jack: base of the nut at x = 0, the head at the other end, at the shortest printed L. Socket screw: the socket
opens at x = 0. Screw with wrench flats: the wrench end starts at x = 0, its loose washer lies in front of it. Bolt: the head starts at x = 0.
Lock nut: the hexagon starts at x = 0, the collar is at the other end. Each printed letter is measured on the feature its lines end at, and
the side a feature is on is measured with its sign. Values that are not printed are GAP rows, never passes.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

from .catalogue import BOLT, DRAWING, FLAT, JACK, SOCKET

TOL = 1e-5
BAND = .005
ROOT3 = math.sqrt(3)
HEX_UP = [(1, 0), (-1, 0), (.5, ROOT3 / 2), (.5, -ROOT3 / 2), (-.5, ROOT3 / 2), (-.5, -ROOT3 / 2)]        # corners up and down
HEX_SIDE = [(z, y) for y, z in HEX_UP]                                                                    # corners at the sides
FOUR = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def rings(edges):
    """(radius, x) of every circular edge or arc around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        found = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in found) or max(math.dist(p, q) for p in found for q in found) < TOL:
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in found], [p[0] for p in found]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def planes(faces):
    """(normal, centroid) of the flat faces. A cylinder face can carry a plane_normal too, so only real planes count."""
    return [(f["plane_normal"], f["centroid"]) for f in faces
            if f.get("plane_normal") and f.get("centroid") and not f.get("cylinder") and f.get("surface_type", "plane") == "plane"]


def flats(faces):
    """(normal y, normal z, signed distance from the axis along the normal, x of the centroid) of every flat along the axis.
    The distance is positive on an outside face and negative in a socket."""
    return [(n[1], n[2], n[1] * c[1] + n[2] * c[2], c[0]) for n, c in planes(faces) if abs(n[0]) < 1e-6]


def stations(faces):
    """The x positions of the flat faces square to the axis."""
    return uniq([c[0] for n, c in planes(faces) if abs(n[0]) > .999999], tol=1e-4)


def one(values):
    values = uniq(values, tol=1e-4)
    return values[0] if len(values) == 1 else None


def across(found, directions):
    """The distance across the flats, when each listed normal is there and no other, all at one distance from the axis."""
    for f in found:
        if not any(math.hypot(f[0] - y, f[1] - z) < 1e-4 for y, z in directions):
            return None
    for y, z in directions:
        if not any(math.hypot(f[0] - y, f[1] - z) < 1e-4 for f in found):
            return None
    half = one([f[2] for f in found])
    return None if half is None else 2 * half


def around(faces):
    """The radii of the round walls about the X axis, from the inside out."""
    return uniq([c["radius"] for c in hole_cylinders(faces)
                 if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < 1e-4], tol=1e-4)


def cross_holes(faces):
    """(diameter, x, {direction in degrees from +Y toward +Z}) of every hole square to the axis: one direction for each side it opens on."""
    walls = [f for f in faces if f.get("cylinder") and abs(f["cylinder"]["axis"][0]) < 1e-6]
    out = []
    for hole in hole_cylinders(walls):
        axis, origin = hole["axis"], hole["origin"]
        if math.hypot(origin[1], origin[2]) > 1e-4:
            continue
        sides = set()
        for face in walls:
            center = face.get("centroid")
            if not center or len(hole_cylinders([face, {"cylinder": hole}])) != 1:
                continue
            side = 1 if center[1] * axis[1] + center[2] * axis[2] > 0 else -1
            sides.add(round(math.degrees(math.atan2(side * axis[2], side * axis[1]))) % 360)
        out.append((2 * hole["radius"], origin[0], sides))
    return out


def num(rows, name, spec, got, src, note=""):
    rows.num(name, float(spec), got, BAND, src, note)


def never(rows, name, spec, src, why):
    rows.rows.append((GAP, name, str(spec), "-", "", src, "DECLARED GAP: " + why + "; never checked"))


def minus(a, b):
    return None if a is None or b is None else a - b


def twice(radius):
    return None if radius is None else 2 * radius


def interval(thread):
    axis, at = thread["axis"], thread["axis_point"]
    return sorted(at[0] + axis[0] * thread[key] for key in ("start", "end"))


def thread_rows(rows, part, threads, spans, src):
    """`spans`: the printed (start, end) of each thread of the part."""
    name = f"M{part.row['M']}x{part.row['pitch']:g}"
    read = [str(t.get("designation", "")).replace(" ", "") for t in threads]
    rows.eq(f"threads {name}, fine pitch", [name] * len(spans), read, src)
    got = sorted(interval(t) for t in threads)
    fits = len(got) == len(spans) and all(abs(a - b) < .01 for g, s in zip(got, sorted(spans)) for a, b in zip(g, s))
    rows.true("each thread runs over its whole printed length", fits, src, f"from and to x = {', '.join(f'{a:g}..{b:g}' for a, b in sorted(spans))}")


def through(rows, name, radius, circles, start, end, src):
    at = [x for r, x in circles if radius is not None and abs(r - radius) < 1e-4]
    rows.true(name, at and abs(min(at) - start) < BAND and abs(max(at) - end) < BAND, src)


def wrench_holes(rows, where, holes, x, diameter, src, printed_d, printed_x):
    sides = sorted(a for d, at, s in holes for a in s)
    rows.eq(f"six wrench holes in the {where}, one in each flat", [30, 90, 150, 210, 270, 330], sides, src, "degrees from +Y toward +Z")
    got_d, got_x = one([h[0] for h in holes]), one([h[1] for h in holes])
    if printed_d:
        num(rows, f"diameter of the wrench holes in the {where}", diameter, got_d, src)
    else:
        rows.gap(f"diameter of the wrench holes in the {where}", diameter, got_d, src, "no number of its own, drawn as large as in the head")
    below = minus(x, got_x)
    if printed_x:
        num(rows, f"top face of the {where} to the centers of its wrench holes", printed_x, below, src, "printed as a reference value")
    else:
        rows.gap(f"top face of the {where} to the centers of its wrench holes", DRAWING["wrench_x"], below, src, "measured from the drawing")


def jack_rows(rows, part, boxes, faces, circles, threads, src):
    r, stroke, screw, nut = part.row, part.length, boxes[0], boxes[1]
    base = nut[0][0] if nut else None
    num(rows, "base of the nut at x = 0", 0, base, src, "the head is at the other end")
    top = nut[1][0] if nut else None
    num(rows, "S+10 height of the nut", stroke + DRAWING["nut_over"], minus(top, base), src)
    cap = screw[1][0] if screw else None
    total = minus(cap, base)
    num(rows, "L base of the nut to the top of the head, shortest printed", part.limits[0], total, src, f"printed range {part.limits[0]} to {part.limits[1]}")
    walls = stations(faces[0])
    under = walls[-2] if len(walls) >= 2 else None
    num(rows, "10 height of the head", DRAWING["head_h"], minus(cap, under), src)
    rows.true("the head is above the nut", under is not None and top is not None and under > top - BAND, src)
    for name, body, box in (("head", faces[0], screw), ("nut", faces[1], nut)):
        num(rows, f"B across the flats of the {name}, corners at the sides", r["B"], across(flats(body), HEX_SIDE), src)
        wide = minus(box[1][1], box[0][1]) if box else None
        rows.num(f"(C) across the corners of the {name}", r["C"], wide, .0501, src, "a reference value, printed to 0.1 mm")
    radii = around(faces[0])
    bore, shank = radii if len(radii) == 2 else (None, None)
    num(rows, "d bore of the screw", r["d"], twice(bore), src)
    through(rows, "the bore runs through the whole screw", bore, circles[0], walls[0] if walls else 0, cap or 0, src)
    num(rows, "M thread diameter of the screw", r["M"], twice(shank), src)
    inside = around(faces[1])
    num(rows, "M thread diameter in the nut", r["M"], twice(one(inside)), src)
    through(rows, "the thread bore runs through the whole nut", one(inside), circles[1], 0, stroke + DRAWING["nut_over"], src)
    wrench_holes(rows, "head", cross_holes(faces[0]), cap, DRAWING["wrench_d"], src, True, 0)
    if part.nr:
        wrench_holes(rows, "nut", cross_holes(faces[1]), top, DRAWING["nr_d"], src, False, DRAWING["nr_x"])
    else:
        rows.eq("no wrench holes in the nut without NR", 0, len(cross_holes(faces[1])), src)
    length = stroke + DRAWING["screw_over"]
    rows.gap("threaded part below the head", length, minus(under, walls[0] if walls else None), src, "scaled from the drawing of S = 10")
    ends = part.limits[0] - DRAWING["head_h"]
    thread_rows(rows, part, threads, [(ends - length, ends), (0, stroke + DRAWING["nut_over"])], src)
    never(rows, "depth of the wrench holes", "no number", src, "drawn into the bore, as the photo shows them")
    never(rows, "chamfers of the head and the nut, neck under the head", "no size", src, "left out")
    never(rows, "applicable screw and allowable load", f"{r['screw']}, {r['load_steel']} N and {r['load_stainless']} N", src, "not geometry")


def socket_rows(rows, part, boxes, faces, circles, threads, src):
    r, length = part.row, part.length
    walls = stations(faces[0])
    start, floor, step, end = walls if len(walls) == 4 else (None,) * 4
    rows.eq("flat faces square to the axis: socket face, H1, H, far face", 4, len(walls), src)
    num(rows, "socket face at x = 0", 0, start, src, "the bore d opens at the other end")
    num(rows, "L", length, minus(end, start), src)
    num(rows, "H1 socket face to the floor of the hexagon", r["H1"], minus(floor, start), src)
    num(rows, "H socket face to the floor of the counterbore", r["H"], minus(step, start), src)
    found = flats(faces[0])
    inside = across(found, HEX_UP)
    num(rows, "B across the flats of the socket, corners up and down", r["B"], -inside if inside is not None else None, src)
    rows.true("the hexagon lies between the socket face and H1", found and all(0 < f[3] < r["H1"] for f in found), src)
    radii = around(faces[0])
    bore, counter, outside = radii if len(radii) == 3 else (None,) * 3
    num(rows, "B diameter of the counterbore", r["B"], twice(counter), src, f"drawn {DRAWING['clearance']:g} mm smaller, so that it does not touch the flats")
    through(rows, "the counterbore runs from H1 to H", counter, circles[0], r["H1"], r["H"], src)
    num(rows, "d bore", r["d"], twice(bore), src)
    through(rows, "the bore d runs from H to the far face", bore, circles[0], r["H"], length, src)
    num(rows, "M thread diameter", r["M"], twice(outside), src)
    thread_rows(rows, part, threads, [(0, length)], src)
    never(rows, "thread end chamfers", "no size", src, "drawn on both ends without a size, left out")
    never(rows, "applicable bolts", r["bolts"], src, "not geometry")


def flat_rows(rows, part, boxes, faces, circles, threads, src):
    r, length = part.row, part.length
    walls = stations(faces[0])
    start, shoulder, end = walls if len(walls) == 3 else (None,) * 3
    rows.eq("flat faces square to the axis: wrench end, shoulder, far face", 3, len(walls), src)
    num(rows, "wrench end at x = 0", 0, start, src, "the thread is at the other end")
    num(rows, "T length of the wrench end", r["T"], minus(shoulder, start), src)
    num(rows, "L shoulder to the far face", length, minus(end, shoulder), src, "without T")
    found = flats(faces[0])
    num(rows, "B across both pairs of wrench flats", r["B"], across(found, FOUR), src)
    rows.true("the flats lie on the wrench end", found and all(0 < f[3] < r["T"] for f in found), src)
    radii = around(faces[0])
    bore, outside = radii if len(radii) == 2 else (None, None)
    num(rows, "d bore", r["d"], twice(bore), src)
    through(rows, "the bore runs through", bore, circles[0], 0, r["T"] + length, src)
    num(rows, "M thread diameter", r["M"], twice(outside), src)
    thread_rows(rows, part, threads, [(r["T"], r["T"] + length)], src)
    washer = around(faces[1])
    hole, rim = washer if len(washer) == 2 else (None, None)
    num(rows, "D washer outside diameter", r["D"], twice(rim), src)
    num(rows, "d1 washer hole", r["d1"], twice(hole), src)
    box = boxes[1]
    num(rows, "t washer thickness", r["t"], minus(box[1][0], box[0][0]) if box else None, src)
    rows.gap("washer to the wrench end", DRAWING["washer_gap"], minus(start, box[1][0]) if box else None, src, "chosen; the page gives no position")
    never(rows, "corners of the wrench end", "no size", src, "drawn at M; the page draws them at the root of the thread")
    never(rows, "applicable bolts", r["bolts"], src, "not geometry")


def bolt_rows(rows, part, boxes, faces, circles, threads, src):
    r, length = part.row, part.length
    walls = stations(faces[0])
    start, under, end = walls if len(walls) == 3 else (None,) * 3
    rows.eq("flat faces square to the axis: top of the head, underside, far face", 3, len(walls), src)
    num(rows, "top of the head at x = 0", 0, start, src, "the thread is at the other end")
    num(rows, "T thickness of the head", r["T"], minus(under, start), src)
    num(rows, "L underside of the head to the far face", length, minus(end, under), src, "without T")
    found = flats(faces[0])
    num(rows, "B across the flats of the head, corners up and down", r["B"], across(found, HEX_UP), src)
    rows.true("the hexagon is the head", found and all(0 < f[3] < r["T"] for f in found), src)
    radii = around(faces[0])
    bore, outside = radii if len(radii) == 2 else (None, None)
    num(rows, "d bore", r["d"], twice(bore), src)
    through(rows, "the bore runs through", bore, circles[0], 0, r["T"] + length, src)
    num(rows, "M thread diameter", r["M"], twice(outside), src)
    thread_rows(rows, part, threads, [(r["T"], r["T"] + length)], src)
    never(rows, "neck between the head and the thread", "no size", src, "drawn without a size, left out: the thread is drawn up to the head")
    never(rows, "chamfers of the head and the thread end", "no size", src, "left out")
    never(rows, "applicable bolts", r["bolts"], src, "not geometry")


def nut_rows(rows, part, boxes, faces, circles, threads, src):
    r, collar_h = part.row, DRAWING["collar_h"]
    walls = stations(faces[0])
    start, shoulder, end = walls if len(walls) == 3 else (None,) * 3
    rows.eq("flat faces square to the axis: hexagon face, shoulder, collar face", 3, len(walls), src)
    num(rows, "hexagon face at x = 0", 0, start, src, "the collar is at the other end")
    num(rows, "T thickness of the hexagon", r["T"], minus(shoulder, start), src, "without the collar")
    num(rows, "2 height of the collar", collar_h, minus(end, shoulder), src)
    found = flats(faces[0])
    num(rows, "B across the flats, corners up and down", r["B"], across(found, HEX_UP), src)
    rows.true("the flats end at the shoulder", found and all(0 < f[3] < r["T"] for f in found), src)
    radii = around(faces[0])
    bore, collar = radii if len(radii) == 2 else (None, None)
    num(rows, "B diameter of the collar", r["B"], twice(collar), src, f"drawn {DRAWING['clearance']:g} mm smaller, so that it does not touch the flats")
    through(rows, "the collar runs from the shoulder to its face", collar, circles[0], r["T"], r["T"] + collar_h, src)
    num(rows, "M thread diameter", r["M"], twice(bore), src)
    through(rows, "the thread bore runs through", bore, circles[0], 0, r["T"] + collar_h, src)
    thread_rows(rows, part, threads, [(0, r["T"] + collar_h)], src)


def evaluate(part, measurement, faces, edges, threads):
    """`faces` and `edges` hold one list for each body, the longest body first."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = ordered(measurement)
    wanted = 2 if part.design in (JACK, FLAT) else 1
    rows.eq("closed bodies", wanted, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    boxes = [(b["bbox"]["min"], b["bbox"]["max"]) for b in bodies][:2]
    boxes += [None] * (2 - len(boxes))
    circles = [rings(e) for e in edges]
    run = {JACK: jack_rows, SOCKET: socket_rows, FLAT: flat_rows, BOLT: bolt_rows}.get(part.design, nut_rows)
    run(rows, part, boxes, faces, circles, threads, src)
    never(rows, "surface treatment and material", part.kind["material"], src, "stated, not modeled")
    return rows


def extent(body):
    return body["bbox"]["max"][0] - body["bbox"]["min"][0]


def ordered(measurement):
    return sorted(measurement.get("bodies", []), key=extent, reverse=True)


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    measured = run_measure(design, [{"command": "inspect.measure", "params": {}}], out, "leveling-part")[0]
    names = [b["name"] for b in ordered(measured)][:2]
    commands = [{"command": command, "params": {"body": name}} for name in names for command in ("model.faces", "model.edges")]
    replies = run_measure(design, commands + [{"command": "model.threads", "params": {}}], out, "leveling-part-faces")
    faces = [_reply(replies[2 * i], "faces") if i < len(names) else [] for i in range(2)]
    edges = [_reply(replies[2 * i + 1], "edges") if i < len(names) else [] for i in range(2)]
    return evaluate(part, measured, faces, edges, replies[-1]["threads"])
