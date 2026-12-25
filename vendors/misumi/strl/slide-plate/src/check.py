"""Spec check of an inserted MISUMI oil free slide plate against 2019 US p.733, read from data/ on its own (never the design's tables).

The plate lies as the plan views show it: L along X from x = 0, W along Y from y = 0, the thickness along Z, the face with the screw heads on top.
Each letter on the feature its lines end at:

  L end face to end face    W edge to edge    thickness bottom face to top face
  X end face to the axis of the nearest hole, at both ends    l1 hole axis to hole axis along L
  Y edge to the axis of the nearest row, at both edges    l2 row axis to row axis (W 80 only)
  d through hole    d1 its counterbore or countersink where it meets the TOP face    t depth from the TOP face
  R1 the four edges of the TOP face    C1 the four edges of the BOTTOM face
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


def edges_of(m):
    """R1 along the four edges of the top face, C1 along those of the bottom face."""
    part = m.part
    r, c, l, w, top = DRAWING["edge_r"], DRAWING["edge_c"], part.l, part.w, part.thick
    for axis, name, across in ((X, "lower", w), (X, "upper", w), (Y, "left", l), (Y, "right", l)):
        far = name in ("upper", "right")
        side = 1 - axis
        center = [0, 0, top - r]
        center[side] = across - r if far else r
        got = [d for d in at(m.faces, axis, center) if abs(d - 2 * r) < TOL]
        m.num(f"R1 {name} edge of the face with the screw heads", r, got[0] / 2 if len(got) == 1 else None)
        m.axes[axis].add(tuple(center[i] for i in range(3) if i != axis))
        normal = [0, 0, -S2]
        normal[side] = S2 if far else -S2
        place = only(offsets(m.faces, normal))
        m.num(f"C1 {name} edge of the other face", c, None if place is None else (across if far else 0) - place / S2)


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


def edges_volume(l, w):
    """What R1 and C1 take off a plate: at each height the section is (L - 2e)(W - 2e), with e the set-back of the edge."""
    r, c = DRAWING["edge_r"], DRAWING["edge_c"]
    first = r * r * (1 - math.pi / 4) + c * c / 2
    second = r ** 3 * (5 / 3 - math.pi / 2) + c ** 3 / 3
    return 2 * (l + w) * first - 4 * second


def evaluate(part, measurement, faces, edges=()):
    m = Measure(part, measurement, faces)
    l, w, top, t, d, d1 = part.l, part.w, part.thick, part.t, part.d, part.d1
    bored = part.head == "counterbore"
    m.envelope((0, l), (0, w), (0, top))
    m.faces_at("faces toward -X", (-1, 0, 0), [("left end", 0)])
    m.faces_at("faces toward +X", (1, 0, 0), [("L right end", l)])
    m.faces_at("faces toward -Y", (0, -1, 0), [("lower edge", 0)])
    m.faces_at("faces toward +Y", (0, 1, 0), [("W upper edge", w)])
    m.faces_at("faces toward -Z", (0, 0, -1), [("bottom face", 0)])
    m.faces_at("faces toward +Z", (0, 0, 1), [("thickness, top face", top)] + ([("t counterbore floors", top - t)] if bored else []))
    edges_of(m)
    want = {(0.0, d), (round(top - t, 2), d), (top, d1)} | ({(round(top - t, 2), d1)} if bored else set())
    want = {(round(z, 2) + 0.0, round(v, 2)) for z, v in want}
    for row, y in enumerate(part.ys, 1):
        for column, x in enumerate(part.xs, 1):
            label = f"hole {column} of row {row}" if len(part.ys) > 1 else f"hole {column}"
            if bored:
                m.hole(label, Z, (x, y, 0), (d1, d), ("d1", "d"))
            else:
                m.hole(label, Z, (x, y, 0), (d,), ("d",))
            m.rows.eq(f"{label}: circles by height, {part.head} d1 at the top face, t deep, d below", sorted(want), sorted(circles(edges, x, y, d1)), m.src)
            head = disk(d1) * t if bored else math.pi * t * (d1 * d1 + d1 * d + d * d) / 12
            m.removed += head + disk(d) * (top - t)
    m.rows.eq("countersink cones", 0 if bored else len(part.xs) * len(part.ys), sum(f.get("surface_type") == "cone" for f in faces), m.src)
    if len(part.ys) == 1:
        m.gap("row centered in W", "drawn without a number")
    if len(part.xs) == 1:
        m.gap("single hole in the middle of L", "drawn without a number")
    m.gap("solid lubricant plugs", "drawn without a size, left out")
    m.gap("included screws", "accessory, not modeled")
    return m.finish(l * w * top - edges_volume(l, w))


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.edges", "params": {"body": BODY}}], out, "slide-plate")
    faces, edges = ((r if isinstance(r, dict) else r[0])[key] for r, key in zip(result[1:], ("faces", "edges")))
    return evaluate(part, result[0], faces, edges)
