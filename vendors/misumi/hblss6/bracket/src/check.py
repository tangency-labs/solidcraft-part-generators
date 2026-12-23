"""Spec check of an inserted 6 series bracket against MISUMI 2019 US pp.2742, 2743, 2746 and 2747, read from data/ (never the design's tables).

The bracket stands in the corner of its two mounting faces: the foot runs along +Y with its mounting face at z = 0, the upright along +Z
with its mounting face at y = 0, the width along X about x = 0. Seen from the foot tip toward the upright, as the catalog draws it, the
right side face is the one toward -X. Every place is measured from a named face, so a part with the foot and upright letters swapped fails,
and so does the mirror image of a bracket whose holes are off the middle. A size scaled from the figure is a GAP row, never compared.
"""
from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import FLANGE, THIN, TRIANGLE

TOL = 0.005
DENSITY = {"A6N01SS-T5 aluminum alloy": 2.70, "6063-T5 aluminum alloy": 2.70, "304 stainless steel": 7.93}      # g/cm3, nominal, not printed


def cylinders(faces, axis, radius=None):
    return [h for h in hole_cylinders(faces) if abs(h["axis"][axis]) > 0.999 and (radius is None or abs(h["radius"] - radius) < TOL)]


def centers(faces, axis, radius):
    """Centers in the two other coordinates, sorted."""
    keep = [i for i in range(3) if i != axis]
    return sorted({tuple(round(h["origin"][i], 4) + 0.0 for i in keep) for h in cylinders(faces, axis, radius)})


def flats(faces, axis):
    """(position along the axis, centroid) of every flat face square to the axis."""
    found = []
    for f in faces:
        normal, centroid = f.get("plane_normal"), f.get("centroid")
        if f.get("surface_type") == "plane" and normal and centroid and abs(abs(normal[axis]) - 1) < 1e-4:
            found.append((centroid[axis], centroid))
    return found


def flat_at(faces, axis, position, where=lambda c: True):
    return any(abs(at - position) < TOL and where(c) for at, c in flats(faces, axis))


def gap(rows, names, source):
    for name in names:
        rows.rows.append((GAP, name, "not printed", "-", "", source, "scaled from the drawing; never checked"))


def outline(rows, measurement, foot, up, width, low, source):
    bodies = measurement.get("bodies", [])
    rows.eq("one closed bracket body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, source)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min", [None] * 3), box.get("max", [None] * 3)
    under, behind = ("foot tab underside, -Z", "upright tab back, -Y") if low else ("foot underside, -Z", "upright back, -Y")
    for name, want, got in (("right side face, -X", -width / 2, lo[0]), ("left side face, +X", width / 2, hi[0]),
                            ("foot tip face, +Y", foot, hi[1]), ("upright tip face, +Z", up, hi[2]), (under, low, lo[2]), (behind, low, lo[1])):
        rows.num(name, want, got, TOL, source)
    return bodies[0] if bodies else {}


def legs(rows, faces, t, source):
    rows.true("mounting face under the foot at z = 0", flat_at(faces, 2, 0, lambda c: c[1] > 0), source)
    rows.true("mounting face behind the upright at y = 0", flat_at(faces, 1, 0, lambda c: c[2] > 0), source)
    rows.true(f"foot thickness: inner face at z = {t:g}", flat_at(faces, 2, t, lambda c: c[1] > t), source)
    rows.true(f"upright thickness: inner face at y = {t:g}", flat_at(faces, 1, t, lambda c: c[2] > t), source, "drawn as thick as the foot")


def holes(rows, faces, name, axis, radius, xs, places, width, source):
    """The holes of one leg: how many, and each from the right side face and from the corner."""
    found = centers(faces, axis, radius)
    want = [(x, at) for at in places for x in xs]
    rows.eq(f"{name} hole count", len(want), len(found), source)
    corner = "upright back" if name == "foot" else "foot underside"
    for x, at in want:
        near = min(found, key=lambda p: abs(p[0] - x) + abs(p[1] - at), default=(None, None))
        label = f"{name} hole {width / 2 + x:g} from the right side face, {at:g} from the {corner}"
        rows.num(f"{label}: across", width / 2 + x, None if near[0] is None else near[0] + width / 2, TOL, source)
        rows.num(f"{label}: along the leg", at, near[1], TOL, source)


def given(row, *names):
    return [row[n] for n in names if row[n] is not None]


def thin_rows(rows, part, measurement, faces, source):
    s = THIN[part.shape]
    tab = s["tab_h"] or 0
    body = outline(rows, measurement, s["leg"], s["leg"], s["width"], -tab, source)
    legs(rows, faces, s["leg_t"], source)
    xs, r = given(s, "hole_x1", "hole_x2", "hole_x3"), s["hole_d"] / 2
    holes(rows, faces, "foot", 2, r, xs, [s["foot_at"]], s["width"], source)
    holes(rows, faces, "upright", 1, r, xs, [s["up_at"]], s["width"], source)
    if tab:
        rows.true("foot tab between the corner and the hole", flat_at(faces, 2, -tab, lambda c: 0 < c[1] < s["foot_at"] - r), source)
        rows.true("upright tab between the corner and the hole", flat_at(faces, 1, -tab, lambda c: 0 < c[2] < s["up_at"] - r), source)
        gap(rows, ["tab distance from the corner", "tab length", "tab width"], source)
    return body


