"""Spec check of an inserted side mounting bracket against MISUMI 2019 US pp.2250 and 2251, read from data/ (never the design's tables).

The post lies along X, B is centered on it. The mounting face is z = 0 and the free end, where the slit opens, is up. +Y is the upper arm of
the page's side view, with the thread MA; the screw head sits in the counterbore of the lower arm, -Y. Each printed letter is measured on the
feature its lines end at on the page:

  A flange across the post (block types: mounting face to the free end)    B along the post    L mounting face to the free end    T flange
  D post bore    h mounting face to the bore axis    H bore axis to the clamp screw axis    E across the clamp body    W slit
  d clearance hole, d1 and Z counterbore, from the lower side of E    MA thread of the upper arm
  F and G mounting holes across and along the post    K hole or slot width    J counterbore, or center distance of the slot ends    P dowel hole
  M, S1 and S2 (block types): threads in the mounting face, across and along the post
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure
from .catalogue import CAST, COMPACT, DOWEL, DRAWING, SLOTTED, THREADS, casting_tolerance

TOL = .005
ARM = {-1: "lower", 1: "upper"}
END = {-1: "back", 0: "middle", 1: "front"}


def disk(diameter):
    return math.pi * diameter ** 2 / 4


def slit_overlap(diameter, half):
    """The part of the slit, +-half wide and cut from the bore axis outward, that the bore already took, as an area."""
    r = diameter / 2
    return half * math.sqrt(r * r - half * half) + r * r * math.asin(half / r)


def flats(faces, normal):
    """(centroid, area) of the flat faces whose outward normal is this one."""
    return [(f["centroid"], f.get("area")) for f in faces if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")
            and math.dist(f["plane_normal"], normal) < 1e-3]


def lines(cylinders, axis):
    """The hole axes along this coordinate: [(the two other coordinates, sorted diameters)]."""
    others, out = [i for i in range(3) if i != axis], []
    for c in cylinders:
        if abs(c["axis"][axis]) < .999:
            continue
        a, b = (c["origin"][i] for i in others)
        for known in out:
            if math.hypot(known[0] - a, known[1] - b) < TOL:
                known[2].append(2 * c["radius"])
                break
        else:
            out.append((a, b, [2 * c["radius"]]))
    return [(a, b, sorted(d)) for a, b, d in out]


def nearest(items, a, b, near=2.0):
    """The item closest to this place, if it is near enough to be meant for it."""
    best = min(items, key=lambda i: math.hypot(i[0] - a, i[1] - b), default=None)
    return best if best and math.hypot(best[0] - a, best[1] - b) < near else None


def at(faces, x, y, other=1):
    """The flat face centered on this hole axis: `other` is the second coordinate that counts."""
    found = [f for f in faces if math.hypot(f[0][0] - x, f[0][other] - y) < .02]
    return found[0] if len(found) == 1 else None


def placed_threads(threads, axis):
    """(first other coordinate, second, designation, lower end, upper end). SolidCraft gives start and end along the thread's own axis,
    counted from its axis point."""
    others, out = [i for i in range(3) if i != axis], []
    for t in threads:
        way, point = t["axis"][axis], t["axis_point"]
        if abs(way) > .999:
            low, high = sorted(point[axis] + way * t[k] for k in ("start", "end"))
            out.append((point[others[0]], point[others[1]], t.get("designation"), low, high))
    return out


def pick(item, index):
    return None if item is None else item[index]


def evaluate(part, measurement, faces, threads=()):
    """`faces`: the model.faces reply list of the body; `threads`: the model.threads reply list."""
    rows, s = Rows(), part.spec
    src = f"{s['source']} 2019 US p.{s['page']}"
    flanged, cast = part.flanged, part.cast
    reach_letter, across_letter = ("L", "A") if flanged else ("A", "E")
    reach, across = s[reach_letter], s[across_letter]
    B, D, E, W, h, clamp_z = s["B"], s["D"], s["E"], s["W"], s["h"], s["h"] + s["H"]
    bodies = measurement.get("bodies", [])
    rows.eq("closed bodies", "Bracket", ", ".join(str(b.get("name")) for b in bodies if b.get("closed")), src)
    body = bodies[0] if len(bodies) == 1 else {}
    box = body.get("bbox") or {"min": [None] * 3, "max": [None] * 3}
    for name, axis, size in ((f"B {END[-1]} and {END[1]} side", 0, B), (f"{across_letter} {ARM[-1]} and {ARM[1]} side", 1, across)):
        rows.num(f"{name}, minus", -size / 2, box["min"][axis], TOL, src)
        rows.num(f"{name}, plus", size / 2, box["max"][axis], TOL, src)
    rows.num("mounting face at z = 0", 0, box["min"][2], TOL, src)
    rows.num(f"{reach_letter} mounting face to the free end", reach, box["max"][2], TOL, src)

    cylinders = hole_cylinders(faces)
    along, ahead, up = lines(cylinders, 0), lines(cylinders, 1), lines(cylinders, 2)
    bore = along[0] if len(along) == 1 and len(along[0][2]) == 1 else None
    rows.num("D post bore", D, bore[2][0] if bore else None, TOL, src)
    rows.num("h mounting face to the bore axis", h, pick(bore, 1), TOL, src)
    rows.num("bore axis on the middle of E", 0, pick(bore, 0), TOL, src)

    # The arms of the clamp: their outer faces, the slit between them, open at the free end.
    top = s["T"] if flanged else 0
    for sign in (-1, 1):
        outer = [f for f in flats(faces, [0, sign, 0]) if f[0][2] > top and f[0][1] * sign > D / 2]
        rows.num(f"E outer face of the {ARM[sign]} arm", sign * E / 2, outer[0][0][1] if len(outer) == 1 else None, TOL, src)
        wall = [f for f in flats(faces, [0, -sign, 0]) if f[0][1] * sign > 0]
        rows.num(f"W slit wall of the {ARM[sign]} arm", sign * W / 2, wall[0][0][1] if len(wall) == 1 else None, TOL, src)
        rows.true(f"slit wall of the {ARM[sign]} arm on the free side of the bore", len(wall) == 1 and wall[0][0][2] > h, src,
                  "the slit opens at the free end, away from the mounting face")

    # The clamp screws: from the lower side of E through the lower arm, and the thread of the upper arm.
    ends = {SLOTTED: "G", CAST: "G", DOWEL: "G", COMPACT: None}.get(part.design, "S2")
    stations = [(0, 0)] if ends is None else [(-1, -s[ends] / 2), (1, s[ends] / 2)]
    rows.eq("clamp screw axes", len(stations), len(ahead), src)
    shoulders, clamp_threads = flats(faces, [0, -1, 0]), placed_threads(threads, 1)
    removed = 0
    for sign, x in stations:
        tag = f"{END[sign]} clamp screw"
        hole = nearest(ahead, x, clamp_z)
        rows.num(f"{tag}: {'middle of B' if ends is None else ends + ' / 2 from the middle of B'}", x, pick(hole, 0), TOL, src)
        rows.num(f"{tag}: H from the bore axis", s["H"], hole[1] - h if hole else None, TOL, src, "read at h + H")
        tap, d, d1 = hole[2] if hole and len(hole[2]) == 3 else (None, None, None)
        rows.num(f"{tag}: d clearance hole", s["d"], d, TOL, src)
        rows.num(f"{tag}: d1 counterbore", s["d1"], d1, TOL, src)
        seat = at([f for f in shoulders if -E / 2 + .01 < f[0][1] < -W / 2], x, clamp_z, 2)
        rows.num(f"{tag}: Z counterbore depth from the lower side of E", s["Z"], seat[0][1] + E / 2 if seat else None, TOL, src)
        rows.num(f"{tag}: d and d1 meet in the lower arm (ring area)", disk(s["d1"]) - disk(s["d"]), pick(seat, 1), .2, src,
                 "derived from d and d1")
        mine = [t for t in clamp_threads if math.hypot(t[0] - x, t[1] - clamp_z) < .02]
        rows.eq(f"{tag}: MA thread", f"M{s['MA']}", ", ".join(str(t[2]) for t in mine), src)
        rows.num(f"{tag}: MA from the slit", W / 2, mine[0][3] if len(mine) == 1 else None, .01, src, "in the upper arm, +Y")
        rows.num(f"{tag}: MA to the upper side of E", E / 2, mine[0][4] if len(mine) == 1 else None, .01, src, "drawn through the arm")
        rows.gap(f"{tag}: tap drill of MA", THREADS[str(s["MA"])]["pilot"], tap, "S2 2019 US p.2409", "derived, appearance; never checked")
        removed += (disk(s["d"]) + disk(tap or 0)) * (E - W) / 2 + (disk(s["d1"]) - disk(s["d"])) * s["Z"]

    solid = B * E * reach - disk(D) * B - (W * (reach - h) - slit_overlap(D, W / 2)) * B
    corners = [(a, b) for b in (-1, 1) for a in (-1, 1)]
    place = {(a, b): f"{ARM[b]} {END[a]}" for a, b in corners}
    if flanged:
        solid += B * (across - E) * s["T"] - (relief(rows, part, faces, src) if cast else 0)
        front = [f for f in flats(faces, [0, 0, 1]) if E / 2 < abs(f[0][1]) and abs(f[0][2] - s["T"]) < 1]
        for sign in (-1, 1):
            mine = [f for f in front if f[0][1] * sign > 0]
            rows.num(f"T mounting face to the {ARM[sign]} flange front", s["T"], mine[0][0][2] if len(mine) == 1 else None, TOL, src)
        removed += mounting_holes(rows, part, faces, up, corners, place, src)
        if not cast:
            removed += flange_corners(rows, part, faces, corners, place, src)
    else:
        removed += mounting_threads(rows, part, faces, up, placed_threads(threads, 2), corners, place, src)
    rows.eq("threads in all", len(stations) + (0 if flanged else 4), len(threads), src)
    volume = solid - removed
    rows.num("volume", volume, body.get("volume_mm3"), abs(volume) * 1e-5, src,
             "derived from the printed letters and the scaled or drilled features as measured: no other material or cut")
    declared(rows, part, src)
    return rows


def relief(rows, part, faces, src):
    """The relief of the cast types: its printed depth, and its width, which has no number. Returns its volume with the width as measured."""
    s, depth = part.spec, DRAWING["relief_depth"]
    floor = [f for f in flats(faces, [0, 0, -1]) if .01 < f[0][2] < s["T"] and abs(f[0][0]) < .02 and abs(f[0][1]) < .02]
    floor = floor[0] if len(floor) == 1 else None
    rows.num("relief in the mounting face: depth 2", depth, pick(floor, 0) and floor[0][2], TOL, src)
    flanks = [f["centroid"] for f in faces if f.get("surface_type") == "plane" and f["plane_normal"][2] < -.05 and abs(f["plane_normal"][1]) > .05]
    sides = sorted(c[1] for c in flanks if abs(c[2] - depth / 2) < .02)
    middle = (sides[1] - sides[0]) / 2 if len(sides) == 2 else None
    rows.num("relief on the middle of A", 0, sum(sides) / 2 if len(sides) == 2 else None, TOL, src)
    width = floor[1] / s["B"] if floor and floor[1] else None
    mouth = None if None in (middle, width) else 4 * middle - width
    why = "scaled from the drawing, which gives no number; never checked"
    rows.gap("relief width at the mounting face", part.scaled["recess_mouth"], mouth, src, why)
    rows.gap("relief width at its floor", part.scaled["recess_floor"], width, src, why)
    return 2 * (middle or 0) * depth * s["B"]


def mounting_holes(rows, part, faces, up, corners, place, src):
    """The holes or slots of the flange, and the dowel holes. Returns the volume they take."""
    s, seats = part.spec, flats(faces, [0, 0, 1])
    T, K, J = s["T"], s["K"], s.get("J")
    dowels = part.design == DOWEL
    rows.eq("hole axes in the flange", {SLOTTED: 8, DOWEL: 6}.get(part.design, 4), len(up), src)
    removed = 0
    for a, b in corners:
        x, y, tag = a * s["G"] / 2, b * s["F"] / 2, place[a, b]
        if part.design == SLOTTED:
            found = [nearest(up, x, y + c * J / 2, J / 2) for c in (-1, 1)]
            inner, outer = found if all(found) else (None, None)
            rows.num(f"{tag} slot: G / 2 from the middle of B", x, pick(inner, 0), TOL, src)
            rows.num(f"{tag} slot: F / 2 from the bore axis", y, (inner[1] + outer[1]) / 2 if inner else None, TOL, src)
            rows.num(f"{tag} slot: J between the centers of its ends", J, outer[1] - inner[1] if inner else None, TOL, src)
            for end, hole in (("lower", inner), ("upper", outer)):
                rows.num(f"{tag} slot: K at its {end} end", K, hole[2][0] if hole and len(hole[2]) == 1 else None, TOL, src)
            removed += (disk(K) + J * K) * T
            continue
        hole = nearest(up, x, y)
        rows.num(f"{tag} hole: G / 2 from the middle of B", x, pick(hole, 0), TOL, src)
        rows.num(f"{tag} hole: F / 2 from the bore axis", y, pick(hole, 1), TOL, src)
        rows.num(f"{tag} hole: K", K, hole[2][0] if hole and len(hole[2]) == (2 if part.cast else 1) else None, TOL, src)
        removed += disk(K) * T
        if part.cast:
            depth = DRAWING["head_depth"]
            rows.num(f"{tag} hole: J counterbore", J, hole[2][1] if hole and len(hole[2]) == 2 else None, TOL, src)
            seat = at([f for f in seats if f[0][2] < T - .01], x, y)
            rows.num(f"{tag} hole: J counterbore depth (2)", depth, T - seat[0][2] if seat else None, TOL, src, "from the front of the flange")
            removed += (disk(J) - disk(K)) * depth
    for b in (-1, 1) if dowels else ():
        hole, tag = nearest(up, 0, b * s["F"] / 2), f"{ARM[b]} dowel hole"
        rows.num(f"{tag}: middle of B", 0, pick(hole, 0), TOL, src)
        rows.num(f"{tag}: F / 2 from the bore axis", b * s["F"] / 2, pick(hole, 1), TOL, src)
        rows.num(f"{tag}: P", s["P"], hole[2][0] if hole and len(hole[2]) == 1 else None, TOL, src)
        removed += disk(s["P"]) * T
    return removed


def flange_corners(rows, part, faces, corners, place, src):
    s, c = part.spec, DRAWING["corner_c"]
    for a, b in corners:
        found = [f[0] for f in flats(faces, [a * math.sqrt(.5), b * math.sqrt(.5), 0])]
        mid = found[0] if len(found) == 1 else None
        rows.num(f"{place[a, b]} corner: C1 along B", c, s["B"] - 2 * a * mid[0] if mid else None, TOL, src)
        rows.num(f"{place[a, b]} corner: C1 along A", c, s["A"] - 2 * b * mid[1] if mid else None, TOL, src)
    return 4 * c * c / 2 * s["T"]


def mounting_threads(rows, part, faces, up, threads, corners, place, src):
    """The threads M of the block types. Their depth is not printed: it is shown, never compared. Returns the volume of the bores as measured."""
    s, floors = part.spec, flats(faces, [0, 0, -1])
    rows.eq("hole axes in the mounting face", 4, len(up), src)
    removed = 0
    for a, b in corners:
        x, y, tag = a * s["S2"] / 2, b * s["S1"] / 2, f"{place[a, b]} mounting thread"
        hole = nearest(up, x, y)
        rows.num(f"{tag}: S2 / 2 from the middle of B", x, pick(hole, 0), TOL, src)
        rows.num(f"{tag}: S1 / 2 from the bore axis", y, pick(hole, 1), TOL, src)
        mine = [t for t in threads if math.hypot(t[0] - x, t[1] - y) < .02]
        rows.eq(f"{tag}: M", f"M{s['M']}", ", ".join(str(t[2]) for t in mine), src)
        rows.num(f"{tag}: from the mounting face", 0, mine[0][3] if len(mine) == 1 else None, .01, src)
        floor = at([f for f in floors if f[0][2] > .01], x, y)
        deep = floor[0][2] if floor else None
        why = "scaled from the drawing, which gives no number; never checked"
        rows.gap(f"{tag}: depth of M", part.scaled["thread_depth"], mine[0][4] if len(mine) == 1 else None, src, why)
        rows.gap(f"{tag}: depth of its drill", part.scaled["drill_depth"], deep, src, why)
        rows.gap(f"{tag}: tap drill of M", THREADS[str(s["M"])]["pilot"], hole[2][0] if hole else None, "S2 2019 US p.2409",
                 "derived, appearance; never checked")
        removed += (deep or 0) * disk(hole[2][0] if hole else 0)
    return removed


def declared(rows, part, src):
    s, kind = part.spec, part.kind
    items = [("D tolerance", f"+{s['D_upper']:g}/0 mm (H7)"), ("h tolerance", "+-0.1 mm")]
    if part.cast:
        items += [(f"{letter} tolerance, as cast (CT12)", f"+-{casting_tolerance(s[letter]):g} mm") for letter in "ABLET"]
        items += [("draft and casting radii", "drawn, left out")]
    if part.design == DOWEL:
        items += [("P tolerance", f"+{s['P_upper']:g}/0 mm (H7)"), ("F / 2 tolerance of the dowel holes", "+-0.01 mm"), ("depth of the dowel holes", "not printed; modeled through the flange")]
    items += [("material", kind["material"]), ("surface treatment", kind["surface"]), ("accessories", kind["accessories"])]
    for name, value in items:
        rows.rows.append((GAP, name, value, "-", "", src, "DECLARED GAP: printed or drawn, stated or left out, not modeled"))


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.faces", "params": {"body": "Bracket"}},
                                  {"command": "model.threads", "params": {}}], out, "stand-bracket")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces, result[2]["threads"])
