"""Spec check of an inserted HFS6 sheet metal plate or bracket against MISUMI 2019 US pp.2754 and 2755, read from data/ (never the design's
tables).

Flat plates lie as printed: x to the right, y up, the back at z = 0, the front at z = T. L plate: heel at the origin. Gusset: square corner at
the top left, (0, leg). T plate, cross and strip: x = 0 in the middle. Angles: the foot runs along +Y on z = 0 and has the round holes, the upright
runs along +Z on y = 0 and has the slots, the width lies about x = 0. Brace: foot tab at y = 0, top tab ending at z = total, its outside face at
y = total. Every outline edge of a flat plate is compared as a flat face with its side, place and direction, so swapped letters and a mirror
image fail. A size that is only drawn (bend radii, a feature drawn in the middle without a number) is a GAP row and never a pass.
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
    size = math.hypot(*normal)
    return abs(abs(dot(n, normal)) / size - 1) < 1e-6


def has_face(faces, normal, center):
    """A flat face square to `normal` whose centroid is `center`."""
    return any(along(n, normal) and math.dist(c, center) < TOL for n, c in flats(faces))


def has_plane(faces, normal, point, where=lambda c: True):
    """A flat face in the plane through `point` square to `normal`; for faces whose centroid the holes move."""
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


def not_checked(rows, name, source, why):
    rows.rows.append((GAP, name, "not printed", "-", "", source, why))


def through(rows, faces, axis, spots, low, high, source):
    """No flat floor between the two faces of the plate, at `low` and `high` along `axis`, on the axis of a hole."""
    keep = [i for i in range(3) if i != axis]
    normal = [int(i == axis) for i in range(3)]
    floors = [c for n, c in flats(faces) if along(n, normal) and low + TOL < c[axis] < high - TOL
              and any(math.dist([c[i] for i in keep], spot) < 1 for spot in spots)]
    rows.eq(f"openings along {'XYZ'[axis]} go through the plate: floors found", 0, len(floors), source)


def body_box(rows, measurement, source):
    bodies = measurement.get("bodies", [])
    rows.eq("one closed bracket body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, source)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    return box.get("min") or [None] * 3, box.get("max") or [None] * 3


def bounds(rows, box, wants, source):
    """wants: {name: (axis, end, value)}; end 0 is the low side, 1 the high side."""
    for name, (axis, end, value) in wants.items():
        rows.num(name, value, box[end][axis], TOL, source)


def outline(rows, faces, corners, names, t, source):
    """Every straight edge of a flat plate, corner by corner in the printed order; names[i] is the edge from corner i to the next."""
    for name, a, b in zip(names, corners, corners[1:] + corners[:1]):
        size = math.dist(a, b)
        normal, middle = ((b[1] - a[1]) / size, (a[0] - b[0]) / size, 0), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, t / 2)
        rows.true(name, has_face(faces, normal, middle), source, f"side face at ({middle[0]:g}, {middle[1]:g})")
    sides = [c for n, c in flats(faces) if abs(n[2]) < 1e-6]
    rows.eq("outline edges: count", len(corners), len(sides), source)


def plate(rows, box, t, source):
    bounds(rows, box, {"back at z": (2, 0, 0), "T plate thickness, front at z": (2, 1, t)}, source)


def middle_of(faces, low, high, axis=0):
    """The middle between the two side faces a printed width apart, or None: where a feature drawn without a position really is."""
    normal = [int(i == axis) for i in range(3)]
    spots = sorted({round(c[axis], 4) + 0.0 for n, c in flats(faces) if along(n, normal) and low < c[axis] < high})
    return (spots[0] + spots[-1]) / 2 if len(spots) == 2 else None


def strip_rows(rows, s, box, faces, source):
    t, l, w, r = s["plate_t"], s["length"] / 2, s["width"] / 2, s["corner_r"]
    plate(rows, box, t, source)
    bounds(rows, box, {"left end": (0, 0, -l), "right end": (0, 1, l), "lower long edge": (1, 0, -w), "upper long edge": (1, 1, w)}, source)
    places(rows, "4-R2 outline corners", {f"corner round {a} {b}": (x * (l - r), y * (w - r)) for a, x in (("left", -1), ("right", 1))
                                          for b, y in (("lower", -1), ("upper", 1))}, round_places(faces, 2, r), source)
    found = round_places(faces, 2, s["hole_d"] / 2)
    n = s["holes"]
    rows.eq("holes: count", n, len(found), source)
    for i in range(n):
        want = (i - (n - 1) / 2) * s["pitch"]
        rows.num(f"hole {i + 1} from the center line", want, found[i][0] if len(found) == n else None, TOL, source)
    rows.eq("holes in one row", 1, len({p[1] for p in found}), source)
    not_checked(rows, "hole row from the long edges", source, "drawn in the middle without a number")
    through(rows, faces, 2, found, 0, t, source)


def corner_rows(rows, s, box, faces, source):
    t, l, b, c = s["plate_t"], s["leg"], s["band"], s["chamfer"]
    plate(rows, box, t, source)
    bounds(rows, box, {"heel, left": (0, 0, 0), "foot end": (0, 1, l), "heel, below": (1, 0, 0), "upright end": (1, 1, l)}, source)
    outline(rows, faces, [(c, 0), (l - c, 0), (l, c), (l, b - c), (l - c, b), (b, b), (b, l - c), (b - c, l), (c, l), (0, l - c), (0, c)],
            ["foot underside", "C5 foot end, lower", "foot end edge", "C5 foot end, upper", "foot top edge (foot width)", "upright inner edge (upright width)",
             "C5 upright end, inner", "upright end edge", "C5 upright end, outer", "upright back edge", "C5 heel"], t, source)
    across = [s["side"]] + ([s["side"] + s["cross"]] if s["cross"] else [])
    want = {}
    for i, a in enumerate(across, 1):
        for name, at in (("end", l - s["end"]), ("next", l - s["end"] - s["pitch"])):
            want[f"upright {name} hole, column {i}"] = (a, at)
            want[f"foot {name} hole, row {i}"] = (at, a)
    found = round_places(faces, 2, s["hole_d"] / 2)
    places(rows, "holes", want, found, source)
    through(rows, faces, 2, found, 0, t, source)


def gusset_rows(rows, s, box, faces, source):
    t, l, e, c = s["plate_t"], s["leg"], s["end_w"], s["chamfer"]
    plate(rows, box, t, source)
    bounds(rows, box, {"left edge": (0, 0, 0), "right end": (0, 1, l), "bottom end": (1, 0, 0), "top edge": (1, 1, l)}, source)
    outline(rows, faces, [(c, 0), (e, 0), (l, l - e), (l, l - c), (l - c, l), (c, l), (0, l - c), (0, c)],
            ["bottom end edge", "slanted edge at 45 degrees", "right end edge", "C2 top right", "top edge", "C2 square corner, top left",
             "left edge", "C2 bottom left"], t, source)
    near, far = s["side"] + s["step"], s["side"] + s["step"] + s["span"]
    found = round_places(faces, 2, s["hole_d"] / 2)
    places(rows, "holes", {"top row, near hole": (near, l - s["side"]), "top row, far hole": (far, l - s["side"]),
                           "left column, near hole": (s["side"], l - near), "left column, far hole": (s["side"], l - far)}, found, source)
    through(rows, faces, 2, found, 0, t, source)


def tee_rows(rows, s, box, faces, source):
    t, b, w, h, half, c = s["plate_t"], s["bar_l"] / 2, s["bar_w"], s["total"], s["stem_w"] / 2, s["chamfer"]
    plate(rows, box, t, source)
    bounds(rows, box, {"left bar end": (0, 0, -b), "right bar end": (0, 1, b), "stem end": (1, 0, 0), "top edge": (1, 1, h)}, source)
    if s["half"]:
        m = b - s["half"]                      # 50 from the right end of the bar to the stem axis
    else:
        m = middle_of(faces, -b + TOL, b - TOL)
        rows.true("two side edges of the stem", m is not None, source)
        m = m or 0
        not_checked(rows, "stem along the bar", source, "drawn in the middle without a number")
    u = h - w
    outline(rows, faces, [(m - half + c, 0), (m + half - c, 0), (m + half, c), (m + half, u), (b - c, u), (b, u + c), (b, h - c), (b - c, h), (-b + c, h),
                          (-b, h - c), (-b, u + c), (-b + c, u), (m - half, u), (m - half, c)],
            ["stem end edge", "C5 stem end, right", "stem right edge", "bar lower edge, right", "C5 bar right, lower", "bar right end edge", "C5 bar right, upper",
             "bar top edge", "C5 bar left, upper", "bar left end edge", "C5 bar left, lower", "bar lower edge, left", "stem left edge", "C5 stem end, left"],
            t, source)
    want = {}
    for i, y in enumerate([h - s["bar_side"]] + ([h - s["bar_side"] - s["bar_pitch"]] if s["bar_pitch"] else []), 1):
        want[f"bar left hole, row {i}"], want[f"bar right hole, row {i}"] = (-b + s["bar_end"], y), (b - s["bar_end"], y)
    columns = [m - half + s["stem_side"], m - half + s["stem_side"] + s["stem_cross"]] if s["stem_side"] else [m]
    for i, x in enumerate(columns, 1):
        for name, y in (("end", s["stem_end"]), ("next", s["stem_end"] + s["stem_pitch"])):
            want[f"stem {name} hole, column {i}"] = (x, y)
    found = round_places(faces, 2, s["hole_d"] / 2)
    places(rows, "holes", want, found, source)
    through(rows, faces, 2, found, 0, t, source)


def slots(rows, leg, starts, columns, s, faces, axis, source):
    """Slots of one leg: both arc centers and both straight walls of each. `axis` is the leg's thickness direction."""
    r, end = s["slot_w"] / 2, 3 - axis
    want = {}
    for side, x in columns.items():
        for name, (a, b) in starts.items():
            want[f"{leg} {name} {side}, arc near the bend"], want[f"{leg} {name} {side}, arc far from the bend"] = (x, a), (x, b)
            for wall, wx in (("left", x - r), ("right", x + r)):
                center = [wx, 0, 0]
                center[axis], center[end] = s["plate_t"] / 2, (a + b) / 2
                rows.true(f"{leg} {name} {side}, {wall} wall", has_face(faces, (1, 0, 0), center), source, "slot width and direction")
    places(rows, f"{leg} slot arcs", want, round_places(faces, axis, r), source)


