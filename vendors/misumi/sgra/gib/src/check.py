"""Spec check of an inserted MISUMI grooved gib against 2019 US p.737, read from data/ on its own (never the design's tables).

The gib lies as the front view shows it: A along X from x = 0, B along Y from y = 0, the height T along Z, the grooved face you look at on top at
z = T (it is the left side of the side view). Each letter on the feature its lines end at:

  A end face to end face    B edge to edge    T back face to grooved face    W between the two groove walls    S grooved face to groove floor
  X end face to the axis of the nearest holes, at both ends    Y axis of the lower row to axis of the upper row
  SGRA  four holes d2 through, counterbore d1 deep h from the back ("from the opposite side")
  SGRB  four threads M from the grooved face, M x 2 deep; two holes d2 through on the center line of the groove, counterbore d1 deep h from the
        groove floor
  SC    grooved face to groove floor, in place of S    NC two dowel holes d through, one in each row at Y
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING, TAPS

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


def limits(m, name, nominal, got):
    low, high = nominal + DRAWING["fit_lower"], nominal + DRAWING["fit_upper"]
    m.num(name, (low + high) / 2, got, (high - low) / 2 + 1e-4, f"printed limits {low:g} to {high:g} mm")


def groove(m):
    """W and S from the walls and the floor of the groove. -> (its width, its depth), as measured."""
    part = m.part
    a, b, t = part.a, part.b, part.t
    lower = only([y for y in offsets(m.faces, (0, 1, 0)) if TOL < y < b - TOL])           # the lower wall looks up
    upper = only([-y for y in offsets(m.faces, (0, -1, 0)) if TOL < -y < b - TOL])        # the upper wall looks down
    width = upper - lower if lower is not None and upper is not None else None
    limits(m, "W groove wall to groove wall", part.w, width)
    m.num("groove centered in B", b / 2, (upper + lower) / 2 if width is not None else None, TOL, "as drawn")
    floor = only([z for z, c in flats(m.faces, (0, 0, 1)) if z < t - TOL and abs(c[0] - a / 2) < .1 and abs(c[1] - b / 2) < .1])
    depth = t - floor if floor is not None else None
    if part.altered:
        m.num("SC grooved face to groove floor", part.s, depth, TOL, "nominal: no limits are printed for SC")
    else:
        limits(m, "S grooved face to groove floor", part.s, depth)
    return width or part.w, depth or part.s


def dowel(m, label, y):
    """A dowel hole of NC: its diameter and its row are printed, its place along A is only drawn."""
    d = m.part.dowel
    found = only([c for c in hole_cylinders(m.faces) if abs(c["axis"][Z]) > .999 and abs(c["origin"][1] - y) < .02 and abs(2 * c["radius"] - d) < TOL])
    m.num(f"{label}: d", d, 2 * found["radius"] if found else None)
    m.rows.gap(f"{label}: place along A", m.part.a / 2, found["origin"][0] if found else None, m.src, "drawn in the middle of A, without a number")
    if found:
        m.axes[Z].add((found["origin"][0], y))
    m.removed += disk(d) * m.part.t


def evaluate(part, measurement, faces, threads=()):
    m = Measure(part, measurement, faces, threads)
    a, b, t, h = part.a, part.b, part.t, part.h
    m.envelope((0, a), (0, b), (0, t))
    width, depth = groove(m)
    m.faces_at("faces toward -X", (-1, 0, 0), [("left end", 0)])
    m.faces_at("faces toward +X", (1, 0, 0), [("A right end", a)])
    m.faces_at("faces toward -Y", (0, -1, 0), [("lower edge", 0), ("upper groove wall", -(b + width) / 2)])
    m.faces_at("faces toward +Y", (0, 1, 0), [("B upper edge", b), ("lower groove wall", (b - width) / 2)])
    fronts, backs = [("T grooved face", t), ("groove floor", t - depth)], [("back face", 0)]
    if part.thread:
        reach = DRAWING["tap_factor"] * int(part.thread)
        fronts += [("Mx2 thread bore floors", t - reach), ("h counterbore floors below the groove floor", t - depth - h)]
    else:
        backs.append(("h counterbore floors above the back face", -h))
    m.faces_at("faces toward +Z", (0, 0, 1), fronts)
    m.faces_at("faces toward -Z", (0, 0, -1), backs)
    legs = m.corners(a, b, DRAWING["corner_max"])
    low, high = (b - part.y) / 2, (b + part.y) / 2
    for label, x, y in (("lower left hole", part.x, low), ("lower right hole", a - part.x, low), ("upper left hole", part.x, high),
                        ("upper right hole", a - part.x, high)):
        if part.thread:
            tap = TAPS[part.thread]
            m.thread(label, Z, (x, y, 0), t - reach, t, tap["designation"], float(tap["drill"]))
        else:
            m.hole(label, Z, (x, y, 0), (part.d1, part.d2), ("d1", "d2"))
            m.floor(f"{label}: floor h above the back face", (0, 0, -1), (x, y, 0), h)
            m.removed += disk(part.d1) * h + disk(part.d2) * (t - h)
    if part.thread:
        for label, x in (("left groove hole", part.x), ("right groove hole", a - part.x)):
            m.hole(label, Z, (x, b / 2, 0), (part.d1, part.d2), ("d1", "d2"))
            m.floor(f"{label}: floor h below the groove floor", (0, 0, 1), (x, b / 2, 0), t - depth - h)
            m.removed += disk(part.d1) * h + disk(part.d2) * (t - depth - h)
    if part.dowel:
        dowel(m, "lower dowel hole", low)
        dowel(m, "upper dowel hole", high)
    m.gap("2-R0.2 or less in the groove corners", "drawn sharp")
    return m.finish((a * b - sum(c * c / 2 for c in legs)) * t - a * width * depth)


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.threads", "params": {}}], out, "grooved-gib")
    reply = result[1]
    faces = reply["faces"] if isinstance(reply, dict) else reply[0]["faces"]
    return evaluate(part, result[0], faces, result[2]["threads"])
