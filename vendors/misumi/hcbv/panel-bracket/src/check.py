"""Spec check of an inserted panel bracket against MISUMI 2019 US pp.2899 and 2900, read from data/ (never the design's tables).

The foot lies on z = 0 and runs along +Y, the upright stands on y = 0 and runs along +Z: both outside faces meet in the edge y = z = 0. Brackets with
fixed sizes have their width about x = 0; a bracket cut to length runs from x = 0 to x = L. The foot has the round holes or the slots, the upright the
M5 hole for the panel, so a part with the legs exchanged fails. Every hole is compared by its leg, place and diameter, both legs of the steel brackets by their thickness
(the aluminum brackets print it at the upright only: a GAP row for the foot).
A bracket that is mirrored end to end is the same part. The bend radii, the place of the slots across the width and the thread are GAP rows.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 0.005


def flats(faces):
    """(unit normal, centroid) of every flat face."""
    out = []
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        if n and c and f.get("surface_type", "plane") == "plane":
            size = math.hypot(*n)
            out.append(([v / size for v in n], c))
    return out


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def along(n, normal):
    return abs(abs(dot(n, normal)) / math.hypot(*normal) - 1) < 1e-6


def has_face(faces, normal, center):
    """A flat face square to `normal` whose centroid is `center`."""
    return any(along(n, normal) and math.dist(c, center) < TOL for n, c in flats(faces))


def has_plane(faces, normal, point, where=lambda c: True):
    """A flat face in the plane through `point` square to `normal`; for faces whose centroid the holes and cuts move."""
    size = math.hypot(*normal)
    return any(along(n, normal) and where(c) and abs(dot(c, normal) - dot(point, normal)) / size < TOL for n, c in flats(faces))


def round_places(faces, axis, radius):
    """Centers of the round faces of this radius along `axis`, in the two other coordinates."""
    keep = [i for i in range(3) if i != axis]
    return sorted(tuple(round(h["origin"][i], 4) + 0.0 for i in keep) for h in hole_cylinders(faces)
                  if abs(h["axis"][axis]) > .999999 and abs(h["radius"] - radius) < TOL)


def places(rows, name, want, have, source):
    """One row for the count and one per place; `want` is {feature: (a, b)}."""
    rows.eq(f"{name}: count", len(want), len(have), source)
    for feature, spot in want.items():
        near = min(have, key=lambda p: math.dist(p, spot), default=None)
        rows.true(f"{feature} at ({spot[0]:g}, {spot[1]:g})", near is not None and math.dist(near, spot) < TOL, source, f"nearest found {near}")


def not_checked(rows, name, source, why, printed="not printed"):
    rows.rows.append((GAP, name, printed, "-", "", source, why))


def through(rows, faces, axis, spots, high, source):
    """No flat floor inside the leg, between 0 and `high` along `axis`, on the axis of a hole."""
    keep = [i for i in range(3) if i != axis]
    floors = [c for n, c in flats(faces) if along(n, [int(i == axis) for i in range(3)]) and TOL < c[axis] < high - TOL
              and any(math.dist([c[i] for i in keep], spot) < 1 for spot in spots)]
    rows.eq(f"holes of the {'upright' if axis == 1 else 'foot'} go through: floors found", 0, len(floors), source)


def legs(rows, measurement, faces, ends, foot, up, t, source, sheet=True):
    """One closed body, the printed box and T of both legs. The aluminum angles print T at the upright only (sheet=False)."""
    bodies = measurement.get("bodies", [])
    rows.eq("one closed bracket body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, source)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    low, high = box.get("min") or [None] * 3, box.get("max") or [None] * 3
    for name, want, found in (("one end at x", ends[0], low[0]), ("other end at x", ends[1], high[0]), ("upright outside face at y", 0, low[1]),
                              ("foot, free end at y", foot, high[1]), ("foot underside at z", 0, low[2]), ("upright, free end at z", up, high[2])):
        rows.num(name, want, found, TOL, source)
    foot_top = has_plane(faces, (0, 0, 1), (0, 0, t), lambda c: c[1] > t)
    if sheet:
        rows.true("T of the foot: top face at z", foot_top, source)
    else:
        rows.rows.append((GAP, "T of the foot", f"{t:g}", f"{t:g}" if foot_top else "other", "", source, "printed at the upright only, drawn as thick here; never checked"))
    rows.true("T of the upright: inside face at y", has_plane(faces, (0, 1, 0), (0, t, 0), lambda c: c[2] > t), source)


def panel_holes(rows, faces, s, want, source):
    found = round_places(faces, 1, s["tap_d"] / 2)
    places(rows, "M5 holes of the upright (x, z)", want, found, source)
    through(rows, faces, 1, found, s["plate_t"], source)
    not_checked(rows, "thread of the M5 hole", source, "drawn at the nominal size, without a helix; the pitch is not printed", "M5")


def foot_holes(rows, faces, s, want, source):
    found = round_places(faces, 2, s["hole_d"] / 2)
    places(rows, "round holes of the foot (x, distance S from the upright's outside face)", want, found, source)
    through(rows, faces, 2, found, s["plate_t"], source)


def round_faces(rows, faces, wanted, source):
    """No other hole in either leg, of any diameter."""
    found = [h for h in hole_cylinders(faces) if abs(h["axis"][0]) < 1e-6]
    rows.eq("round faces across both legs: count", wanted, len(found), source)


def slot_rows(rows, faces, s, source):
    r, a, b = s["slot_w"] / 2, s["hole_at"], s["hole_at"] + s["slot_long"]
    found = round_places(faces, 2, r)
    xs = sorted({p[0] for p in found})
    middle, reach = (xs[0] + xs[-1]) / 2 if xs else 0, (s["side_a"] - s["slot_less"]) / 2
    want = {}
    for side, x in (("left", middle - reach), ("right", middle + reach)):
        want[f"{side} slot, arc near the upright"], want[f"{side} slot, arc far from the upright"] = (x, a), (x, b)
        for wall, wx in (("left", x - r), ("right", x + r)):
            rows.true(f"{side} slot, {wall} wall", has_face(faces, (1, 0, 0), (wx, (a + b) / 2, s["plate_t"] / 2)), source, "slot width and direction")
    places(rows, "slot arcs of the foot (x, distance from the upright's outside face)", want, found, source)
    through(rows, faces, 2, [(x, (a + b) / 2) for x in (middle - reach, middle + reach)], s["plate_t"], source)
    not_checked(rows, "slots across the width", source, "A - 20 between them is printed, their distance from the sides is not; drawn in the middle")


def bent_rows(rows, part, measurement, faces, source):
    s, half = part.size, part.size["side_a"] / 2
    legs(rows, measurement, faces, (-half, half), s["foot_b"], s["side_a"], s["plate_t"], source)
    panel_holes(rows, faces, s, {"M5 hole, A/2 from the side and from the underside": (0, half)}, source)
    if s["hole_d"]:
        first = s["hole_side"] - half
        foot_holes(rows, faces, s, {"left hole": (first, s["hole_at"]), "right hole": (first + s["hole_pitch"], s["hole_at"])}, source)
    else:
        slot_rows(rows, faces, s, source)
    round_faces(rows, faces, 3 if s["hole_d"] else 5, source)
    bends = sorted(round(h["radius"], 3) for h in hole_cylinders(faces) if abs(h["axis"][0]) > .999999)
    rows.rows.append((GAP, "bend radii, inside and outside", "not printed", str(bends), "", source, "scaled from the picture; never checked"))
    not_checked(rows, "mass", source, "the page gives no density; never checked", f"{part.mass_g:g} g")


def angle_rows(rows, part, measurement, faces, source):
    s, half = part.size, part.size["width"] / 2
    legs(rows, measurement, faces, (-half, half), s["leg_foot"], s["leg_up"], s["plate_t"], source, sheet=False)
    panel_holes(rows, faces, s, {"M5 hole, 17.5 from the side and 12 from the underside": (s["tap_side"] - half, s["tap_up"])}, source)
    first = s["hole_side"] - half
    foot_holes(rows, faces, s, {"left hole": (first, s["hole_at"]), "right hole": (first + s["hole_pitch"], s["hole_at"])}, source)
    round_faces(rows, faces, 3, source)
    not_checked(rows, "mass", source, "the page gives no density; never checked", f"{part.mass_g:g} g")


def ends_of(rows, part, faces, source):
    """Square ends, or with CTW45 one slanted face at each end that starts at the full length on the underside and runs inward up to the free edge."""
    length = part.length
    slanted = [c for n, c in flats(faces) if min(abs(n[0]), abs(n[2])) > 1e-3]
    rows.eq("slanted end faces: count", 2 if part.cut45 else 0, len(slanted), source)
    if part.cut45:
        rows.true("CTW45, first end: 45 degrees inward from the underside", has_plane(faces, (1, 0, -1), (0, 0, 0)), source)
        rows.true("CTW45, last end: 45 degrees inward from the underside", has_plane(faces, (1, 0, 1), (length, 0, 0)), source)
        not_checked(rows, "L with CTW45", source, "taken over the ends of the underside, the longest edges; the page does not say where it is measured", str(length))
    else:
        rows.true("first end square", has_plane(faces, (1, 0, 0), (0, 0, 0)), source)
        rows.true("last end square", has_plane(faces, (1, 0, 0), (length, 0, 0)), source)


def long_rows(rows, part, measurement, faces, source):
    s, length = part.size, part.length
    legs(rows, measurement, faces, (0, length), s["leg_foot"], s["leg_up"], s["plate_t"], source, sheet=False)
    ends_of(rows, part, faces, source)
    end = s["tap_end_cut"] if part.cut45 else s["tap_end"]
    want = {"M5 hole near the first end": (end, s["tap_up"]), "M5 hole near the last end": (length - end, s["tap_up"])}
    if part.middle:
        want["MH, M5 hole in the middle of L"] = (length / 2, s["tap_up"])
    panel_holes(rows, faces, s, want, source)
    foot_holes(rows, faces, s, {"hole near the first end": (s["hole_end"], s["hole_at"]), "hole near the last end": (length - s["hole_end"], s["hole_at"])}, source)
    round_faces(rows, faces, 2 + len(want), source)


SHAPES = {"bent": bent_rows, "angle": angle_rows, "long": long_rows}


def evaluate(part, measurement, faces):
    rows = Rows()
    SHAPES[part.design](rows, part, measurement, faces, f"{part.source} 2019 US p.{part.page}")
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}}], out, "panel-bracket")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
