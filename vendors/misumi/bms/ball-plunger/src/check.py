"""Spec check of an inserted ball plunger against MISUMI 2019 US pp.1748-1749, read from data/ on its own (never the design's tables).

The plunger lies along X: the end face of the body on the ball side is x = 0, the ball stands S out of it to -x, and the socket, slot or nuts
are at the other end face, x = L. Every letter is measured on the feature its extension lines end at (the list is in the pull request).
"""
import math

from runtime.check import GAP, Rows, run_measure

from .catalogue import DRAWING

TOL = 2e-3
BODIES = {"bms-adjustable-plunger": ["Plunger", "Ball", "Front nut", "Rear nut"]}


def names(part):
    return BODIES.get(part.design, ["Plunger", "Ball"])


def near(a, b, tol=TOL):
    return a is not None and abs(a - b) <= tol


def rings(edges):
    """(radius, x) of every edge that runs round the X axis at one x, whole circles and arcs."""
    out = set()
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < TOL:
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.add((round(radii[0], 3) + 0.0, round(stations[0], 3) + 0.0))
    return sorted(out)


def planes(faces):
    return [(f["plane_normal"], f["centroid"]) for f in faces
            if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")]


def across(faces, low, high):
    """Six hexagon walls around the X axis between two x: [distance between opposite walls], and where the walls are centered along X.
    A wall counts when it looks at the axis."""
    found = []
    for n, c in planes(faces):
        if abs(n[0]) < 1e-6 and low - TOL < c[0] < high + TOL:
            away = n[1] * c[1] + n[2] * c[2]
            if away < 0:
                found.append((-2 * away, c[0], math.degrees(math.atan2(n[2], n[1])) % 360))
    return sorted(found, key=lambda f: f[2])


class Measure:
    def __init__(self, part, measurement, faces, edges, threads):
        self.part, self.faces, self.edges, self.threads = part, faces, edges, threads
        self.v = part.letters
        self.rows = Rows()
        self.src = f"{part.source} 2019 US p.{part.page}"
        self.bodies = {b.get("name"): b for b in measurement.get("bodies", [])}

    def num(self, name, want, got, note=""):
        self.rows.num(name, want, got, TOL, self.src, note)

    def true(self, name, value, note=""):
        self.rows.true(name, value, self.src, note)

    def gap(self, name, spec, why):
        self.rows.rows.append((GAP, name, spec, "-", "", self.src, why + "; never checked"))

    def end(self, body, side, axis):
        return ((self.bodies.get(body) or {}).get("bbox") or {}).get(side, [None] * 3)[axis]

    def span(self, name, body, low, high, axis=0):
        self.num(f"{name}, from", low, self.end(body, "min", axis))
        self.num(f"{name}, to", high, self.end(body, "max", axis))

    def common(self):
        v, wanted = self.v, names(self.part)
        closed = sorted(str(n) for n, b in self.bodies.items() if b.get("closed"))
        self.rows.eq("closed bodies", ", ".join(sorted(wanted)), ", ".join(closed), self.src)
        self.span("L, end face to end face (x)", "Plunger", 0, v["L"])
        for axis, name in ((1, "y"), (2, "z")):
            self.span(f"M, outside of the body ({name})", "Plunger", -v["M"] / 2, v["M"] / 2, axis)
            self.span(f"d, ball ({name})", "Ball", -v["d"] / 2, v["d"] / 2, axis)
        low, high = self.end("Ball", "min", 0), self.end("Ball", "max", 0)
        self.num("S, ball top to the end face on the ball side (x = -S)", -v["S"], low)
        self.num("d, ball along the axis", v["d"], None if None in (low, high) else high - low)
        self.num("M, outside of the body, ball end", v["M"] / 2, self.ring(0, v["M"] / 2))
        self.num("M, outside of the body, far end", v["M"] / 2, self.ring(v["L"], v["M"] / 2))
        mouth = math.sqrt(v["S"] * (v["d"] - v["S"]))
        self.num("mouth: radius where the ball leaves the end face", mouth, self.ring(0, mouth), "follows from the printed d and S")

    def ring(self, x, radius):
        """The radius of the circle at this x that is the wanted one, or None."""
        return next((r for r, s in rings(self.edges.get("Plunger", [])) if near(s, x) and near(r, radius)), None)

    def stray(self, allowed):
        """Circles of the body at a place no letter of the page accounts for."""
        left = [(r, x) for r, x in rings(self.edges.get("Plunger", []))
                if not any(near(x, ax) and near(r, ar) for ar, ax in allowed)]
        self.true("no other circle on the body", not left, f"(radius, x) {left}")

    def hexagon(self, name, body, size, low, high):
        """Six walls B apart over the whole depth. The page draws two flats left and right and two corners up and down."""
        walls = across(self.faces.get(body, []), low, high)
        self.rows.eq(f"{name}: walls", 6, len(walls), self.src)
        for i in range(6):
            self.num(f"{name}: across flats, wall {i + 1}", size, walls[i][0] if len(walls) == 6 else None)
        self.true(f"{name}: walls 60 degrees apart, two of them left and right",
                  len(walls) == 6 and all(near(a % 60, 0, .01) or near(a % 60, 60, .01) for _, _, a in walls))
        middle = {round(x, 3) + 0.0 for _, x, _ in walls}
        self.true(f"{name}: walls run from x = {low:g} to {high:g}", len(middle) == 1 and near(middle.pop(), (low + high) / 2))

    def floors(self, body, way):
        return sorted({round(c[0], 3) + 0.0 for n, c in planes(self.faces.get(body, [])) if n[0] * way > .999999})

    def outside(self, sizes):
        got = sorted(str(t.get("designation")) for t in self.threads)
        self.rows.eq("threads", ", ".join(sorted(sizes)), ", ".join(got), self.src)

    def socket(self):
        v, part = self.v, self.part
        start = v["L"] - v["l"]
        self.hexagon("B, hex socket at the end away from the ball", "Plunger", v["B"], start, v["L"])
        allowed = [(v["M"] / 2, 0), (v["M"] / 2, v["L"]), (math.sqrt(v["S"] * (v["d"] - v["S"])), 0)]
        floors = [start, v["L"]]
        if "h" in v:
            floors.insert(0, start - part.scaled)
            allowed += [(v["h"] / 2, start), (v["h"] / 2, start - part.scaled)]
            self.num("h, small hole at the socket floor (radius)", v["h"] / 2, self.ring(start, v["h"] / 2))
            self.gap("length of the h hole", f"{part.scaled:g}", "not printed, scaled from the drawing")
        found = self.floors("Plunger", 1)
        self.num("l, floor of the hex socket", start, next((x for x in found if near(x, start)), None), "l is measured from x = L")
        self.rows.eq("flat faces that look away from the ball", len(floors), len(found), self.src)
        self.stray(allowed)
        self.outside([part.thread])

    def slot(self):
        v, part = self.v, self.part
        low = v["L"] - part.scaled
        walls = [(n[2], c) for n, c in planes(self.faces.get("Plunger", [])) if abs(n[2]) > .999999 and low - TOL < c[0] < v["L"] + TOL]
        self.rows.eq("slot walls at the end away from the ball", 2, len(walls), self.src)
        for name, way in (("lower", 1), ("upper", -1)):
            at = [c[2] for n, c in walls if n * way > 0]
            self.num(f"a, {name} slot wall (z)", -way * v["a"] / 2, at[0] if len(at) == 1 else None, "the slot runs along y")
        self.true("the slot runs across the full end", len(walls) == 2 and all(near(c[1], 0) for _, c in walls))
        found = self.floors("Plunger", 1)
        self.rows.eq("flat faces that look away from the ball", 2, len(found), self.src, "slot floor and end face")
        self.gap("slot depth", f"{part.scaled:g}", "not printed, scaled from the drawing")
        self.stray([(v["M"] / 2, 0), (v["M"] / 2, v["L"]), (v["M"] / 2, low), (math.sqrt(v["S"] * (v["d"] - v["S"])), 0)])
        self.outside([part.thread])

    def nuts(self):
        v, part, t = self.v, self.part, DRAWING["nut_t"]
        start, bore = v["L"] - v["l"], (v["M2"] - DRAWING["nut_pitch"]) / 2
        found = self.floors("Plunger", 1)
        self.num("l, end of the M2 thread in the bore", start, next((x for x in found if near(x, start)), None), "l is measured from x = L")
        self.rows.eq("flat faces that look away from the ball", 2, len(found), self.src, "bore floor and end face")
        inner = f"M{v['M2']:g}x{DRAWING['nut_pitch']:g}"
        self.outside([part.thread, inner])
        mine = [x for x in self.threads if x.get("designation") == inner]
        ends = [None, None]
        if len(mine) == 1 and mine[0].get("axis") and mine[0].get("axis_point"):
            one = mine[0]
            ends = sorted(one["axis_point"][0] + one["axis"][0] * one[k] for k in ("start", "end"))
        self.rows.num("M2 thread, from", start, ends[0], .01, self.src)
        self.rows.num("M2 thread, to the end face away from the ball", v["L"], ends[1], .01, self.src)
        rear = v["L"] - v["C"]
        self.span("C and 1.9, rear nut (x)", "Rear nut", rear - t, rear)
        self.span("1.9, front nut (x)", "Front nut", rear - 2 * t, rear - t)
        self.hexagon("2.5, hexagon of the rear nut", "Rear nut", DRAWING["rear_nut_b"], rear - t, rear)
        self.hexagon("2, hexagon of the front nut", "Front nut", DRAWING["front_nut_b"], rear - 2 * t, rear - t)
        self.stray([(v["M"] / 2, 0), (v["M"] / 2, v["L"]), (math.sqrt(v["S"] * (v["d"] - v["S"])), 0), (bore, start), (bore, v["L"])])
        self.gap("drill of the M2 thread, outside of the nuts", f"{2 * bore:g}", "not printed, M2 less the pitch")
        self.gap("screwdriver slits", "no size printed", "not drawn, side not clear on the page")


def evaluate(part, measurement, faces, edges, threads):
    """faces and edges: {body: model.faces / model.edges of it}; threads: model.threads."""
    m = Measure(part, measurement, faces, edges, threads)
    m.common()
    {"bms-hex-plunger": m.socket, "bms-slotted-plunger": m.slot, "bms-adjustable-plunger": m.nuts}[part.design]()
    m.gap("spring, spacer, ball seat, end chamfers", "no size printed", "not drawn")
    m.gap("materials and load", f"{part.material}; {part.load}", "stated as printed")
    return m.rows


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
