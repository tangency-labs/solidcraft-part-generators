"""Spec check of an inserted slider against MISUMI 2019 US p.2909, read from data/ (never the design's tables).

The plate lies on z = 0, the web and the T-shaped head point up (+Z) into the slot. The length runs along X and the width along Y, both about 0.
Heights are compared face by face, so a slider with the chamfered edges on the wrong side, a head turned over and exchanged letters fail.
A slider is its own mirror image. The web corners of HFAFSTB and the slope of its head are only drawn: GAP rows, never a pass.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 0.005


def flats(faces, normal):
    """(offset along the normal, centroid) of every flat face square to it."""
    unit = [v / math.hypot(*normal) for v in normal]
    out = []
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        if f.get("surface_type") == "plane" and n and c and abs(abs(sum(a * b for a, b in zip(n, unit))) / math.hypot(*n) - 1) < 1e-6:
            out.append((sum(a * b for a, b in zip(c, unit)), c))
    return out


def has(found, want):
    return any(abs(v - want) < TOL for v, _ in found)


def on_both_sides(faces, axis, half):
    found = flats(faces, [int(i == axis) for i in range(3)])
    return has(found, -half) and has(found, half)


def web_corners(faces, half, side, chamfer):
    """True when all four upright corners of the web are cut by `chamfer` at 45 degrees."""
    want = (half + side - chamfer) / math.sqrt(2)
    return all(has(flats(faces, (1, sign, 0)), end * want) for sign in (-1, 1) for end in (-1, 1))


def head_rows(rows, part, faces, src):
    s = part.size
    low, top, half = s["plate_h"] + s["key_f"], s["plate_h"] + s["key_f"] + s["head_t"], s["head_b"] / 2
    rows.true(f"F: underside of the head {s['key_f']:g} over the plate", has(flats(faces, (0, 0, 1)), low), src)
    rows.true(f"B: sides of the head at {-half:g} and {half:g}", on_both_sides(faces, 1, half), src)
    for name, width, over in (("S: the web lies under the head", s["key_s"] / 2, False), ("B: the head lies over the web", half, True)):
        sides = [f["centroid"][2] for f in faces if f.get("surface_type") == "plane" and f.get("centroid") and (n := f.get("plane_normal"))
                 and abs(n[1]) > 0.999999 * math.hypot(*n) and abs(abs(f["centroid"][1]) - width) < TOL]
        rows.true(name, bool(sides) and all((z > low) == over for z in sides), src)
    slopes = [c for f in faces if f.get("surface_type") == "plane" and (n := f.get("plane_normal")) and (c := f.get("centroid"))
              and abs(n[0]) < 1e-6 and min(abs(n[1]), abs(n[2])) > 1e-3 * math.hypot(*n)]
    rows.eq("sloped faces of the head: count", 2, len(slopes), src)
    for name, sign in (("-Y", -1), ("+Y", 1)):
        middle = [c[2] for c in slopes if c[1] * sign > 0]
        rows.num(f"E: height of the slope {name}", s["head_e"], 2 * (top - middle[0]) if len(middle) == 1 else None, TOL, src)
    rows.rows.append((GAP, "slope of the head", "45 deg", "-", "", src, "drawn, not printed; never checked"))
    rows.rows.append((GAP, "corners of the web", f"C{part.web_c:g}", "-", "", src, "scaled from the drawing, not printed for this type; never checked"))


def evaluate(part, measurement, faces):
    rows, s, tee = Rows(), part.size, part.design == "tee"
    src = f"{s['source']} 2019 US p.{s['page']}"
    half_l, half_w, half_s, plate = s["length"] / 2, s["width"] / 2, s["key_s"] / 2, s["plate_h"]
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    top = plate + s["key_f"] + (s["head_t"] if tee else 0)
    for name, axis, end, want in (("L: end -X", 0, "min", -half_l), ("L: end +X", 0, "max", half_l), ("W: side -Y", 1, "min", -half_w), ("W: side +Y", 1, "max", half_w),
                                  ("back of the plate", 2, "min", 0), ("H + F + T: top" if tee else "H + F: top", 2, "max", top)):
        rows.num(name, want, (box.get(end) or [None] * 3)[axis], TOL, src)
    rows.true(f"H: front of the plate at {plate:g}", has(flats(faces, (0, 0, 1)), plate), src)
    rows.true(f"S: sides of the web at {-half_s:g} and {half_s:g}", on_both_sides(faces, 1, half_s), src)
    edge = (half_l + plate - s["end_c"]) / math.sqrt(2)
    for name, sign in (("+X", 1), ("-X", -1)):
        rows.true(f"C{s['end_c']:g} on the end {name} of the plate, on the side of the web", has(flats(faces, (sign, 0, 1)), edge), src)
    if s["key_c"]:
        rows.true(f"C{s['key_c']:g} on the four corners of the web", web_corners(faces, half_l, half_s, s["key_c"]), src)
    radius = s["thread_m"] / 2
    holes = sorted(tuple(round(v, 3) + 0.0 for v in h["origin"][:2]) for h in hole_cylinders(faces) if abs(h["axis"][2]) > 0.999999 and abs(h["radius"] - radius) < TOL)
    rows.eq(f"holes of nominal dia {s['thread_m']:g}: count", 2, len(holes), src)
    for i, want in enumerate((-s["hole_p"] / 2, s["hole_p"] / 2)):
        x, y = holes[i] if len(holes) == 2 else (None, None)
        rows.num(f"P: hole {i + 1} from the middle", want, x, TOL, src)
        rows.num(f"hole {i + 1} from the center line", 0, y, TOL, src)
    rows.eq("no other round face", 2, len(hole_cylinders(faces)), src)
    if tee:
        head_rows(rows, part, faces, src)
    rows.rows.append((GAP, "thread", f"M{s['thread_m']:g}", "-", "", src, "drawn at the nominal size, without a helix; the pitch is not printed"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}}], out, "slider")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
