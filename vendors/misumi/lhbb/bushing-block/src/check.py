"""Spec check of an inserted linear bushing block against MISUMI 2019 US p.400 and p.375, read from data/ on its own (never the design's tables).

The bore lies along X and its axis is the X axis, the block centered at x = 0. The mounting face of the drawing (the top of the end view) is at
z = +h; the datum side face, opposite the grease fitting, at y = -W/2; the fitting on +y. Long blocks have the fitting P toward -x from the
middle holes: seen from the fitting side with the mounting face up, to the right, as the side view draws it. Every letter is measured on
the feature its extension lines end at, on each side of the section by itself.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 2e-3
BODIES = ("Block", "Bushing1", "Bushing2", "GreaseFitting")
SIDES = (("-Y", -1), ("+Y", 1))


def points(edge):
    found = [edge.get(k) for k in ("start", "mid", "end")]
    return found if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in found) else []


def near(a, b, tol=TOL):
    return abs(a - b) <= tol


def corners(edges, x):
    """The (y, z) ends of the straight edges that lie in the end face at x."""
    out = []
    for edge in edges:
        found = points(edge)
        if not found or any(not near(p[0], x) for p in found):
            continue
        start, mid, end = found
        if math.dist([(a + b) / 2 for a, b in zip(start, end)], mid) > TOL:
            continue                                    # an arc: the bore or a hole
        out += [(start[1], start[2]), (end[1], end[2])]
    return out


def circles(edges, x, y, radius):
    """The heights of the circular edges about the vertical axis through (x, y) with this radius."""
    heights = set()
    for edge in edges:
        found = points(edge)
        if found and max(math.dist(found[0], p) for p in found) > TOL and all(near(math.hypot(p[0] - x, p[1] - y), radius) for p in found) \
                and all(near(p[2], found[0][2]) for p in found):
            heights.add(round(found[0][2], 3))
    return sorted(heights)


def section(part):
    """The corners of the end face on one side as (distance from the middle, height), from the mounting face down."""
    half, side, root = part.width / 2, part.width / 2 - part.chamfer, part.boss_w / 2
    top, low = part.h, part.h - part.height
    wing = part.h - part.wing_h
    return [(part.recess_w / 2 - part.recess_d, top - part.recess_d), (part.recess_w / 2, top), (side, top), (half, top - part.chamfer),
            (half, top - part.step_h), (side, top - part.step_h - part.chamfer), (side, wing), (root, wing), (root - (wing - low), low)]


def volume(part):
    """The nominal volume of the block in mm3: the section along L, less the bushing seat and the mounting holes."""
    ring = section(part) + [(0, part.h - part.height), (0, part.h - part.recess_d)]
    half = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))) / 2
    hole = math.pi / 4 * (part.tap_d**2 * part.tap_l + part.drill_d**2 * (part.wing_h - part.tap_l))
    return (2 * half - math.pi * part.bush_d**2 / 4) * part.length - part.holes * hole


def evaluate(part, measurement, faces, edges, threads):
    """faces: {body: model.faces}; edges: the Block's model.edges; threads: model.threads."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bush_src = "S2 2019 US p.375"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(sorted(BODIES)), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    box = lambda name, end, axis: (bodies.get(name, {}).get("bbox") or {}).get(end, [None] * 3)[axis]
    extent = lambda name, axis: None if box(name, "max", axis) is None else box(name, "max", axis) - box(name, "min", axis)

    rows.num("L length along the bore", part.length, extent("Block", 0), TOL, src)
    rows.num("L centered on x = 0", -part.length / 2, box("Block", "min", 0), TOL, src)
    rows.num("h mounting face above the bore axis", part.h, box("Block", "max", 2), TOL, src, "printed h ±0.02")
    rows.num("H overall height", part.height, extent("Block", 2), TOL, src)
    rows.num("W/2 datum side face from the bore axis", -part.width / 2, box("Block", "min", 1), TOL, src, "printed W/2 ±0.02; the side opposite the fitting")
    rows.num("W width", part.width, extent("Block", 1), TOL, src)

    def about_x(name):
        return sorted({round(c["radius"], 4) for c in hole_cylinders(faces.get(name, []))
                       if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < TOL})
    seat = about_x("Block")
    rows.num("bushing seat diameter, D of the bushing, on the bore axis", part.bush_d, 2 * seat[0] if len(seat) == 1 else None, TOL, bush_src)

    ends = [corners(edges, sign * part.length / 2) for sign in (-1, 1)]
    for end_name, found in zip(("-X", "+X"), ends):
        for side_name, sign in SIDES:
            mine = sorted({(round(sign * y, 4), round(z, 4)) for y, z in found if sign * y > TOL})
            where = f"{side_name} side, {end_name} end"
            top = [p for p in mine if near(p[1], part.h)]
            inner, outer = (top[0][0], top[-1][0]) if len(top) == 2 else (None, None)
            rows.num(f"(A) top recess width, {where}", part.recess_w, None if inner is None else 2 * inner, TOL, src)
            floor = [p for p in mine if near(p[1], part.h - part.recess_d)]
            rows.num(f"(B) top recess depth, {where}", part.recess_d, part.h - floor[0][1] if floor else None, TOL, src)
            rows.num(f"(B) recess side at 45 degrees, {where}", part.recess_w / 2 - part.recess_d, floor[0][0] if floor else None, TOL, src,
                     "angle measured from the drawing")
            rows.num(f"C top corner chamfer across, {where}", part.chamfer, None if outer is None else part.width / 2 - outer, TOL, src)
            full = sorted(z for y, z in mine if near(y, part.width / 2))
            rows.num(f"C top corner chamfer down, {where}", part.chamfer, part.h - full[-1] if len(full) == 2 else None, TOL, src)
            rows.num(f"(H2) full width depth, {where}", part.step_h, part.h - full[0] if len(full) == 2 else None, TOL, src)
            wing = part.h - part.wing_h
            inset = [z for y, z in mine if near(y, part.width / 2 - part.chamfer) and z < part.h - part.chamfer - TOL]
            rows.num(f"side step C below H2, {where}", part.step_h + part.chamfer, part.h - max(inset) if inset else None, TOL, src,
                     "the step inward is drawn like C; no letter of its own")
            rows.num(f"(H1) lower flange face, {where}", part.wing_h, part.h - min(inset) if inset else None, TOL, src)
            root = [y for y, z in mine if near(z, wing) and y < part.width / 2 - part.chamfer - TOL]
            tip = [y for y, z in mine if near(z, part.h - part.height)]
            rows.num(f"lower boss width at its root, {where}", part.boss_w, 2 * root[0] if len(root) == 1 else None, .002, src,
                     "measured from the drawing; not a printed dimension")
            rows.num(f"lower boss width at the bottom, {where}", part.boss_w - 2 * (part.height - part.wing_h), 2 * tip[0] if len(tip) == 1 else None,
                     TOL, src, "45 degree sides, measured from the drawing")

    drill = [c for c in hole_cylinders(faces.get("Block", [])) if abs(c["axis"][2]) > .999999]
    for radius, label in ((part.drill_d / 2, "d hole"), (part.tap_d / 2, f"{part.thread} tap drill")):
        found = [c for c in drill if near(c["radius"], radius)]
        rows.eq(f"{label}: number", part.holes, len(found), src)
    middle = [0.0] if part.holes == 6 else []
    stations = [-part.pitch / 2] + middle + [part.pitch / 2]
    for x in stations:
        for side_name, sign in SIDES:
            y = sign * part.pitch_w / 2
            name = f"hole at x {x:g}, {side_name}"
            at = {c["radius"]: c for c in drill if near(c["origin"][0], x) and near(c["origin"][1], y)}
            rows.eq(f"{name}: L1 and W1 place, d hole and tap drill", 2, len(at), src)
            rows.true(f"{name}: d from the face H1 up to ell", circles(edges, x, y, part.drill_d / 2)
                      == sorted(round(v, 3) for v in (part.h - part.wing_h, part.h - part.tap_l)), src)
            rows.true(f"{name}: tap drill from ell to the mounting face", circles(edges, x, y, part.tap_d / 2)
                      == sorted(round(v, 3) for v in (part.h - part.tap_l, part.h)), src)
            mine = [t for t in threads if near(t["axis_point"][0], x) and near(t["axis_point"][1], y)]
            rows.eq(f"{name}: thread", part.thread, ", ".join(t.get("designation", "") for t in mine), src)
            reach = sorted(t["axis_point"][2] + t["axis"][2] * t[k] for t in mine[:1] for k in ("start", "end"))
            rows.num(f"{name}: thread ell deep", part.tap_l, reach[1] - reach[0] if reach else None, .01, src)
            rows.num(f"{name}: thread from the mounting face", part.h, reach[1] if reach else None, .01, src)
    rows.eq("threads in the part", part.holes, len(threads), src)

    for name, start in (("Bushing1", -part.length / 2), ("Bushing2", part.length / 2 - part.bush_l)):
        radii = about_x(name)
        rows.num(f"{name}: dr shaft bore", part.dr, 2 * radii[0] if len(radii) == 2 else None, TOL, src)
        rows.num(f"{name}: D outside diameter", part.bush_d, 2 * radii[1] if len(radii) == 2 else None, TOL, bush_src)
        rows.num(f"{name}: L length", part.bush_l, extent(name, 0), TOL, bush_src)
        rows.num(f"{name}: flush with its end face", start, box(name, "min", 0), TOL, src, "appearance: the page prints no place for the bushings")

    fit = lambda axis, a, b: None if box("GreaseFitting", a, axis) is None else (box("GreaseFitting", a, axis) + box("GreaseFitting", b, axis)) / 2
    tip = box("GreaseFitting", "max", 1)
    rows.num("N grease fitting beyond the side face, opposite the datum side", part.fitting_n, None if tip is None else tip - part.width / 2, TOL, src)
    rows.num("P grease fitting from the middle, toward -x" if part.style == "long" else "grease fitting in the middle of L",
             -part.offset_p, fit(0, "min", "max"), TOL, src)
    rows.num("grease fitting at the height of the bore axis", 0, fit(2, "min", "max"), TOL, src, "as drawn; not a printed dimension")

    want = volume(part)
    rows.num("block volume of the nominal shape", want, bodies.get("Block", {}).get("volume_mm3"), want * 1e-4, src,
             "derived from the values above; mm3")
    for name, spec, why in (("thread helix and countersinks", part.thread, "cosmetic thread on a tap drill; countersinks not drawn"),
                            ("bushing inside", part.bushing, "a plain sleeve; balls, retainers, seals and rings not drawn"),
                            ("grease fitting shape", "M6", "a plain cylinder"),
                            ("end face chamfers", "no size", "not drawn")):
        rows.rows.append((GAP, name, spec, "-", "", src, why + "; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}] + [{"command": "model.faces", "params": {"body": n}} for n in BODIES] \
        + [{"command": "model.edges", "params": {"body": "Block"}}, {"command": "model.threads", "params": {}}]
    result = run_measure(design, commands, out, "bushing-block")
    faces = {n: _reply(r, "faces") for n, r in zip(BODIES, result[1:])}
    return evaluate(part, result[0], faces, _reply(result[-2], "edges"), _reply(result[-1], "threads"))
