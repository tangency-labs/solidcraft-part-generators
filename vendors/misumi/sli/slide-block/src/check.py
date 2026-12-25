"""Spec check of an inserted MISUMI slide block against 2019 US p.732, read from data/ on its own (never the design's tables).

The block stands as the front view shows it: A along X from x = 0, B along Z from the bottom at z = 0, L along Y; the front end you look at is y = 0.
Each letter on the feature its lines end at:

  A side to side of the base    B bottom to top    L front end to rear end    T bottom to the shoulders
  C side of the base to the side of the top part, on both sides
  SS bottom to the axis of one thread in the FRONT end, at A / 2
  SQ side of the base to the hole axes, from both sides; Y bottom to the lower axes; G lower to upper axes: four threads in the FRONT end
  JD LEFT edge of the top to the axes of two threads in the TOP; Y FRONT end to the first axis; G first to second axis
  TM side of the base to the groove, from both sides; F groove width; both grooves are in the BOTTOM, 1.5 deep
  M x 2 thread depth from the front end or from the top
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING, TAPS

BODY = "Block"
TOL = .005
S2 = math.sqrt(.5)
X, Y, Z = 0, 1, 2
AXIS = "XYZ"


def disk(d):
    return math.pi * d * d / 4


def flats(faces, normal):
    """The flat faces with this outward normal: (offset along the normal, centroid), by offset."""
    out = []
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        if f.get("surface_type") == "plane" and n and c and sum(a * b for a, b in zip(n, normal)) > .9999:
            out.append((round(sum(a * b for a, b in zip(n, c)), 4) + 0.0, c))
    return sorted(out, key=lambda p: p[0])


def offsets(faces, normal):
    return sorted({p[0] for p in flats(faces, normal)})


def at(faces, axis, point):
    """The diameters of the cylinders along `axis` through `point` (its coordinate along the axis is ignored), smallest first."""
    return sorted(2 * c["radius"] for c in hole_cylinders(faces) if abs(c["axis"][axis]) > .999
                  and all(abs(c["origin"][i] - point[i]) < .02 for i in range(3) if i != axis))


def only(values):
    return values[0] if len(values) == 1 else None


def pick(values, count, index):
    return values[index] if len(values) == count else None


def placed_threads(threads):
    """(designation, axis index, axis point, low, high): SolidCraft gives start and end along the thread's own axis from its axis point."""
    out = []
    for t in threads:
        axis, point = t["axis"], t["axis_point"]
        k = max(range(3), key=lambda i: abs(axis[i]))
        low, high = sorted(point[k] + axis[k] * t[e] for e in ("start", "end"))
        out.append((t.get("designation"), k, point, low, high))
    return out


class Measure:
    def __init__(self, part, measurement, faces, threads):
        self.part, self.faces = part, faces
        self.threads = placed_threads(threads)
        self.rows = Rows()
        self.src = f"{part.source} 2019 US p.{part.page}"
        bodies = measurement.get("bodies", [])
        self.body = bodies[0] if len(bodies) == 1 else {}
        self.rows.eq("closed bodies", BODY, ", ".join(str(b.get("name")) for b in bodies if b.get("closed")), self.src)
        self.box = self.body.get("bbox") or {"min": [None] * 3, "max": [None] * 3}
        self.removed = 0.0          # volume of the holes
        self.axes = {X: set(), Y: set(), Z: set()}
        self.count = 0              # threads expected

    def num(self, name, spec, got, tol=TOL, note=""):
        self.rows.num(name, spec, got, tol, self.src, note)

    def gap(self, name, why):
        self.rows.rows.append((GAP, name, "-", "-", "", self.src, why + "; never checked"))

    def envelope(self, x, y, z):
        for i, (low, high) in enumerate((x, y, z)):
            self.num(f"envelope {AXIS[i]} from", low, self.box["min"][i])
            self.num(f"envelope {AXIS[i]} to", high, self.box["max"][i])

    def faces_at(self, label, normal, expected):
        """Every flat face with this outward normal, by its place along it: an extra, a missing or a moved face fails."""
        got = offsets(self.faces, normal)
        self.rows.eq(f"{label}: number of flat faces", len(expected), len(got), self.src)
        for i, (name, value) in enumerate(sorted(expected, key=lambda e: e[1])):
            self.num(f"{label}: {name}", value, pick(got, len(expected), i))

    def hole(self, label, axis, point, diameters, names):
        """Every cylinder on this axis, by diameter."""
        self.axes[axis].add(tuple(round(point[i], 2) + 0.0 for i in range(3) if i != axis))
        got = at(self.faces, axis, point)
        self.rows.eq(f"{label}: coaxial cylinders", len(diameters), len(got), self.src)
        for i, (value, name) in enumerate(sorted(zip(diameters, names))):
            self.num(f"{label}: {name}", value, pick(got, len(diameters), i))

    def floor(self, label, normal, point, value):
        """The floor of a counterbore: the flat face with this outward normal at this place on the axis of the hole."""
        k = max(range(3), key=lambda i: abs(normal[i]))
        found = [c for _, c in flats(self.faces, normal)
                 if all(abs(c[i] - point[i]) < .02 for i in range(3) if i != k) and abs(c[k] - value) < TOL]
        self.num(label, value, found[0][k] if len(found) == 1 else None)

    def no_other_holes(self):
        """Every cylinder of the part lies on the axis of a hole that was asked for."""
        other = 0
        for c in hole_cylinders(self.faces):
            k = max(range(3), key=lambda i: abs(c["axis"][i]))
            place = [c["origin"][i] for i in range(3) if i != k]
            other += not any(math.dist(place, known) < .03 for known in self.axes[k])
        self.rows.eq("cylinders on no printed hole axis", 0, other, self.src)

    def thread(self, label, axis, point, low, high, designation, tap):
        """A tapped hole: its designation, its axis and the length it is threaded over. The tap drill is not printed."""
        self.count += 1
        self.axes[axis].add(tuple(round(point[i], 2) + 0.0 for i in range(3) if i != axis))
        mine = [t for t in self.threads if t[1] == axis and all(abs(t[2][i] - point[i]) < .02 for i in range(3) if i != axis)]
        one = mine[0] if len(mine) == 1 else None
        self.rows.eq(f"{label}: thread", designation, one[0] if one else None, self.src)
        self.num(f"{label}: thread from", low, one[3] if one else None, .01)
        self.num(f"{label}: thread to", high, one[4] if one else None, .01)
        bores = at(self.faces, axis, point)
        bore = only(bores) if bores and abs(bores[0] - tap) < .1 else None
        self.rows.true(f"{label}: one bore on the thread axis", bore is not None, self.src)
        self.gap(f"{label}: tap drill bore diameter", "not printed, appearance, approximate")
        self.removed += disk(bore or 0.0) * (high - low)

    def finish(self, solid):
        self.rows.eq("threads in all", self.count, len(self.threads), self.src)
        self.no_other_holes()
        volume = solid - self.removed
        self.rows.num("volume", volume, self.body.get("volume_mm3"), volume * 1e-5, self.src,
                      "from the printed letters and the tapped bores as measured: no other material or cut")
        for name in ("material", "surface treatment", "surface roughness"):
            self.gap(name, "stated or left out, not geometry")
        return self.rows


