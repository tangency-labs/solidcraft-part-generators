"""Spec check of an inserted MISUMI L-gib against 2019 US p.729, read from data/ on its own (never the design's tables).

The gib lies as the front view shows it: A along X from x = 0, B along Y from y = 0, T along Z, the counterbored face you look at on top at z = T
(it is the left side of the side view). Each letter on the feature its lines end at:

  A end face to end face    B lower edge to upper edge    T back face to front face
  W lower edge to the ledge, where the relief ends    S, SC BACK face to the wall of the relief: the leg that is left lies at the front
  X end face to the axis of the nearest hole, at both ends    Y UPPER edge to the hole axis
  d1, h counterbore from the front face    d2 through hole    a third hole halfway between the other two where the page prints three
  d3 two dowel holes through, on the axis line of the others, l apart
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING

BODY = "Gib"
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


class Measure:
    def __init__(self, part, measurement, faces):
        self.part, self.faces = part, faces
        self.rows = Rows()
        self.src = f"{part.source} 2019 US p.{part.page}"
        bodies = measurement.get("bodies", [])
        self.body = bodies[0] if len(bodies) == 1 else {}
        self.rows.eq("closed bodies", BODY, ", ".join(str(b.get("name")) for b in bodies if b.get("closed")), self.src)
        self.box = self.body.get("bbox") or {"min": [None] * 3, "max": [None] * 3}
        self.removed = 0.0          # volume of the holes
        self.axes = {X: set(), Y: set(), Z: set()}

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

    def corners(self, length, width, limit):
        """The four corners of the front view, printed C`limit` or less: their legs, lower left, lower right, upper right, upper left."""
        legs = []
        for name, sx, sy in (("lower left", -1, -1), ("lower right", 1, -1), ("upper right", 1, 1), ("upper left", -1, 1)):
            sharp = ((length if sx > 0 else 0) * sx + (width if sy > 0 else 0) * sy) * S2
            got = only(offsets(self.faces, (sx * S2, sy * S2, 0)))
            leg = None if got is None else (sharp - got) / S2
            self.num(f"{name} corner C", limit / 2, leg if leg is None or leg > TOL else None, limit / 2 + .001,
                     f"printed C{limit:g} or less")
            legs.append(leg or 0.0)
        return legs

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

    def finish(self, solid):
        self.no_other_holes()
        volume = solid - self.removed
        self.rows.num("volume", volume, self.body.get("volume_mm3"), volume * 1e-5, self.src,
                      "from the printed letters: no other material or cut")
        for name in ("material", "surface treatment", "surface roughness"):
            self.gap(name, "stated or left out, not geometry")
        return self.rows


def relief(m):
    """S from the wall of the relief, the flat face that looks to the back between the back face and the front face. -> S as measured."""
    part = m.part
    got = only([-z for z in offsets(m.faces, (0, 0, -1)) if -z > TOL])
    name = "S back face to the wall of the relief"
    if part.fit is None:
        m.num("SC back face to the wall of the relief", part.s, got, TOL, "nominal: no limits are printed for SC")
    elif part.fit[0] <= 0:
        m.num(name, part.s, got, TOL, "nominal lies inside the printed limits")
    else:
        low, high = (part.s + v for v in part.fit)
        m.num(name, (low + high) / 2, got, (high - low) / 2 + 1e-4, f"printed limits {low:g} to {high:g} mm")
    return got or part.s


def evaluate(part, measurement, faces):
    m = Measure(part, measurement, faces)
    a, b, t, h, y = part.a, part.b, part.t, part.h, part.b - part.y
    m.envelope((0, a), (0, b), (0, t))
    depth = relief(m)
    m.faces_at("faces toward -X", (-1, 0, 0), [("left end", 0)])
    m.faces_at("faces toward +X", (1, 0, 0), [("A right end", a)])
    m.faces_at("faces toward -Y", (0, -1, 0), [("lower edge", 0), ("W ledge above the lower edge", -part.w)])
    m.faces_at("faces toward +Y", (0, 1, 0), [("B upper edge", b)])
    m.faces_at("faces toward -Z", (0, 0, -1), [("back face", 0), ("wall of the relief", -depth)])
    m.faces_at("faces toward +Z", (0, 0, 1), [("T front face", t), ("h counterbore floors", t - h)])
    legs = m.corners(a, b, DRAWING["corner_max"])
    places = [("left hole", part.x), ("right hole", a - part.x)] + ([("middle hole", a / 2)] if part.holes == 3 else [])
    for label, x in places:
        m.hole(label, Z, (x, y, 0), (part.d1, part.d2), ("d1", "d2"))
        m.floor(f"{label}: floor h below the front face, axis Y below the upper edge", (0, 0, 1), (x, y, 0), t - h)
        m.removed += disk(part.d1) * h + disk(part.d2) * (t - h)
    if part.dowel:
        for label, x in (("left dowel hole", (a - part.pitch) / 2), ("right dowel hole", (a + part.pitch) / 2)):
            m.hole(label, Z, (x, y, 0), (part.dowel,), ("d3",))
            m.removed += disk(part.dowel) * t
        m.gap("place of the dowel holes along A", "l is printed, the pair is drawn centered on A without a number")
    m.gap("R0.2 or less between leg and ledge", "drawn sharp")
    if part.part_type == "GRMZ":
        m.gap("solid lubricant plugs", "drawn without a size, left out")
    below = sum(c * c / 2 for c in legs[:2])
    return m.finish((a * b - sum(c * c / 2 for c in legs)) * t - (a * part.w - below) * depth)


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": BODY}}], out, "l-gib")
    reply = result[1]
    faces = reply["faces"] if isinstance(reply, dict) else reply[0]["faces"]
    return evaluate(part, result[0], faces)
