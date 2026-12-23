"""Spec check of an inserted side mount shaft support against MISUMI 2019 US pp.322 and 323, read from data/ (never the design's tables).

The shaft lies along X. The bottom face is z = 0; the front face is x = T and is seen from +X, so the right side of the printed front view
is +Y. The two mounting holes d go through along X. Each printed letter is measured on the feature its lines end at on the page:

  D the shaft bore    H bottom face to the bore axis    H1 bottom face to the top face    H2 bottom face to the mounting hole axes
  L side to side      T back to front    L1 mounting hole axis to mounting hole axis (split: also screw axis to screw axis, one center line)
  M standard: the set screw thread, from the top face down into the bore, on the middle of L and T
  C slit or gap width    E with slit: bore axis up to the clamp screw axis; side slit: bore axis to the screw axis, on the right
  d2 clearance hole, d1 and l counterbore: with slit from the right side face, side slit and split from the top face
  M clamp thread, from the slit or gap face: with slit to the left, side slit and split down
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure


TOL = .005
SIDE = {-1: "left", 1: "right"}


def body_names(part):
    return ("Lower block", "Upper block") if part.design == "split" else ("Shaft support",)


def disk(diameter):
    return math.pi * diameter ** 2 / 4


def cap(diameter, distance):
    """The part of a circle beyond a chord at this distance from its center."""
    r = diameter / 2
    return r * r * math.acos(distance / r) - distance * math.sqrt(r * r - distance * distance)


def slit_web(diameter, half):
    """The part of a circle inside a strip, +-half wide, that runs from the center to one side."""
    r = diameter / 2
    return half * math.sqrt(r * r - half * half) + r * r * math.asin(half / r)


def set_screw_volume(bore, hole, rise, steps=400):
    """A round hole from a flat face down to the wall of a crossing bore; rise is the flat face above the bore axis."""
    big, small = bore / 2, hole / 2
    missing = 0
    for i in range(steps):                                       # y = -small cos(angle): the chord ends have no corner
        angle = math.pi * (i + .5) / steps
        y, width = small * math.cos(angle), 2 * small * math.sin(angle)
        missing += math.sqrt(big * big - y * y) * width * small * math.sin(angle) * math.pi / steps
    return math.pi * small * small * rise - missing


def less(a, b):
    return None if a is None or b is None else a - b


def one(items):
    return items[0] if len(items) == 1 else None


def flats(faces, axis, sign):
    """(centroid, area) of the flat faces that look this way along the axis out of the solid."""
    return [(f["centroid"], f.get("area")) for f in faces
            if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid") and f["plane_normal"][axis] * sign > .9999]


def on_line(found, axis, point):
    """Of these flat faces, those whose centroid lies on the line along `axis` through `point`, lowest first."""
    others = [i for i in range(3) if i != axis]
    return sorted((f for f in found if all(abs(f[0][i] - point[i]) < .02 for i in others)), key=lambda f: f[0][axis])


def bores(faces, axis):
    """The cylindrical holes along this axis, one for each axis line and radius: (origin, radius)."""
    out = []
    for c in hole_cylinders(faces):
        if abs(c["axis"][axis]) < .999:
            continue
        others = [i for i in range(3) if i != axis]
        if not any(all(abs(o[i] - c["origin"][i]) < TOL for i in others) and abs(r - c["radius"]) < TOL for o, r in out):
            out.append((c["origin"], c["radius"]))
    return out


def along(found, axis, point):
    """Radii of the holes of `bores` on the line through `point`, smallest first."""
    others = [i for i in range(3) if i != axis]
    return sorted(r for o, r in found if all(abs(o[i] - point[i]) < .02 for i in others))


def placed_threads(threads, axis):
    """(designation, axis point, low, high) along `axis`. SolidCraft counts start and end along the thread's own axis, from its axis point."""
    out = []
    for t in threads:
        way, at = t["axis"], t["axis_point"]
        if abs(way[axis]) > .999:
            low, high = sorted(at[axis] + way[axis] * t[k] for k in ("start", "end"))
            out.append((t.get("designation"), at, low, high))
    return out


def threads_at(placed, axis, point):
    others = [i for i in range(3) if i != axis]
    return [t for t in placed if all(abs(t[1][i] - point[i]) < .02 for i in others)]


