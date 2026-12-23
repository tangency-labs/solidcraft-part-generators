"""Spec check of an inserted stopper bolt, stopper screw or locating bolt against MISUMI 2019 US p.1696 and p.1697, read from data/
on its own (never the design's tables).

The part lies along X with the outer head face (the socket end of a stopper screw) at x = 0 and the tip at the far end. A locating
bolt has a second body, its nut. Every station is read from faces and edges of the inserted bodies. Values that are not printed
(scaled chamfers, the place of the nut) and printed reference values the shape cannot carry are GAP rows, never passes.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

TOL = 1e-5
BAND = 0.002
ROOT3 = math.sqrt(3)
HEXAGON = [(1, 0), (-1, 0), (.5, ROOT3 / 2), (.5, -ROOT3 / 2), (-.5, ROOT3 / 2), (-.5, -ROOT3 / 2)]


def points(edge):
    found = [edge.get(k) for k in ("start", "mid", "end")]
    return found if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in found) else []


def rings(edges):
    """(radius, x) of every circular edge or arc around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        found = points(edge)
        if not found or max(math.dist(p, q) for p in found for q in found) < TOL:
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in found], [p[0] for p in found]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0] + 0.0))
    return out


def stations_at(edges, radius):
    """x of every edge end that lies at this distance from the axis."""
    return [p[0] + 0.0 for e in edges for p in points(e) if abs(math.hypot(p[1], p[2]) - radius) < 1e-4]


def one(values):
    values = uniq(values, tol=1e-4)
    return values[0] if len(values) == 1 else None


def two(values):
    values = uniq(values, tol=1e-4)
    return values if len(values) == 2 else [None, None]


def diff(a, b):
    return None if a is None or b is None else a - b


def flats(faces, inward=False):
    """Distances from the axis of the flat faces along the axis that face away from it (inward: toward it), by normal."""
    out = []
    for face in faces:
        n, c = face.get("plane_normal"), face.get("centroid")
        # SolidCraft can give a plane_normal on a cylinder face too (a trimmed corner), so those are left out.
        if not n or not c or abs(n[0]) >= 1e-6 or face.get("cylinder") or face.get("surface_type", "plane") != "plane":
            continue
        distance = n[1] * c[1] + n[2] * c[2]
        if (distance < 0) == inward:
            out.append((n[1], n[2], abs(distance)))
    return out


def across(found):
    """The distance across opposite flats of a hexagon: all six normals once, all at one distance from the axis."""
    if len(found) != 6 or any(sum(1 for f in found if math.hypot(f[0] - y, f[1] - z) < 1e-4) != 1 for y, z in HEXAGON):
        return None
    half = one([f[2] for f in found])
    return None if half is None else 2 * half


def radii_of(faces):
    return [c["radius"] for c in hole_cylinders(faces)
            if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < 1e-4]


def num(rows, name, spec, got, src, note=""):
    rows.num(name, float(spec), got, BAND, src, note)


def never(rows, name, spec, src, why):
    rows.rows.append((GAP, name, str(spec), "-", "", src, "DECLARED GAP: " + why + "; never checked"))


def thread_rows(rows, part, threads, start, end, src):
    rows.eq("one thread on the part", 1, len(threads), src)
    thread = threads[0] if len(threads) == 1 else {}
    name = str(thread.get("designation", "")).replace(" ", "").removesuffix(".0")
    fine = f"M{part.size}x{float(part.pitch):g}"
    wanted = [fine] if part.fine else [fine, f"M{part.size}"]
    rows.true(f"thread M{part.size} x {float(part.pitch):g}", name in wanted, src, f"the thread reads {name or '-'}")
    got = None
    if thread:
        axis, at = thread["axis"], thread["axis_point"]
        got = sorted(at[0] + axis[0] * thread[key] for key in ("start", "end"))
    rows.true("the thread ends at the tip end of the full thread diameter",
              got and end is not None and abs(got[1] - end) < .01, src)
    return got[0] if got and start else None


def socket_rows(rows, faces, edges, end, sign, width, depth, src):
    """A hexagon socket in the end face at x = end; sign +1 when it runs from there toward +x."""
    got = across(flats(faces, inward=True))
    num(rows, "B1 across the flats of the socket", width, got, src)
    bottom = None
    if got:
        found = uniq(stations_at(edges, got / ROOT3), tol=1e-4)
        if found and min(abs(x - end) for x in found) < 1e-4:
            bottom = max(found, key=lambda x: abs(x - end))
    num(rows, "socket depth from the end face", depth, None if bottom is None else sign * (bottom - end), src,
        "the cone under it is not modeled")


def head_chamfer(face_radius, corner_radius, run):
    """The angle of the chamfer from the end face."""
    if face_radius is None or run is None or corner_radius - face_radius <= TOL:
        return None
    return math.degrees(math.atan2(run, corner_radius - face_radius))


