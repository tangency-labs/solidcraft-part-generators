"""Spec check of an inserted pillow block or diamond flange unit against MISUMI 2019 US p.1050 and p.1051, read from data/ on its own (never the
design's tables).

Pillow blocks: the shaft axis is X, the set screw collar points to +X, the base is z = 0, L runs along Y, the bearing center is x = 0.
Diamond flanges: the shaft axis is Z, the collar points to +Z, the mounting face is z = 0, the ears run along Y.
Each letter is read from the feature its lines end at on the page, found by where that feature lies and never by the printed value.
Scaled and appearance values are never read here; they are listed as GAP rows.
"""
import math
import re

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .005
AXES = "xyz"
COARSE = {"3": ".5", "4": ".7", "5": ".8", "10": "1.5", "14": "2", "16": "2"}


def metric(name):
    """(diameter, pitch) of a designation; M4 and M4x0.7 are the same thread."""
    m = re.fullmatch(r"M([\d.]+)(?:x([\d.]+))?", str(name))
    return (float(m[1]), float(m[2] or COARSE.get(m[1], 0))) if m else None


def points(edge):
    out = [edge.get(k) for k in ("start", "mid", "end")]
    return out if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in out) else None


def across(point, center, axis):
    """Distance of a point from the line along an axis through a center."""
    return math.hypot(*(point[i] - center[i] for i in range(3) if i != axis))


def along(faces, axis):
    return [c for c in hole_cylinders(faces) if abs(c["axis"][axis]) > .9999]


def rings(edges, axis, center, radius):
    """Where the circular edges of a radius around a line lie along it."""
    out = []
    for edge in edges:
        at = points(edge)
        if at and all(abs(across(p, center, axis) - radius) < TOL for p in at) and max(p[axis] for p in at) - min(p[axis] for p in at) < TOL:
            out.append(at[0][axis])
    return out


def outer_corners(edges):
    """The upright edges at the two far ends along Y (the corners of the feet or ears): [(x, y, z low, z high)]."""
    upright = []
    for edge in edges:
        at = points(edge)
        if at and all(math.dist(p[:2], at[0][:2]) < TOL for p in at) and abs(at[0][2] - at[2][2]) > TOL:
            upright.append((at[0][0], at[0][1], min(at[0][2], at[2][2]), max(at[0][2], at[2][2])))
    far = max((abs(e[1]) for e in upright), default=0)
    return [e for e in upright if abs(abs(e[1]) - far) < TOL]


def _span(rows, name, spec, box, axis, src):
    low, high = spec
    rows.num(f"{name}: {AXES[axis]} from", low, box["min"][axis] if box else None, TOL, src)
    rows.num(f"{name}: {AXES[axis]} to", high, box["max"][axis] if box else None, TOL, src)


def _step(rows, name, spec, corners, src):
    """The foot or ear thickness, on the four upright corner edges."""
    rows.eq(f"{name}: upright corner edges", 4, len(corners), src)
    rows.num(f"{name}: lower end", 0, max((c[2] for c in corners), key=abs, default=None), TOL, src)
    worst = max((c[3] for c in corners), key=lambda z: abs(z - spec), default=None)
    rows.num(f"{name}: upper end", spec, worst, TOL, src, "the corner that is farthest off")


def _bearing(rows, part, faces, edges, src):
    """Bore D and its place, B, S and the collar side. Returns the axis, a point on it, the bearing center and the collar end."""
    axis = 2 if part.design == "pbt-diamond" else 0
    rounds = along(faces["Bearing"], axis)
    inner = min(rounds, key=lambda c: c["radius"], default=None)
    rows.num("D bearing bore", part.d, 2 * inner["radius"] if inner else None, TOL, src, "the smallest cylinder along the shaft")
    place = inner["origin"] if inner else [math.nan] * 3
    if axis == 2:
        rows.num("bore axis: x", 0, place[0], TOL, src)
        rows.num("bore axis: y", 0, place[1], TOL, src)
    else:
        rows.num("bore axis: y", 0, place[1], TOL, src)
        rows.num("H base to the shaft axis", part.height_h, place[2], TOL, src)
    outer = max((c["radius"] for c in rounds), default=0)
    ends = rings(edges["Bearing"], axis, place, inner["radius"]) if inner else []
    shell = rings(edges["Bearing"], axis, place, outer) if outer else []
    low, high = (min(ends), max(ends)) if ends else (None, None)
    center = (min(shell) + max(shell)) / 2 if shell else None
    have = None not in (low, high, center)
    if axis == 2:
        rows.num("A2 mounting face to the bearing center", part.center_z, center, TOL, src, "the middle of the outer ring")
        rows.num("A mounting face to the collar end", part.depth_a, high, TOL, src)
    else:
        rows.num("bearing center in the middle of the foot", 0, center, TOL, src, "the middle of the outer ring")
    side = f"{AXES[axis]}"
    rows.num("B inner ring width", part.ring_b, high - low if have else None, TOL, src)
    rows.num(f"S bearing center to the inner ring end away from the collar (-{side})", part.ring_s, center - low if have else None, TOL, src)
    rows.num(f"B - S bearing center to the collar end (+{side})", part.ring_b - part.ring_s, high - center if have else None, TOL, src)
    seat = [c for c in along(faces["Housing"], axis) if across(c["origin"], place, axis) < TOL and abs(c["radius"] - outer) < TOL]
    rows.eq("housing bore around the bearing, on the shaft axis", 1, len(seat), src)
    return axis, place, center, high