def tapped(rows, label, part, faces, threads, axis, point, seat, src):
    """A tapped hole that opens at `seat` and runs toward -axis. The drill diameter and the floor are not printed and are not compared.
    Returns the volume of the drilled hole as measured."""
    size, depth = part.spec["M"], part.spec["M_depth"]
    placed = threads_at(placed_threads(threads, axis), axis, point)
    mine = [t for t in placed if abs(t[3] - seat) < .01]
    rows.eq(f"{label}: thread", f"M{size}", ", ".join(str(t[0]) for t in mine), src)
    rows.num(f"{label}: thread depth", depth, mine[0][3] - mine[0][2] if len(mine) == 1 else None, .01, src)
    # the floor of the drill: the face that looks toward +axis, below the opening
    floors = [f for f in on_line(flats(faces, axis, 1), axis, point) if f[0][axis] < seat - .01]
    floor = floors[-1] if floors else None
    bored = seat - floor[0][axis] if floor else 0
    rows.true(f"{label}: drill reaches the printed thread depth", floor and bored >= depth - TOL, src)
    rows.rows.append((GAP, f"{label}: tap drill, its diameter and depth past the thread", "not printed", "-", "", src,
                      "appearance, approximate; never checked"))
    return bored * floor[1] if floor and floor[1] else 0


def clamp(rows, label, part, faces, axis, point, far, gap_face, src):
    """Clearance hole d2 from the face at `far` to the slit face at `gap_face`, with the counterbore d1 x l at `far`. Returns its volume."""
    s = part.spec
    radii = along(bores(faces, axis), axis, point)
    if len(radii) == 3:                      # the tap drill on the other side of the slit lies on the same line
        radii = radii[1:]
    small, large = radii if len(radii) == 2 else (None, None)
    rows.num(f"{label}: d2 clearance hole", s["d2"], None if small is None else 2 * small, TOL, src)
    rows.num(f"{label}: d1 counterbore", s["d1"], None if large is None else 2 * large, TOL, src)
    shoulder = one([f for f in on_line(flats(faces, axis, 1), axis, point) if f[0][axis] > gap_face + .01 and abs(f[0][axis] - far) > .01])
    rows.num(f"{label}: l counterbore depth", s["l"], None if shoulder is None else far - shoulder[0][axis], TOL, src)
    return disk(s["d2"]) * (far - gap_face) + (disk(s["d1"]) - disk(s["d2"])) * s["l"]


def outline(rows, part, boxes, names, src):
    T, L = part.thickness, part.spec["L"]
    for n in names:
        box, tag = boxes[n], f"{n}: " if len(names) > 1 else ""
        rows.num(f"{tag}T back face at x = 0", 0, box["min"][0], TOL, src)
        rows.num(f"{tag}T front face", T, box["max"][0], TOL, src)
        rows.num(f"{tag}L left side", -L / 2, box["min"][1], TOL, src)
        rows.num(f"{tag}L right side", L / 2, box["max"][1], TOL, src)
    rows.num("bottom face at z = 0", 0, boxes[names[0]]["min"][2], TOL, src)
    rows.num("H1 bottom face to the top face", part.top, less(boxes[names[-1]]["max"][2], boxes[names[0]]["min"][2]), TOL, src,
             f"H + {part.spec['H1_less_H']:g}")


def shaft_and_mounting(rows, part, faces, names, src):
    """The bore on every body and the two mounting holes."""
    s, T = part.spec, part.thickness
    for n in names:
        tag = f"{n}: " if len(names) > 1 else ""
        found = one([b for b in bores(faces.get(n, []), 0) if abs(b[0][2] - part.spec["H2"]) > .02])
        rows.num(f"{tag}D shaft bore", s["D"], 2 * found[1] if found else None, TOL, src)
        rows.num(f"{tag}H bottom face to the bore axis", part.height, found[0][2] if found else None, TOL, src)
        rows.num(f"{tag}bore axis on the middle of L", 0, found[0][1] if found else None, TOL, src)
    low = [b for b in bores(faces.get(names[0], []), 0) if abs(b[0][2] - part.height) > .02]
    rows.eq("mounting holes", 2, len(low), src)
    for sign in (-1, 1):
        y = sign * s["L1"] / 2
        hole = min(low, key=lambda b: abs(b[0][1] - y), default=None)
        tag = f"{SIDE[sign]} mounting hole"
        rows.num(f"{tag}: L1 / 2 from the bore axis", y, hole[0][1] if hole else None, TOL, src)
        rows.num(f"{tag}: H2 above the bottom face", s["H2"], hole[0][2] if hole else None, TOL, src)
        rows.num(f"{tag}: d", s["d"], 2 * hole[1] if hole else None, TOL, src)
    return 2 * disk(s["d"]) * T


