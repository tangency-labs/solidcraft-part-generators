"""Spec check of an inserted cast bearing unit against MISUMI 2019 US p.1052 and p.1053, read from data/ on its own (never the design's tables).

The shaft axis is Z and the set screw collar points to +Z. Flanged units: the mounting face is z = 0; A2 is the bearing center above it, A
the collar end, A1 the housing front, t the flange front face. S runs from the bearing center to the inner ring end away from the collar.
HDMC: the pilot E runs J below the mounting face. HDTKP: centered on z = 0, the lug along +X.
Scaled and appearance values are never read here; they are listed as GAP rows.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .005
AXES = "xyz"


def bodies(measurement):
    return {b.get("name"): b for b in measurement.get("bodies", [])}


def along(faces, axis, where=None):
    """The coordinates of the planar faces square to an axis, of those whose centroid `where` accepts."""
    out = []
    for f in faces:
        n = f.get("plane_normal")
        c = f.get("centroid")
        if n and c and abs(abs(n[axis]) - 1) < 1e-4 and (where is None or where(c)):
            out.append(c[axis])
    return out


def nearest(values, want):
    return min(values, key=lambda v: abs(v - want), default=None)


def cylinders(faces, axis):
    """Cylinders that run along an axis (axis None: square to Z)."""
    if axis is None:
        return [c for c in hole_cylinders(faces) if abs(c["axis"][2]) < 1e-4]
    return [c for c in hole_cylinders(faces) if abs(c["axis"][axis]) > .9999]


def rings(edges, radius):
    """The z of every circular edge of a radius around the Z axis."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if all(abs(math.hypot(p[0], p[1]) - radius) < TOL for p in points) and max(p[2] for p in points) - min(p[2] for p in points) < TOL:
            out.append(points[0][2])
    return out


def _bearing(rows, part, faces, edges, src):
    """Bore D, inner ring width B, bearing center (A2), S, the collar side and the two set screw holes."""
    takeup = part.part_type == "HDTKP"
    round_ = [c for c in cylinders(faces, 2) if math.hypot(c["origin"][0], c["origin"][1]) < TOL]
    bore = [c for c in round_ if abs(2 * c["radius"] - part.d) <= TOL]
    rows.eq(f"D bearing bore: one cylinder of diameter {part.d}", 1, len(bore), src)
    ends = rings(edges, part.d / 2)
    low, high = (min(ends), max(ends)) if ends else (None, None)
    outer = max((c["radius"] for c in round_), default=None)
    ring = rings(edges, outer) if outer else []
    center = (min(ring) + max(ring)) / 2 if ring else None
    have = None not in (low, high, center)
    want = 0 if takeup else part.center_z
    rows.num("bearing center plane at z = 0" if takeup else "A2 mounting face to bearing center", want, center, TOL, src,
             "the middle of the outer ring")
    rows.num("B inner ring width", part.ring_b, high - low if have else None, TOL, src)
    rows.num("S bearing center to the inner ring end away from the collar (-Z)", part.ring_s, center - low if have else None, TOL, src)
    rows.num("B - S bearing center to the collar end (+Z)", part.ring_b - part.ring_s, high - center if have else None, TOL, src)
    if not takeup:
        rows.num("A mounting face to the collar end", part.depth_a, high, TOL, src)
    radial = [c for c in cylinders(faces, None) if .7 * part.m <= 2 * c["radius"] <= part.m + TOL]
    rows.eq(f"2-M1 set screw holes (M{part.m:g})", 2, len(radial), src, "tap drill cylinders square to the shaft")
    rows.true("set screws on the collar side (+Z of the bearing center)",
              have and len(radial) == 2 and all(c["origin"][2] > center for c in radial), src)


def _holes(rows, faces, name, diameter, centers, src):
    found = [c for c in cylinders(faces, 2) if abs(2 * c["radius"] - diameter) <= TOL
             and math.hypot(c["origin"][0], c["origin"][1]) > TOL]
    rows.eq(f"{name}: number of holes", len(centers), len(found), src)
    for i, (x, y) in enumerate(centers, 1):
        near = min(found, key=lambda c: math.hypot(c["origin"][0] - x, c["origin"][1] - y), default=None)
        for axis, value in enumerate((x, y)):
            rows.num(f"{name}: hole {i} {AXES[axis]}", value, near["origin"][axis] if near else None, TOL, src)


def _box(rows, box, spans, src):
    for axis, (name, low, high) in enumerate(spans):
        rows.num(f"{name}: {AXES[axis]} from", low, box["min"][axis] if box else None, TOL, src)
        rows.num(f"{name}: {AXES[axis]} to", high, box["max"][axis] if box else None, TOL, src)


def _diamond(rows, part, box, faces, src):
    _box(rows, box, (("F overall length", -part.flange_f / 2, part.flange_f / 2),
                     ("W housing diameter", -part.width_w / 2, part.width_w / 2),
                     ("mounting face to A1 housing front", 0, part.depth_a1)), src)
    rows.num("t flange front face", part.flange_t, nearest(along(faces, 2), part.flange_t), TOL, src)
    half = part.pitch_f1 / 2
    _holes(rows, faces, "2-d on F1", part.hole_d, [(-half, 0), (half, 0)], src)


def _square(rows, part, box, faces, src):
    half = part.side_l / 2
    _box(rows, box, (("L square side", -half, half), ("L square side", -half, half),
                     ("mounting face to A1 housing front", 0, part.depth_a1)), src)
    rows.num("t flange front face", part.flange_t, nearest(along(faces, 2), part.flange_t), TOL, src)
    p = part.pitch_l1 / 2
    _holes(rows, faces, "4-d1 on L1", part.hole_d1, [(x, y) for x in (-p, p) for y in (-p, p)], src)