def _screws(rows, part, threads, axis, place, center, high, src):
    """The set screws: threads square to the shaft whose line meets it. Returns the threads left over."""
    screws, rest, outward = [], [], []
    others = [i for i in range(3) if i != axis]
    for t in threads:
        u, p = t["axis"], t["axis_point"]
        w = [p[i] - place[i] for i in others]
        square = abs(u[axis]) < 1e-4
        if square and abs(w[0] * u[others[1]] - w[1] * u[others[0]]) < TOL:
            screws.append(t)
            middle = (t["start"] + t["end"]) / 2
            outward.append([w[k] + u[i] * middle for k, i in enumerate(others)])
        else:
            rest.append(t)
    rows.eq("set screws", part.screws, len(screws), src)
    rows.true(f"set screw thread {part.m1}", bool(screws) and all(metric(t.get("designation")) == metric(part.m1) for t in screws), src,
              ", ".join(sorted({str(t.get("designation")) for t in screws})))
    rows.true(f"set screws in the collar (+{AXES[axis]} of the bearing center)", None not in (center, high) and bool(screws)
              and all(center < t["axis_point"][axis] < high for t in screws), src)
    # as seen from the collar: (right, up) is (y, z) on a pillow block and (x, y) on a flange
    up = [v for v in outward if abs(v[0]) < TOL and v[1] > TOL]
    rows.eq("set screws straight up (away from the base, or toward an ear)", 1, len(up), src)
    if part.screws == 2:
        rows.eq("set screws to the lower left seen from the collar", 1, sum(v[0] < -TOL and v[1] < -TOL for v in outward), src)
    if part.screws == 2 and part.page == "1050":
        angle = None
        if len(outward) == 2 and all(math.hypot(*v) > TOL for v in outward):
            (a, b), (c, d) = outward
            angle = math.degrees(math.acos(max(-1, min(1, (a * c + b * d) / math.hypot(a, b) / math.hypot(c, d)))))
        rows.num("angle between the set screws, degrees", 120, angle, .01, src)
    return rest


def _holes(rows, part, faces, src):
    """Round holes through the feet or ears, on L1."""
    found = [c for c in along(faces, 2) if abs(c["origin"][1]) > TOL]
    rows.eq("2-d holes", 2, len(found), src)
    for hole, sign in zip(sorted(found, key=lambda c: c["origin"][1]) if len(found) == 2 else (None, None), (-1, 1)):
        name = f"hole at y {'+' if sign > 0 else '-'}"
        rows.num(f"d {name}: diameter", part.hole_d, 2 * hole["radius"] if hole else None, TOL, src)
        rows.num(f"L1/2 {name}: y", sign * part.pitch_l1 / 2, hole["origin"][1] if hole else None, TOL, src)
        rows.num(f"{name}: x", 0, hole["origin"][0] if hole else None, TOL, src)


def _slots(rows, part, faces, src):
    """Slots: each has a round end of diameter d at either end; d1 is the distance over both."""
    found = along(faces, 2)
    rows.eq("round slot ends", 4, len(found), src)
    for sign in (-1, 1):
        name = f"slot at y {'+' if sign > 0 else '-'}"
        ends = sorted((c for c in found if c["origin"][1] * sign > 0), key=lambda c: c["origin"][1])
        a, b = ends if len(ends) == 2 else (None, None)
        rows.num(f"d {name}: width", part.slot_w, a["radius"] + b["radius"] if a else None, TOL, src)
        rows.num(f"d1 {name}: length along L", part.slot_l, b["origin"][1] - a["origin"][1] + a["radius"] + b["radius"] if a else None, TOL, src)
        rows.num(f"L1/2 {name}: middle", sign * part.pitch_l1 / 2, (a["origin"][1] + b["origin"][1]) / 2 if a else None, TOL, src)
        rows.num(f"{name}: x", 0, max((c["origin"][0] for c in ends), key=abs, default=None), TOL, src)