def standard(rows, part, faces, threads, boxes, src):
    s, T, L, H = part.spec, part.thickness, part.spec["L"], part.height
    name = "Shaft support"
    found = faces.get(name, [])
    point = [T / 2, 0, 0]
    radius = one(along(bores(found, 2), 2, point))
    rows.true("set screw hole on the middle of L and T, along Z", radius is not None and len(bores(found, 2)) == 1, src)
    mine = threads_at(placed_threads(threads, 2), 2, point)
    rows.eq("set screw thread M", f"M{s['M']}", ", ".join(str(t[0]) for t in mine), src)
    rows.num("set screw thread opens at the top face", part.top, mine[0][3] if len(mine) == 1 else None, .01, src)
    rows.num("set screw thread runs down to the bore", part.top - H - s["D"] / 2, mine[0][3] - mine[0][2] if len(mine) == 1 else None, .01, src,
             "H1 - H - D/2")
    rows.eq("threads in all", 1, len(threads), src)
    rows.rows.append((GAP, "set screw tap drill diameter", "not printed", "-", "", src, "appearance, approximate; never checked"))
    drilled = set_screw_volume(s["D"], 2 * radius, s["H1_less_H"]) if radius else 0
    return [L * T * part.top - disk(s["D"]) * T - drilled]


def slit(rows, part, faces, threads, boxes, src):
    """Slit from the bore to the top face; the screw lies along Y, counterbored from the right."""
    s, T, L, H = part.spec, part.thickness, part.spec["L"], part.height
    found = faces.get("Shaft support", [])
    C, z = s["C"], H + s["E"]
    # the walls of the slit: the faces that look into it from the left and from the right
    left = max((f for f in flats(found, 1, 1) if f[0][1] < L / 2 - .01 and f[0][2] > H and f[0][1] < 0), key=lambda f: f[0][1], default=None)
    right = min((f for f in flats(found, 1, -1) if f[0][1] > -L / 2 + .01 and f[0][2] > H), key=lambda f: f[0][1], default=None)
    a, b = left[0][1] if left else None, right[0][1] if right else None
    rows.num("C width of the slit", C, less(b, a), TOL, src)
    rows.num("C centered on the bore axis", 0, None if None in (a, b) else (a + b) / 2, TOL, src)
    rows.true("slit runs from the bore up to the top face", left is not None and right is not None and min(left[0][2], right[0][2]) > H, src)
    point = [T / 2, 0, z]
    screws = bores(found, 1)
    rows.true("E clamp screw axis above the bore axis, on the middle of T", screws and all(
        abs(o[0] - T / 2) < TOL and abs(o[2] - z) < TOL for o, _ in screws), src)
    removed = clamp(rows, "clamp screw from the right side", part, found, 1, point, L / 2, C / 2, src)
    removed += tapped(rows, "clamp thread M, left of the slit", part, found, threads, 1, point, -C / 2, src)
    rows.eq("threads in all", 1, len(threads), src)
    cut = (C * s["H1_less_H"] - slit_web(s["D"], C / 2)) * T
    return [L * T * part.top - disk(s["D"]) * T - cut - removed]


def side_slit(rows, part, faces, threads, boxes, src):
    """Slit from the bore to the right side face; one vertical screw, counterbored from the top."""
    s, T, L, H = part.spec, part.thickness, part.spec["L"], part.height
    found = faces.get("Shaft support", [])
    C, E = s["C"], s["E"]
    walls = {sign: min((f for f in flats(found, 2, sign) if abs(f[0][2] - H) < s["D"] / 4 + C),
                       key=lambda f: abs(f[0][2] - H), default=None) for sign in (1, -1)}
    a, b = walls[1][0][2] if walls[1] else None, walls[-1][0][2] if walls[-1] else None
    for name, wall in (("lower", walls[1]), ("upper", walls[-1])):
        rows.eq(f"slit on the right side only, {name} wall", "right", None if wall is None else SIDE[1 if wall[0][1] > 0 else -1], src,
                "right as printed: +Y, seen from the front face")
    rows.num("C height of the slit", C, less(b, a), TOL, src)
    rows.num("C centered on the bore axis", H, None if None in (a, b) else (a + b) / 2, TOL, src)
    point = [T / 2, E, 0]
    screws = bores(found, 2)
    rows.true("E clamp screw axis right of the bore axis, on the middle of T", screws and all(
        abs(o[0] - T / 2) < TOL and abs(o[1] - E) < TOL for o, _ in screws), src)
    removed = clamp(rows, "right clamp screw", part, found, 2, point, part.top, H + C / 2, src)
    removed += tapped(rows, "right clamp thread M, below the slit", part, found, threads, 2, point, H - C / 2, src)
    rows.eq("threads in all", 1, len(threads), src)
    cut = (C * L / 2 - slit_web(s["D"], C / 2)) * T
    return [L * T * part.top - disk(s["D"]) * T - cut - removed]


