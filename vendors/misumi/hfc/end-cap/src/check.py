"""Spec check of an inserted end cap against MISUMI 2019 US p.2721, read from data/ on its own (never the design's tables or outline).

Orientation: the outer face is z = 0, the pins point to +z, and the view is from the pin side as the page draws it: x to the right,
y up. Flat and angled caps have the middle of their lower width at x = 0 and their lower edge at y = 0; the L-shaped cap is centered.
Checked: one closed body, the plate thickness, every side face of the outline and every corner round with its place, so a swapped or
mirrored outline fails, and the printed pin lengths above the plate. The height (23.29) or (23.73) of an angled cap is a reference
dimension: where the arms meet is worked out from it, so on an angled cap the places of the slanted arm's three faces and two rounds
are GAP rows; its 20 width, its angle and its radii are checked. The 5.3 of HFC5-2020 reads two ways: GAP. Pin diameters, places and
number are appearance.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .005


def outline(size):
    """[(x, y, radius or 0, corner name)] counterclockwise, worked out from the printed widths, heights, angle and radii."""
    w, h, r, big = size["width"], size["height"], size["corner_r"], size["big_r"]
    if size["shape"] == "l":
        a, leg = w / 2, 0
        return [(-a, -a, r, "lower left"), (a, -a, r, "lower right"), (a, leg, r, "right leg top"), (leg, leg, r, "inner"),
                (leg, a, r, "upper leg right"), (-a, a, r, "top left")]
    a = w / 2
    if size["shape"] == "angle":
        angle, mid = math.radians(size["angle"]), size["mitre_mid"]
        left, right = mid + a * math.tan(angle / 2), mid - a * math.tan(angle / 2)
        apex = (-a + left * math.sin(angle), left + left * math.cos(angle))
        far = (apex[0] + w * math.cos(angle), apex[1] - w * math.sin(angle))
        return [(-a, 0, r, "lower left"), (a, 0, r, "lower right"), (a, right, 0, ""), (*far, r, "top right"), (*apex, r, "top left"),
                (-a, left, 0, "")]
    return [(-a, 0, r, "lower left"), (a, 0, r, "lower right"), (a, h, r, "top right"), (-a, h, big, "top left")]


def unit(x, y):
    d = math.hypot(x, y)
    return (x / d, y / d)


def center(before, corner, after, radius):
    """Center of the round of this radius in the corner, convex or concave."""
    u, v = unit(before[0] - corner[0], before[1] - corner[1]), unit(after[0] - corner[0], after[1] - corner[1])
    mid = unit(u[0] + v[0], u[1] + v[1])
    half = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1]))) / 2
    return (corner[0] + mid[0] * radius / math.sin(half), corner[1] + mid[1] * radius / math.sin(half))


def sides(points):
    """[(outward normal, distance from the origin along it, name)] of the straight sides."""
    out = []
    for i, p in enumerate(points):
        q = points[(i + 1) % len(points)]
        nx, ny = unit(q[1] - p[1], p[0] - q[0])
        out.append((nx, ny, nx * p[0] + ny * p[1]))
    return out


def side_name(n):
    fixed = {(0, -1): "lower side", (1, 0): "right side", (0, 1): "upper side", (-1, 0): "left side"}
    for k, name in fixed.items():
        if math.dist(k, n) < 1e-6:
            return name
    return f"side facing {math.degrees(math.atan2(n[1], n[0])):.0f} degrees"


def side_faces(faces):
    """(normal, offset) of every planar face that stands on the plate (normal square to Z)."""
    out = []
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        if n and c and abs(n[2]) < 1e-4:
            out.append(((n[0], n[1]), n[0] * c[0] + n[1] * c[1]))
    return out


def evaluate(part, measurement, faces):
    rows = Rows()
    size, src = part.size, f"{part.source} 2019 US p.{part.page}"
    points = outline(size)
    bodies = measurement.get("bodies", [])
    rows.eq("one closed cap body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    rows.num("outer face at z = 0", 0, box.get("min", [None] * 3)[2], TOL, src)
    levels = [f["centroid"][2] for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][2]) > .9999]
    inner = min((z for z in levels if z > TOL), key=lambda z: abs(z - size["thickness"]), default=None)
    rows.num("plate thickness", size["thickness"], inner, TOL, src, "outer face to the face the pins stand on")

    got = side_faces(faces)
    wanted = sides(points)
    angled = size["shape"] == "angle"
    derived = {2, 3, 4} if angled else set()     # the slanted arm: its sides and end face sit where (23.29) puts them
    matched = set()
    for k, (nx, ny, offset) in enumerate(wanted):
        along = []
        for i, ((gx, gy), d) in enumerate(got):
            sign = 1 if gx * nx + gy * ny > 0 else -1
            if math.dist((sign * gx, sign * gy), (nx, ny)) < 1e-4:
                along.append((abs(sign * d - offset), sign * d, i))
        near = min(along, default=(None, None, None))
        name = f"{side_name((nx, ny))} at {offset:.4g} from the origin"
        if k in derived:
            matched.update(i for _, _, i in along)
            rows.gap(name, offset, near[1], src, "worked out from the reference height; never checked")
        else:
            matched.update(i for miss, _, i in along if miss <= TOL)
            rows.num(name, offset, near[1], TOL, src)
    if angled:
        nx, ny, _ = wanted[2]
        across = [d * (gx * nx + gy * ny) for (gx, gy), d in got if abs(abs(gx * nx + gy * ny) - 1) < 1e-8]
        rows.num("slanted arm width", size["width"], max(across) - min(across) if len(across) == 2 else None, TOL, src)
        ax, ay, _ = wanted[3]
        ends = [1 for (gx, gy), _ in got if abs(abs(gx * ax + gy * ay) - 1) < 1e-8]
        rows.eq(f"end face of the slanted arm, {size['angle']:g} degrees from the lower side", 1, len(ends), src)
    rows.eq("side faces that are not a side of the outline", 0, len(got) - len(matched), src)

    plate = [f for f in faces if f.get("cylinder") and f.get("centroid") and abs(f["cylinder"]["axis"][2]) > .9999
             and f["centroid"][2] < size["thickness"] - TOL]
    rounds = hole_cylinders(plate)
    corners = [(i, p) for i, p in enumerate(points) if p[2]]
    rows.eq("corner rounds", len(corners), len(rounds), src)
    top_left = None
    for i, (x, y, radius, corner) in corners:
        cx, cy = center(points[i - 1], (x, y), points[(i + 1) % len(points)], radius)
        near = min(rounds, key=lambda c: math.dist(c["origin"][:2], (cx, cy)), default=None)
        free = angled and i in (3, 4)          # its place is worked out from the reference height
        there = near is not None and (free or math.dist(near["origin"][:2], (cx, cy)) <= TOL)
        rows.num(f"R{radius:g} {corner} corner", radius, near["radius"] if there else None, TOL, src)
        if corner == "top left":
            top_left = near

    tips = [f["centroid"][2] - size["thickness"] for f in faces if f.get("plane_normal") and f.get("centroid")
            and abs(f["plane_normal"][2]) > .9999 and f["centroid"][2] > size["thickness"] + TOL]
    if angled:
        height = None if top_left is None else top_left["origin"][1] + top_left["radius"]
        rows.gap(f"({size['h_ref']}) height of the angled cap", size["h_ref"], height, src,
                 "a reference dimension in parentheses; never checked")
    if part.key == "HFC5-2020":
        rows.gap("5.3 of the corner pins", size["pin_h"], box.get("max", [None] * 3)[2], src,
                 "its extension lines end on the outer face, the figure draws 5.3 above the plate: the shorter reading is built")
    else:
        lengths = [(size["pin_h"], size["pins"] - bool(size["blade_h"]))] + ([(size["blade_h"], 1)] if size["blade_h"] else [])
        for length, count in lengths:
            rows.eq(f"press-in pins {length:g} above the plate", count, sum(abs(h - length) <= TOL for h in tips), src)
    rows.rows.append((GAP, "press-in pin shape, diameter and place", "not printed", "-", "", src,
                      "appearance, approximate; never checked"))
    rows.rows.append((GAP, f"fit on {part.extrusion}, polyamide, color {part.color_name}", "printed", "-", "", src, "not geometry; never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": "Cap"}}], out, "end-cap")
    reply = result[1][0] if isinstance(result[1], list) else result[1]
    return evaluate(part, result[0], reply["faces"])
