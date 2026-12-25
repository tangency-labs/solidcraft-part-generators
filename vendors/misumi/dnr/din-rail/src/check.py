"""Spec check of an inserted rail, strip bracket or grounding block against MISUMI 2019 US pp.2178-2179, read from data/ on its own (never
the design's tables).

Every part lies along X from x = 0 to its length, centered on y = 0. The mounting face is z = 0: the rails open toward +Z, and the 2-C3
chamfers of the grounding blocks are on the face at the top. Values that only the drawing gives are GAP rows, never PASS.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .005
S2 = math.sqrt(2)
BODY = {"dnr-rail-27": "Rail", "dnr-rail-31": "Rail", "dnr-sensor-rail": "Rail", "dnr-strip-bracket": "Strip",
        "dnr-grounding-block": "Block", "dnr-grounding-block-double": "Block"}


def flats(faces, normal, where=lambda c: True):
    """The offsets along `normal` of the flat faces that look that way and have their middle in the region `where`, once each."""
    out = set()
    for face in faces:
        n, c = face.get("plane_normal"), face.get("centroid")
        if face.get("surface_type") == "plane" and n and c and sum(a * b for a, b in zip(n, normal)) > .9999 and where(c):
            out.add(round(sum(a * b for a, b in zip(n, c)), 4) + 0.0)
    return sorted(out)


def only(values):
    return values[0] if len(values) == 1 else None


def upright(faces):
    """The cylinders along Z: [(x, y, radius)] by place."""
    return sorted((c["origin"][0], c["origin"][1], c["radius"]) for c in hole_cylinders(faces) if abs(c["axis"][2]) > .999)


def round_ends(first, pitch, count, half, radius, length):
    """The x of every round slot end inside the part. A slot that an end face cuts keeps the round end that lies inside."""
    out = []
    for i in range(count):
        center = first + i * pitch
        if half == 0:
            out.append(center)
            continue
        left, right = center - half, center + half
        if left > 0 and left - radius < length:
            out.append(left)
        if right < length and right + radius > 0:
            out.append(right)
    return out


class Measure:
    def __init__(self, part, measurement, faces, threads):
        self.part, self.faces, self.threads = part, faces, threads
        self.rows, self.src = Rows(), f"{part.source} 2019 US p.{part.page}"
        bodies = measurement.get("bodies", [])
        self.rows.eq("closed bodies", BODY[part.design], ", ".join(str(b.get("name")) for b in bodies if b.get("closed")), self.src)
        self.body = bodies[0] if len(bodies) == 1 else {}
        box = self.body.get("bbox") or {"min": [None] * 3, "max": [None] * 3}
        for name, i, low, high in (("length along X", 0, 0, part.length), ("width along Y", 1, -part.width / 2, part.width / 2),
                                   ("height along Z", 2, 0, part.height)):
            self.num(f"{name}, from", low, box["min"][i])
            self.num(f"{name}, to", high, box["max"][i])

    def num(self, name, spec, got, tol=TOL, note=""):
        self.rows.num(name, spec, got, tol, self.src, note)

    def gap(self, name, why="scaled from the drawing"):
        self.rows.rows.append((GAP, name, "not printed", "-", "", self.src, why + "; never checked"))

    def width_between(self, name, printed, normal, where):
        """A printed width from the two faces at +Y and -Y, each found in its own region; both must lie at half of it."""
        for side, sign in (("+Y", 1), ("-Y", -1)):
            got = only(flats(self.faces, (0, sign * normal, 0), lambda c, sign=sign: where(sign * c[1], c[2])))
            self.num(f"{name}, {side} side from the middle", printed / 2, None if got is None else normal * got)

    def slots(self, expected, radius, name, placed=True):
        """The round ends of the slots, or the round holes: number, width and place. Unplaced: only the distances between them are printed."""
        found = upright(self.faces)
        self.rows.eq(f"{name}: number of round ends" if name == "slots" else f"{name}: number", len(expected), len(found), self.src)
        same = len(found) == len(expected)
        wide = max((2 * f[2] for f in found), key=lambda v: abs(v - 2 * radius), default=None)
        self.num(f"{name}: width across the round ends" if name == "slots" else f"{name}: diameter", 2 * radius, wide, note="the one farthest from the printed value")
        off = max((abs(f[1]) for f in found), default=None)
        self.num(f"{name}: distance from the center line", 0, off)
        shift = 0 if placed or not same else found[0][0] - expected[0]
        far = max(abs(f[0] - e - shift) for f, e in zip(found, expected)) if same else None
        self.num(f"{name}: largest error of a place along X", 0, far, note="all printed distances together" if placed else "pitch and slot length; the first slot's place is scaled")

    def volume(self, solid):
        self.num("volume", solid, self.body.get("volume_mm3"), solid * 1e-5, "from the printed values alone: no other material or cut")

    def finish(self):
        self.rows.eq("threads in all", self.part.dims["taps"] * self.part.dims["rows"] if "taps" in self.part.dims else 0, len(self.threads), self.src)
        self.rows.rows.append((GAP, "material, surface treatment, roughness", "printed", "-", "", self.src, "stated, not geometry; never checked"))
        return self.rows


def end_faces(m):
    """Nothing but the two end faces looks along X."""
    m.rows.eq("faces looking along X", str([0.0, float(m.part.length)]),
              str(sorted({-v + 0.0 for v in flats(m.faces, (-1, 0, 0))} | set(flats(m.faces, (1, 0, 0))))), m.src)


def din_rail(m):
    p, d = m.part, m.part.dims
    end_faces(m)
    m.width_between("opening between the side walls", d["inner"], -1, lambda y, z: y > d["inner"] / 4)
    m.width_between("installation surface", d["mount"], 1, lambda y, z: y > d["inner"] / 4 and z < p.height / 2)
    for side, sign in (("+Y", 1), ("-Y", -1)):
        rim = lambda c, sign=sign: sign * c[1] > p.width / 2 - 2
        under = only(flats(m.faces, (0, 0, -1), rim))
        m.num(f"flange thickness, {side} side, at the open face", d["flange_t"], None if under is None else p.height + under)
    half = (d["slot_l"] - d["slot_w"]) / 2
    m.slots(round_ends(d["slot_first"], d["pitch"], d["slot_count"], half, d["slot_w"] / 2, p.length), d["slot_w"] / 2, "slots")
    names = ["web thickness", "slanted step under each flange"]
    if p.design == "dnr-rail-31":
        names += ["side wall thickness", "edge and flare of the installation surface"]
    for name in names:
        m.gap(name)
    m.gap("bend radii", "drawn sharp, not printed")
    return m.finish()


def sensor_rail(m):
    p, d = m.part, m.part.dims
    end_faces(m)
    m.width_between("opening, the width less 4.5 on each side", p.width - 2 * d["lip_w"], -1, lambda y, z: z > .75 * p.height)
    back = only(flats(m.faces, (0, 0, 1), lambda c: c[2] < p.height / 2))
    m.num("back wall thickness", d["web_t"], back)
    bends = [c["radius"] for c in hole_cylinders(m.faces) if abs(c["axis"][0]) > .999]
    m.rows.true("inside corners at most R0.5", max(bends, default=0) <= d["corner_max"] + TOL, m.src, "drawn sharp, inside the printed R0.5max")
    m.slots(round_ends(m.part.scaled["slot_first"], d["pitch"], d["slot_count"], d["slot_c"] / 2, d["slot_w"] / 2, p.length), d["slot_w"] / 2,
            "slots", placed=False)
    for name in ("side wall thickness", "lip thickness", "place of the first slot"):
        m.gap(name)
    return m.finish()


def strip(m):
    p, d = m.part, m.part.dims
    end_faces(m)
    for name, sx, sy in (("near -Y", -1, -1), ("near +Y", -1, 1), ("far -Y", 1, -1), ("far +Y", 1, 1)):
        got = only(flats(m.faces, (sx / S2, sy / S2, 0)))
        corner = (p.length if sx > 0 else 0) + p.width / 2
        m.num(f"C corner chamfer, {name}", d["corner"], None if got is None else corner - got * S2, .01)
    half, radius = d["slot_c"] / 2, d["hole_w"] / 2
    first, pitch = d["end"] + half, d["slot_c"] + d["step"]
    m.slots(round_ends(first, pitch, d["count"], half, radius, p.length), radius, "slots" if half else "holes")
    hole = math.pi * radius ** 2 + 2 * radius * d["slot_c"]
    m.volume((p.length * p.width - 2 * d["corner"] ** 2 - d["count"] * hole) * p.height)
    return m.finish()


def placed_threads(threads):
    """[(designation, x, y, low, high)] of the threads along Z; SolidCraft gives start and end along the thread's own axis."""
    out = []
    for t in threads:
        axis, point = t["axis"], t["axis_point"]
        if abs(axis[2]) > .999:
            low, high = sorted(point[2] + axis[2] * t[e] for e in ("start", "end"))
            out.append((t.get("designation"), point[0], point[1], low, high))
    return out


