"""Spec check of an inserted MISUMI multi-layer slide plate against 2019 US p.736, read from data/ on its own (never the design's tables).

The plate lies as the front view shows it: A along X from x = 0, B along Y from y = 0, T along Z, the face you look at on top. Each letter on the
feature its lines end at:

  A end face to end face    B lower edge to upper edge    T back face to front face
  X hole axis to hole axis along A
  Y of 2H LOWER edge to the axis of the one row; Y of 4H and 6H lower row to upper row
  d through hole    d1, h countersink of P3: where it meets the FRONT face, and its depth from there
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING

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
    a, b, d, d1, h = part.a, part.b, part.d, part.d1, part.h
    low, high = part.t + DRAWING["t_lower"], part.t + DRAWING["t_upper"]
    for axis, name, value in ((X, "A left end to right end", a), (Y, "B lower edge to upper edge", b)):
        m.num(f"{name}: from", 0, m.box["min"][axis])
        m.num(f"{name}: to", value, m.box["max"][axis])
    m.num("back face", 0, m.box["min"][Z])
    m.num("T back face to front face", (low + high) / 2, m.box["max"][Z], (high - low) / 2 + 1e-4, f"printed limits {low:g} to {high:g} mm")
    top = m.box["max"][Z] or (low + high) / 2
    for label, normal, value in (("left end", (-1, 0, 0), 0), ("right end", (1, 0, 0), a), ("lower edge", (0, -1, 0), 0), ("upper edge", (0, 1, 0), b),
                                 ("back face", (0, 0, -1), 0), ("front face", (0, 0, 1), top)):
        m.faces_at(f"faces toward the {label}", normal, [(label, value)])
    want = {(0.0, d), (round(top - h, 2), d), (round(top, 2), d1)} if d1 else {(0.0, d), (round(top, 2), d)}
    for row, y in enumerate(part.ys, 1):
        for column, x in enumerate(part.xs, 1):
            label = f"hole {column} of row {row}"
            m.hole(label, Z, (x, y, 0), (d,), ("d",))
            m.rows.eq(f"{label}: circles by height, any countersink in the front face", sorted(want), sorted(circles(edges, x, y, d1 or d)), m.src)
            m.removed += disk(d) * (top - h) + math.pi * h * (d1 * d1 + d1 * d + d * d) / 12
    m.rows.eq("countersink cones", len(part.xs) * len(part.ys) if d1 else 0, sum(f.get("surface_type") == "cone" for f in faces), m.src)
    if part.xs:
        m.gap("holes centered in A", "drawn without a number")
    if len(part.ys) == 2:
        m.gap("rows centered in B", "drawn without a number")
    m.gap("polymer, bronze and back metal layers", "their thickness and side are not printed, one body")
    return m.finish(a * b * top)


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.edges", "params": {"body": BODY}}], out, "multi-layer-plate")
    faces, edges = ((r if isinstance(r, dict) else r[0])[key] for r, key in zip(result[1:], ("faces", "edges")))
    return evaluate(part, result[0], faces, edges)
