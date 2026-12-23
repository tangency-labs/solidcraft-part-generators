"""Spec check of an inserted catch against MISUMI 2019 US p.3270, read from data/ on its own (never the design's tables).

MGCC: x along the length, y from the back face (0) to the magnet face, z up from the underside; the plate lies beyond the magnet face.
MGCCU: x along the length, y across, z from the back of the body (0) to the back of the plate. JMCG: x from the rear edge of the female
piece toward the door, y across, z up from the cabinet face. Every row measures signed positions on the body it belongs to, so a mirrored
catch, swapped bodies or swapped letters fail. Values come from faces, edges and bounding boxes, never from the recipe's parameters.
"""
import math

from runtime.check import Rows, hole_cylinders, run_measure

from .catalogue import APPEARANCE

TOL = .005
AXES = "xyz"


def holes(part):
    """body -> {name: (axis, the two other coordinates, radius)} of every cylindrical face."""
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
                tip = s["len"] / 2
                over, back = s["wid"] / 2, APPEARANCE["end_set"]
                r = (back * back + over * over) / (2 * back)
                out[body][f"{side} rounded end"] = (2, (sign * (tip - r), 0), r)
                corner = APPEARANCE["recess_r"]          # read from the drawn curves, not printed
                for end, way in (("upper", 1), ("lower", -1)):
                    out[body][f"{side} screw recess, {end} corner"] = (2, (sign * s["pitch"] / 2, way * (s["rec_w"] / 2 - corner)), corner)
                out[body][f"{side} screw hole"] = (2, (sign * s["pitch"] / 2, 0), s["slot_l"] / 2)
    else:
        half = (s["d1_l"] - s["d1_w"]) / 2
        for side, sign in (("left", -1), ("right", 1)):
            y = sign * s["b_pitch"] / 2
            out[a][f"{side} slot, rear end"] = (2, (s["e_pos"] - half, y), s["d1_w"] / 2)
            out[a][f"{side} slot, front end"] = (2, (s["e_pos"] + half, y), s["d1_w"] / 2)
            out[b][f"{side} door screw hole"] = (0, (sign * s["h_pitch"] / 2, APPEARANCE["strike_z"] + s["strike_h"] / 2), s["d2"] / 2)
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
        flat(b, "underside of the flange", 2, APPEARANCE["strike_z"])
        flat(b, "top of the flange", 2, APPEARANCE["strike_z"] + s["strike_h"])
    return out


def boxes(part):
    """body -> ([low x, y, z], [high x, y, z])."""
    s = part.size
    a, b = part.bodies
    if part.family == "mgcc":
        mid = s["body_h"] / 2
        return {a: ([-s["ear_span"] / 2, 0, 0], [s["ear_span"] / 2, s["depth"], s["body_h"]]),
                b: ([-s["plate_l"] / 2, s["depth"], mid - s["plate_w"] / 2], [s["plate_l"] / 2, s["depth"] + s["plate_t"], mid + s["plate_w"] / 2])}
    if part.family == "mgccu":
        x, y = s["len"] / 2, s["wid"] / 2
        return {a: ([-x, -y, 0], [x, y, s["high"]]), b: ([-x, -y, s["closed"] - s["high"]], [x, y, s["closed"]])}
    z = APPEARANCE["strike_z"]
    return {a: ([0, -s["a_w"] / 2, 0], [APPEARANCE["jaw_x1"], s["a_w"] / 2, s["height"]]),
            b: ([s["total"] - s["tip"], -s["g_w"] / 2, z], [s["total"], s["g_w"] / 2, z + s["strike_h"]])}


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
    want_holes, want_planes = holes(part), planes(part)
    for name, (low, high) in boxes(part).items():
        box = bodies.get(name, {}).get("bbox") or {"min": [None] * 3, "max": [None] * 3}
        for i, axis in enumerate(AXES):
            rows.num(f"{name}: lowest {axis}", low[i], box["min"][i], TOL, src)
            rows.num(f"{name}: highest {axis}", high[i], box["max"][i], TOL, src)
        found = [_cylinder(c) for c in hole_cylinders(faces.get(name, []))]
        for label, want in want_holes[name].items():
            here = [c for c in found if _matches(c, want)]
            rows.true(f"{name}: {label}", bool(here), src,
                      f"radius {want[2]:g} along {AXES[want[0]]} at {want[1][0]:g}, {want[1][1]:g}")
        extra = [c for c in found if not any(_matches(c, want) for want in want_holes[name].values())]
        rows.eq(f"{name}: no other round face", 0, len(extra), src)
        for label, (normal, offset) in want_planes[name].items():
            rows.true(f"{name}: {label}", any(_same_plane(f, normal, offset) for f in faces.get(name, [])), src, f"at {offset:g}")
    if part.family == "mgcc":
        s, name = part.size, part.bodies[1]
        rings = [c for c in map(circle, edges.get(name, [])) if c]
        for side, sign in (("left", -1), ("right", 1)):
            for text, y, d in (("3.5 on the magnet face", s["depth"], s["plate_hole"]),
                               ("6.7 countersink on the outer face", s["depth"] + s["plate_t"], s["sink_d"])):
                spot = (sign * s["plate_pitch"] / 2, y, s["body_h"] / 2)
                got = [2 * r for center, r in rings if math.dist(center, spot) <= TOL]
                rows.num(f"{name}: {side} hole {text}", d, got[0] if got else None, .01, src)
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
