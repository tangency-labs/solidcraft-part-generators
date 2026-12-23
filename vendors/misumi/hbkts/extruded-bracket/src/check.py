"""Spec check of an inserted one-slot bracket against MISUMI 2019 US p.2696 and p.2697, read from data/ (never the design's tables).

The bracket stands in the corner of its two contact faces: the foot runs along +Y with its contact face at z = 0, the upright along +Z
with its contact face at y = 0, the width along X about x = 0. Tabs stand out below those faces. The end face of the drawings, with the
profile, is the -X side. Every one-sided position is a signed distance from a named face, so a part with swapped legs, or a mirrored
HBLTH5, fails. A size measured from the figure, not printed, is never compared: it is a GAP row.
"""
from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import THICK, ULTRA

TOL = 0.005


def cylinders(faces, axis, radius):
    return [h for h in hole_cylinders(faces) if abs(h["axis"][axis]) > 0.999 and abs(h["radius"] - radius) < TOL]


def centers(faces, axis, radius):
    """Distinct centers in the two other coordinates, sorted."""
    keep = [i for i in range(3) if i != axis]
    return sorted({tuple(round(h["origin"][i], 3) + 0.0 for i in keep) for h in cylinders(faces, axis, radius)})


def plane(faces, normal, offset, where=lambda c: True):
    """Whether a flat face with this normal line lies at dot(normal, centroid) = offset."""
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        if f.get("surface_type", "plane") != "plane" or not n or not c:
            continue
        if abs(abs(sum(a * b for a, b in zip(n, normal))) - 1) < 1e-4 and abs(sum(a * b for a, b in zip(c, normal)) - offset) < TOL and where(c):
            return True
    return False


def outline(rows, measurement, s, foot, up, source):
    bodies = measurement.get("bodies", [])
    rows.eq("one closed bracket body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, source)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min", [None] * 3), box.get("max", [None] * 3)
    half = s["width"] / 2
    low = -s["tab_h"] if s["tabs"] else 0
    for name, want, got in (("-X side face", -half, lo[0]), ("+X side face", half, hi[0]), ("foot tip face, +Y", foot, hi[1]),
                            ("upright tip face, +Z", up, hi[2]), ("foot underside or tabs, -Z", low, lo[2]),
                            ("upright back or tabs, -Y", low, lo[1])):
        rows.num(name, want, got, TOL, source)
    return bodies[0] if bodies else {}


def holes(rows, faces, s, at_foot, at_up, x, source):
    r = s["hole_d"] / 2
    half = s["width"] / 2
    for leg, axis, ats, position in (("foot", 2, at_foot, "distance from the upright contact face"),
                                     ("upright", 1, at_up, "height over the foot contact face")):
        found = centers(faces, axis, r)
        rows.eq(f"{leg} hole count", len(ats), len(found), source)
        for i, at in enumerate(ats, 1):
            near = min(found, key=lambda p: abs(p[0] - x) + abs(p[1] - at), default=(None, None))
            rows.num(f"{leg} hole {i} {position}", at, near[1], TOL, source)
            for side, want, got in (("+X", half - x, None if near[0] is None else half - near[0]),
                                    ("-X", half + x, None if near[0] is None else half + near[0])):
                rows.num(f"{leg} hole {i} from the {side} side face", want, got, TOL, source)


def boss(rows, faces, s, source):
    at = s["boss_at"]
    found = centers(faces, 0, s["core_d"] / 2)
    rows.true(f"boss hole dia {s['core_d']:g} at ({at:g}, {at:g}) from the contact faces",
              any(abs(y - at) < TOL and abs(z - at) < TOL for y, z in found), source)


def tab_rows(rows, faces, s, source):
    half = s["tab_w"] / 2
    for side, x in (("-X", -half), ("+X", half)):
        # one L-shaped face along both legs, so its centroid lies inside the corner: only its offset is compared
        rows.true(f"tab side face toward {side}", plane(faces, (1, 0, 0), x), source)
    for leg, normal in (("foot", (0, 0, 1)), ("upright", (0, 1, 0))):
        rows.true(f"{leg} strip between the tabs stands {s['rib_h']:g} proud", plane(faces, normal, -s["rib_h"]), source)
        rows.true(f"{leg} tabs stand {s['tab_h']:g} proud", plane(faces, normal, -s["tab_h"]), source)


def gap(rows, names, source):
    for name in names:
        rows.rows.append((GAP, name, "not printed", "-", "", source, "scaled from the drawing; never checked"))


def evaluate(part, measurement, faces):
    rows = Rows()
    source = f"{part.source} 2019 US p.{part.page}"
    ultra = part.key in ULTRA
    s = ULTRA[part.key] if ultra else THICK[part.key]
    foot, up = (s["leg"], s["leg"]) if ultra else (s["foot_len"], s["up_len"])
    body = outline(rows, measurement, s, foot, up, source)
    t = s["leg_t"]
    rows.true("foot thickness: inner face at z", plane(faces, (0, 0, 1), t, lambda c: c[1] > t), source)
    rows.true("upright thickness: inner face at y", plane(faces, (0, 1, 0), t, lambda c: c[2] > t), source)
    if ultra:
        holes(rows, faces, s, [s["at_1"]], [s["at_1"]], 0, source)
    else:
        ats = [s["at_1"], s["at_2"]]
        holes(rows, faces, s, ats[:int(s["foot_n"])], ats[:int(s["up_n"])], s["hole_x"], source)
    boss(rows, faces, s, source)
    if s["tabs"]:
        tab_rows(rows, faces, s, source)
        gap(rows, ["tab lengths and chamfers"], source)
    if ultra:
        gap(rows, ["diagonal web", "cavity walls", "boss outside diameter", "boss slot opening"], source)
    else:
        gap(rows, ["ramps to the boss", "boss outside diameter", "boss slot opening"], source)
    volume = body.get("volume_mm3")
    rows.gap("mass at 2.70 g/cm3", part.mass_g, None if volume is None else volume * 2.70 / 1000, source,
             "unprinted walls, web and boss are scaled from the figure, so the mass is not expected to match")
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}}], out, "bracket-5-series")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