def head_rows(rows, part, total, body, faces, edges, src):
    """The head and the round under it, up to the start of the shank. -> H."""
    r = part.row
    circles = rings(edges)
    shank = max(radii_of(faces), default=None)
    num(rows, "M diameter under the thread", part.size, None if shank is None else 2 * shank, src)
    big = [(radius, x) for radius, x in circles if shank is not None and radius > shank + 1e-4]
    under = [(radius, x) for radius, x in big if x > TOL]
    head_h = one([x for _, x in under])
    num(rows, "H outer head face to the head underside", r["H"], head_h, src)
    num(rows, "L head underside to the tip", part.length, diff(total, head_h), src)
    wide = one([radius for radius, _ in under])
    num(rows, "r round under the head", r["r"], diff(wide, shank), src)
    near = [x for radius, x in circles if shank is not None and abs(radius - shank) < 1e-4]
    num(rows, "r round reaches the shank", r["r"], diff(min(near, default=None), head_h), src)
    width = across(flats(faces))
    num(rows, "B across the flats of the head", r["B"], width, src)
    rows.gap("(C) across the corners of the head", r["C"] if "C" in r else r["B"] * 2 / ROOT3, None if width is None else width * 2 / ROOT3,
             src, "a reference dimension in parentheses")
    corner = None if width is None else width / ROOT3
    run = min(stations_at(edges, corner), default=None) if corner else None
    if part.design == "strcb-round-head":
        sphere = (run * run + corner * corner) / (2 * run) if run else None
        num(rows, "SR2 spherical crown, top at x = 0", r["SR2"], sphere, src)
    else:
        face = one([radius for radius, x in big if abs(x) < TOL])
        num(rows, "chamfer on the outer head face starts at diameter B", r["B"], None if face is None else 2 * face, src)
        rows.num("30 degree chamfer on the outer head face", 30, head_chamfer(face, corner, run) if corner else None, .01, src)
    return head_h


def tip_chamfer_rows(rows, part, total, faces, edges, leg, radial_leg, src):
    """The chamfer at the tip end of a full shank. -> the station where it starts."""
    shank = part.size / 2
    circles = rings(edges)
    start = max((x for radius, x in circles if abs(radius - shank) < 1e-4), default=None)
    end = one([radius for radius, x in circles if abs(x - total) < 1e-4 and radius < shank - 1e-4]) if total else None
    axial, radial = diff(total, start), None if end is None else shank - end
    rows.gap("tip chamfer leg along the axis", leg, axial, src, "no size is printed; scaled from the drawing")
    if radial_leg is not None:
        rows.gap("tip chamfer leg across the axis", radial_leg, radial, src, "no size is printed; scaled from the drawing")
    angle = math.degrees(math.atan2(radial, axial)) if radial is not None and axial is not None else None
    if radial_leg is None:                  # the round head: 45 degrees is printed
        rows.num("45 degree chamfer on the tip end only", 45, angle, .01, src)
    else:
        rows.true("chamfer on the tip end only", angle is not None and 1 < angle < 89, src, "drawn, no angle printed")
    return start


def neck_row(rows, part, got, head_h, src):
    r = part.row
    spec = r["l1"] if "l1" in r and part.design != "strcb-stopper-bolt" else r["l"]
    num(rows, "(l) head underside to the start of the thread", spec, diff(got, head_h), src)


def bolt_rows(rows, part, total, body, faces, edges, threads, src):
    from .catalogue import CHAMFERS
    r = part.row
    head_h = head_rows(rows, part, total, body, faces, edges, src)
    column = "round_head" if part.design == "strcb-round-head" else "stopper"
    column += "_socket" if part.socket else ""
    end = tip_chamfer_rows(rows, part, total, faces, edges, CHAMFERS[part.size][column],
                           None if part.design == "strcb-round-head" else CHAMFERS[part.size][column + "_radial"], src)
    start = thread_rows(rows, part, threads, True, end, src)
    neck_row(rows, part, start, head_h, src)
    if part.socket:
        width, depth = r["B1"], r["l2"] if part.design == "strcb-round-head" else r["l1"]
        socket_rows(rows, faces, edges, total, -1, width, depth, src)
    else:
        rows.true("no socket in a plain type", not flats(faces, inward=True), src)


def round_tip_rows(rows, part, total, body, faces, edges, threads, src):
    r = part.row
    head_h = head_rows(rows, part, total, body, faces, edges, src)
    shank, pilot = part.size / 2, r["d"] / 2
    circles = rings(edges)
    foot = max((x for radius, x in circles if abs(radius - shank) < 1e-4), default=None)
    num(rows, "Z chamfer foot to the top of the tip", r["Z"], diff(total, foot), src)
    small = [(radius, x) for radius, x in circles if foot is not None and x > foot + TOL]
    radius = one([rad for rad, _ in small])
    num(rows, "d pilot diameter", r["d"], None if radius is None else 2 * radius, src)
    near, far = two([x for _, x in small])
    angle = math.degrees(math.atan2(shank - radius, near - foot)) if near is not None and radius is not None else None
    rows.num("60 degree chamfer from the thread to the pilot, from the axis", 60, angle, .01, src)
    height = diff(total, far)
    sphere = (height * height + pilot * pilot) / (2 * height) if height else None
    num(rows, "SR1 spherical tip, top at the end of L", r["SR1"], sphere, src)
    start = thread_rows(rows, part, threads, True, foot, src)
    neck_row(rows, part, start, head_h, src)
    rows.true("no socket", not flats(faces, inward=True), src)


