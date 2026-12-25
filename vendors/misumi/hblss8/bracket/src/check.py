"""Spec check of an inserted thin, block or plate bracket against MISUMI 2019 US, read from data/ (never the design's tables).

Frames:
  thin   the foot runs along +Y, underside z = 0; the upright along +Z, back y = 0; the width along X about x = 0.
  block  the open end is x = 0, the closed end +X; the wide vertical bore opens in the top, +Z; the width runs along Y about y = 0.
  plate  the back is z = 0, the front +Z; length along X and width along Y, both about 0.
Positions are distances from a named face, and every counterbore is compared with the side it opens to, so swapped letters, a turned block and a
plate lying on its front fail. No bracket differs from its own mirror image. Sizes scaled from the drawing are GAP rows, never a pass.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 0.005
SCALED_WHY = "scaled from the drawing, not printed; never checked"


def cylinders(faces, axis, radius=None):
    """One entry per round wall along the axis: (the two other coordinates, radius)."""
    keep = [i for i in range(3) if i != axis]
    return [(tuple(c["origin"][i] for i in keep), c["radius"]) for c in hole_cylinders(faces)
            if abs(c["axis"][axis]) > 0.999999 and (radius is None or abs(c["radius"] - radius) < TOL)]


def centers(faces, axis, radius):
    return sorted(at for at, _ in cylinders(faces, axis, radius))


def close(a, b, tol=TOL):
    return len(a) == len(b) and all(abs(p - q) < tol for p, q in zip(a, b))


def flats(faces, axis, near=None, reach=0.6):
    """Heights along the axis of the flat faces square to it; `near` keeps those whose centroid lies within `reach` of that spot."""
    keep = [i for i in range(3) if i != axis]
    out = []
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        if f.get("surface_type") != "plane" or not n or not c or abs(n[axis]) / math.hypot(*n) < 0.999999:
            continue
        if near is None or math.dist([c[i] for i in keep], near) < reach:
            out.append(c[axis])
    return out


def slanted(faces, normal):
    """Offsets of the flat faces whose normal line is `normal`."""
    unit = [v / math.hypot(*normal) for v in normal]
    out = []
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        if f.get("surface_type") == "plane" and n and c and abs(abs(sum(a * b for a, b in zip(n, unit))) / math.hypot(*n) - 1) < 1e-6:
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
        rows.num(name, want, (box.get(end) or [None] * 3)[axis], TOL, src)


def thin_rows(rows, part, measurement, faces, src):
    s = part.size
    half, r = s["width"] / 2, s["hole_d"] / 2
    outline(rows, measurement, (("one end face, -X", 0, "min", -half), ("other end face, +X", 0, "max", half), ("back of the upright, -Y", 1, "min", 0),
                                ("foot tip, +Y", 1, "max", s["foot"]), ("underside of the foot, -Z", 2, "min", 0), ("upright tip, +Z", 2, "max", s["upright"])), src)
    rows.true(f"foot thickness {s['foot_t']:g}: inner face over the underside", has(flats(faces, 2), s["foot_t"]), src)
    inner = [y for y in flats(faces, 1) if TOL < y < s["foot"] - TOL]
    found = inner[0] if len(inner) == 1 else None
    if s["upright_t"]:
        rows.num("upright thickness", s["upright_t"], found, TOL, src)
    else:
        rows.true("upright thickness: one inner face", found is not None, src)
        rows.gap("upright thickness", part.scaled["upright_t"], found, src, SCALED_WHY)
    foot, upright = centers(faces, 2, r), centers(faces, 1, r)
    want = [s["end_at"]] + ([s["end_at"] + s["pitch"]] if s["pitch"] else [])
    foot_at = s["foot_at"] if s["foot_at"] else s["foot"] - s["tip_at"]
    for leg, holes, height, low in (("foot", foot, foot_at, "from the back of the upright"), ("upright", upright, s["upright_at"], "over the underside")):
        rows.eq(f"{leg} holes of dia {s['hole_d']:g}: count", len(want), len(holes), src)
        for i, place in enumerate(want):
            at = holes[i] if i < len(holes) else (None, None)
            rows.num(f"{leg} hole {i + 1} from the end face", place, None if at[0] is None else at[0] + half, TOL, src)
            rows.num(f"{leg} hole {i + 1} {low}", height, at[1], TOL, src)
    for leg, axis, holes, high in (("foot", 2, foot, s["foot_t"]), ("upright", 1, upright, found or 0)):
        floors = [z for at in holes for z in flats(faces, axis, at) if TOL < z < high - TOL]
        rows.eq(f"{leg} holes go through: floors found", 0, len(floors), src)
    rows.eq("no other round face", 2 * len(want), len(hole_cylinders(faces)), src)


def block_rows(rows, part, measurement, faces, src):
    s = part.size
    length, half, height, open_end = s["length"], s["width"] / 2, s["height"], s["length"] - s["from_closed_end"]
    outline(rows, measurement, (("open end face", 0, "min", 0), ("closed end face, +X", 0, "max", length), ("side face, -Y", 1, "min", -half),
                                ("side face, +Y", 1, "max", half), ("underside, -Z", 2, "min", 0), ("top face, +Z", 2, "max", height)), src)
    for name, axis, d in (("horizontal bore", 0, s["bore_d"]), ("horizontal hole", 0, s["hole_d"]), ("vertical bore", 2, s["bore_d"]), ("vertical hole", 2, s["hole_d"])):
        name, found = f"{name} dia {d:g}", centers(faces, axis, d / 2)
        rows.eq(f"{name}: count", 1, len(found), src)
        a, b = found[0] if len(found) == 1 else (None, None)
        side, other = (a, b) if axis == 0 else (b, a)
        rows.num(f"{name} from the side face -Y", s["from_side"], None if side is None else side + half, TOL, src)
        if axis == 0:
            rows.num(f"{name} from the underside", s["from_bottom"], other, TOL, src)
        else:
            rows.num(f"{name} from the closed end", s["from_closed_end"], None if other is None else length - other, TOL, src)
    rows.eq("no other round face", 4, len(hole_cylinders(faces)), src)
    rows.eq("horizontal bore opens in the end face x = 0", -1, wide_side(faces, 0, (0, s["from_bottom"])), src)
    rows.eq("vertical bore opens in the top face", 1, wide_side(faces, 2, (open_end, 0)), src)
    floor = [x for x in flats(faces, 0, (0, s["from_bottom"])) if TOL < x < length - TOL]
    rows.num("wall at the closed end", s["wall"], length - floor[0] if len(floor) == 1 else None, TOL, src)
    floor = [z for z in flats(faces, 2, (open_end, 0)) if TOL < z < height - TOL]
    rows.num("wall under the vertical bore", s["lower_wall"], floor[0] if len(floor) == 1 else None, TOL, src)


def bored(faces, at, thick, reach):
    """(hole diameter, counterbore diameter, heights of the floors between the faces of the plate) of one counterbored hole; None where it is not one."""
    radii = sorted(r for p, r in cylinders(faces, 2) if close(p, at))
    floors = sorted({round(z, 4) for z in flats(faces, 2, at, reach) if TOL < z < thick - TOL})
    return (2 * radii[0], 2 * radii[1], floors[0]) if len(radii) == 2 and len(floors) == 1 else (None, None, None)


def plate_rows(rows, part, measurement, faces, src):
    s, scaled = part.size, part.scaled
    half_l, half_w, thick = s["length"] / 2, s["width"] / 2, s["thick"]
    outline(rows, measurement, (("end face, -X", 0, "min", -half_l), ("end face, +X", 0, "max", half_l), ("side face, -Y", 1, "min", -half_w),
                                ("side face, +Y", 1, "max", half_w), ("back, -Z", 2, "min", 0), ("front, +Z", 2, "max", thick)), src)
    offset = (half_l + half_w - s["corner_c"]) / math.sqrt(2)
    for name, normal in (("+X+Y and -X-Y", (1, 1, 0)), ("+X-Y and -X+Y", (1, -1, 0))):
        found = slanted(faces, normal)
        rows.true(f"C{s['corner_c']:g} on the corner edges {name}", close(found, (-offset, offset)), src)
    y, reach = half_w - s["row_from_side"], s["cb_d"] / 2            # DC may cut into a counterbore and move the centroid of its floor
    for group, from_end, side, name in (("Z1", s["inner_from_end"], 1, "front"), ("Z2", s["outer_from_end"], -1, "back")):
        x = half_l - from_end
        for at in ((-x, -y), (-x, y), (x, -y), (x, y)):
            spot = f"{group} at ({at[0]:g}, {at[1]:g}), {from_end:g} from the end"
            hole, bore, floor = bored(faces, at, thick, reach)
            rows.true(f"{spot}: a counterbored hole", hole is not None, src)
            rows.eq(f"{spot}: counterbore in the {name}", side, wide_side(faces, 2, at), src)
            depth = None if floor is None else thick - floor if side == 1 else floor
            for what, key, got in (("hole diameter", "hole_d", hole), ("counterbore diameter", "cb_d", bore), ("counterbore depth", "cb_depth", depth)):
                key = key if side == 1 else {"hole_d": "back_hole_d", "cb_d": "back_cb_d", "cb_depth": "back_depth"}[key]
                if s[key]:
                    rows.num(f"{spot}: {what}", s[key], got, TOL, src)
                else:
                    rows.gap(f"{spot}: {what}", scaled[key], got, src, SCALED_WHY)
    center = [r for p, r in cylinders(faces, 2) if close(p, (0, 0))]
    if part.center_d:
        rows.num("DC center hole, diameter", part.center_d, 2 * center[0] if len(center) == 1 else None, TOL, src)
    rows.eq("no other round face", 16 + (1 if part.center_d else 0), len(hole_cylinders(faces)), src)


ROWS = {"thin": thin_rows, "block": block_rows, "plate": plate_rows}


def evaluate(part, measurement, faces):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    ROWS[part.design](rows, part, measurement, faces, src)
    rows.rows.append((GAP, "mass", f"{part.mass_g:g} g", "-", "", src, "the page gives no density; never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}}], out, "bracket-8")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