def tap_rows(rows, part, s, threads, source):
    """The M5 cover taps: only where the page prints their depth."""
    if not s["tap_len"]:
        rows.eq("threads in the part", 0, len(threads), source)
        if part.alteration == "C":
            gap(rows, ["M5 cover taps (stated only: no depth is printed for this bracket)"], source)
        return
    rows.eq("threads in the part", 2, len(threads), source)
    half, at = s["width"] / 2, s["boss_at"]
    spans = []
    for t in threads:
        p, a = t["axis_point"], t["axis"]
        if abs(a[0]) > 0.999999 and abs(p[1] - at) < TOL and abs(p[2] - at) < TOL and t.get("designation") == "M5":
            spans.append(sorted(p[0] + a[0] * t[k] for k in ("start", "end")))
    spans.sort()
    for name, side, end in (("right side face, -X", -half, 0), ("left side face, +X", half, 1)):
        span = next((v for v in spans if abs(v[end] - side) < 0.01), None)
        rows.true(f"M5 thread in the boss hole starts at the {name}", span is not None, source)
        rows.num(f"M5 thread depth from the {name}", s["tap_len"], span and span[1] - span[0], 0.01, source)


def flange_rows(rows, part, measurement, faces, threads, source):
    s = FLANGE[part.shape]
    body = outline(rows, measurement, s["foot_leg"], s["up_leg"], s["width"], 0, source)
    legs(rows, faces, s["leg_t"], source)
    xs, r = given(s, "hole_x1", "hole_x2", "hole_x3", "hole_x4"), s["hole_d"] / 2
    holes(rows, faces, "foot", 2, r, xs, given(s, "foot_1", "foot_2"), s["width"], source)
    holes(rows, faces, "upright", 1, r, xs, given(s, "up_1", "up_2"), s["width"], source)
    boss = centers(faces, 0, s["core_d"] / 2)
    rows.eq("screw boss hole count", 1, len(boss), source)
    y, z = boss[0] if boss else (None, None)
    rows.num("screw boss hole from the upright back", s["boss_at"], y, TOL, source)
    rows.num("screw boss hole from the foot underside", s["boss_at"], z, TOL, source)
    tap_rows(rows, part, s, threads, source)
    gap(rows, ["screw boss outside diameter", "cavity walls", "diagonal wall"], source)
    if s["slot_in"]:
        gap(rows, ["two slots in the diagonal, the rib between them and their round ends"], source)
    return body


def triangle_rows(rows, part, measurement, faces, source):
    s = TRIANGLE[part.shape]
    tab, leg, t = s["tab_h"] or 0, s["leg"], s["leg_t"]
    body = outline(rows, measurement, leg, leg, s["width"], -tab, source)
    legs(rows, faces, t, source)
    for name, axis, along in (("foot", 2, 1), ("upright", 1, 2)):
        keep = [i for i in range(3) if i != axis]
        found = [(h["origin"][keep[0]], h["origin"][keep[1]], h["radius"]) for h in cylinders(faces, axis)]
        for at in (s["at_1"], s["at_2"]):
            here = {round(p[2], 3) for p in found if abs(p[0]) < TOL and abs(p[1] - at) < TOL}
            rows.true(f"{name} screw hole in the middle, {at:g} from the mounting face, with its bore through the diagonal", len(here) == 2, source,
                      f"{len(here)} round sizes on that axis")
        rows.eq(f"{name}: no other bore", 0, len([p for p in found if not (abs(p[0]) < TOL and min(abs(p[1] - s["at_1"]), abs(p[1] - s["at_2"])) < TOL)]), source)
        floors = [round(v, 3) + 0.0 for v, c in flats(faces, axis) if TOL < v < t - TOL]
        if s["cb_floor"]:
            rows.true(f"{name} counterbore floor {s['cb_floor']:g} from the mounting face", bool(floors) and all(abs(v - s["cb_floor"]) < TOL for v in floors),
                      source, f"found {sorted(set(floors))}")
        else:
            rows.eq(f"{name} holes plain, as drawn: floors inside the leg", 0, len(floors), source)
        if tab:
            outside = lambda c, axis=axis: c[axis] < 0
            rows.true(f"{name} corner tab ends {s['tab_in']:g} past the other mounting face", flat_at(faces, along, s["tab_in"], outside), source)
            rows.true(f"{name} end tab starts {s['tab_end']:g} from the {name} tip", flat_at(faces, along, leg - s["tab_end"], outside), source)
    if tab:
        for side, x in (("right", -s["tab_w"] / 2), ("left", s["tab_w"] / 2)):
            rows.true(f"tab side face toward the {side}", flat_at(faces, 0, x, lambda c: min(c[1], c[2]) < 0), source)
    gap(rows, ["screw hole diameter", "counterbore and access bore diameter", "diagonal wall"] + ([] if tab else ["cavity and tip rounds"]), source)
    return body


def evaluate(part, measurement, faces, threads=()):
    rows = Rows()
    source = f"{part.source} 2019 US p.{part.page}"
    if part.shape in THIN:
        body = thin_rows(rows, part, measurement, faces, source)
    elif part.shape in TRIANGLE:
        body = triangle_rows(rows, part, measurement, faces, source)
    else:
        body = flange_rows(rows, part, measurement, faces, threads, source)
    volume, density = body.get("volume_mm3"), DENSITY[part.material]
    rows.gap(f"mass at {density:.2f} g/cm3", part.mass_g, None if volume is None else volume * density / 1000, source,
             "the density is not printed, and walls and rounds without a printed size are scaled from the figure")
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.threads", "params": {}}], out, "bracket-6-series")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    threads = result[2]["threads"] if isinstance(result[2], dict) else result[2][0]["threads"]
    return evaluate(part, result[0], faces, threads)
