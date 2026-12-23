"""Spec check of an inserted threaded stopper block against MISUMI 2019 US pp.1700 and 1701, read from data/ (never the design's tables).

Every block stands on its mounting face z = 0 and is seen from -Y, the printed front view, with +X to the right. Each printed letter is
measured on the feature its lines end at on the page:

  H mounting face to the thread axis    H1 thread axis to the top face    T, T1 thickness    S thickness of the foot or base
  parallel: the upright's outer face at x = 0, the foot to +X, T1 along Y.  W1 outer to inner face of the upright    L1 outer face to foot end
            G1 outer face to the first hole    P first to second hole    the thread runs along X through the upright
  perpendicular: the upright's outer face at x = 0, the foot to +X.  W upright, thread at W/2 along Y    L, G, P as above
  t-shaped: centered on x = 0.  L base, W upright, P1 between the two d1 holes through the base
  side-counterbored: centered on x = 0.  L width, P between the holes, G mounting face to their axes; counterbores on the front face
  two-hole: centered on x = 0.  P1 between the front holes (M left, MA right), P between the vertical holes, counterbores on the top face,
            N threads from the mounting face up, N x 2 deep

The page shows no form with a hand: each block has a mirror plane across its thickness. The sides are still measured with their signs.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING, TAPS, thread_of

TOL = .005
S2 = math.sqrt(.5)
X, Y, Z = 0, 1, 2
AXIS = "XYZ"
FIL = 1 - math.pi / 4


def disk(d):
    return math.pi * d * d / 4


def planes(faces):
    return [(f["plane_normal"], f["centroid"]) for f in faces
            if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")]


def flats(faces, normal):
    """The flat faces with this outward normal: (offset along the normal, centroid), by offset."""
    out = [(round(sum(a * b for a, b in zip(n, c)), 4) + 0.0, c) for n, c in planes(faces)
           if sum(a * b for a, b in zip(n, normal)) > .9999]
    return sorted(out, key=lambda p: p[0])


def offsets(faces, normal):
    return sorted({p[0] for p in flats(faces, normal)})


def cylinders(faces, axis):
    return [c for c in hole_cylinders(faces) if abs(c["axis"][axis]) > .999]


def at(faces, axis, point):
    """The diameters of the cylinders along `axis` through `point` (its coordinate along the axis is ignored), smallest first."""
    return sorted(2 * c["radius"] for c in cylinders(faces, axis)
                  if all(abs(c["origin"][i] - point[i]) < .02 for i in range(3) if i != axis))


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
        self.part, self.faces, self.threads = part, faces, placed_threads(threads)
        self.rows = Rows()
        self.src = f"{part.source} 2019 US p.{part.page}"
        bodies = measurement.get("bodies", [])
        self.body = bodies[0] if len(bodies) == 1 else {}
        self.rows.eq("closed bodies", "Block", ", ".join(str(b.get("name")) for b in bodies if b.get("closed")), self.src)
        self.box = self.body.get("bbox") or {"min": [None] * 3, "max": [None] * 3}
        self.removed = 0.0          # volume of the holes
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
        """Every flat face with this outward normal, by its place: an extra, a missing or a moved face fails."""
        got = offsets(self.faces, normal)
        self.rows.eq(f"{label}: number of flat faces", len(expected), len(got), self.src)
        for i, (name, value) in enumerate(sorted(expected, key=lambda e: e[1])):
            self.num(f"{label}: {name}", value, pick(got, len(expected), i))

    def chamfers(self, leg, sides):
        """Chamfers on the top edges: `sides` = (name, outward normal, offset of the sharp corner along that normal, top)."""
        for name, normal, corner, top in sides:
            tilted = (normal[0] * S2, normal[1] * S2, S2)
            got = only(offsets(self.faces, tilted))
            self.num(f"{name} chamfer C", leg, None if got is None else corner + top - got / S2, .01)

    def hole(self, label, axis, point, diameters, names):
        got = at(self.faces, axis, point)
        self.rows.eq(f"{label}: coaxial cylinders", len(diameters), len(got), self.src)
        for i, (value, name) in enumerate(sorted(zip(diameters, names))):
            self.num(f"{label}: {name}", value, pick(got, len(diameters), i))

    def floor(self, label, normal, point, value):
        """The counterbore floor on one axis: the flat face facing out of the hole at this depth, its centroid on the axis. The step
        between the two vertical bores of the two-hole block also lies on the axis, so the depth is part of the search."""
        k = max(range(3), key=lambda i: abs(normal[i]))
        found = [c for _, c in flats(self.faces, normal)
                 if all(abs(c[i] - point[i]) < .02 for i in range(3) if i != k) and abs(c[k] - value) < TOL]
        self.num(label, value, found[0][k] if len(found) == 1 else None)

    def thread(self, label, axis, point, low, high, designation, tap):
        """A tapped hole: its designation, its axis and the wall it runs through. The tap drill is not printed."""
        self.count += 1
        mine = [t for t in self.threads if t[1] == axis and all(abs(t[2][i] - point[i]) < .02 for i in range(3) if i != axis)]
        one = mine[0] if len(mine) == 1 else None
        self.rows.eq(f"{label}: thread", designation, one[0] if one else None, self.src)
        self.num(f"{label}: thread from", low, one[3] if one else None, .01)
        self.num(f"{label}: thread to", high, one[4] if one else None, .01)
        bores = [d for d in at(self.faces, axis, point) if abs(d - tap) < .1]
        self.rows.true(f"{label}: bore on the thread axis", len(bores) == 1, self.src, "H and the position across the face")
        self.gap(f"{label}: tap drill bore diameter", "not printed, appearance, approximate")
        return only(bores) or 0.0

    def finish(self, solid):
        self.rows.eq("threads in all", self.count, len(self.threads), self.src)
        volume = solid - self.removed
        self.rows.num("volume", volume, self.body.get("volume_mm3"), volume * 1e-5, self.src,
                      "from the printed letters and the tapped bores as measured: no other material or cut")
        for name in ("material", "surface treatment", "surface roughness"):
            self.gap(name, "stated or left out, not geometry")
        return self.rows


def radius(m, leg, base):
    """The inside corner: printed R2 or less."""
    found = cylinders(m.faces, Y)
    mine = [c for c in found if c["radius"] <= DRAWING["radius"] + TOL and abs(c["origin"][0] - leg - c["radius"]) < .02
            and abs(c["origin"][2] - base - c["radius"]) < .02]
    r = mine[0]["radius"] if len(mine) == 1 else None
    m.rows.true("R2 or less at the inside corner", r is not None and 0 < r <= DRAWING["radius"] + TOL, m.src)
    return r or 0.0


def foot_holes(m, row, first):
    """The two counterbored holes down through the foot, from its top face."""
    s, d1, d2, depth = row["S"], row["d1"], row["d2"], row["l"]
    for label, letter, x in (("first hole", "G1" if first == "G1" else "G", row[first]), ("second hole", "P", row[first] + row["P"])):
        m.hole(f"{label} ({letter})", Z, (x, 0, 0), (d2, d1), ("d2", "d1"))
        m.floor(f"{label}: floor at S less l", (0, 0, 1), (x, 0, 0), s - depth)
        m.removed += disk(d2) * (s - depth) + disk(d1) * depth


def l_shaped(m, parallel):
    p, row = m.part, m.part.row
    H, H1, S = p.height, row["H1"], row["S"]
    T, leg, length, first = ((row["T1"], row["W1"], row["L1"], "G1") if parallel else (row["T"], row["W"], row["L"], "G"))
    W, L = ("W1", "L1") if parallel else ("W", "L")
    top = H + H1
    C = DRAWING["chamfer_parallel"] if parallel else row["C"]
    m.envelope((0, length), (-T / 2, T / 2), (0, top))
    m.faces_at("faces toward -X", (-1, 0, 0), [("upright outer face", 0)])
    m.faces_at("faces toward +X", (1, 0, 0), [(f"{W} inner face of the upright", leg), (f"{L} end of the foot", length)])
    m.faces_at("faces toward +Z", (0, 0, 1), [("S top of the foot", S), ("l counterbore floors", S - row["l"]), ("H + H1 top", top)])
    m.faces_at("faces toward -Z", (0, 0, -1), [("mounting face", 0)])
    r = radius(m, leg, S)
    foot_holes(m, row, first)
    designation, tap = thread_of(p)
    if parallel:
        m.chamfers(C, [("left", (0, -1, 0), T / 2, top), ("right", (0, 1, 0), T / 2, top)])
        bore = m.thread("M", X, (0, 0, H), 0, leg, designation, tap)
        m.removed += disk(bore) * leg
        return m.finish(T * (length * S + leg * (top - S) + r * r * FIL) - C * C * leg)
    m.chamfers(C, [("outer", (-1, 0, 0), 0, top), ("inner", (1, 0, 0), leg, top)])
    bore = m.thread("M at W/2", Y, (leg / 2, 0, H), -T / 2, T / 2, designation, tap)
    m.removed += disk(bore) * T
    return m.finish(T * (length * S + leg * (top - S) + r * r * FIL - C * C))


def t_shaped(m):
    p, row = m.part, m.part.row
    H, H1, S, T, L, W, P1, d1, C = p.height, row["H1"], row["S"], row["T"], row["L"], row["W"], row["P1"], row["d1"], DRAWING["chamfer_t"]
    top = H + H1
    m.envelope((-L / 2, L / 2), (-T / 2, T / 2), (0, top))
    m.faces_at("faces toward +X", (1, 0, 0), [("W/2 upright side", W / 2), ("L/2 base end", L / 2)])
    m.faces_at("faces toward -X", (-1, 0, 0), [("W/2 upright side", W / 2), ("L/2 base end", L / 2)])
    m.faces_at("faces toward +Z", (0, 0, 1), [("S top of the base", S), ("H + H1 top", top)])
    m.faces_at("faces toward -Z", (0, 0, -1), [("mounting face", 0)])
    m.chamfers(C, [("left", (-1, 0, 0), W / 2, top), ("right", (1, 0, 0), W / 2, top)])
    for label, x in (("left hole (P1)", -P1 / 2), ("right hole (P1)", P1 / 2)):
        m.hole(label, Z, (x, 0, 0), (d1,), ("d1",))
        m.removed += disk(d1) * S
    designation, tap = thread_of(p)
    bore = m.thread("M", Y, (0, 0, H), -T / 2, T / 2, designation, tap)
    m.removed += disk(bore) * T
    return m.finish(T * (L * S + W * (top - S) - C * C))


def plate(m, T, L, H1, C, steps=()):
    """The faces the two plate types share. `steps`: offsets toward -Z of faces above the mounting face."""
    top = m.part.height + H1
    m.envelope((-L / 2, L / 2), (-T / 2, T / 2), (0, top))
    m.faces_at("faces toward +X", (1, 0, 0), [("L/2 end", L / 2)])
    m.faces_at("faces toward -X", (-1, 0, 0), [("L/2 end", L / 2)])
    m.faces_at("faces toward -Z", (0, 0, -1), [("mounting face", 0), *steps])
    m.chamfers(C, [("left", (-1, 0, 0), L / 2, top), ("right", (1, 0, 0), L / 2, top)])
    return top


def side_counterbored(m):
    p, row = m.part, m.part.row
    H, T, P, G, d1, d2, depth = p.height, row["T"], row["P"], row["G"], row["d1"], row["d2"], row["l"]
    L = row["L_stainless"] if p.material == "304 stainless steel" else row["L"]
    C = DRAWING["chamfer_side"]
    top = plate(m, T, L, row["H1"], C)
    m.faces_at("faces toward +Z", (0, 0, 1), [("H + H1 top", top)])
    # front (-Y): the front face and the two counterbore floors, l behind it
    m.faces_at("faces toward -Y", (0, -1, 0), [("front face", T / 2), ("l counterbore floors", T / 2 - depth)])
    m.faces_at("faces toward +Y", (0, 1, 0), [("back face", T / 2)])
    for label, x in (("left hole (P)", -P / 2), ("right hole (P)", P / 2)):
        m.hole(label, Y, (x, 0, G), (d2, d1), ("d2", "d1"))
        m.floor(f"{label}: counterbore floor, from the front", (0, -1, 0), (x, 0, G), -T / 2 + depth)
        m.removed += disk(d2) * (T - depth) + disk(d1) * depth
    designation, tap = thread_of(p)
    bore = m.thread("M at L/2", Y, (0, 0, H), -T / 2, T / 2, designation, tap)
    m.removed += disk(bore) * T
    return m.finish(T * (L * top - C * C))


def two_hole(m):
    p, row = m.part, m.part.row
    H, T, L, P, P1, d1, d2, depth, N = p.height, row["T"], row["L"], row["P"], row["P1"], row["d1"], row["d2"], row["l"], row["N"]
    C = DRAWING["chamfer_two"]
    n_depth = DRAWING["n_depth_factor"] * int(N[1:])
    # where the tap drill is wider than d2, the end of the base thread is a step that looks down into it
    top = plate(m, T, L, row["H1"], C, [("Nx2 end of the base thread", -n_depth)] if thread_tap(N) > d2 else [])
    tops = offsets(m.faces, (0, 0, 1))
    m.num("H + H1 top face", top, tops[-1] if tops else None)
    for label, x in (("left vertical hole (P)", -P / 2), ("right vertical hole (P)", P / 2)):
        bores = at(m.faces, Z, (x, 0, 0))
        bore = m.thread(f"{label}: 2-N", Z, (x, 0, 0), 0, n_depth, N, thread_tap(N))
        m.rows.eq(f"{label}: coaxial cylinders", 3, len(bores), m.src)
        for name, value in (("d2 through", d2), ("d1 counterbore", d1)):
            m.num(f"{label}: {name}", value, only([d for d in bores if abs(d - value) < .1]))
        m.floor(f"{label}: floor l below the top face", (0, 0, 1), (x, 0, 0), top - depth)
        m.removed += disk(d1) * depth + disk(d2) * (top - depth - n_depth) + disk(bore) * n_depth
    for (letters, number), label, x in zip(p.holes, ("left front hole", "right front hole"), (-P1 / 2, P1 / 2)):
        designation, tap = thread_of(p, letters, number)
        if designation is None:
            m.hole(f"{label}: {letters} plain", Y, (x, 0, H), (tap,), (f"{letters}{number}",))
            m.removed += disk(tap) * T
        else:
            bore = m.thread(f"{label}: {letters}", Y, (x, 0, H), -T / 2, T / 2, designation, tap)
            m.removed += disk(bore) * T
    return m.finish(T * (L * top - C * C))


def thread_tap(designation):
    return next(t["tap"] for t in TAPS.values() if t["designation"] == designation)


def evaluate(part, measurement, faces, threads=()):
    m = Measure(part, measurement, faces, threads)
    if part.design == "parallel":
        return l_shaped(m, True)
    if part.design == "perpendicular":
        return l_shaped(m, False)
    return {"t-shaped": t_shaped, "side-counterbored": side_counterbored, "two-hole": two_hole}[part.design](m)


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": "Block"}},
                                  {"command": "model.threads", "params": {}}], out, "stopper-block")
    reply = result[1]
    faces = reply["faces"] if isinstance(reply, dict) else reply[0]["faces"]
    return evaluate(part, result[0], faces, result[-1]["threads"])
