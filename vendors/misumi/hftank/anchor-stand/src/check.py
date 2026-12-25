"""Spec check of an inserted anchor stand against MISUMI 2019 US p.2934, read from data/ (never the design's tables).

The underside of the base is z = 0 and the open end of the tube points up (+Z), both about the z axis. W, the wide side of the tube, runs along X and V
along Y; the two anchor holes of HFTANM lie along Y, where the page draws A beside V. Every face is compared by its own distance from an axis or the
underside, so exchanged W and V, a base turned by 90 degrees and a tube standing on its open end fail. A stand is its own mirror image.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 0.005


def flats(faces, axis, near=None):
    """Heights along the axis of the flat faces square to it; `near` keeps those with the centroid on that spot."""
    keep = [i for i in range(3) if i != axis]
    out = []
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        if f.get("surface_type") != "plane" or not n or not c or abs(n[axis]) / math.hypot(*n) < 0.999999:
            continue
        if near is None or math.dist([c[i] for i in keep], near) < 0.05:
            out.append(c[axis])
    return out


def has(values, want):
    return any(abs(v - want) < TOL for v in values)


def slanted(faces, sign):
    """Offsets of the flat corner faces along the direction (1, sign, 0)."""
    out = []
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        if f.get("surface_type") == "plane" and n and c and abs(n[2]) < 1e-6 and abs(n[0] * sign - n[1]) < 1e-6 * math.hypot(*n):
            out.append((c[0] + sign * c[1]) / math.sqrt(2))
    return sorted(out)


def wall_holes(faces, axis, radius):
    """(side of the tube, place across, height) of every round wall of this radius along X or Y."""
    found = set()
    for f in faces:
        cylinder, c = f.get("cylinder"), f.get("centroid")
        if cylinder and c and abs(cylinder["axis"][axis]) > 0.999999 and abs(cylinder["radius"] - radius) < TOL:
            origin = cylinder["origin"]
            found.add((1 if c[axis] > 0 else -1, round(origin[1 - axis], 3) + 0.0, round(origin[2], 3)))
    return sorted(found)


def same_places(got, want):
    return len(got) == len(want) and all(math.dist(a, b) < TOL for a, b in zip(got, sorted(want)))


def evaluate(part, measurement, faces):
    rows, s = Rows(), part.size
    src = f"{s['source']} 2019 US p.{s['page']}"
    four = s["anchors"] == 4
    half_w, half_v, half_a, wall = s["tube_w"] / 2, part.tube_v / 2, s["base_a"] / 2, s["wall"]
    half_x = half_a if four else half_w + wall
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    across = "A" if four else "W + 6.4"
    for name, axis, end, want in ((f"base, {across}: side -X", 0, "min", -half_x), (f"base, {across}: side +X", 0, "max", half_x), ("base, A: side -Y", 1, "min", -half_a),
                                  ("base, A: side +Y", 1, "max", half_a), ("underside", 2, "min", 0), ("overall height", 2, "max", s["total_h"])):
        rows.num(name, want, (box.get(end) or [None] * 3)[axis], TOL, src)
    rows.true("base thickness: top face", has(flats(faces, 2), s["base_t"]), src)
    rows.eq("the base closes the tube: faces about the axis at the top of the base", 2 if four else 1,
            sum(abs(z - s["base_t"]) < TOL for z in flats(faces, 2, (0, 0))), src)
    corner = (half_x + half_a - s["corner_c"]) / math.sqrt(2)
    for name, sign in (("+X+Y and -X-Y", 1), ("+X-Y and -X+Y", -1)):
        found = slanted(faces, sign)
        rows.true(f"C{s['corner_c']:g} on the corners {name}", len(found) == 2 and abs(found[0] + corner) < TOL and abs(found[1] - corner) < TOL, src)
    for name, axis, half in (("W", 0, half_w), ("V" if s["tube_v"] else "W, other direction", 1, half_v)):
        for side in (-1, 1):
            at = flats(faces, axis)
            rows.true(f"tube inside, {name}: face at {side * half:g}", has(at, side * half), src)
            rows.true(f"tube outside, {name} + {wall:g}: face at {side * (half + wall):g}", has(at, side * (half + wall)), src)
    out = half_a - s["hole_edge"]
    places = [(x, y) for x in ((-out, out) if four else (0,)) for y in (-out, out)]
    base = sorted(tuple(round(v, 3) + 0.0 for v in h["origin"][:2]) for h in hole_cylinders(faces) if abs(h["axis"][2]) > 0.999999 and abs(h["radius"] - s["hole_d"] / 2) < TOL)
    rows.eq(f"anchor holes of dia {s['hole_d']:g}: count", s["anchors"], len(base), src)
    rows.true(f"anchor holes {s['hole_edge']:g} from the edges of the base", same_places(base, places), src)
    height, radius = s["total_h"] - s["tap_down"], s["tap_d"] / 2
    wide = (-s["tube_w"] / 4, s["tube_w"] / 4) if s["taps"] == 6 else (0,)
    narrow = wall_holes(faces, 0, radius)
    broad = wall_holes(faces, 1, radius)
    rows.eq(f"M{s['tap_d']:g} holes: count", s["taps"], len(narrow) + len(broad), src)
    rows.true(f"M{s['tap_d']:g} holes in the walls -X and +X, on the center line, {s['tap_down']:g} under the top", same_places(narrow, [(n, 0, height) for n in (-1, 1)]), src)
    rows.true(f"M{s['tap_d']:g} holes in the walls -Y and +Y, {'W/4 from the inside corners' if s['taps'] == 6 else 'on the center line'}, {s['tap_down']:g} under the top",
              same_places(broad, [(n, x, height) for n in (-1, 1) for x in wide]), src)
    lines = {(round(x, 3), "Y") for x in wide} | {(0, "X")}
    rows.eq("no other round face", s["anchors"] + len(lines), len(hole_cylinders(faces)), src)
    rows.rows.append((GAP, "thread", f"M{s['tap_d']:g}", "-", "", src, "holes are drawn at the nominal size, without a helix; the pitch is not printed"))
    rows.rows.append((GAP, "mass", f"{part.mass_g:g} g", "-", "", src, "the page gives no density, and the printed masses do not follow the printed sizes; never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}}], out, "anchor-stand")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
