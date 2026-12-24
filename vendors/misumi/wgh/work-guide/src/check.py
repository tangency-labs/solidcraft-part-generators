"""Spec check of an inserted work guide against MISUMI 2019 US pp.1724 and 1725, read from data/ (never from the designs' tables).

Every guide stands on its mounting face z = 0; the counterbores open in the top face. Each letter is measured on the feature its lines
end at on the page:

  straight, pedestal: back face at x = 0, guiding face toward +X, A along Y, centered on y = 0
    A length    H mounting face to the top face (straight) or to the top of the foot (pedestal)    T thickness (straight), guiding face to
    the end of the foot (pedestal)    W back face to the guiding face    B mounting face to the top    X end of the guide to a hole axis
    Y back face to the hole axes    h, B-5 mounting face to the start of the slope
  L-shaped, height adjusting: outer faces at x = 0 and y = 0, free ends of the two legs at x = A and y = A
    H mounting face to the top (L-shaped) or to the shelf (height adjusting)    T thickness of both legs (L-shaped), guiding face to the
    outer face of the shelf (height adjusting)    W outer face to the guiding face    b mounting face to the start of the slope
    L-shaped: X free end of a leg to its hole axis, Y outer face of the leg to it
    height adjusting: F free end of a wall to its hole axis, X outer face of the wall to it
  d2 through, d1 counterbore l deep from the top face    slope 30 degrees from the guiding face, back toward the outer face

The page shows no form with a hand: straight and pedestal types have a mirror plane at y = 0, the two others at x = y. The guiding side, the
top and the ends are still measured with their signs, so a guide turned around or upside down fails.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING

TOL = .005
AXIS = "XYZ"
SLOPE = math.radians(DRAWING["slope_deg"])


def disk(d):
    return math.pi * d * d / 4


def offsets(faces, normal):
    """The distances along `normal` of the flat faces that look that way."""
    out = set()
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        if f.get("surface_type") == "plane" and n and c and sum(a * b for a, b in zip(n, normal)) > .99999:
            out.add(round(sum(a * b for a, b in zip(c, normal)), 3) + 0.0)
    return sorted(out)


def tilted(normal):
    """Outward normal of the slope above the guiding face that looks along `normal`."""
    return (normal[0] * math.cos(SLOPE), normal[1] * math.cos(SLOPE), math.sin(SLOPE))


class Measure:
    def __init__(self, part, measurement, faces):
        self.part, self.faces, self.rows = part, faces, Rows()
        self.src = f"{part.source} 2019 US p.{part.page}"
        bodies = measurement.get("bodies", [])
        self.body = bodies[0] if len(bodies) == 1 else {}
        self.rows.eq("closed bodies", "Main", ", ".join(str(b.get("name")) for b in bodies if b.get("closed")), self.src)
        self.box = self.body.get("bbox") or {"min": [None] * 3, "max": [None] * 3}

    def num(self, name, spec, got, tol=TOL, note=""):
        self.rows.num(name, spec, got, tol, self.src, note)

    def gap(self, name, why):
        self.rows.rows.append((GAP, name, "not printed", "-", "", self.src, why + "; never checked"))

    def envelope(self, x, y, z):
        for i, (low, high) in enumerate((x, y, z)):
            self.num(f"envelope {AXIS[i]} from", low, self.box["min"][i])
            self.num(f"envelope {AXIS[i]} to", high, self.box["max"][i])

    def flats(self, label, normal, expected):
        """Every flat face that looks along `normal`, by its place: an extra, a missing or a moved face fails."""
        got = offsets(self.faces, normal)
        self.rows.eq(f"{label}: number of places", len(expected), len(got), self.src)
        for i, (name, value) in enumerate(sorted(expected, key=lambda e: e[1])):
            self.num(f"{label}: {name}", value, got[i] if len(got) == len(expected) else None)

    def slope(self, label, normal, guide):
        """One 30 degree slope: it leaves the guiding face at `guide` along `normal`, at the height where h, b or B-5 ends."""
        got = offsets(self.faces, tilted(normal))
        self.rows.eq(f"{label}: flat faces at 30 degrees from the guiding face", 1, len(got), self.src)
        start = (got[0] - guide * math.cos(SLOPE)) / math.sin(SLOPE) if len(got) == 1 else None
        self.num(f"{label}: height where it leaves the guiding face", self.part.slope_from, start, .01)

    def holes(self, places):
        """`places`: (name, x, y) of each axis. d2 to the mounting face, d1 from the top face down to a floor l deep."""
        p, found = self.part, [c for c in hole_cylinders(self.faces) if abs(c["axis"][2]) > .99999]
        for name, x, y in places:
            mine = sorted(2 * c["radius"] for c in found if math.dist(c["origin"][:2], (x, y)) <= TOL)
            self.rows.eq(f"{name}: cylinders on its axis", 2, len(mine), self.src, f"axis at x = {x:g}, y = {y:g}")
            self.num(f"{name}: d2 through", p.d2, mine[0] if len(mine) == 2 else None)
            self.num(f"{name}: d1 counterbore", p.d1, mine[1] if len(mine) == 2 else None)
            floor = [f["centroid"][2] for f in self.faces if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")
                     and f["plane_normal"][2] > .99999 and math.dist(f["centroid"][:2], (x, y)) <= TOL]
            self.num(f"{name}: l from the top face to the counterbore floor", p.l, p.top - floor[0] if len(floor) == 1 else None)
        self.rows.eq("cylinders in all", 2 * len(places), len(hole_cylinders(self.faces)), self.src)

    def finish(self, solid):
        p = self.part
        volume = solid - 2 * (disk(p.d2) * (p.top - p.l) + disk(p.d1) * p.l)
        self.rows.num("volume", volume, self.body.get("volume_mm3"), volume * 1e-5, self.src, "from the printed letters: no other material or cut")
        self.gap("tolerances, roughness, material, hardness and surface treatment", "stated or left out, not geometry")
        return self.rows


def wedge(part):
    """Cross-section the slope takes off a guide."""
    return (part.top - part.slope_from) ** 2 * math.tan(SLOPE) / 2


def straight(m):
    p, end = m.part, m.part.A / 2
    m.envelope((0, p.T), (-end, end), (0, p.H))
    m.flats("faces toward +X", (1, 0, 0), [("T guiding face, from the back face", p.T)])
    m.flats("faces toward -X", (-1, 0, 0), [("back face", 0)])
    m.flats("faces toward +Y", (0, 1, 0), [("A/2 end", end)])
    m.flats("faces toward -Y", (0, -1, 0), [("A/2 end", end)])
    m.flats("faces toward +Z", (0, 0, 1), [("counterbore floors", p.H - p.l), ("H top face", p.H)])
    m.flats("faces toward -Z", (0, 0, -1), [("mounting face", 0)])
    m.slope("slope", (1, 0, 0), p.T)
    m.holes([("hole near y = -A/2 (X, Y)", p.Y, p.X - end), ("hole near y = +A/2 (X, Y)", p.Y, end - p.X)])
    return m.finish(p.A * (p.T * p.H - wedge(p)))


def pedestal(m):
    p, end = m.part, m.part.A / 2
    m.envelope((0, p.W + p.T), (-end, end), (0, p.top))
    m.flats("faces toward +X", (1, 0, 0), [("W guiding face, from the back face", p.W), ("W + T end of the foot", p.W + p.T)])
    m.flats("faces toward -X", (-1, 0, 0), [("back face", 0)])
    m.flats("faces toward +Y", (0, 1, 0), [("A/2 end", end)])
    m.flats("faces toward -Y", (0, -1, 0), [("A/2 end", end)])
    m.flats("faces toward +Z", (0, 0, 1), [("H top of the foot", p.H), ("counterbore floors", p.top - p.l), ("B top face", p.top)])
    m.flats("faces toward -Z", (0, 0, -1), [("mounting face", 0)])
    m.slope("slope", (1, 0, 0), p.W)
    m.holes([("hole near y = -A/2 (X, Y)", p.Y, p.X - end), ("hole near y = +A/2 (X, Y)", p.Y, end - p.X)])
    m.gap("inside corner of the foot, R0.5 or less", "drawn sharp, inside the printed limit")
    return m.finish(p.A * (p.W * p.top - wedge(p) + p.T * p.H))


def corner_volume(A, leg, low, top):
    """Two crossed legs of thickness `leg` along the outer faces of a square A, their inner faces sloped back from `low` to `top`. At each
    height the open corner is a square: A - leg up to `low`, then growing evenly by (top - low) tan 30 degrees."""
    free = A - leg
    wide = free + (top - low) * math.tan(SLOPE)
    return A * A * top - free * free * low - (top - low) * (free * free + free * wide + wide * wide) / 3


def corner(m, leg, ends, tops, places):
    """The two mirrored directions of an L-shaped or a height adjusting guide."""
    p = m.part
    m.envelope((0, p.A), (0, p.A), (0, p.top))
    for axis, along in (("X", (1, 0, 0)), ("Y", (0, 1, 0))):
        m.flats(f"faces toward +{axis}", along, ends)
        m.flats(f"faces toward -{axis}", tuple(-v for v in along), [("outer face", 0)])
        m.slope(f"slope toward +{axis}", along, leg)
    m.flats("faces toward +Z", (0, 0, 1), tops)
    m.flats("faces toward -Z", (0, 0, -1), [("mounting face", 0)])
    m.holes(places)
    m.gap("round relief in the inner corner", "drawn without a size, left out: the guiding faces meet in a sharp corner")


def l_shaped(m):
    p = m.part
    free = p.A - p.X
    corner(m, p.T, [("T guiding face, from the outer face", p.T), ("A free end of the leg", p.A)],
           [("counterbore floors", p.H - p.l), ("H top face", p.H)],
           [("hole of the leg along X (X, Y)", free, p.Y), ("hole of the leg along Y (X, Y)", p.Y, free)])
    return m.finish(corner_volume(p.A, p.T, p.slope_from, p.top))


def height_adjusting(m):
    p = m.part
    free, shelf = p.A - p.F, p.W + p.T
    ends = [("W guiding face, from the outer face", p.W), ("A free end of the wall", p.A)]
    if shelf < p.A:                             # T at its largest closes the open corner below the shelf
        ends.append(("W + T outer face of the shelf", shelf))
    corner(m, p.W, ends, [("H shelf", p.H), ("counterbore floors", p.top - p.l), ("B top face", p.top)],
           [("hole of the wall along X (F, X)", free, p.X), ("hole of the wall along Y (F, X)", p.X, free)])
    if shelf < p.A:
        m.gap("inside corner of the shelf's outer faces, R2 or less", "drawn sharp, inside the printed limit")
    # the shelf stands T in front of both walls up to their free ends: the open corner is a square of A - W above H and of A - W - T below it
    return m.finish(corner_volume(p.A, p.W, p.slope_from, p.top) + ((p.A - p.W) ** 2 - (p.A - shelf) ** 2) * p.H)


def evaluate(part, measurement, faces):
    m = Measure(part, measurement, faces)
    return {"straight": straight, "l-shaped": l_shaped, "height-adjusting": height_adjusting, "pedestal": pedestal}[part.design](m)


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.faces", "params": {"body": "Main"}}],
                         out, "work-guide")
    reply = result[1][0] if isinstance(result[1], list) else result[1]
    return evaluate(part, result[0], reply["faces"])