def screw_rows(rows, part, total, faces, edges, threads, src):
    from .catalogue import CHAMFERS
    r = part.row
    num(rows, "L end face to end face", part.length, total, src)
    shank = max(radii_of(faces), default=None)
    num(rows, "M diameter under the thread", part.size, None if shank is None else 2 * shank, src)
    circles = rings(edges)
    half = part.size / 2
    on = [x for radius, x in circles if abs(radius - half) < 1e-4]
    first, last = two(on)
    socket_end = one([radius for radius, x in circles if abs(x) < TOL and radius < half - 1e-4])
    rows.gap("chamfer on the socket end", CHAMFERS[part.size]["screw_socket_end"], first, src,
             "no size is printed; scaled from the drawing")
    rows.true("socket end chamfer at 45 degrees",
              socket_end is not None and first is not None and abs(half - socket_end - first) < BAND, src, "drawn, no angle printed")
    tip = one([radius for radius, x in circles if total and abs(x - total) < 1e-4])
    num(rows, "(d) flat of the hardened tip", r["d"], None if tip is None else 2 * tip, src)
    axial, radial = diff(total, last), None if tip is None else half - tip
    angle = math.degrees(math.atan2(radial, axial)) if axial is not None and radial is not None else None
    rows.num("45 degree chamfer from d to M", 45, angle, .01, src)
    start = thread_rows(rows, part, threads, True, last, src)
    rows.true("thread runs from the socket end chamfer", start is not None and first is not None and abs(start - first) < .01, src)
    socket_rows(rows, faces, edges, 0.0, 1, r["B1"], r["l"], src)


def nut_rows(rows, part, box, faces, edges, src):
    from .catalogue import NUT
    r, nut = part.row, NUT[part.size]
    thick = nut["T1" if part.fine else "T"]
    low, high = (box[0][0], box[1][0]) if box else (None, None)
    num(rows, ("T1" if part.fine else "T") + " nut thickness", thick, diff(high, low), src)
    width = across(flats(faces))
    num(rows, "B nut across flats", r["B"], width, src)
    rows.true("nut bore at M", any(abs(x - part.size / 2) < 1e-4 for x in radii_of(faces)), src,
              "a plain bore; the thread in the nut is not modeled")
    face = one([radius for radius, x in rings(edges) if high is not None and abs(x - high) < 1e-4 and radius > part.size / 2 + 1e-4])
    corner = None if width is None else width / ROOT3
    far = max(stations_at(edges, corner), default=None) if corner else None
    near = min(stations_at(edges, corner), default=None) if corner else None
    angle = head_chamfer(face, corner, diff(high, far)) if corner else None
    rows.num("(30) degree chamfer on the nut face away from the head", 30, angle, .01, src)
    rows.true("no chamfer on the other nut face", near is not None and low is not None and abs(near - low) < 1e-4, src)
    never(rows, "place of the nut on the thread", "no dimension", src, "appearance, approximate")


def extent(body):
    return body["bbox"]["max"][0] - body["bbox"]["min"][0]


def evaluate(part, measurement, faces, edges, threads):
    """`faces` and `edges` are lists by body: the part's first, then the nut's."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    locating = part.design.startswith("strcb-round")
    bodies = sorted(measurement.get("bodies", []), key=extent, reverse=True)
    wanted = 2 if locating else 1
    rows.eq("closed bodies", wanted, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    boxes = [(b["bbox"]["min"], b["bbox"]["max"]) for b in bodies]
    box = boxes[0] if boxes else None
    num(rows, "outer end face at x = 0", 0, box[0][0] if box else None, src, "the tip is at the far end")
    total = box[1][0] + 0.0 if box else None
    if part.design == "strcb-stopper-screw":
        screw_rows(rows, part, total, faces[0], edges[0], threads, src)
    elif part.design == "strcb-round-tip":
        round_tip_rows(rows, part, total, box, faces[0], edges[0], threads, src)
    else:
        bolt_rows(rows, part, total, box, faces[0], edges[0], threads, src)
    if locating:
        nut_rows(rows, part, boxes[1] if len(boxes) == 2 else None, faces[1] if len(faces) > 1 else [],
                 edges[1] if len(edges) > 1 else [], src)
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    measured = run_measure(design, [{"command": "inspect.measure", "params": {}}], out, "stopper-bolt")[0]
    names = [b["name"] for b in sorted(measured.get("bodies", []), key=extent, reverse=True)]
    commands = [{"command": command, "params": {"body": name}} for name in names for command in ("model.faces", "model.edges")]
    replies = run_measure(design, commands + [{"command": "model.threads", "params": {}}], out, "stopper-bolt-faces")
    faces = [_reply(replies[2 * i], "faces") for i in range(len(names))] or [[]]
    edges = [_reply(replies[2 * i + 1], "edges") for i in range(len(names))] or [[]]
    return evaluate(part, measured, faces, edges, replies[-1]["threads"])