def split(rows, part, faces, threads, boxes, src):
    """Two blocks with the gap C between them, and two vertical screws counterbored from the top."""
    s, T, L, H = part.spec, part.thickness, part.spec["L"], part.height
    lower, upper = faces.get("Lower block", []), faces.get("Upper block", [])
    C = s["C"]
    floor, ceiling = boxes["Lower block"]["max"][2], boxes["Upper block"]["min"][2]
    rows.num("C height of the gap", C, less(ceiling, floor), TOL, src)
    rows.num("C centered on the bore axis", H, None if None in (floor, ceiling) else (floor + ceiling) / 2, TOL, src)
    removed_top = removed_low = 0
    rows.eq("clamp screw holes", 2, len({round(o[1], 2) for o, _ in bores(upper, 2)}), src)
    for sign in (-1, 1):
        point = [T / 2, sign * s["L1"] / 2, 0]
        tag = f"{SIDE[sign]} clamp screw"
        removed_top += clamp(rows, f"{tag} at L1 / 2", part, upper, 2, point, part.top, H + C / 2, src)
        removed_low += tapped(rows, f"{tag} thread M", part, lower, threads, 2, point, H - C / 2, src)
    rows.eq("threads in all", 2, len(threads), src)
    half = cap(s["D"], C / 2) * T
    return [L * T * (H - C / 2) - half - removed_low, L * T * (s["H1_less_H"] - C / 2) - half - removed_top]


DESIGN = {"standard": standard, "slit": slit, "side-slit": side_slit, "split": split}


def evaluate(part, measurement, faces, threads=()):
    """`faces`: body name -> model.faces reply list; `threads`: the model.threads reply list."""
    rows, s = Rows(), part.spec
    src = f"{s['source']} 2019 US p.{s['page']}"
    names = body_names(part)
    found = measurement.get("bodies", [])
    bodies = {b.get("name"): b for b in found}
    rows.eq("closed bodies", ", ".join(names), ", ".join(sorted(str(b.get("name")) for b in found if b.get("closed"))), src)
    boxes = {n: bodies.get(n, {}).get("bbox") or {"min": [None] * 3, "max": [None] * 3} for n in names}
    outline(rows, part, boxes, names, src)
    mounting = shaft_and_mounting(rows, part, faces, names, src)
    volumes = DESIGN[part.design](rows, part, faces, list(threads), boxes, src)
    volumes[0] -= mounting
    for n, volume in zip(names, volumes):
        rows.num(f"{n}: volume", volume, bodies.get(n, {}).get("volume_mm3"), volume * 1e-5, src,
                 "derived from the printed letters and the drilled holes as measured: no other material or cut")

    fit = "+0.1/0" if part.design == "split" else "H7" if part.design == "standard" else "H7; may become H8 depending on the machining condition"
    for name, value in (("D tolerance", fit), ("surface roughness", "1.6 / 6.3 / 25"), ("material", part.kind["material"]),
                        ("surface treatment", part.kind["surface"]), ("accessories", part.kind["accessories"])):
        rows.rows.append((GAP, name, value, "-", "", src, "DECLARED GAP: printed, stated or left out, not modeled"))
    return rows


def check(part, design, out):
    names = body_names(part)
    commands = [{"command": "inspect.measure", "params": {}}] + [{"command": "model.faces", "params": {"body": n}} for n in names]
    result = run_measure(design, commands + [{"command": "model.threads", "params": {}}], out, "side-mount-support")
    faces = {n: (r["faces"] if isinstance(r, dict) else r[0]["faces"]) for n, r in zip(names, result[1:])}
    return evaluate(part, result[0], faces, result[-1]["threads"])