def middle(found):
    """The middle in x of a row of features of which the page prints only the pitch."""
    xs = sorted({p[0] for p in found})
    return (xs[0] + xs[-1]) / 2 if xs else 0


def foot_hole_rows(rows, s, faces, source):
    """The round holes of HPTBS6 (placed from the side edge) and HPTBD6 (only their pitch is printed)."""
    found, name = round_places(faces, 2, s["hole_d"] / 2), "foot hole{} (x, distance from the upright's outside face)"
    if s["hole_side"]:
        want = {name.format(""): (s["hole_side"] - s["width"] / 2, s["hole_at"])}
    else:
        m = middle(found)
        want = {name.format(" left"): (m - s["hole_pitch"] / 2, s["hole_at"]), name.format(" right"): (m + s["hole_pitch"] / 2, s["hole_at"])}
        not_checked(rows, "foot holes across the width", source, "drawn in the middle without a number")
    places(rows, "round holes of the foot", want, found, source)
    through(rows, faces, 2, found, 0, s["plate_t"], source)


def chain(s, letter):
    """The slots of one leg in line, counted from the outside face of the other leg: {name: (first arc center, second arc center)}."""
    start, long = s[f"{letter}_start"], s[f"{letter}_long"]
    if not s[f"{letter}_gap"]:
        return {"slot": (start, start + long)}
    second = start + long + s[f"{letter}_gap"]
    return {"near slot": (start, start + long), "far slot": (second, second + s[f"{letter}_second"])}


