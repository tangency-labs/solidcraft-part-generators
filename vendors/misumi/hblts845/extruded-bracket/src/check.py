"""Spec check of an inserted 8-45 extruded bracket against MISUMI 2019 US p.2820 and p.2821, read from data/ (never the design's tables).

The bracket stands in the corner of its two mounting faces: the foot runs along +Y with its mounting face at z = 0, the upright along +Z
with its mounting face at y = 0, the width along X about x = 0. Every one-sided position is a signed distance from a named face, so a
part with swapped hole letters, or a mirrored HBLTS845, fails. Sizes marked "scaled" are measured from the figure, not printed.
"""
from runtime.check import Rows, hole_cylinders, run_measure

from .catalogue import FLANGE, TRIANGLE

TOL = 0.005
SCALED = "scaled from the figure, not printed (sources.toml)"
AXES = {0: "X", 1: "Y", 2: "Z"}


def cylinders(faces, axis, radius):
    return [h for h in hole_cylinders(faces) if abs(h["axis"][axis]) > 0.999 and abs(h["radius"] - radius) < TOL]


def centers(faces, axis, radius):
    """Centers in the two other coordinates, sorted."""
    keep = [i for i in range(3) if i != axis]
    return sorted(tuple(round(h["origin"][i], 4) for i in keep) for h in cylinders(faces, axis, radius))


def plane(faces, normal, offset, where=lambda c: True):
    """Whether a flat face with this normal line lies at dot(normal, centroid) = offset."""
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        if n and c and abs(abs(sum(a * b for a, b in zip(n, normal))) - 1) < 1e-4 and abs(sum(a * b for a, b in zip(c, normal)) - offset) < TOL and where(c):
            return True
    return False


def match(rows, name, want, have, source, note=""):
    """One row per expected hole: the found center nearest to it."""
    near = min(have, key=lambda p: abs(p[0] - want[0]) + abs(p[1] - want[1]), default=None)
    ok = near is not None and abs(near[0] - want[0]) < TOL and abs(near[1] - want[1]) < TOL
    rows.true(f"{name} at ({want[0]:g}, {want[1]:g})", ok, source, note or f"nearest found {near}")


def outline(rows, measurement, s, low, source):
    bodies = measurement.get("bodies", [])
    rows.eq("one closed bracket body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, source)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min", [None] * 3), box.get("max", [None] * 3)
    half = s["width"] / 2
    for name, want, got in (("-X side face", -half, lo[0]), ("+X side face", half, hi[0]), ("foot tip face, +Y", s["leg"], hi[1]),
                            ("upright tip face, +Z", s["leg"], hi[2]), ("foot underside, -Z", low, lo[2]),
                            ("upright back, -Y", low, lo[1])):
        rows.num(name, want, got, TOL, source)
    return bodies[0] if bodies else {}


def legs(rows, faces, s, source):
    t = s["leg_t"]
    rows.true("foot thickness: inner face at z", plane(faces, (0, 0, 1), t, lambda c: c[1] > t), source)
    rows.true("upright thickness: inner face at y", plane(faces, (0, 1, 0), t, lambda c: c[2] > t), source)


DIAGONAL = (0, 0.7071067812, 0.7071067812)


