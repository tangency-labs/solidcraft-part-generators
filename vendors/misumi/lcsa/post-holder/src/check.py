"""Spec check of an inserted post holder against MISUMI 2019 US p.2914, read from data/ (never the design's tables).

The mounting face of the base is z = 0, the key lies under it, the block stands on +Z. A, the long side of the base, runs along X. LCSA: the post bore
runs along Y and the clamping screw along X; LCSBN: the bore runs along X and the screw along Y. The head of the screw lies on the + side.
Every round face has a printed place and radius, so exchanged letters, a bore turned by 90 degrees and a screw put in from the other side fail.
A holder is its own mirror image.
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


def pairs(a, b):
    return [(x, y) for x in ((-a, a) if a else (0,)) for y in ((-b, b) if b else (0,))]


def expected(part):
    """(name, axis, place across the axis, radius) of every round face; the two other coordinates of a place are in the order x, y, z."""
    s, along = part.size, part.design == "along"
    bore, screw = (0, 1) if along else (1, 0)
    block = (s["block_b"], s["block_e"]) if along else (s["block_e"], s["block_b"])
    half_w, rb, end = s["block_b"] / 2 + 1, s["edge_rb"], s["length"] - s["edge_rb"]
    out = [("D, post bore, h over the mounting face", bore, (0, s["bore_h"]), s["bore_d"] / 2)]
    height = s["bore_h"] + s["screw_h"]
    for name, d in (("d, screw hole", s["screw_d"]), ("d1, counterbore of the screw", s["screw_d1"]), ("MA, tapped side", s["tap_m"])):
        out.append((f"{name}, H over the bore", screw, (0, height), d / 2))
    for at in pairs(s["hole_f"] / 2, 0):
        out.append((f"b, mounting hole at {at[0]:g}", 2, at, s["hole_b"] / 2))
        if along:
            out.append((f"b1, counterbore of the mounting hole at {at[0]:g}", 2, at, s["cb_b1"] / 2))
    for at in pairs(s["base_a"] / 2 - s["end_ra"], half_w - s["end_ra"]):
        out.append((f"Ra, end of the base about ({at[0]:g}, {at[1]:g})", 2, at, s["end_ra"]))
    for at in pairs(s["key_j"] / 2 - rb, s["key_k"] / 2 - rb):
        out.append((f"Rb, corner of the key about ({at[0]:g}, {at[1]:g})", 2, at, rb))
    for axis in (0, 1):                                                             # the edges of the end face: along Y at +-x, along X at +-y
        for side in (-1, 1):
            out.append((f"Rb, end edge of the block on the side {'-' if side < 0 else '+'}{'XY'[axis]}", 1 - axis, (side * (block[axis] / 2 - rb), end), rb))
    return out


def round_faces(rows, part, faces, src):
    found = [(max(range(3), key=lambda i: abs(h["axis"][i])), h) for h in hole_cylinders(faces)]
    left = [(axis, [v for i, v in enumerate(h["origin"]) if i != axis], h["radius"]) for axis, h in found]
    for name, axis, place, radius in expected(part):
        hits = [h for h in left if h[0] == axis and math.dist(h[1], place) < TOL and abs(h[2] - radius) < TOL]
        rows.eq(f"{name}: radius {radius:g}", 1, len(hits), src)
        left = [h for h in left if h not in hits]
    rows.eq("no other round face", 0, len(left), src)


def side_of(faces, axis, radius, height):
    """+1 or -1: the side of the slit on which the round wall of the clamping screw with this radius lies."""
    sides = {1 if f["centroid"][axis] > 0 else -1 for f in faces if f.get("cylinder") and f.get("centroid") and abs(f["cylinder"]["axis"][axis]) > 0.999999
             and abs(f["cylinder"]["radius"] - radius) < TOL and abs(f["cylinder"]["origin"][2] - height) < TOL}
    return sides.pop() if len(sides) == 1 else 0


def evaluate(part, measurement, faces):
    rows, s, along = Rows(), part.size, part.design == "along"
    src = f"{s['source']} 2019 US p.{s['page']}"
    screw = 1 if along else 0
    block = (s["block_b"], s["block_e"]) if along else (s["block_e"], s["block_b"])
    half_a, half_w = s["base_a"] / 2, s["block_b"] / 2 + 1
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    for name, axis, end, want in (("A: end of the base, -X", 0, "min", -half_a), ("A: end of the base, +X", 0, "max", half_a), ("B + 2: side of the base, -Y", 1, "min", -half_w),
                                  ("B + 2: side of the base, +Y", 1, "max", half_w), ("key under the mounting face", 2, "min", -s["key_h"]), ("L: end face", 2, "max", s["length"])):
        rows.num(name, want, (box.get(end) or [None] * 3)[axis], TOL, src)
    heights = flats(faces, 2)
    rows.true("mounting face at z = 0", has(heights, 0), src)
    rows.true(f"base {s['base_t']:g} thick: front face", has(heights, s["base_t"]), src)
    for names, sizes in ((("E", "B") if not along else ("B", "E"), block), (("J, key", "K, key"), (s["key_j"], s["key_k"]))):
        for axis in (0, 1):
            at = flats(faces, axis)
            rows.true(f"{names[axis]}: faces at {-sizes[axis] / 2:g} and {sizes[axis] / 2:g} along {'XY'[axis]}", has(at, -sizes[axis] / 2) and has(at, sizes[axis] / 2), src)
    at = flats(faces, screw)
    rows.true(f"W: faces of the slit at {-s['slit_w'] / 2:g} and {s['slit_w'] / 2:g}", has(at, -s["slit_w"] / 2) and has(at, s["slit_w"] / 2), src)
    round_faces(rows, part, faces, src)
    height, half = s["bore_h"] + s["screw_h"], s["block_e"] / 2
    for name, d, side in (("screw hole", s["screw_d"], 1), ("counterbore", s["screw_d1"], 1), ("tapped hole", s["tap_m"], -1)):
        rows.eq(f"side of the {name}", side, side_of(faces, screw, d / 2, height), src)
    far = {d: max((abs(f["centroid"][screw]) for f in faces if f.get("cylinder") and f.get("centroid") and abs(f["cylinder"]["axis"][screw]) > 0.999999
                   and abs(f["cylinder"]["radius"] - d / 2) < TOL), default=0) for d in (s["screw_d"], s["screw_d1"])}
    rows.true("the counterbore lies further out than the screw hole", far[s["screw_d1"]] > far[s["screw_d"]] > 0, src)
    floor = [v for v in flats(faces, screw, (0, height)) if s["slit_w"] / 2 + TOL < v < half - TOL]
    rows.num("Z: depth of the counterbore of the screw", s["screw_z"], half - floor[0] if len(floor) == 1 else None, TOL, src)
    if along:
        for x in (-s["hole_f"] / 2, s["hole_f"] / 2):
            floor = [z for z in flats(faces, 2, (x, 0)) if TOL < z < s["base_t"] - TOL]
            rows.num(f"Y: depth of the counterbore at {x:g} from the front of the base", s["cb_y"], s["base_t"] - floor[0] if len(floor) == 1 else None, TOL, src)
    rows.rows.append((GAP, "thread", f"M{s['tap_m']:g}", "-", "", src, "drawn at the nominal size, without a helix; the pitch is not printed"))
    rows.rows.append((GAP, "R1 along the front edge of the base", "R1", "-", "", src, "printed, left out of the model; never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}}], out, "post-holder")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
