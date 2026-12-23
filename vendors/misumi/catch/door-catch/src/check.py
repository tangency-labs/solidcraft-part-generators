"""Spec check of an inserted catch against MISUMI 2019 US p.3270, read from data/ on its own (never the design's tables).

MGCC: x along the length, y from the back face (0) to the magnet face, z up from the underside; the plate lies beyond the magnet face.
MGCCU: x along the length, y across, z from the back of the body (0) to the back of the plate. JMCG: x from the rear edge of the female
piece toward the door, y across, z up from the cabinet face. Every row measures signed positions on the body it belongs to, so a mirrored
catch, swapped bodies or swapped letters fail. Values come from faces, edges and bounding boxes, never from the recipe's parameters. No size of
data/appearance.csv is compared: each is listed as a GAP row, shown and not counted.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .005
AXES = "xyz"


def holes(part):
    """body -> {name: (axis, the two other coordinates, radius)} of every cylindrical face of printed radius. MGCC and JMCG only; the MGCCU
    arcs of unprinted radius are in `arcs`. z of the JMCG male piece counts from its own underside."""
    s, out = part.size, {body: {} for body in part.bodies}
    a, b = part.bodies
    if part.family == "mgcc":
        for side, sign in (("left", -1), ("right", 1)):
            x = sign * s["ear_pitch"] / 2
            out[a][f"{side} wall hole"] = (1, (x, s["hole_h"]), s["ear_hole"] / 2)
            out[a][f"{side} slot end"] = (2, (x, s["slot_c"]), s["slot_w"] / 2)
    elif part.family == "mgccu":
        for body in part.bodies:
            for side, sign in (("left", -1), ("right", 1)):
                out[body][f"{side} screw hole"] = (2, (sign * s["pitch"] / 2, 0), s["slot_l"] / 2)
    else:
        half = (s["d1_l"] - s["d1_w"]) / 2
        for side, sign in (("left", -1), ("right", 1)):
            y = sign * s["b_pitch"] / 2
            out[a][f"{side} slot, rear end"] = (2, (s["e_pos"] - half, y), s["d1_w"] / 2)
            out[a][f"{side} slot, front end"] = (2, (s["e_pos"] + half, y), s["d1_w"] / 2)
            out[b][f"{side} door screw hole"] = (0, (sign * s["h_pitch"] / 2, s["strike_h"] / 2), s["d2"] / 2)
    return out


def arcs(part):
    """body -> {name: test(axis, the two other coordinates, radius)}: arcs of unprinted radius, held only by the printed size they reach."""
    s, out = part.size, {body: {} for body in part.bodies}
    if part.family != "mgccu":
        return out

    def end(sign):
        return lambda axis, at, r: (axis == 2 and abs(at[1]) <= TOL and sign * at[0] > 0
                                    and abs(sign * at[0] + r - s["len"] / 2) <= TOL)

    def corner(sign, way):
        return lambda axis, at, r: (axis == 2 and abs(at[0] - sign * s["pitch"] / 2) <= TOL and way * at[1] > 0
                                    and abs(way * at[1] + r - s["rec_w"] / 2) <= TOL)

    for body in part.bodies:
        for side, sign in (("left", -1), ("right", 1)):
            out[body][f"{side} rounded end reaches the length"] = end(sign)
            for text, way in (("upper", 1), ("lower", -1)):
                out[body][f"{side} screw recess, {text} corner meets the recess wall"] = corner(sign, way)
    return out


def planes(part):
    """body -> {name: (unit normal up to its sign, signed distance from the origin along it)}."""
    s, out = part.size, {body: {} for body in part.bodies}
    a, b = part.bodies

    def flat(body, name, axis, at):
        out[body][name] = (tuple(1 if i == axis else 0 for i in range(3)), at)

    if part.family == "mgcc":
        flat(a, "back face", 1, 0)
        flat(a, "magnet face at 15", 1, s["depth"])
        flat(a, "top of the block", 2, s["body_h"])
        flat(a, "top of the ears", 2, s["ear_h"])
        flat(a, "wall thickness", 1, s["wall_t"])
        flat(a, "foot depth", 1, s["foot_d"])
        flat(a, "foot thickness", 2, s["foot_t"])
        for side, sign in (("left", -1), ("right", 1)):
            flat(a, f"{side} side of the block", 0, sign * s["body_l"] / 2)
            flat(a, f"{side} slot wall, outer", 0, sign * (s["ear_pitch"] + s["slot_w"]) / 2)
            flat(a, f"{side} slot wall, inner", 0, sign * (s["ear_pitch"] - s["slot_w"]) / 2)
        flat(b, "plate on the magnet face", 1, s["depth"])
        flat(b, "plate outer face", 1, s["depth"] + s["plate_t"])
    elif part.family == "mgccu":
        for body, up in ((a, True), (b, False)):
            at = lambda z: z if up else s["closed"] - z
            flat(body, "back face", 2, at(0))
            flat(body, "raised face", 2, at(s["high"]))
            flat(body, "floor of the screw recesses", 2, at(s["low"]))
            run, rise = s["len"] / 2 - s["flat_l"] / 2, s["high"] - s["low"]
            length = math.hypot(run, rise)
            for side, sign in (("left", -1), ("right", 1)):
                normal = (sign * rise / length, 0, (1 if up else -1) * run / length)
                point = (sign * s["flat_l"] / 2, 0, at(s["high"]))
                out[body][f"{side} sloped face"] = (normal, sum(n * p for n, p in zip(normal, point)))
                flat(body, f"{side} screw hole, inner flat", 0, sign * (s["pitch"] - s["slot_w"]) / 2)
                flat(body, f"{side} screw hole, outer flat", 0, sign * (s["pitch"] + s["slot_w"]) / 2)
                flat(body, f"{side} recess wall", 1, sign * s["rec_w"] / 2)
                flat(body, f"{side} recess end at the raised face", 0, sign * s["flat_l"] / 2)
    else:
        flat(a, "underside", 2, 0)
        flat(a, "lug thickness L", 2, s["l_t"])
        flat(a, "female height", 2, s["height"])
        flat(a, "rear edge", 0, 0)
        flat(a, "lug depth", 0, s["base_d"])
        flat(b, "face on the door, 21.5 from the rear edge", 0, s["total"])
        flat(b, "flange thickness", 0, s["total"] - s["strike_t"])
        flat(b, "underside of the flange", 2, 0)
        flat(b, "top of the flange", 2, s["strike_h"])
    return out


def boxes(part):
    """body -> ([low x, y, z], [high x, y, z]); None where the side is not printed. z of the JMCG male piece counts from its underside."""
    s = part.size
    a, b = part.bodies
    if part.family == "mgcc":
        mid = s["body_h"] / 2
        return {a: ([-s["ear_span"] / 2, 0, 0], [s["ear_span"] / 2, s["depth"], s["body_h"]]),
                b: ([-s["plate_l"] / 2, s["depth"], mid - s["plate_w"] / 2], [s["plate_l"] / 2, s["depth"] + s["plate_t"], mid + s["plate_w"] / 2])}
    if part.family == "mgccu":
        x, y = s["len"] / 2, s["wid"] / 2
        return {a: ([-x, -y, 0], [x, y, s["high"]]), b: ([-x, -y, s["closed"] - s["high"]], [x, y, s["closed"]])}
    return {a: ([0, -s["a_w"] / 2, 0], [None, s["a_w"] / 2, s["height"]]),
            b: ([s["total"] - s["tip"], -s["g_w"] / 2, 0], [s["total"], s["g_w"] / 2, s["strike_h"]])}


def unprinted(part):
    """What the model shows at an unprinted size."""
    return {"mgcc": ["ear corners, plate corner chamfers and the magnet"],
            "mgccu": ["radius of the rounded ends", "radius of the screw recess corners", "corner rounds, magnet and plastic coat"],
            "jmcg": ["jaws and tongue inside the printed envelope", "height of the male piece above the cabinet face"]}[part.family]


def circle(edge):
    """(center, radius) of a circular edge, full or partial, from its start, middle and end points; None for a line."""
    p, q, r = (edge.get(k) for k in ("start", "mid", "end"))
    if not (p and q and r):
        return None
    if math.dist(p, r) < 1e-6:
        return [(x + y) / 2 for x, y in zip(p, q)], math.dist(p, q) / 2
    u, v = [y - x for x, y in zip(p, q)], [y - x for x, y in zip(p, r)]
    uu, vv, uv = (sum(x * y for x, y in zip(s, o)) for s, o in ((u, u), (v, v), (u, v)))
    det = uu * vv - uv * uv
    if det <= 1e-12 * uu * vv:
        return None
    s, o = (uu * vv - vv * uv) / (2 * det), (uu * vv - uu * uv) / (2 * det)
    center = [x + s * y + o * z for x, y, z in zip(p, u, v)]
    return center, math.dist(center, p)


def _same_plane(face, normal, offset):
    n, c = face.get("plane_normal"), face.get("centroid")
    if not (n and c):
        return False
    dot = sum(x * y for x, y in zip(n, normal))
    return abs(abs(dot) - 1) < 1e-6 and abs(sum(x * y for x, y in zip(normal, c)) - offset) <= TOL


def _cylinder(c):
    axis = max(range(3), key=lambda i: abs(c["axis"][i]))
    return axis, tuple(c["origin"][i] for i in range(3) if i != axis), c["radius"]


def _matches(a, b):
    return a[0] == b[0] and abs(a[2] - b[2]) <= TOL and math.dist(a[1], b[1]) <= TOL


def evaluate(part, measurement, faces, edges):
    """`faces`, `edges`: body name -> reply list of model.faces and model.edges."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(sorted(part.bodies)), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    want_holes, want_planes, want_arcs = holes(part), planes(part), arcs(part)
    for name, (low, high) in boxes(part).items():
        box = bodies.get(name, {}).get("bbox") or {"min": [None] * 3, "max": [None] * 3}
        rise = 0                                     # how far this body's z = 0 lies above the model's: unprinted, so measured
        if part.family == "jmcg" and name == part.bodies[1] and box["min"][2] is not None:
            rise = box["min"][2]
        for i, axis in enumerate(AXES):
            shift = rise if i == 2 else 0
            for text, want, got in (("lowest", low[i], box["min"][i]), ("highest", high[i], box["max"][i])):
                if want is not None and not (rise and text == "lowest" and i == 2):
                    rows.num(f"{name}: {text} {axis}", want, None if got is None else got - shift, TOL, src)
        found = [_cylinder(c) for c in hole_cylinders(faces.get(name, []))]
        found = [(n, (at[0], at[1] - rise) if n == 0 else at, r) for n, at, r in found]
        for label, want in want_holes[name].items():
            here = [c for c in found if _matches(c, want)]
            rows.true(f"{name}: {label}", bool(here), src,
                      f"radius {want[2]:g} along {AXES[want[0]]} at {want[1][0]:g}, {want[1][1]:g}")
        for label, holds in want_arcs[name].items():
            rows.true(f"{name}: {label}", any(holds(*c) for c in found), src)
        extra = [c for c in found if not any(_matches(c, want) for want in want_holes[name].values())
                 and not any(holds(*c) for holds in want_arcs[name].values())]
        rows.eq(f"{name}: no other round face", 0, len(extra), src)
        for label, (normal, offset) in want_planes[name].items():
            at = offset + rise * normal[2]
            rows.true(f"{name}: {label}", any(_same_plane(f, normal, at) for f in faces.get(name, [])), src, f"at {offset:g}")
    if part.family == "mgcc":
        s, name = part.size, part.bodies[1]
        rings = [c for c in map(circle, edges.get(name, [])) if c]
        for side, sign in (("left", -1), ("right", 1)):
            for text, y, d in (("3.5 on the magnet face", s["depth"], s["plate_hole"]),
                               ("6.7 countersink on the outer face", s["depth"] + s["plate_t"], s["sink_d"])):
                spot = (sign * s["plate_pitch"] / 2, y, s["body_h"] / 2)
                got = [2 * r for center, r in rings if math.dist(center, spot) <= TOL]
                rows.num(f"{name}: {side} hole {text}", d, got[0] if got else None, .01, src)
    for label in unprinted(part):
        rows.rows.append((GAP, label, "not printed", "-", "", src, "appearance, approximate; never checked"))
    return rows


def _reply(result, key):
    return (result[0] if isinstance(result, list) else result).get(key, [])


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}]
    commands += [{"command": f"model.{what}", "params": {"body": n}} for n in part.bodies for what in ("faces", "edges")]
    result = run_measure(design, commands, out, "door-catch")
    faces = {n: _reply(result[1 + 2 * i], "faces") for i, n in enumerate(part.bodies)}
    edges = {n: _reply(result[2 + 2 * i], "edges") for i, n in enumerate(part.bodies)}
    return evaluate(part, result[0], faces, edges)
