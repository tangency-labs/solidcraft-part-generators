"""Spec check of an inserted adjusting stopper screw against MISUMI 2019 US pp.1694 and 1695, read from data/ on its own (never the design's
tables).

The screw lies along X: the face with the socket, the wrench flats, the head or the knob is at x = 0, the spherical tip is at the other end.
The included nut is a second body, loose on the thread. Each printed letter is measured on the feature its lines end at, and the side a
feature is on is measured with its sign. Values that are not printed are GAP rows, never passes.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

from .catalogue import BOLT, DRAWING, FLAT, KNOB, PILOT

TOL = 1e-5
BAND = .005
ROOT3 = math.sqrt(3)
HEX_UP = [(1, 0), (-1, 0), (.5, ROOT3 / 2), (.5, -ROOT3 / 2), (-.5, ROOT3 / 2), (-.5, -ROOT3 / 2)]        # corners up and down
HEX_SIDE = [(z, y) for y, z in HEX_UP]                                                                    # corners at the sides
TWO = [(1, 0), (-1, 0)]


def rings(edges):
    """(radius, x) of every circular edge or arc around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        found = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in found) or max(math.dist(p, q) for p in found for q in found) < TOL:
            continue
        radii, places = [math.hypot(p[1], p[2]) for p in found], [p[0] for p in found]
        if max(radii) - min(radii) < TOL and max(places) - min(places) < TOL:
            out.append((radii[0], places[0]))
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
    half = one([abs(f[2]) for f in found])
    return None if half is None else 2 * half


def around(faces):
    """The radii of the round walls about the X axis, from the inside out."""
    return uniq([c["radius"] for c in hole_cylinders(faces)
                 if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < 1e-4], tol=1e-4)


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


class Screw:
    """The screw body, read once: `walls` are its flat faces square to the axis, `tip` is the end of its box."""

    def __init__(self, box, faces, edges):
        self.box, self.faces, self.circles = box, faces, rings(edges)
        self.walls, self.radii = stations(faces), around(faces)
        found = flats(faces)
        self.inside, self.outside = [f for f in found if f[2] < 0], [f for f in found if f[2] > 0]
        self.tip = box[1][0] if box else None

    def ends(self, radius):
        """(first, last) x of the circles of this radius."""
        at = [x for r, x in self.circles if abs(r - radius) < 1e-4]
        return (min(at), max(at)) if at else (None, None)

    def wall(self, index, count):
        return self.walls[index] if len(self.walls) == count else None


def walls_row(rows, screw, count, names, src):
    rows.eq(f"flat faces square to the axis: {names}", count, len(screw.walls), src, "the tip has none")
    num(rows, "tool end at x = 0", 0, screw.walls[0] if screw.walls else None, src, "the tip is at the other end")


def tip_row(rows, screw, r, diameter, src):
    """SR from the circle where the cylinder ends and the top of the tip: radius (a * a + h * h) / (2 * h)."""
    edge, height = screw.ends(diameter / 2)[1], None
    if edge is not None and screw.tip is not None:
        height = screw.tip - edge
    got = (diameter * diameter / 4 + height * height) / (2 * height) if height and height > TOL else None
    num(rows, "SR of the tip", r["SR"], got, src, "from the circle where the sphere starts and the top of the tip")


def socket_rows(rows, screw, letter, width, depth, directions, count, src):
    corners = "up and down" if directions is HEX_UP else "at the sides"
    num(rows, f"{letter} across the flats of the socket, corners {corners}", width, across(screw.inside, directions), src)
    num(rows, "l depth of the socket", depth, minus(screw.wall(1, count), screw.wall(0, count)), src)
    rows.true("the socket opens at the tool end", screw.inside and all(0 < f[3] < depth for f in screw.inside), src)
    never(rows, "drill point of the socket", "no size", src, "drawn without a size, left out: the socket has a flat floor")


def tip_start(r, end, diameter):
    """Where a cylinder meets the sphere SR whose top is at `end`."""
    return end - r["SR"] + math.sqrt(r["SR"] ** 2 - diameter ** 2 / 4)


def hex_socket(rows, part, screw, src):
    r = part.row
    walls_row(rows, screw, 2, "socket face, socket floor", src)
    num(rows, "L", part.length, minus(screw.tip, screw.wall(0, 2)), src, "with the tip")
    socket_rows(rows, screw, "B1", r["B1"], r["l"], HEX_UP, 2, src)
    rows.eq("no flats on the outside", 0, len(screw.outside), src)
    num(rows, "M thread diameter", r["M"], twice(one(screw.radii)), src)
    tip_row(rows, screw, r, r["M"], src)
    never(rows, "chamfer at the socket end", "no size", src, "left out")
    return 0, tip_start(r, part.length, r["M"])


