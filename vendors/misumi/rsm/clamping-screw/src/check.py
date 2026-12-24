"""Spec check of an inserted clamping or long-lock screw against MISUMI 2019 US pp.1716 and 1717, read from data/ (never from the
designs' tables).

The screw lies along X: the hex socket opens at x = 0 and the clamping end points to +X. Two bodies: "Main" is the threaded body, the
other is the ball ("Ball") or the head of a long-lock screw ("Head"). Each letter is measured on the feature its lines end at:

  L   socket end face to the top of the ball (RSM, RSU), to the flat (FSM, FSU, FSMB, FSUB), to the tooth roots (FSMG, FSUG), to the
      tip or the flat of the head (long-lock)
  S, S1, S2   end face of the threaded body to that same end        d1   ball diameter        d2   diameter of the flat
  B   across the flats of the socket        l   socket end face to the end of the full hexagon (long-lock: l2)
  long-lock: l   socket end face to the end of the full thread diameter        (F)   end face of the body to the tip of the head
             d, d1   head diameter        SR   radius of the head's end        h   rear face of the flat head to its flat

Every circle is tied to its own station along X, so a swapped letter or a part turned end for end puts one at the wrong place.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = .005
X = 0


def bodies_of(part):
    return ("Main", "Head") if part.design.startswith("long") else ("Main", "Ball")


def rings(edges):
    """(station, diameter) of every circular edge around the X axis, from its start, middle and end points."""
    out = set()
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < 1e-5:
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[X] for p in points]
        if max(radii) - min(radii) < 1e-4 and max(stations) - min(stations) < 1e-4:
            out.add((round(stations[0], 3) + 0.0, round(2 * radii[0], 3)))
    return sorted(out)


def planes(faces):
    return [(f["plane_normal"], f["centroid"]) for f in faces
            if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")]


def ends(faces, way):
    """The stations of the flat faces whose outward normal points along X, `way` = +1 or -1."""
    return sorted({round(c[X], 3) + 0.0 for n, c in planes(faces) if n[X] * way > .9999})


def at(circles, station):
    return [d for x, d in circles if abs(x - station) <= TOL]


def one(values):
    return values[0] if len(values) == 1 else None


def match(got, want):
    return len(got) == len(want) and all(abs(a - b) <= TOL for a, b in zip(sorted(got), sorted(want)))


def socket_volume(part):
    return math.sqrt(3) / 2 * part.B ** 2 * part.depth


def opening(part):
    """Diameter of the circle the ball leaves in the end face of the threaded body."""
    r = part.tip_d / 2
    return 2 * math.sqrt(r * r - (r - part.S) ** 2)


def frustum(length, a, b):
    return math.pi * length * (a * a + a * b + b * b) / 12


def dome(part):
    """Height of the head's spherical end over its diameter d."""
    return part.SR - math.sqrt(part.SR ** 2 - part.tip_d ** 2 / 4)


