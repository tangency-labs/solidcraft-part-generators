"""Spec check of an inserted bar clamp against MISUMI 2019 US p.2274, read from data/ (never the design's tables).

Axes: the clamp bore axis is Y and the arm or bar axis is X, both through the origin; the arm or bar points to +X; Z is up in the front view of
the page. Each printed letter is measured on the feature its lines end at:

  arm types   A bore axis to the shoulder (+X)    P shoulder to the free end    E bore axis to the slit side end face (-X)
              H bore axis to the screw axis, on the slit side (-X)    W the slit, open at -X    S screw axis to screw axis along Y
  bar types   G bore axis to the back face of the head (+X)    L that face to the free end    E bore axis to the front face (-X)
              H bore axis to the screw axis, on the bar side (+X)    J bore axis to the closed end of the slit, inside the bar
              C the four edges of the front face    C1 the edge at the free end    2 the slit
  both        D the bore    D1 the arm or bar    B height and width    d, d1, Z the hole and the counterbore from the top face (+Z)
              M the thread from the slit through the bottom face (-Z)

The groove at the shoulder of the arm types and the tap drills have no printed size: they are reported as gaps and never checked. Areas and
volumes are derived with the sizes that the part itself has there.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import GROOVES, THREADS

TOL = .005
AREA = .02
BODY = "Main"           # the recipe's body; an inserted part keeps the model's own body name


def disk(diameter):
    return math.pi * diameter ** 2 / 4


def strip(radius, half):
    """Area of a circle's strip between its center line and its wall, `half` to each side of the axis: one side only."""
    return half * math.sqrt(radius ** 2 - half ** 2) + radius ** 2 * math.asin(half / radius)


def right_of(radius, x):
    """Area of a circle about the origin to the right of x."""
    return math.pi * radius ** 2 / 2 - x * math.sqrt(radius ** 2 - x ** 2) - radius ** 2 * math.asin(x / radius)


def flats(faces, axis, sign, level):
    """The flat faces whose outward normal is this direction and whose centroid lies at `level` on that axis."""
    return [f for f in faces if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")
            and f["plane_normal"][axis] * sign > .9999 and abs(f["centroid"][axis] - level) < .01]


def area(faces):
    return sum(f.get("area") or 0 for f in faces) if faces else None


def radii(faces, axis, **at):
    """The radii of the cylinders along this axis that run through the point given by the other two coordinates, smallest first."""
    return sorted(c["radius"] for c in hole_cylinders(faces) if abs(c["axis"][axis]) > .999
                  and all(abs(c["origin"]["xyz".index(k)] - v) < .02 for k, v in at.items()))


def threads_at(threads, x, y):
    """(designation, lower, upper) of the upright threads through that point. SolidCraft gives start and end along the thread's own axis."""
    out = []
    for t in threads:
        p, a = t["axis_point"], t["axis"]
        if abs(a[2]) > .999 and abs(p[0] - x) < .02 and abs(p[1] - y) < .02:
            low, high = sorted(p[2] + a[2] * t[k] for k in ("start", "end"))
            out.append((t.get("designation"), low, high))
    return out


