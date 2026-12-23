"""Spec check of an inserted 5 series bracket against MISUMI 2019 US pp.2700 and 2701, read from data/ (never the design's tables).

Frames, each named after the page figure:
  angle  the foot runs along +Y, underside z = 0; the upright along +Z, back y = 0; the width along X about x = 0. The far left end of the
         figure (inside of the corner, foot toward the reader) is +X.
  block  the open end is x = 0, the closed end +X; the wide vertical bore opens in the top, +Z; the depth runs along Y about y = 0.
  strut  the lower cut face is z = 0, the upper one y = 0; the outer tips are at y = L and z = L; the width runs along X about x = 0.
  plate  the back is z = 0, the front +Z; length along X and width along Y, both about 0.
One-sided positions are signed distances from a named face, so swapped letters and a mirrored HBLST5-P fail. Sizes that are scaled from the
figure are GAP rows, never compared; what they belong to is still counted and its side is still checked.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import ANGLE, BLOCK, PLATE, SCALED, STRUT

TOL = 0.005
NEAR = 0.6                        # how far the centroid of a counterbore floor may lie from its axis when another hole cuts into it
SCALED_WHY = "scaled from the drawing, not printed; never checked"


def cylinders(faces, axis, radius=None):
    """One entry per round wall along the axis: (the two other coordinates, radius)."""
    keep = [i for i in range(3) if i != axis]
    return [(tuple(c["origin"][i] for i in keep), c["radius"]) for c in hole_cylinders(faces)
            if abs(c["axis"][axis]) > 0.999999 and (radius is None or abs(c["radius"] - radius) < TOL)]


def centers(faces, axis, radius):
    return sorted(at for at, _ in cylinders(faces, axis, radius))


def close(a, b, tol=TOL):
    return all(abs(p - q) < tol for p, q in zip(a, b))


def flats(faces, axis, near=None):
    """Heights along the axis of the flat faces square to it; `near` keeps those whose centroid lies on that spot."""
    keep = [i for i in range(3) if i != axis]
    out = []
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        if f.get("surface_type") != "plane" or not n or not c or abs(n[axis]) < 0.999999:
            continue
        if near is None or close([c[i] for i in keep], near, NEAR):
            out.append(c[axis])
    return out


def slanted(faces, normal):
    """Offsets of the flat faces whose normal line is `normal`."""
    size = math.sqrt(sum(v * v for v in normal))
    unit = [v / size for v in normal]
    out = []
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        if f.get("surface_type") == "plane" and n and c and abs(abs(sum(a * b for a, b in zip(n, unit))) - 1) < 1e-6:
            out.append(sum(a * b for a, b in zip(c, unit)))
    return sorted(out)


def has(values, want):
    return any(abs(v - want) < TOL for v in values)


def middle(faces, axis, at, radius):
    """Where along the axis the round wall of this radius on the axis line `at` has its centroid."""
    keep = [i for i in range(3) if i != axis]
    found = [f["centroid"][axis] for f in faces if f.get("cylinder") and f.get("centroid") and abs(f["cylinder"]["axis"][axis]) > 0.999999
             and abs(f["cylinder"]["radius"] - radius) < TOL and close([f["cylinder"]["origin"][i] for i in keep], at)]
    return sum(found) / len(found) if found else None


def wide_side(faces, axis, at):
    """+1 when the wider of two round walls on the axis line lies on the + side, -1 for the - side, None without a counterbore."""
    walls = sorted({round(r, 4) for p, r in cylinders(faces, axis) if close(p, at)})
    if len(walls) != 2:
        return None
    narrow, wide = (middle(faces, axis, at, r) for r in walls)
    return None if narrow is None or wide is None else 1 if wide > narrow else -1


def outline(rows, measurement, bounds, src):
    """bounds: (name, axis, end, want) of the six outer faces."""
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    for name, axis, end, want in bounds:
        rows.num(name, want, box.get(end, [None] * 3)[axis], TOL, src)


def angle_rows(rows, part, measurement, faces, src):
    s, scaled = ANGLE[part.shape], SCALED[part.shape]
    half, r = s["width"] / 2, s["hole_d"] / 2
    outline(rows, measurement, (("far left end face, +X", 0, "max", half), ("near right end face, -X", 0, "min", -half),
                                ("foot tip, +Y", 1, "max", s["leg"]), ("back of the upright, -Y", 1, "min", 0),
                                ("upright tip, +Z", 2, "max", s["leg"]), ("underside of the foot, -Z", 2, "min", 0)), src)
    rows.true("foot thickness 3: inner face over the underside", has(flats(faces, 2), s["foot_t"]), src)
    inner = [y for y in flats(faces, 1) if TOL < y < s["foot_at"] - r]
    rows.gap("upright thickness", scaled["upright_t"], inner[0] if len(inner) == 1 else None, src, SCALED_WHY)
    foot, upright = centers(faces, 2, r), centers(faces, 1, r)
    printed = [s[f"upright_{i}"] for i in (1, 2, 3) if s[f"upright_{i}"] not in ("", None)]
    rows.eq("foot holes of dia 5.5", len(printed), len(foot), src)
    rows.eq("upright holes of dia 5.5", len(printed), len(upright), src)
    rows.eq("no other round face", 2 * len(printed), len(hole_cylinders(faces)), src)
    from_far = [half - x for x, _ in reversed(upright)] + [None] * 3
    for i, want in enumerate(printed):
        rows.num(f"upright hole {i + 1} from the far left end (+X)", want, from_far[i], TOL, src)
    rows.num("last upright hole from the near right end (-X)", s["last_to_end"], upright[0][0] + half if upright else None, TOL, src)
    for name, holes, want in (("foot holes from the back of the upright", foot, s["foot_at"]),
                              ("upright holes over the underside", upright, s["upright_at"])):
        rows.true(f"{name}: {want:g}", holes and all(abs(at - want) < TOL for _, at in holes), src, f"found {[round(a, 4) for _, a in holes]}")
    from_far = [half - x for x, _ in reversed(foot)] + [None] * 3
    for i in range(len(printed)):
        name = f"foot hole {i + 1} from the far left end (+X)"
        if f"foot_{i + 1}" in scaled:
            rows.gap(name, scaled[f"foot_{i + 1}"], from_far[i], src, SCALED_WHY)
        else:
            rows.num(name, s[f"foot_{i + 1}"], from_far[i], TOL, src, "drawn in line with the upright hole")
    if "foot_1" in scaled:                               # no number, but the side they are moved to is drawn
        rows.true("each foot hole nearer the far left end (+X) than its upright hole",
                  len(foot) == len(upright) == len(printed) and all(f[0] > u[0] + TOL for f, u in zip(foot, upright)), src, "as drawn")


def block_rows(rows, part, measurement, faces, src):
    s = BLOCK[part.shape]
    length, half, height = s["length"], s["width"] / 2, s["height"]
    outline(rows, measurement, (("open end face", 0, "min", 0), ("closed end face, +X", 0, "max", length), ("side face, -Y", 1, "min", -half),
                                ("side face, +Y", 1, "max", half), ("underside, -Z", 2, "min", 0), ("top face, +Z", 2, "max", height)), src)
    for name, axis, radius in (("horizontal bore dia 9.5", 0, s["bore_d"] / 2), ("horizontal hole dia 5.5", 0, s["hole_d"] / 2),
                               ("vertical bore dia 9.5", 2, s["bore_d"] / 2), ("vertical hole dia 5.5", 2, s["hole_d"] / 2)):
        found = centers(faces, axis, radius)
        rows.eq(f"{name}: count", 1, len(found), src)
        a, b = found[0] if len(found) == 1 else (None, None)
        side, up = (a, b) if axis == 0 else (b, a)
        rows.num(f"{name} from the side face -Y", s["from_side"], None if side is None else side + half, TOL, src)
        if axis == 0:
            rows.num(f"{name} from the top face", s["from_top"], None if up is None else height - up, TOL, src)
        else:
            rows.num(f"{name} from the closed end", s["from_closed_end"], None if up is None else length - up, TOL, src)
            rows.num(f"{name} from the open end", s["from_open_end"], up, TOL, src)
    rows.eq("no other round face", 4, len(hole_cylinders(faces)), src)
    level = height - s["from_top"]
    rows.eq("horizontal dia 9.5 opens in the end face x = 0", -1, wide_side(faces, 0, (0, level)), src)
    rows.eq("vertical dia 9.5 opens in the top face", 1, wide_side(faces, 2, (s["from_open_end"], 0)), src)
    floor = [x for x in flats(faces, 0, (0, level)) if TOL < x < length - TOL]
    rows.num("wall at the closed end", s["wall"], length - floor[0] if len(floor) == 1 else None, TOL, src)
    floor = [z for z in flats(faces, 2, (s["from_open_end"], 0)) if TOL < z < height - TOL]
    rows.gap("wall under the vertical bore", SCALED[part.shape]["lower_wall"], floor[0] if len(floor) == 1 else None, src, SCALED_WHY)


def strut_rows(rows, part, measurement, faces, src):
    s, scaled = STRUT[part.shape], SCALED.get(part.shape, {})
    length, half, depth = part.length, s["width"] / 2, s["depth"]
    outline(rows, measurement, (("side face, -X", 0, "min", -half), ("side face, +X", 0, "max", half), ("upper cut face", 1, "min", 0),
                                ("outer tip of the lower end: L", 1, "max", length), ("lower cut face", 2, "min", 0),
                                ("outer tip of the upper end: L", 2, "max", length)), src)
    long = slanted(faces, (0, 1, 1))
    rows.eq("faces at 45 degrees", 2, len(long), src)
    inner, outer = long if len(long) == 2 else (None, None)
    rows.num("long face through both outer tips", length / math.sqrt(2), outer, TOL, src, "the long edge is sqrt(2) L")
    rows.num("depth of the bar", depth, None if outer is None else outer - inner, TOL, src, "from the extrusion number")
    corner = None if inner is None else inner * math.sqrt(2)          # inner corner of each cut face, from the other cut face
    count = 2 if "pitch" in scaled else 1
    ends = {}
    for name, axis in (("lower", 2), ("upper", 1)):
        holes = [centers(faces, axis, s[k] / 2) for k in ("hole_d", "cb_d")]
        ends[name] = holes
        rows.eq(f"{name} end: holes of dia 5.5", count, len(holes[0]), src)
        rows.true(f"{name} end: a dia 9.5 counterbore on each hole",
                  len(holes[0]) == len(holes[1]) and all(close(a, b) for a, b in zip(*holes)), src)
        rows.true(f"{name} end: the counterbores open away from the cut face",
                  holes[0] and all(wide_side(faces, axis, at) == 1 for at in holes[0]), src)
        rows.true(f"{name} end: counterbore floor 3 from the cut face",
                  holes[0] and all(has(flats(faces, axis, at), s["floor"]) for at in holes[0]), src)
        xs = [x for x, _ in holes[0]]
        if count == 1:
            rows.num(f"{name} end: hole on the center line", 0, xs[0] if len(xs) == 1 else None, TOL, src, "as drawn")
        else:
            rows.true(f"{name} end: one hole on each side of the center line", len(xs) == 2 and xs[0] < -TOL and xs[1] > TOL, src)
            rows.gap(f"{name} end: distance between the holes", scaled["pitch"], xs[1] - xs[0] if len(xs) == 2 else None, src, SCALED_WHY)
    along = [at for _, at in ends["lower"][0]]
    if s["from_inner"] not in ("", None):
        got = [None if corner is None else at - corner for at in along]
        name, want = "lower end: hole from the inner corner", s["from_inner"]
    else:
        got, name, want = [length - at for at in along], "lower end: hole from the outer tip", s["from_tip"]
    for i in range(count):
        rows.num(name + (f" ({i + 1})" if count > 1 else ""), want, got[i] if i < len(got) else None, TOL, src)
    mirrored = all(len(a) == len(b) and all(close(p, q) for p, q in zip(a, b)) for a, b in zip(ends["lower"], ends["upper"]))
    rows.true("upper end: holes mirror those of the lower end", along and mirrored, src, "as drawn; the detail is printed for the lower end")
    rows.eq("no other round face", 4 * count, len(hole_cylinders(faces)), src)
    rows.rows.append((GAP, "slots and core holes of the extrusion", "not printed", "-", "", src, "left out; never checked"))


def plate_rows(rows, part, measurement, faces, src):
    s = PLATE[part.key]
    half_l, half_w, thick = s["length"] / 2, s["width"] / 2, s["thick"]
    outline(rows, measurement, (("end face, -X", 0, "min", -half_l), ("end face, +X", 0, "max", half_l), ("side face, -Y", 1, "min", -half_w),
                                ("side face, +Y", 1, "max", half_w), ("back, -Z", 2, "min", 0), ("front, +Z", 2, "max", thick)), src)
    offset = (half_l + half_w - s["corner_c"]) / math.sqrt(2)
    for name, normal in (("+X+Y and -X-Y", (1, 1, 0)), ("+X-Y and -X+Y", (1, -1, 0))):
        found = slanted(faces, normal)
        rows.true(f"C1 on the corner edges {name}", len(found) == 2 and close(found, (-offset, offset)), src)
    level = thick - s["cb_depth"]
    y = half_w - s["row_from_side"]
    for side, x in (("-X", half_l - s["inner_from_end"]), ("+X", half_l - s["inner_from_end"])):
        for row in (-y, y):
            at = (-x if side == "-X" else x, row)
            name = f"Z1 at ({at[0]:g}, {at[1]:g}), {s['inner_from_end']:g} from the {side} end"
            radii = sorted(r for p, r in cylinders(faces, 2) if close(p, at))
            rows.true(f"{name}: dia 5.5 with dia 9.5", len(radii) == 2 and close(radii, (s["hole_d"] / 2, s["cb_d"] / 2)), src)
            rows.eq(f"{name}: counterbore in the front", 1, wide_side(faces, 2, at), src)
            rows.true(f"{name}: counterbore 5.5 deep", has(flats(faces, 2, at), level), src)
    x = half_l - s["outer_from_end"]
    found = []
    for at in ((-x, -y), (-x, y), (x, -y), (x, y)):
        name = f"Z2 at ({at[0]:g}, {at[1]:g}), {s['outer_from_end']:g} from the end"
        rows.eq(f"{name}: counterbore in the back", -1, wide_side(faces, 2, at), src)
        found.append((sorted(r for p, r in cylinders(faces, 2) if close(p, at)), [z for z in flats(faces, 2, at) if TOL < z < thick - TOL]))
    radii, floors = found[0]
    whole = len(radii) == 2 and len(floors) == 1
    why = "printed at Z1 only; both have the same screw, M5, and are drawn alike; never checked"
    rows.gap("Z2 hole diameter", s["hole_d"], 2 * radii[0] if whole else None, src, why)
    rows.gap("Z2 counterbore diameter", s["cb_d"], 2 * radii[1] if whole else None, src, why)
    rows.gap("Z2 counterbore depth", SCALED[part.key]["back_depth"], floors[0] if whole else None, src, SCALED_WHY)
    center = [r for p, r in cylinders(faces, 2) if close(p, (s["dc_from_end"] - half_l, s["dc_from_side"] - half_w))]
    if part.center_d:
        rows.num("DC center hole, diameter", part.center_d, 2 * center[0] if len(center) == 1 else None, TOL, src)
    rows.eq("no other round face", 16 + (1 if part.center_d else 0), len(hole_cylinders(faces)), src)


ROWS = {"angle": angle_rows, "block": block_rows, "strut": strut_rows, "plate": plate_rows}


def evaluate(part, measurement, faces):
    rows = Rows()
    ROWS[part.kind](rows, part, measurement, faces, f"{part.source} 2019 US p.{part.page}")
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}}], out, "bracket-5")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