def wrench_flats(rows, part, screw, src):
    r = part.row
    walls_row(rows, screw, 2, "end face, end of the wrench flats", src)
    num(rows, "L", part.length, minus(screw.tip, screw.wall(0, 2)), src, "with the tip")
    num(rows, "A across the two wrench flats", r["A"], across(screw.outside, TWO), src)
    num(rows, "l1 length of the wrench flats", r["l1"], minus(screw.wall(1, 2), screw.wall(0, 2)), src)
    rows.true("the wrench flats are at the end without the tip", screw.outside and all(0 < f[3] < r["l1"] for f in screw.outside), src)
    rows.eq("no socket", 0, len(screw.inside), src)
    num(rows, "M thread diameter", r["M"], twice(one(screw.radii)), src)
    tip_row(rows, screw, r, r["M"], src)
    never(rows, "chamfer at the wrench end", "no size", src, "left out")
    return 0, tip_start(r, part.length, r["M"])


def flat_tip(rows, part, screw, src):
    r = part.row
    walls_row(rows, screw, 3, "socket face, socket floor, shoulder", src)
    shoulder = screw.wall(2, 3)
    num(rows, "L", part.length, minus(screw.tip, screw.wall(0, 3)), src, "with the tip")
    num(rows, "E shoulder to the top of the tip", r["E"], minus(screw.tip, shoulder), src, "with the tip")
    socket_rows(rows, screw, "B1", r["B1"], r["l"], HEX_UP, 3, src)
    pilot, outside = screw.radii if len(screw.radii) == 2 else (None, None)
    num(rows, "D diameter of the tip end", r["D"], twice(pilot), src)
    num(rows, "t across the two flats of the tip end", r["t"], across(screw.outside, TWO), src)
    rows.true("the flats are on the tip end", screw.outside and all(part.length - r["E"] < f[3] < part.length for f in screw.outside), src)
    num(rows, "M thread diameter", r["M"], twice(outside), src)
    tip_row(rows, screw, r, r["D"], src)
    never(rows, "chamfers of the threaded part", "no size", src, "left out")
    never(rows, "turn of the socket against the flats of the tip end", "no angle", src, "drawn as in the two end views of the page")
    return 0, part.length - r["E"]


def hex_head(rows, part, screw, src):
    r = part.row
    walls_row(rows, screw, 3, "top of the head, socket floor, underside", src)
    under = screw.wall(2, 3)
    num(rows, "H height of the head", r["H"], minus(under, screw.wall(0, 3)), src)
    num(rows, "L underside of the head to the top of the tip", part.length, minus(screw.tip, under), src, "without H")
    num(rows, "B across the flats of the head, corners up and down", r["B"], across(screw.outside, HEX_UP), src)
    rows.true("the hexagon is the head", screw.outside and all(0 < f[3] < r["H"] for f in screw.outside), src)
    rows.num("(C) across the corners of the head", r["C"], twice(screw.box[1][2]) if screw.box else None, .0501, src, "a reference value, printed to 0.1 mm")
    socket_rows(rows, screw, "B1", r["B1"], r["l"], HEX_SIDE, 3, src)
    num(rows, "M thread diameter", r["M"], twice(one(screw.radii)), src)
    tip_row(rows, screw, r, r["M"], src)
    never(rows, "R1 or less under the head, 30 degrees on the head", "a limit and an angle", src, "no size to draw them with, left out")
    end = r["H"] + part.length
    return r["H"] + r["l1"], tip_start(r, end, r["M"])