class Measure:
    def __init__(self, part, measurement, faces, edges):
        self.part, self.rows, self.src = part, Rows(), f"{part.source} 2019 US p.{part.page}"
        self.faces, self.names = faces, bodies_of(part)
        self.circles = {name: rings(edges.get(name, [])) for name in self.names}
        found = measurement.get("bodies", [])
        self.rows.eq("closed bodies", ", ".join(sorted(self.names)), ", ".join(sorted(str(b.get("name")) for b in found if b.get("closed"))),
                     self.src)
        self.bodies = {b.get("name"): b for b in found}

    def num(self, name, spec, got, tol=TOL, note=""):
        self.rows.num(name, spec, got, tol, self.src, note)

    def gap(self, name, why, got="-"):
        self.rows.rows.append((GAP, name, "not printed", got, "", self.src, why + "; never checked"))

    def box(self, body, low, high, diameter, what):
        """The body's box: (what the low end is, x), (what the high end is, x), and the diameter around the X axis."""
        found = self.bodies.get(body, {}).get("bbox") or {}
        lo, hi = found.get("min") or [None] * 3, found.get("max") or [None] * 3
        self.num(low[0], low[1], lo[X])
        self.num(high[0], high[1], hi[X])
        for axis, letter in ((1, "Y"), (2, "Z")):
            self.num(f"{what} along {letter}", diameter, None if lo[axis] is None else hi[axis] - lo[axis])
            self.num(f"{body}: centered along {letter}", 0, None if lo[axis] is None else (hi[axis] + lo[axis]) / 2)

    def station(self, body, name, x, diameters):
        got = at(self.circles[body], x)
        self.rows.true(f"{name}: circles {', '.join(f'{d:g}' for d in diameters)}", match(got, diameters), self.src, f"measured {got} at x = {x:g}")

    def only_stations(self, body, stations):
        stray = [c for c in self.circles[body] if not any(abs(c[0] - x) <= TOL for x in stations)]
        self.rows.true(f"{body}: no circle at another station", not stray, self.src, f"(x, diameter) {stray}")

    def volume(self, body, value):
        self.rows.num(f"{body}: volume", value, self.bodies.get(body, {}).get("volume_mm3"), max(value * 1e-4, .002), self.src,
                      "from the printed letters: no other material or cut")

    def socket(self):
        """Six flats around the axis, B apart, from the end face at x = 0 to a floor at l that looks back out of the opening."""
        p, faces = self.part, self.faces.get("Main", [])
        walls = [(n, c) for n, c in planes(faces) if abs(n[X]) < .001]
        self.rows.eq("hex socket: flats", 6, len(walls), self.src)
        across = [-2 * (n[1] * c[1] + n[2] * c[2]) for n, c in walls]        # the walls look at the axis
        self.num("B, smallest across flats", p.B, min(across, default=None))
        self.num("B, largest across flats", p.B, max(across, default=None))
        floors = [x for x in ends(faces, -1) if abs(x) > TOL]
        name = "l2 socket depth" if p.design.startswith("long") else "l socket depth"
        self.num(f"{name}, from the end face opposite the clamping end", p.depth, one(floors))
        self.rows.true("hex socket reaches from x = 0 to its floor",
                       len(walls) == 6 and all(abs(2 * c[X] - p.depth) <= 2 * TOL for _, c in walls), self.src)

    def finish(self):
        self.gap("thread pitch and helix, end chamfers of the thread", "the thread is a plain cylinder at M")
        self.gap("drill cone and corner rounds of the hex socket", "drawn without a size, left out")
        return self.rows


def ball(m):
    p = m.part
    face = p.length - p.S
    m.box("Main", ("socket end face", 0), ("L - S: end face of the threaded body", face), p.M, "M")
    m.station("Main", "socket end face", 0, [p.M])
    m.station("Main", "end face the ball stands out of", face, [p.M, opening(p)])
    m.only_stations("Main", (0, face))
    m.rows.true("the end face at the ball looks to +X", match(ends(m.faces.get("Main", []), 1), [face]), m.src)
    m.socket()
    m.box("Ball", ("back of the ball: L - d1", p.length - p.tip_d), ("L: top of the ball", p.length), p.tip_d, "d1")
    m.volume("Ball", math.pi * p.tip_d ** 3 / 6)
    cap = math.pi * p.S ** 2 * (3 * p.tip_d / 2 - p.S) / 3
    m.volume("Main", math.pi / 4 * p.M ** 2 * face - socket_volume(p) - (math.pi * p.tip_d ** 3 / 6 - cap))
    m.gap("clearance and lip that hold the ball", "the seat is modeled at the ball's own size")
    return m.finish()


def flat(m):
    p = m.part
    face = p.length - p.S
    angle = p.part_type in ("FSM", "FSU")
    letter = "S1" if angle else "S2"
    end = "L: tooth roots" if p.part_type in ("FSMG", "FSUG") else "L: flat of the ball"
    m.box("Main", ("socket end face", 0), (f"L - {letter}: end face of the threaded body", face), p.M, "M")
    m.station("Main", "socket end face", 0, [p.M])
    m.station("Main", "end face at the clamping end", face, [p.M])
    m.only_stations("Main", (0, face))
    m.rows.true("the end face at the ball looks to +X", match(ends(m.faces.get("Main", []), 1), [face]), m.src)
    m.socket()
    m.box("Ball", (f"{letter} starts at the end face of the body", face), (end, p.length), p.tip_d, "d2")
    m.station("Ball", "d2 at the clamping end", p.length, [p.tip_d])
    m.rows.true("the flat looks to +X", match(ends(m.faces.get("Ball", []), 1), [p.length]), m.src)
    m.volume("Main", math.pi / 4 * p.M ** 2 * face - socket_volume(p))
    m.volume("Ball", math.pi / 4 * p.tip_d ** 2 * p.S)
    m.gap("the ball inside the body and its seat", "drawn in dashed lines without a size, left out")
    if not angle:
        m.gap("rounded side of the ball beside d2", "drawn as a cylinder d2")
    if p.part_type in ("FSMG", "FSUG"):
        m.gap("teeth", "drawn beyond the end of L, without a size, left out")
    return m.finish()