def angle_rows(rows, s, box, faces, source):
    t, w, r = s["plate_t"], s["width"] / 2, s["corner_r"]
    foot, up = s["foot"], s["upright"]
    bounds(rows, box, {"left side": (0, 0, -w), "right side": (0, 1, w), "upright outside face": (1, 0, 0), "foot end": (1, 1, foot),
                       "foot underside": (2, 0, 0), "upright end": (2, 1, up)}, source)
    rows.true("T of the foot: top face at z", has_plane(faces, (0, 0, 1), (0, 0, t), lambda c: c[1] > t), source)
    rows.true("T of the upright: inside face at y", has_plane(faces, (0, 1, 0), (0, t, 0), lambda c: c[2] > t), source)
    for leg, axis, end in (("foot", 2, foot), ("upright", 1, up)):
        places(rows, f"R2 corners of the {leg}", {f"{leg} corner round {n}": (x * (w - r), end - r) for n, x in (("left", -1), ("right", 1))},
               round_places(faces, axis, r), source)
    found = round_places(faces, 1, s["slot_w"] / 2)
    through(rows, faces, 1, found, 0, t, source)
    m, reach = middle(found), (s["slot_pitch"] or 0) / 2
    columns = {"left": m - reach, "right": m + reach} if reach else {"single": m}
    slots(rows, "upright", chain(s, "up"), columns, s, faces, 1, source)
    not_checked(rows, "upright slots across the width", source, "drawn in the middle without a number")
    if s["foot_start"]:                        # HPTBDW6: slots in the foot too, on both sides of a drawn center line
        slots(rows, "foot", chain(s, "foot"), {"left": -reach, "right": reach}, s, faces, 2, source)
        through(rows, faces, 2, round_places(faces, 2, s["slot_w"] / 2), 0, t, source)
    else:
        foot_hole_rows(rows, s, faces, source)
    bends = sorted(round(h["radius"], 3) for h in hole_cylinders(faces) if abs(h["axis"][0]) > .999999)
    why = "drawn sharp and modeled sharp" if s["bend"] == "sharp" else "scaled from the side view; never checked"
    rows.rows.append((GAP, "bend radii, inside and outside", "not printed", str(bends), "", source, why))