def _tapped(rows, part, threads, faces, edges, src):
    """PDB: tapped holes that open at the base only."""
    bores = [c for c in along(faces, 2) if abs(c["origin"][1]) > TOL]
    rows.eq("2-M holes in the base", 2, len(bores), src)
    for hole, sign in zip(sorted(bores, key=lambda c: c["origin"][1]) if len(bores) == 2 else (None, None), (-1, 1)):
        name = f"base hole at y {'+' if sign > 0 else '-'}"
        levels = rings(edges, 2, hole["origin"], hole["radius"]) if hole else []
        rows.num(f"{name}: opens at the base", 0, min(levels, default=None), TOL, src)
        rows.true(f"{name}: closed below the shaft bore, at least l deep", bool(levels)
                  and part.thread_l - TOL < max(levels) < part.height_h - part.d / 2, src, f"{max(levels):g}" if levels else "")
    rows.eq("2-M threads in the base", 2, len(threads), src)
    for t, sign in zip(sorted(threads, key=lambda t: t["axis_point"][1]) if len(threads) == 2 else (None, None), (-1, 1)):
        name = f"base thread at y {'+' if sign > 0 else '-'}"
        rows.true(f"M {name}: {part.tap_m}, upright", bool(t) and metric(t.get("designation")) == metric(part.tap_m) and abs(t["axis"][2]) > .9999, src)
        reach = sorted(t["axis_point"][2] + t["axis"][2] * t[k] for k in ("start", "end")) if t else (None, None)
        rows.num(f"L1/2 {name}: y", sign * part.pitch_l1 / 2, t["axis_point"][1] if t else None, TOL, src)
        rows.num(f"{name}: x", 0, t["axis_point"][0] if t else None, TOL, src)
        rows.num(f"{name}: starts at the base", 0, reach[0], .01, src)
        rows.num(f"l {name}: end of the thread", part.thread_l, reach[1], .01, src)


def _pillow(rows, part, box, faces, edges, src):
    _span(rows, "L overall length", (-part.length_l / 2, part.length_l / 2), box, 1, src)
    _span(rows, "base to H1 housing top", (0, part.height_h1), box, 2, src)
    corners = outer_corners(edges)
    _step(rows, "t foot thickness", part.foot_t, corners, src)
    xs = [c[0] for c in corners]
    rows.num("A foot depth along the shaft: x from", -part.depth_a / 2, min(xs, default=None), TOL, src)
    rows.num("A foot depth along the shaft: x to", part.depth_a / 2, max(xs, default=None), TOL, src)


def _diamond(rows, part, box, faces, edges, src):
    _span(rows, "L overall length", (-part.length_l / 2, part.length_l / 2), box, 1, src)
    _span(rows, "W round flange", (-part.width_w / 2, part.width_w / 2), box, 0, src)
    _span(rows, "mounting face to A1 housing front", (0, part.depth_a1), box, 2, src)
    _step(rows, "t flange thickness", part.flange_t, outer_corners(edges), src)
    reach = box["max"][0] if box else 0
    level = rings(edges, 2, (0, 0, 0), reach)
    rows.num("W ends at the flange front, not at the housing front", part.flange_t, max(level, default=None), TOL, src)


NEVER = (("cast contour, fillets, recesses and grease nipple", "not printed"),
         ("housing depth and width, pad width, raised housing diameter and ear width", "scaled from the drawing"),
         ("bearing outside diameter, outer ring width and inner ring outside diameter", "scaled from the drawing"),
         ("balls, cage, seals and spherical seat", "not printed"),
         ("set screw position along the shaft and turned position", "scaled or as drawn"),
         ("tap drill diameters and thread form", "not printed; cosmetic threads"))
EXTRA = {"ring": (("through hole of the eccentric ring", "left out, no size printed"),),
         "p1051": (("angle between the set screws", "drawn 135 degrees, not printed"),),
         "PDB": (("drill runout behind the base threads", "left out, no size printed"),),
         "slot": (("shape of the slot ends", "no view from above; round ends assumed"),)}


def evaluate(part, measurement, faces, edges, threads):
    """`faces` and `edges`: body name -> model.faces / model.edges reply list; `threads`: the model.threads reply list."""
    rows = Rows()
    src = f"S1 2019 US p.{part.page}"
    found = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", "Bearing, Housing", ", ".join(sorted(str(n) for n, b in found.items() if b.get("closed"))), src)
    box = found.get("Housing", {}).get("bbox")
    (_diamond if part.design == "pbt-diamond" else _pillow)(rows, part, box, faces["Housing"], edges["Housing"], src)
    axis, place, center, high = _bearing(rows, part, faces, edges, src)
    rest = _screws(rows, part, threads, axis, place, center, high, src)
    if part.part_type == "PDB":
        _tapped(rows, part, rest, faces["Housing"], edges["Housing"], src)
    else:
        rows.eq("other threads", 0, len(rest), src)
        (_slots if part.design == "pbt-slotted" else _holes)(rows, part, faces["Housing"], src)
    extra = EXTRA["ring"] if part.eccentric else EXTRA["p1051"] if part.page == "1051" else ()
    for name, why in NEVER + extra + EXTRA.get(part.part_type, ()) + (EXTRA["slot"] if part.design == "pbt-slotted" else ()):
        rows.rows.append((GAP, name, why, "-", "", src, "appearance, approximate; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    bodies = ("Housing", "Bearing")
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}]
    commands += [{"command": f"model.{what}", "params": {"body": b}} for what in ("faces", "edges") for b in bodies]
    result = run_measure(design, commands, out, "pillow-block")
    faces = {b: _reply(result[2 + i], "faces") for i, b in enumerate(bodies)}
    edges = {b: _reply(result[4 + i], "edges") for i, b in enumerate(bodies)}
    return evaluate(part, result[0], faces, edges, _reply(result[1], "threads"))