def head_edges(m, body_end, rear, shoulder, neck):
    """The circles of the head: the neck between the body and the head's rear face, the head d from there to `shoulder`."""
    p = m.part
    m.station("Head", "neck at the threaded body", body_end, [neck or 0])
    m.station("Head", "rear face of the head", rear, [neck or 0, p.tip_d])
    m.station("Head", "end of the head's cylinder", shoulder, [p.tip_d])
    m.only_stations("Head", (body_end, rear, shoulder))


def long_body(m, body_end):
    """The threaded body with its cone; returns the measured neck diameter, which the page does not print."""
    p = m.part
    m.box("Main", ("socket end face", 0), ("end face of the threaded body", body_end), p.M, "M")
    m.station("Main", "socket end face", 0, [p.M])
    m.station("Main", "l: end of the full thread diameter", p.thread_l, [p.M])
    m.only_stations("Main", (0, p.thread_l, body_end))
    m.socket()
    small = one(at(m.circles["Main"], body_end))
    m.rows.true("the body tapers from M at l to a smaller end face", small is not None and 0 < small < p.tip_d, m.src)
    m.gap("diameter of the neck and of the body's end face", "scaled from the drawing, approximate", "-" if small is None else f"{small:g}")
    if small:
        m.volume("Main", math.pi / 4 * p.M ** 2 * p.thread_l + frustum(body_end - p.thread_l, p.M, small) - socket_volume(p))
    return small


def long(m):
    p = m.part
    body_end, shoulder = p.length - p.F, p.length - dome(p)
    neck = long_body(m, body_end)
    m.box("Head", ("(F) starts at the end face of the body", body_end), ("L: tip of the head", p.length), p.tip_d, "d")
    rear = one([x for x in ends(m.faces.get("Head", []), -1) if abs(x - body_end) > TOL])
    m.rows.true("rear face of the head lies between the body and the SR end", rear is not None and body_end < rear < shoulder, m.src)
    m.gap("length of the head", "scaled from the drawing, approximate", "-" if rear is None else f"{p.length - rear:g}")
    m.rows.true("the head's end is round: no flat looks to +X", not ends(m.faces.get("Head", []), 1), m.src)
    if rear is not None:
        head_edges(m, body_end, rear, shoulder, neck)
        s = dome(p)
        cap = math.pi * s * s * (3 * p.SR - s) / 3                          # SR: a flatter or rounder end has another volume
        m.volume("Head", math.pi / 4 * ((neck or 0) ** 2 * (rear - body_end) + p.tip_d ** 2 * (shoulder - rear)) + cap)
    m.gap("the ball and the shank inside the body", "drawn without a size, left out")
    return m.finish()


def long_flat(m):
    p = m.part
    rear = p.length - p.h
    found = (m.bodies.get("Main", {}).get("bbox") or {}).get("max")
    body_end = found[X] if found else None
    inside = body_end is not None and p.thread_l < body_end < rear
    m.rows.true("the body ends between l and the head", inside, m.src)
    m.gap("length of the neck", "scaled from the drawing, approximate", "-" if body_end is None else f"{rear - body_end:g}")
    if not inside:
        return m.finish()
    neck = long_body(m, body_end)
    m.box("Head", ("the neck starts at the end face of the body", body_end), ("L: flat of the head", p.length), p.tip_d, "d1")
    m.rows.true("h: rear face of the head", any(abs(x - rear) <= TOL for x in ends(m.faces.get("Head", []), -1)), m.src, f"x = {rear:g}")
    m.rows.true("the head's flat looks to +X", match(ends(m.faces.get("Head", []), 1), [p.length]), m.src)
    head_edges(m, body_end, rear, p.length, neck)
    m.volume("Head", math.pi / 4 * ((neck or 0) ** 2 * (rear - body_end) + p.tip_d ** 2 * p.h))
    m.gap("the ball and the shank inside the body", "drawn without a size, left out")
    m.gap("the loose polyacetal cap", "the diameter of its recess is not printed, left out")
    return m.finish()


def evaluate(part, measurement, faces, edges):
    """`faces` and `edges`: body name -> list of the model.faces and model.edges reply."""
    m = Measure(part, measurement, faces, edges)
    return {"ball": ball, "flat": flat, "long": long, "long-flat": long_flat}[part.design](m)


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    names = bodies_of(part)
    commands = [{"command": "inspect.measure", "params": {}}]
    commands += [{"command": f"model.{what}", "params": {"body": name}} for what in ("faces", "edges") for name in names]
    result = run_measure(design, commands, out, "clamping-screw")
    faces = {name: _reply(r, "faces") for name, r in zip(names, result[1:])}
    edges = {name: _reply(r, "edges") for name, r in zip(names, result[1 + len(names):])}
    return evaluate(part, result[0], faces, edges)
