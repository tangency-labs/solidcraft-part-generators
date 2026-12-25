"""Spec check of an inserted MISUMI configurable slide plate against 2019 US p.734, read from data/ on its own (never the design's tables).

The plate lies as the front view shows it: A along X from x = 0, B along Y from y = 0, T along Z, the face you look at on top. Each letter on the
feature its lines end at:

  A end face to end face    B lower edge to upper edge    T back face to front face    4-C1 the corners of the front view
  X hole axis to hole axis along A    B/2 LOWER edge to the one row of 2H and 3H    Y lower row to upper row
  2HA a hole at the LOWER LEFT and one at the UPPER RIGHT; 2HB the other two corners
  d through hole    d1, h countersink (P) or counterbore (Z) in the FRONT face, h from there
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import _load

DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}
BODY = "Plate"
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


def corners(m):
    """4-C1: the legs of the four corner chamfers."""
    a, b, c = m.part.a, m.part.b, DRAWING["corner"]
    for name, sx, sy in (("lower left", -1, -1), ("lower right", 1, -1), ("upper right", 1, 1), ("upper left", -1, 1)):
        sharp = ((a if sx > 0 else 0) * sx + (b if sy > 0 else 0) * sy) * S2
        got = only(offsets(m.faces, (sx * S2, sy * S2, 0)))
        m.num(f"C1 {name} corner", c, None if got is None else (sharp - got) / S2)


def circles(edges, x, y, limit):
    """Circular edges about the vertical through (x, y): {(height, diameter)}."""
    out = set()
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        radii = [math.hypot(p[0] - x, p[1] - y) for p in points]
        heights = [p[2] for p in points]
        if max(radii) - min(radii) < TOL and max(heights) - min(heights) < TOL and TOL < radii[0] < limit and math.dist(points[0], points[1]) > TOL:
            out.add((round(heights[0], 2) + 0.0, round(2 * radii[0], 2)))
    return out


def evaluate(part, measurement, faces, edges=()):
    m = Measure(part, measurement, faces)
    a, b, t, d, d1, h = part.a, part.b, part.t, part.d, part.d1, part.h
    bored = part.head == "counterbore"
    m.envelope((0, a), (0, b), (0, t))
    for label, normal, value in (("left end", (-1, 0, 0), 0), ("right end", (1, 0, 0), a), ("lower edge", (0, -1, 0), 0), ("upper edge", (0, 1, 0), b),
                                 ("back face", (0, 0, -1), 0)):
        m.faces_at(f"faces toward the {label}", normal, [(label, value)])
    m.faces_at("faces toward the front", (0, 0, 1), [("T front face", t)] + ([("h counterbore floors", t - h)] if bored else []))
    corners(m)
    want = {(0.0, d), (round(t - h, 2), d), (t, d1)} | ({(round(t - h, 2), d1)} if bored else set())
    for x, y in part.places:
        label = f"hole {x:g} from the left end, {y:g} from the lower edge"
        m.hole(label, Z, (x, y, 0), (d1, d) if bored else (d,), ("d1", "d") if bored else ("d",))
        m.rows.eq(f"{label}: circles by height, {part.head} in the front face", sorted(want), sorted(circles(edges, x, y, d1)), m.src)
        m.removed += disk(d) * (t - h) + (disk(d1) * h if bored else math.pi * h * (d1 * d1 + d1 * d + d * d) / 12)
    m.rows.eq("countersink cones", 0 if bored else len(part.places), sum(f.get("surface_type") == "cone" for f in faces), m.src)
    m.gap("columns centered in A", "drawn without a number")
    if part.rows == 2:
        m.gap("rows centered in B", "drawn without a number")
    m.gap("C1 and C0.5 around the two faces", "the page does not say which face has which, left out")
    m.gap("solid lubricant plugs", "drawn without a size, left out")
    m.gap("included screws", "accessory, not modeled")
    return m.finish((a * b - 2 * DRAWING["corner"] ** 2) * t)


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.edges", "params": {"body": BODY}}], out, "configurable-slide-plate")
    faces, edges = ((r if isinstance(r, dict) else r[0])[key] for r, key in zip(result[1:], ("faces", "edges")))
    return evaluate(part, result[0], faces, edges)