def merged(places):
    """Faces at the same place count once."""
    out = {}
    for name, value in places:
        out[round(value, 4)] = f"{out[round(value, 4)]} and {name}" if round(value, 4) in out else name
    return [(name, value) for value, name in out.items()]


def shoulders(m):
    """T from the shoulders, the flat faces that look up between the bottom and the top. -> T as measured."""
    part = m.part
    low, high = part.t + DRAWING["t_lower"], part.t + DRAWING["t_upper"]
    got = only([z for z in offsets(m.faces, (0, 0, 1)) if low - .05 < z < high + .05])
    m.num("T bottom to the shoulders", (low + high) / 2, got, (high - low) / 2 + 1e-4, f"printed limits {low:g} to {high:g} mm")
    return got or part.t


def places(part):
    """[(label, axis, point)] of the threads of the alteration."""
    v = part.values
    if part.alteration == "SS":
        return [("SS thread in the front end", Y, (part.a / 2, 0, v["SS"]))]
    if part.alteration == "SQ":
        return [(f"SQ {row} {side} thread in the front end", Y, (x, 0, z)) for row, z in (("lower", v["Y"]), ("upper", v["Y"] + v["G"]))
                for side, x in (("left", v["SQ"]), ("right", part.a - v["SQ"]))]
    if part.alteration == "JD":
        return [(f"JD {name} thread in the top", Z, (part.c + v["JD"], y, 0)) for name, y in (("front", v["Y"]), ("rear", v["Y"] + v["G"]))]
    return []


def evaluate(part, measurement, faces, threads=()):
    m = Measure(part, measurement, faces, threads)
    a, b, c, l = part.a, part.b, part.c, part.l
    m.envelope((0, a), (0, l), (0, b))
    t = shoulders(m)
    left, right = [("left side of the base", 0), ("C left side of the top part", -c)], [("A right side of the base", a), ("C right side of the top part", a - c)]
    front, bottom, top = [("front end", 0)], [("bottom", 0)], [("B top", b), ("shoulders", t)]
    if part.alteration == "TM":
        near, far = part.values["TM"], part.values["TM"] + part.values["F"]
        left += [("TM + F inner wall of the left groove", -far), ("TM outer wall of the right groove", -(a - near))]
        right += [("TM outer wall of the left groove", near), ("TM + F inner wall of the right groove", a - far)]
        bottom.append(("groove floors", -DRAWING["groove_depth"]))
        m.removed += 2 * part.values["F"] * DRAWING["groove_depth"] * l
    depth = DRAWING["tap_factor"] * part.values.get("M", 0)
    for label, axis, point in places(part):
        tap = TAPS[f"{part.values['M']:g}"]
        low, high = (0, depth) if axis == Y else (b - depth, b)
        m.thread(label, axis, point, low, high, tap["designation"], float(tap["drill"]))
    if part.alteration in ("SS", "SQ"):
        front.append(("Mx2 thread bore floors", -depth))
    if part.alteration == "JD":
        top.append(("Mx2 thread bore floors", b - depth))
    m.faces_at("faces toward -X", (-1, 0, 0), merged(left))
    m.faces_at("faces toward +X", (1, 0, 0), merged(right))
    m.faces_at("faces toward -Y", (0, -1, 0), front)
    m.faces_at("faces toward +Y", (0, 1, 0), [("L rear end", l)])
    m.faces_at("faces toward -Z", (0, 0, -1), bottom)
    m.faces_at("faces toward +Z", (0, 0, 1), top)
    m.gap("edges chamfered C0.2 to C0.5", "drawn sharp")
    return m.finish((a * b - 2 * c * (b - t)) * l)


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.threads", "params": {}}], out, "slide-block")
    reply = result[1]
    faces = reply["faces"] if isinstance(reply, dict) else reply[0]["faces"]
    return evaluate(part, result[0], faces, result[2]["threads"])