def knurled_knob(rows, part, screw, src):
    r, cut = part.row, DRAWING["knob_c"]
    walls_row(rows, screw, 3, "outer face of the knob, socket floor, underside", src)
    under = screw.wall(2, 3)
    num(rows, "A length of the knob", r["A"], minus(under, screw.wall(0, 3)), src)
    num(rows, "L underside of the knob to the top of the tip", part.length, minus(screw.tip, under), src, "without A")
    socket_rows(rows, screw, "B2", r["B2"], r["l"], HEX_UP, 3, src)
    rows.eq("no flats on the outside", 0, len(screw.outside), src)
    outside, knob = screw.radii if len(screw.radii) == 2 else (None, None)
    num(rows, "B1 diameter of the knob", r["B1"], twice(knob), src)
    first, last = screw.ends(r["B1"] / 2)
    num(rows, "C1 chamfer of the knob along the axis", cut, first, src, "on the outer face")
    num(rows, "C1 chamfer of the knob across the axis", cut, minus(r["B1"] / 2, one([a for a, x in screw.circles if abs(x) < TOL])), src)
    num(rows, "no chamfer on the underside of the knob", r["A"], last, src, "the page draws one on the outer face only")
    num(rows, "M thread diameter", r["M"], twice(outside), src)
    tip_row(rows, screw, r, r["M"], src)
    never(rows, "crisscross knurl", "no size", src, "not modeled: the knob is a plain cylinder at B1")
    end = r["A"] + part.length
    return r["A"] + r["l1"], tip_start(r, end, r["M"])


def nut_rows(rows, part, box, faces, span, src):
    r = part.row
    num(rows, "B across the flats of the nut, corners up and down", r["B"], across(flats(faces), HEX_UP), src)
    rows.num("(C) across the corners of the nut", r["C"], box[1][2] - box[0][2] if box else None, .0501, src, "a reference value, printed to 0.1 mm")
    num(rows, "T thickness of the nut", r["T"], minus(box[1][0], box[0][0]) if box else None, src)
    num(rows, "M thread diameter in the nut", r["M"], twice(one(around(faces))), src)
    rows.true("the nut is on the thread", box and span[0] - BAND < box[0][0] and box[1][0] < span[1] + BAND, src)
    never(rows, "place of the nut along the thread", "no size", src, "chosen: the middle of the thread")
    never(rows, "(30 degrees) chamfers of the nut", "an angle only", src, "left out")


def thread_rows(rows, part, box, span, threads, src):
    r = part.row
    name = f"M{r['M']}x{r['pitch']:g}" if r["thread"] == "F" else f"M{r['M']}"
    kind = "fine" if r["thread"] == "F" else "coarse"
    rows.eq(f"{kind} thread on the screw and in the nut", [name, name], [str(t.get("designation", "")).replace(" ", "") for t in threads], src)
    wanted = sorted([span, (box[0][0], box[1][0])]) if box else []
    got = sorted(interval(t) for t in threads)
    fits = len(got) == len(wanted) and all(abs(a - b) < .01 for g, w in zip(got, wanted) for a, b in zip(g, w))
    rows.true("the thread runs from its printed start to the tip, and through the nut", wanted and fits, src, f"screw: x = {span[0]:g} to {span[1]:.4f}")


def extent(body):
    return body["bbox"]["max"][0] - body["bbox"]["min"][0]


def ordered(measurement):
    return sorted(measurement.get("bodies", []), key=extent, reverse=True)


def evaluate(part, measurement, faces, edges, threads):
    """`faces` and `edges` hold one list for each body, the longer body (the screw) first."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = ordered(measurement)
    rows.eq("closed bodies: the screw and its nut", 2, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    boxes = [(b["bbox"]["min"], b["bbox"]["max"]) for b in bodies][:2]
    boxes += [None] * (2 - len(boxes))
    screw = Screw(boxes[0], faces[0], edges[0])
    run = {FLAT: wrench_flats, PILOT: flat_tip, BOLT: hex_head, KNOB: knurled_knob}.get(part.design, hex_socket)
    span = run(rows, part, screw, src)
    nut_rows(rows, part, boxes[1], faces[1], span, src)
    thread_rows(rows, part, boxes[1], span, threads, src)
    never(rows, "material, hardness and surface treatment", part.kind["material"], src, "stated, not modeled")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    measured = run_measure(design, [{"command": "inspect.measure", "params": {}}], out, "stopper-screw")[0]
    names = [b["name"] for b in ordered(measured)][:2]
    commands = [{"command": command, "params": {"body": name}} for name in names for command in ("model.faces", "model.edges")]
    replies = run_measure(design, commands + [{"command": "model.threads", "params": {}}], out, "stopper-screw-faces")
    faces = [_reply(replies[2 * i], "faces") if i < len(names) else [] for i in range(2)]
    edges = [_reply(replies[2 * i + 1], "edges") if i < len(names) else [] for i in range(2)]
    return evaluate(part, measured, faces, edges, replies[-1]["threads"])