def rings(edges):
    """(radius, x) of the circular edges around the X axis."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        r, x = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(r) - min(r) < 1e-4 and max(x) - min(x) < 1e-4 and r[0] > 1e-4:
            out.append((r[0], x[0]))
    return out


class Layout:
    """Where the printed letters put the features of one code."""

    def __init__(self, part):
        s = part.spec
        self.arm = part.design == "arm"
        self.B, self.E, self.R, self.R1 = s["B"], s["E"], s["D"] / 2, s["D1"] / 2
        self.half = (s["W"] if self.arm else s["slit"]) / 2
        self.shoulder = s["A"] if self.arm else s["G"]
        self.end = self.shoulder + part.length
        self.leg = self.B / 2 - self.half
        self.screw_x = -s["H"] if self.arm else s["H"]
        self.screws = [-s["S"] / 2, s["S"] / 2] if self.arm and s["S"] else [0]
        self.wall = math.sqrt(self.R ** 2 - self.half ** 2)       # bore axis to where the slit leaves the bore


def groove(at, faces):
    """(width, depth) of the groove at the shoulder as the part has it, or (None, None)."""
    back = [f for f in faces if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid") and f["plane_normal"][0] < -.9999
            and at.shoulder + .01 < f["centroid"][0] < at.end and math.hypot(*f["centroid"][1:]) < .01]
    line = radii(faces, 0, y=0, z=0)
    if len(back) != 1 or len(line) != 2:
        return None, None
    return back[0]["centroid"][0] - at.shoulder, at.R1 - line[0]


def removed_by_holes(part, at, tap_r):
    s = part.spec
    return len(at.screws) * (math.pi * tap_r ** 2 * at.leg + disk(s["d"]) * (at.leg - s["Z"]) + disk(s["d1"]) * s["Z"])


def arm_volume(part, at, tap_r, neck):
    width, depth = neck
    block = at.B ** 2 * (at.E + at.shoulder) - math.pi * at.R ** 2 * at.B - at.B * (2 * at.half * at.E - strip(at.R, at.half))
    return (block + math.pi * (at.R1 ** 2 * (part.length - width) + (at.R1 - depth) ** 2 * width) - removed_by_holes(part, at, tap_r))


def saddle_volume(at, C):
    """The bore inside the head: B long behind the chamfer, shorter by twice the chamfer in front of it."""
    cube = lambda x: (at.R ** 2 - x ** 2) ** 1.5
    front, back = -at.E, -at.E + C
    in_front = right_of(at.R, front) - right_of(at.R, back)
    moment = 2 * (cube(front) - cube(back)) / 3                   # integral of x times the chord
    return at.B * right_of(at.R, back) + (at.B - 2 * C + 2 * at.E) * in_front + 2 * moment


def bar_volume(part, at, tap_r):
    s, C, c1 = part.spec, part.spec["C"], part.spec["rod_c"]
    inner = at.B - 2 * C
    head = at.B ** 2 * (at.E + at.shoulder - C) + C * (at.B ** 2 + inner ** 2 + at.B * inner) / 3
    r = at.R1 - c1
    bar = math.pi * (at.R1 ** 2 * (part.length - c1) + c1 * (at.R1 ** 2 + r ** 2 + at.R1 * r) / 3)
    slit = at.B * (2 * at.half * at.shoulder - strip(at.R, at.half)) + (s["J"] - at.shoulder) * 2 * strip(at.R1, at.half)
    return head + bar - saddle_volume(at, C) - slit - removed_by_holes(part, at, tap_r)


def evaluate(part, measurement, faces, edges=(), threads=()):
    rows, s, at = Rows(), part.spec, Layout(part)
    src = f"{s['source']} 2019 US p.{s['page']}"
    bodies = measurement.get("bodies", [])
    body = next((b for b in bodies if b.get("closed") and b.get("name") == BODY), {})
    rows.eq("closed bodies", BODY, ", ".join(str(b.get("name")) for b in bodies if b.get("closed")), src)
    box = body.get("bbox") or {"min": [None] * 3, "max": [None] * 3}
    A, P = ("A", "P") if at.arm else ("G", "L")
    rows.num(f"E bore axis to the {'slit side' if at.arm else 'front'} face, -X", -at.E, box["min"][0], TOL, src)
    rows.num(f"{A} + {P} bore axis to the free end, +X", at.end, box["max"][0], TOL, src)
    for axis, name in ((1, "width"), (2, "height")):
        for key, sign in (("min", -1), ("max", 1)):
            rows.num(f"B {name}, {'+' if sign > 0 else '-'}{'XYZ'[axis]} face", sign * at.B / 2, box[key][axis], TOL, src)

    bore = radii(faces, 1, x=0, z=0)
    rows.num("D bore along Y through the origin", 2 * at.R, 2 * bore[0] if len(bore) == 1 else None, TOL, src)
    rows.eq("cylinders along Y", 1, len([c for c in hole_cylinders(faces) if abs(c["axis"][1]) > .999]), src)
    line = radii(faces, 0, y=0, z=0)
    rows.num("D1 outside of the arm" if at.arm else "D1 outside of the bar", 2 * at.R1, 2 * line[-1] if line else None, TOL, src)

    lines = [radii(faces, 2, x=at.screw_x, y=y) for y in at.screws]
    tap = [found[0] for found in lines if len(found) == 3]
    tap_r = tap[0] if len(tap) == len(lines) and max(tap) - min(tap) < TOL else None
    screws(rows, part, at, faces, threads, lines, src)
    neck = groove(at, faces) if at.arm else (0, 0)
    (arm_faces if at.arm else bar_faces)(rows, part, at, faces, edges, tap_r or 0, neck, src)
    if tap_r and neck[0] is not None:
        volume = arm_volume(part, at, tap_r, neck) if at.arm else bar_volume(part, at, tap_r)
        rows.num("volume", volume, body.get("volume_mm3"), volume * 1e-5, src, "derived from the printed letters: no other material or cut")
    else:
        rows.true("volume", False, src, "a tap bore or the groove is missing, so no volume can be derived")
    gaps(rows, part, at, tap_r, neck, src)
    return rows


def screws(rows, part, at, faces, threads, lines, src):
    s = part.spec
    side = "slit side, -X" if at.arm else "bar side, +X"
    floors = flats(faces, 2, 1, at.B / 2 - s["Z"])
    for y, line in zip(at.screws, lines):
        tag = f"screw at y = {y:g}" if len(at.screws) > 1 else "screw"
        rows.true(f"{tag}: H from the bore axis, {side}" + (", and S / 2" if len(at.screws) > 1 else ""), len(line) == 3, src,
                  "tap, clearance hole and counterbore on one axis")
        rows.num(f"{tag}: d clearance hole", s["d"], 2 * line[1] if len(line) == 3 else None, TOL, src)
        rows.num(f"{tag}: d1 counterbore", s["d1"], 2 * line[2] if len(line) == 3 else None, TOL, src)
        floor = [f for f in floors if abs(f["centroid"][0] - at.screw_x) < .02 and abs(f["centroid"][1] - y) < .02]
        rows.num(f"{tag}: Z counterbore depth from the top face, +Z", disk(s["d1"]) - disk(s["d"]), area(floor), AREA, src, "floor area at B / 2 - Z")
        mine = threads_at(threads, at.screw_x, y)
        rows.eq(f"{tag}: M", f"M{s['M']}", ", ".join(str(t[0]) for t in mine), src)
        rows.num(f"{tag}: thread starts at the lower slit face", -at.half, mine[0][2] if len(mine) == 1 else None, .01, src)
        rows.num(f"{tag}: thread runs out at the bottom face, -Z", -at.B / 2, mine[0][1] if len(mine) == 1 else None, .01, src)
    rows.eq("threads in all", len(at.screws), len(threads), src)
    rows.eq("cylinders along Z", 3 * len(at.screws), len([c for c in hole_cylinders(faces) if abs(c["axis"][2]) > .999]), src)


def slit_faces(rows, part, at, faces, tap_r, plain, name, src):
    n = len(at.screws)
    rows.num(f"{name} upper slit face, half of it above the axis", plain - n * disk(part.spec["d"]), area(flats(faces, 2, -1, at.half)), AREA, src,
             "derived, less the clearance hole")
    rows.num(f"{name} lower slit face, half of it below the axis", plain - n * math.pi * tap_r ** 2, area(flats(faces, 2, 1, -at.half)), AREA, src,
             "derived, less the tap")


def arm_faces(rows, part, at, faces, edges, tap_r, neck, src):
    s, n = part.spec, len(at.screws)
    long = at.E + at.shoulder
    neck_r = at.R1 - (neck[1] or 0)
    rows.num("A shoulder on the arm side, +X", at.B ** 2 - math.pi * neck_r ** 2, area(flats(faces, 0, 1, at.shoulder)), AREA, src,
             "derived from B and the arm where it meets the block")
    rows.num("P free end face, sharp", math.pi * at.R1 ** 2, area(flats(faces, 0, 1, at.end)), AREA, src)
    rows.num("W slit open at the slit side face, -X", at.B * (at.B - 2 * at.half), area(flats(faces, 0, -1, -at.E)), AREA, src, "derived from B and W")
    slit_faces(rows, part, at, faces, tap_r, at.B * (at.E - at.wall), "W", src)
    rows.num("top face area, +Z", at.B * long - n * disk(s["d1"]), area(flats(faces, 2, 1, at.B / 2)), AREA, src, "derived from A, E, B and d1")
    rows.num("bottom face area, -Z", at.B * long - n * math.pi * tap_r ** 2, area(flats(faces, 2, -1, -at.B / 2)), AREA, src, "derived from A, E, B and the tap")
    side = at.B * long - math.pi * at.R ** 2 - (2 * at.half * at.E - strip(at.R, at.half))
    for sign in (-1, 1):
        rows.num(f"side face area, {'+' if sign > 0 else '-'}Y", side, area(flats(faces, 1, sign, sign * at.B / 2)), AREA, src, "derived from A, E, B, D and W")


def bar_faces(rows, part, at, faces, edges, tap_r, neck, src):
    s, C, c1 = part.spec, part.spec["C"], part.spec["rod_c"]
    long = at.E + at.shoulder - C
    chord = 2 * math.sqrt(at.R1 ** 2 - at.half ** 2)
    front = flats(faces, 0, -1, -at.E)
    opening = math.sqrt(at.R ** 2 - at.E ** 2)
    for sign, name in ((1, "above"), (-1, "below")):
        rows.num(f"E and C: front face {name} the saddle", (at.B - 2 * C) * (at.B / 2 - C - opening), area([f for f in front if f["centroid"][2] * sign > 0]),
                 AREA, src, "derived from B, C, D and E: the saddle is open to the front")
    rows.num("G back face of the head, +X", at.B * (at.B - 2 * at.half) - math.pi * at.R1 ** 2 + 2 * strip(at.R1, at.half),
             area(flats(faces, 0, 1, at.shoulder)), AREA, src, "derived from B, D1 and the slit")
    rows.num("L free end face inside C1", math.pi * (at.R1 - c1) ** 2, area(flats(faces, 0, 1, at.end)), AREA, src)
    rims = [at.end - x for r, x in rings(edges) if abs(r - at.R1) < TOL and x > at.shoulder + TOL and x > s["J"]]
    rows.num("C1 chamfer at the free end, along the bar", c1, min(rims) if rims else None, TOL, src)
    rows.num("J closed end of the slit, inside the bar", 2 * strip(at.R1, at.half), area(flats(faces, 0, -1, s["J"])), AREA, src,
             "end wall area at J from the bore axis")
    slit_faces(rows, part, at, faces, tap_r, at.B * (at.shoulder - at.wall) + (s["J"] - at.shoulder) * chord, "2 mm", src)
    rows.num("top face area behind C, +Z", at.B * long - disk(s["d1"]), area(flats(faces, 2, 1, at.B / 2)), AREA, src, "derived from G, E, C, B and d1")
    rows.num("bottom face area behind C, -Z", at.B * long - math.pi * tap_r ** 2, area(flats(faces, 2, -1, -at.B / 2)), AREA, src,
             "derived from G, E, C, B and the tap")
    side = at.B * long - right_of(at.R, -at.E + C) - (2 * at.half * at.shoulder - strip(at.R, at.half))
    for sign in (-1, 1):
        rows.num(f"side face area behind C, {'+' if sign > 0 else '-'}Y", side, area(flats(faces, 1, sign, sign * at.B / 2)), AREA, src,
                 "derived from G, E, C, B, D and the slit")


def gaps(rows, part, at, tap_r, neck, src):
    s = part.spec
    if at.arm:
        printed = GROOVES[part.size]
        rows.gap("groove width at the shoulder", printed["groove_w"], neck[0], src, "drawn without a number, scaled from the drawing; never checked")
        rows.gap("groove depth at the shoulder", printed["groove_depth"], neck[1], src, "drawn without a number, scaled from the drawing; never checked")
    rows.gap(f"tap drill of M{s['M']}", THREADS[str(s["M"])]["tap_drill"], 2 * tap_r if tap_r else None, f"{src}, S2 p.2409",
             "not printed: thread size less the coarse pitch; never checked")
    for name, value in (("D tolerance H7", f"+{s['D_upper']:g}/0 mm, before the slit is cut"), ("D1 tolerance g6", f"{s['D1_upper']:g}/{s['D1_lower']:g} mm"),
                        *((("A tolerance", "+-0.2 mm"), ("arm perpendicular to the bore", "0.05 mm")) if at.arm else ()),
                        ("center hole at the free end", "may remain from 50 mm on"), ("surface roughness", "1.6 / 6.3"), ("material", part.kind["material"]),
                        ("surface treatment", part.kind["surface"]), ("included screws", f"{s['screws']} x {s['screw']}")):
        rows.rows.append((GAP, name, value, "-", "", src, "DECLARED GAP: printed or stated, not modeled; never checked"))


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.edges", "params": {"body": BODY}}, {"command": "model.threads", "params": {}}], out, "bar-clamp")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"), _reply(result[3], "threads"))