def _pilot(rows, part, box, faces, src):
    half = part.flange_f / 2
    _box(rows, box, (("F flange diameter", -half, half), ("F flange diameter", -half, half),
                     ("J pilot below the mounting face to A1 housing front", -part.pilot_j, part.depth_a1)), src)
    rows.num("mounting face at z = 0", 0, nearest(along(faces, 2), 0), TOL, src)
    rows.num("t flange front face", part.flange_t, nearest(along(faces, 2), part.flange_t), TOL, src)
    pilot = [c for c in cylinders(faces, 2) if abs(2 * c["radius"] - part.pilot_e) <= TOL]
    rows.eq(f"E pilot: one cylinder of diameter {part.pilot_e:g}", 1, len(pilot), src)
    p = part.pitch_p / 2
    _holes(rows, faces, "4-d on P", part.hole_d, [(x, y) for x in (-p, p) for y in (-p, p)], src)
    circle = [2 * math.hypot(c["origin"][0], c["origin"][1]) for c in cylinders(faces, 2)
              if abs(2 * c["radius"] - part.hole_d) <= TOL and math.hypot(c["origin"][0], c["origin"][1]) > TOL]
    pcd = sum(circle) / 4 if len(circle) == 4 and max(circle) - min(circle) < TOL else None
    rows.num("P.C.D. of the holes (printed to 1 mm)", part.pcd, pcd, .15, src, "from the measured hole axes")


def _takeup(rows, part, box, faces, src):
    back = part.length_l - part.length_l1
    _box(rows, box, (("L - L1 back of the body to L1 lug end", -back, part.length_l1),
                     ("H1 overall height", -part.height_h1 / 2, part.height_h1 / 2),
                     ("A lug boss diameter", -part.boss_a / 2, part.boss_a / 2)), src)
    # Each letter is read from the faces at its own feature, found by where they lie: a swap of two letters cannot borrow the other's face.
    far = part.length_l1 - part.wall_w2
    window_x = far - part.window_w1 / 2
    groove_y = (part.height_h1 + part.groove_h2) / 4
    heights = (("H2 guide groove bottom", part.groove_h2 / 2, 1, lambda c: abs(c[0]) < TOL),
               ("H4 window face", part.window_h4 / 2, 1, lambda c: abs(c[0] - window_x) < TOL),
               ("Z guide end", part.guide_z / 2, 0, lambda c: abs(c[1]) > 1),
               ("A2 guide groove wall", part.groove_a2 / 2, 2, lambda c: abs(c[0]) < TOL and abs(abs(c[1]) - groove_y) < TOL))
    for name, value, axis, where in heights:
        for sign in (-1, 1):
            got = nearest(along(faces, axis, where), sign * value)
            rows.num(f"{name} at {AXES[axis]} {'+' if sign > 0 else '-'}", sign * value, got, TOL, src)
    lug = along(faces, 1, lambda c: c[0] > part.guide_z / 2)
    body = along(faces, 2)
    for sign, pick, mark in ((-1, min, "-"), (1, max, "+")):
        rows.num(f"H3 lug face at y {mark}", sign * part.lug_h3 / 2, pick(lug, default=None), TOL, src, "the outermost face of the lug")
        rows.num(f"A1 body face at z {mark}", sign * part.depth_a1 / 2, pick(body, default=None), TOL, src, "the outermost face square to Z")
    end = along(faces, 0, lambda c: abs(c[1]) < TOL)
    rows.num("W2 window face towards the lug end", far, nearest(end, far), TOL, src)
    rows.num("W1 window face towards the bearing", far - part.window_w1, nearest(end, far - part.window_w1), TOL, src)
    for name, value in (("A lug boss", part.boss_a), ("d adjusting screw hole", part.hole_d)):
        found = [c for c in cylinders(faces, 0) if abs(2 * c["radius"] - value) <= TOL
                 and math.hypot(c["origin"][1], c["origin"][2]) < TOL]
        rows.eq(f"{name}: one cylinder of diameter {value:g} along X", 1, len(found), src)


CHECKS = {"HDH": _diamond, "HDHCP": _diamond, "HDF": _square, "HDMC": _pilot, "HDTKP": _takeup}
NEVER = (("cast contour, fillets, recesses and grease nipple", "not printed"),
         ("bearing outside diameter, outer ring width and inner ring outside diameter", "scaled from the drawing"),
         ("balls, cage, seals and spherical seat", "not printed"),
         ("set screw position along the shaft and angle around it", "scaled or as drawn"),
         ("round housing diameter (HDF, HDMC) and cutout around the holes (HDHCP)", "scaled from the drawing"),
         ("set screw thread form", "cosmetic"))


def evaluate(part, measurement, faces, edges):
    """`faces`: body name -> model.faces reply list; `edges`: the bearing's model.edges reply list."""
    rows = Rows()
    src = f"S1 2019 US p.{part.page}"
    found = bodies(measurement)
    rows.eq("closed bodies", "Bearing, Housing", ", ".join(sorted(str(n) for n, b in found.items() if b.get("closed"))), src)
    CHECKS[part.part_type](rows, part, found.get("Housing", {}).get("bbox"), faces["Housing"], src)
    _bearing(rows, part, faces["Bearing"], edges, src)
    for name, why in NEVER:
        rows.rows.append((GAP, name, why, "-", "", src, "appearance, approximate; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": "Housing"}},
                                  {"command": "model.faces", "params": {"body": "Bearing"}},
                                  {"command": "model.edges", "params": {"body": "Bearing"}}], out, "bearing-unit")
    faces = {"Housing": _reply(result[1], "faces"), "Bearing": _reply(result[2], "faces")}
    return evaluate(part, result[0], faces, _reply(result[3], "edges"))