def cross_rows(rows, s, box, faces, source):
    t, b, h, c = s["plate_t"], s["across"] / 2, s["total"], s["chamfer"]
    a, half = s["arm_w"] / 2, s["bar_w"] / 2
    plate(rows, box, t, source)
    bounds(rows, box, {"left end of the bar": (0, 0, -b), "right end of the bar": (0, 1, b), "bottom end of the arm": (1, 0, 0),
                       "top end of the arm": (1, 1, h)}, source)
    mx = middle_of(faces, -b + TOL, b - TOL)                 # where the upright arm really is
    my = middle_of(faces, TOL, h - TOL, axis=1)              # where the bar across really is
    rows.true("two side edges of the upright arm", mx is not None, source)
    rows.true("two long edges of the bar across", my is not None, source)
    mx, my = mx or 0, my if my is not None else h / 2
    not_checked(rows, "upright arm along the bar across", source, "drawn in the middle without a number")
    not_checked(rows, "bar across along the upright arm", source, "drawn in the middle without a number")
    outline(rows, faces, [(mx - a + c, 0), (mx + a - c, 0), (mx + a, c), (mx + a, my - half), (b - c, my - half), (b, my - half + c), (b, my + half - c),
                          (b - c, my + half), (mx + a, my + half), (mx + a, h - c), (mx + a - c, h), (mx - a + c, h), (mx - a, h - c), (mx - a, my + half),
                          (-b + c, my + half), (-b, my + half - c), (-b, my - half + c), (-b + c, my - half), (mx - a, my - half), (mx - a, c)],
            ["bottom end edge", "C5 bottom end, right", "arm right edge, lower", "bar lower edge, right", "C5 bar right, lower", "bar right end edge",
             "C5 bar right, upper", "bar upper edge, right", "arm right edge, upper", "C5 top end, right", "top end edge", "C5 top end, left",
             "arm left edge, upper", "bar upper edge, left", "C5 bar left, upper", "bar left end edge", "C5 bar left, lower", "bar lower edge, left",
             "arm left edge, lower", "C5 bottom end, left"], t, source)
    first, second = s["first"], s["first"] + s["pitch"]
    found = round_places(faces, 2, s["hole_d"] / 2)
    places(rows, "holes", {"bar left hole": (-b + s["end"], my), "bar right hole": (b - s["end"], my), "bottom end hole": (mx, first),
                           "bottom next hole": (mx, second), "top end hole": (mx, h - first), "top next hole": (mx, h - second)}, found, source)
    not_checked(rows, "bar holes across the bar", source, "drawn in the middle without a number")
    not_checked(rows, "arm holes across the upright arm", source, "drawn in the middle without a number")
    through(rows, faces, 2, found, 0, t, source)