def block(m):
    p, d = m.part, m.part.dims
    end_faces(m)
    for side, sign in (("+Y", 1), ("-Y", -1)):
        got = only(flats(m.faces, (0, sign / S2, 1 / S2)))
        m.num(f"C chamfer of the front face, {side} edge", d["chamfer"], None if got is None else p.width / 2 + p.height - got * S2, .01)
    m.rows.eq("chamfers of the mounting face", 0, sum(len(flats(m.faces, (0, s / S2, -1 / S2))) for s in (1, -1)), m.src)
    bores, threads = upright(m.faces), placed_threads(m.threads)
    lines = [d["row_pitch"] / 2, -d["row_pitch"] / 2] if d["rows"] == 2 else [0]
    at = lambda found, x, y: [f for f in found if math.hypot(f[0] - x, f[1] - y) < .02]
    m.rows.eq("holes in all", d["rows"] * (d["taps"] + 2), len(bores), m.src)
    removed = 0.0
    for row, y in enumerate(lines, 1):
        for name, x in (("near", d["end"]), ("far", d["end"] + d["hole_span"])):
            hole = only([2 * b[2] for b in at(bores, x, y)])
            m.num(f"d of the {name} hole, row {row}", d["d"], hole)
            removed += math.pi * (hole or 0) ** 2 / 4
        for i in range(1, d["taps"] + 1):
            x, label = d["end"] + i * d["pitch"], f"M{i} of row {row}"
            mine = only([t for t in threads if math.hypot(t[1] - x, t[2] - y) < .02])
            m.rows.eq(f"{label}: thread", d["designation"], mine and mine[0], m.src)
            m.num(f"{label}: thread from", 0, mine and mine[3], .01)
            m.num(f"{label}: thread to", p.height, mine and mine[4], .01)
            bore = only([2 * b[2] for b in at(bores, x, y)])
            m.rows.true(f"{label}: bore on the thread axis", bore is not None and abs(bore - d["tap"]) < .1, m.src)
            removed += math.pi * (bore or 0) ** 2 / 4
    m.gap("tap drill of M", "appearance, approximate")
    m.volume(p.length * (p.width * p.height - d["chamfer"] ** 2) - removed * p.height)
    return m.finish()


CHECKS = {"dnr-rail-27": din_rail, "dnr-rail-31": din_rail, "dnr-sensor-rail": sensor_rail, "dnr-strip-bracket": strip,
          "dnr-grounding-block": block, "dnr-grounding-block-double": block}


def evaluate(part, measurement, faces, threads=()):
    return CHECKS[part.design](Measure(part, measurement, faces, threads))


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": BODY[part.design]}},
                                  {"command": "model.threads", "params": {}}], out, "din-rail")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "threads"))