def flange_rows(rows, part, faces, source):
    s = FLANGE[part.key]
    legs(rows, faces, s, source)
    r = s["hole_d"] / 2
    pairs = [(s["foot_x1"], s["up_x1"], s["at_1"])]
    if part.key not in ("HBLTS845-6L", "HBLTS845-6R"):
        pairs.append((s["foot_x2"], s["up_x2"], s["at_2"]))
    foot, up = centers(faces, 2, r), centers(faces, 1, r)
    rows.eq("foot hole count", len(pairs), len(foot), source)
    rows.eq("upright hole count", len(pairs), len(up), source)
    half = s["width"] / 2
    for i, (fx, ux, at) in enumerate(pairs, 1):
        match(rows, f"foot hole {i} (x, distance from the upright back)", (fx, at), foot, source)
        match(rows, f"upright hole {i} (x, height over the foot underside)", (ux, at), up, source)
    if len(pairs) == 1:
        x = up[0][0] if len(up) == 1 else None
        for side, want, got in (("+X", half - s["up_x1"], None if x is None else half - x),
                                ("-X", half + s["up_x1"], None if x is None else half + x)):
            rows.num(f"upright hole from the {side} side face", want, got, TOL, source)
    at = s["boss_at"]
    match(rows, "screw boss hole (y, z)", (at, at), centers(faces, 0, s["core_d"] / 2), source)
    match(rows, "screw boss outside, scaled (y, z)", (at, at), centers(faces, 0, s["boss_d"] / 2), source)
    k = 0.7071067812
    rows.true("inner face of the diagonal web, scaled", plane(faces, DIAGONAL, s["web_k"] * k), source, SCALED)
    rows.true("cavity face under the diagonal web, scaled", plane(faces, DIAGONAL, s["cav_k"] * k), source, SCALED)
    rows.true("cavity wall at the upright back, scaled", plane(faces, (0, 1, 0), s["cav_off"]), source, SCALED)
    rows.true("cavity wall at the foot underside, scaled", plane(faces, (0, 0, 1), s["cav_off"]), source, SCALED)
    if part.key == "HBLUD8-45":
        cap = s["cap_r"]
        inner, outer = s["cav_off"] + cap, s["slot_out"] - s["cav_off"] - cap * 2.41421356
        have = centers(faces, 0, cap)
        match(rows, "round end of the upright slot, toward the upright tip (y, z)", (inner, outer), have, source)
        match(rows, "round end of the foot slot, toward the foot tip (y, z)", (outer, inner), have, source)


def triangle_rows(rows, part, faces, source):
    s = TRIANGLE[part.key]
    legs(rows, faces, s, source)
    half_tab, h, leg = s["tab_w"] / 2, s["tab_h"], s["leg"]
    for side, x in (("-X", -half_tab), ("+X", half_tab)):
        rows.true(f"tab side face toward {side}", plane(faces, (1, 0, 0), x, lambda c: min(c[1], c[2]) < 0), source)
    rows.true("corner tab of the foot ends tab_len past the upright back", plane(faces, (0, 1, 0), s["tab_len"], lambda c: c[2] < 0), source)
    rows.true("corner tab of the upright ends tab_len over the foot underside", plane(faces, (0, 0, 1), s["tab_len"], lambda c: c[1] < 0), source)
    rows.true("end tab of the foot starts tab_len from the foot tip", plane(faces, (0, 1, 0), leg - s["tab_len"], lambda c: c[2] < 0), source)
    rows.true("end tab of the upright starts tab_len from the upright tip", plane(faces, (0, 0, 1), leg - s["tab_len"], lambda c: c[1] < 0), source)
    holes = [(0, s["at_1"]), (0, s["at_2"])]
    seats = sorted(holes + [(0, at + s["key_off"]) for _, at in holes])
    for name, axis in (("foot", 2), ("upright", 1)):
        found = centers(faces, axis, s["hole_d"] / 2)
        rows.eq(f"{name} screw hole count, scaled diameter", 2, len(found), source)
        for i, want in enumerate(holes, 1):
            match(rows, f"{name} screw hole {i} (x, distance from the corner)", want, found, source)
        found = centers(faces, axis, s["cb_d"] / 2)
        rows.eq(f"{name} counterbore and keyhole circle count", 4, len(found), source)
        for want in seats:
            match(rows, f"{name} counterbore or keyhole circle, keyhole toward the tip", want, found, source)
    rows.true("foot counterbore floor", plane(faces, (0, 0, 1), s["cb_floor"]), source)
    rows.true("upright counterbore floor", plane(faces, (0, 1, 0), s["cb_floor"]), source)
    k = 0.7071067812
    rows.true("outer face of the diagonal wall, scaled", plane(faces, DIAGONAL, s["k_out"] * k), source, SCALED)
    rows.true("inner face of the diagonal wall, scaled", plane(faces, DIAGONAL, s["k_in"] * k), source, SCALED)


def evaluate(part, measurement, faces):
    rows = Rows()
    source = f"{part.source} 2019 US p.{part.page}"
    triangle = part.key in TRIANGLE
    s = TRIANGLE[part.key] if triangle else FLANGE[part.key]
    body = outline(rows, measurement, s, -s["tab_h"] if triangle else 0, source)
    (triangle_rows if triangle else flange_rows)(rows, part, faces, source)
    volume = body.get("volume_mm3")
    rows.gap("mass at 2.70 g/cm3", part.mass_g, None if volume is None else volume * 2.70 / 1000, source,
             "walls, webs and rounds that are not printed are scaled from the figure, so the mass is not expected to match")
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}}], out, "bracket-8-45")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