def brace_rows(rows, s, box, faces, source):
    t, w, c, l, tab = s["plate_t"], s["width"] / 2, s["chamfer"], s["total"], s["total"] - s["rise"]
    bounds(rows, box, {"left side": (0, 0, -w), "right side": (0, 1, w), "foot tab end": (1, 0, 0), "top tab outside face": (1, 1, l),
                       "foot tab underside": (2, 0, 0), "top tab end": (2, 1, l)}, source)
    k = t * math.tan(math.pi / 8)
    rows.true("T of the foot tab: top face at z", has_plane(faces, (0, 0, 1), (0, 0, t), lambda p: p[1] < tab), source)
    rows.true("T of the top tab: inside face at y", has_plane(faces, (0, 1, 0), (0, l - t, 0), lambda p: p[2] > s["rise"]), source)
    rows.true("slope, lower face between the two printed bend points", has_face(faces, (0, 1, -1), (0, (tab + l) / 2, s["rise"] / 2)), source,
              "150 from the right face and 150 from the underside, at 45 degrees")
    rows.true("slope, upper face one T above", has_face(faces, (0, 1, -1), (0, (tab + l - t) / 2 - k / 2, (s["rise"] + t + k) / 2)), source)
    rows.true("foot tab end edge between its chamfers", has_face(faces, (0, 1, 0), (0, 0, t / 2)), source)
    rows.true("top tab end edge between its chamfers", has_face(faces, (0, 0, 1), (0, l - t / 2, l)), source)
    for side, x in (("left", -1), ("right", 1)):
        rows.true(f"C3 foot tab, {side}", has_face(faces, (x, -1, 0), (x * (w - c / 2), c / 2, t / 2)), source)
        rows.true(f"C3 top tab, {side}", has_face(faces, (x, 0, 1), (x * (w - c / 2), l - t / 2, l - c / 2)), source)
    x, first, second = s["hole_side"] - w, s["first_at"], s["first_at"] + s["pitch"]
    foot, top = round_places(faces, 2, s["hole_d"] / 2), round_places(faces, 1, s["hole_d"] / 2)
    m = middle(foot)                        # 14 is drawn in the view of the top tab only; no view shows the foot tab across its width
    places(rows, "foot tab holes", {"foot tab hole near the bend": (m, tab - first), "foot tab hole far from the bend": (m, tab - second)}, foot, source)
    not_checked(rows, "foot tab holes across the width", source, "no view shows them across the width; modeled in the middle, as the top tab's")
    places(rows, "top tab holes", {"top tab hole near the bend": (x, s["rise"] + first), "top tab hole far from the bend": (x, s["rise"] + second)}, top, source)
    through(rows, faces, 2, foot, 0, t, source)
    through(rows, faces, 1, top, l - t, l, source)
    not_checked(rows, "bend radii", source, "drawn sharp and modeled sharp")


SHAPES = {"strip": strip_rows, "corner": corner_rows, "gusset": gusset_rows, "tee": tee_rows, "cross": cross_rows, "angle": angle_rows,
          "brace": brace_rows}


def evaluate(part, measurement, faces):
    rows = Rows()
    source = f"{part.source} 2019 US p.{part.page}"
    box = body_box(rows, measurement, source)
    SHAPES[part.design](rows, part.size, box, faces, source)
    rows.rows.append((GAP, "mass", f"{part.mass_g:g} g", "-", "", source,
                      "one printed mass for steel and stainless steel, and no density on the page; never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}}], out, "sheet-bracket")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
