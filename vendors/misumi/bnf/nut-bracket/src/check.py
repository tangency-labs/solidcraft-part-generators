"""Spec check of an inserted ball screw nut bracket against MISUMI 2019 US p.810, read from data/ (never the design's tables).

The bore axis is the X axis and the bracket is centered at x = 0. Datum face A, the end view of the drawing, is at x = -L/2; the mounting
face at z = +H, the slot downward. Every letter is measured on the feature its extension lines end at.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import m1_places, m2_places

TOL = 2e-3


def near(a, b, tol=TOL):
    return abs(a - b) <= tol


def points(edge):
    found = [edge.get(k) for k in ("start", "mid", "end")]
    return found if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in found) else []


def circles(edges, axis, center, radius):
    """Positions along `axis` of the circular edges of this radius about the line through `center` (the other two coordinates, in order)."""
    across = [i for i in range(3) if i != axis]
    found = set()
    for edge in edges:
        p = points(edge)
        if p and max(math.dist(p[0], q) for q in p) > TOL and all(near(q[axis], p[0][axis]) for q in p) \
                and all(near(math.hypot(q[across[0]] - center[0], q[across[1]] - center[1]), radius) for q in p):
            found.add(round(p[0][axis], 3))
    return sorted(found)


def slot_walls(edges, x, bottom):
    """{y: top z} of the straight edges of the end face at x that stand on the bottom face, the outer sides left out."""
    out = {}
    for edge in edges:
        p = points(edge)
        if not p or any(not near(q[0], x) for q in p):
            continue
        start, mid, end = p
        if math.dist([(a + b) / 2 for a, b in zip(start, end)], mid) > TOL or not near(start[1], end[1]):
            continue
        low, high = sorted((start[2], end[2]))
        if near(low, bottom) and high - low > TOL:
            out[round(start[1], 3)] = high
    return out


def volume(part):
    """The nominal volume in mm3: the section along L, less the bore with its slot and the eight (or six) holes."""
    r, a, k = part.bore / 2, part.slot / 2, part.B - part.H
    chord = math.sqrt(r * r - a * a)
    opening = math.pi * r * r + 2 * a * k - (a * chord + r * r * math.asin(a / r))
    holes = part.holes1 * part.m1_tap**2 * part.m1_depth + 4 * part.m2_tap**2 * part.m2_depth
    return (part.A * part.B - opening) * part.length - math.pi / 4 * holes


def evaluate(part, measurement, faces, edges, threads):
    """faces: model.faces of the bracket; edges: its model.edges; threads: model.threads."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", "Bracket", ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    body = bodies.get("Bracket", {})
    box = lambda end, axis: (body.get("bbox") or {}).get(end, [None] * 3)[axis]
    extent = lambda axis: None if box("max", axis) is None else box("max", axis) - box("min", axis)

    rows.num("L length along the bore", part.length, extent(0), TOL, src)
    rows.num("L centered on x = 0", -part.length / 2, box("min", 0), TOL, src)
    rows.num("A width", part.A, extent(1), TOL, src)
    rows.num("A/2 bore axis from the side face", -part.A / 2, box("min", 1), TOL, src)
    rows.num("H mounting face above the bore axis", part.H, box("max", 2), TOL, src, "printed H ±0.1")
    rows.num("B mounting face to the bottom face", part.B, extent(2), TOL, src)

    cylinders = hole_cylinders(faces)
    bore = sorted({round(c["radius"], 4) for c in cylinders
                   if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < TOL})
    rows.num("D bore diameter, on the bore axis", part.bore, 2 * bore[0] if len(bore) == 1 else None, TOL, src)
    bottom, top_of_wall = part.H - part.B, -math.sqrt((part.bore / 2)**2 - (part.slot / 2)**2)
    for end, x in (("datum face A", -part.length / 2), ("far end", part.length / 2)):
        walls = slot_walls(edges, x, bottom)
        inner = {y: z for y, z in walls.items() if abs(y) < part.A / 2 - TOL}
        for side, sign in (("-Y", -1), ("+Y", 1)):
            found = [(sign * y, z) for y, z in inner.items() if sign * y > 0]
            one = found[0] if len(found) == 1 else (None, None)
            rows.num(f"F slot wall, {side} side, {end}", part.slot / 2, one[0], TOL, src)
            rows.num(f"slot wall from the bottom face to the bore, {side} side, {end}", top_of_wall, one[1], .002, src,
                     "where D and F meet")

    def holes(axis):
        return [c for c in cylinders if abs(c["axis"][axis]) > .999999
                and not (axis == 0 and math.hypot(c["origin"][1], c["origin"][2]) < TOL)]

    front, top = -part.length / 2, part.H
    mine1, mine2 = holes(0), holes(2)
    rows.eq(f"4-M1 holes (2 when K is 0): {part.m1} tap drills along the bore", part.holes1, len(mine1), src)
    rows.eq(f"4-M2 holes: {part.m2} tap drills from the mounting face", 4, len(mine2), src)
    named = lambda y, z: f"{'+' if y > 0 else '-'}Y {'upper' if z > 0 else 'lower' if z < 0 else 'level'}"
    for y, z in m1_places(part):
        name = f"M1 hole {named(y, z)}"
        at = [c for c in mine1 if near(c["origin"][1], y) and near(c["origin"][2], z)]
        rows.num(f"{name}: P.C.D. and K place, tap drill", part.m1_tap, 2 * at[0]["radius"] if len(at) == 1 else None, TOL, src,
                 "tap drill not printed")
        rows.true(f"{name}: ell deep from datum face A",
                  circles(edges, 0, (y, z), part.m1_tap / 2) == sorted(round(v, 3) for v in (front, front + part.m1_depth)), src)
        thread = [t for t in threads if near(t["axis_point"][1], y) and near(t["axis_point"][2], z) and abs(t["axis"][0]) > .999999]
        rows.eq(f"{name}: thread", part.m1, ", ".join(t.get("designation", "") for t in thread), src)
        reach = sorted(t["axis_point"][0] + t["axis"][0] * t[k] for t in thread[:1] for k in ("start", "end"))
        rows.num(f"{name}: thread from datum face A", front, reach[0] if reach else None, .01, src)
        rows.num(f"{name}: thread ell deep", part.m1_depth, reach[1] - reach[0] if reach else None, .01, src)
    for x, y in m2_places(part):
        row = "first" if near(x, front + part.l2) else "second"
        name = f"M2 hole {'+' if y > 0 else '-'}Y, {row} row"
        at = [c for c in mine2 if near(c["origin"][0], x) and near(c["origin"][1], y)]
        rows.num(f"{name}: l2, l3 and l1 place, tap drill", part.m2_tap, 2 * at[0]["radius"] if len(at) == 1 else None, TOL, src,
                 "tap drill not printed")
        rows.true(f"{name}: ell deep from the mounting face",
                  circles(edges, 2, (x, y), part.m2_tap / 2) == sorted(round(v, 3) for v in (top - part.m2_depth, top)), src)
        thread = [t for t in threads if near(t["axis_point"][0], x) and near(t["axis_point"][1], y) and abs(t["axis"][2]) > .999999]
        rows.eq(f"{name}: thread", part.m2, ", ".join(t.get("designation", "") for t in thread), src)
        reach = sorted(t["axis_point"][2] + t["axis"][2] * t[k] for t in thread[:1] for k in ("start", "end"))
        rows.num(f"{name}: thread from the mounting face", top, reach[1] if reach else None, .01, src)
        rows.num(f"{name}: thread ell deep", part.m2_depth, reach[1] - reach[0] if reach else None, .01, src)
    rows.eq("threads in the part", part.holes1 + 4, len(threads), src)

    want = volume(part)
    rows.num("volume of the nominal shape", want, body.get("volume_mm3"), want * 1e-4, src, "derived from the values above; mm3")
    for name, spec, why in (("thread helix and drill points", part.m2, "cosmetic thread on a tap drill that ends flat at ell"),
                            ("edge chamfers and countersinks", "no size", "not drawn"),
                            ("material and surface", f"{part.material}; {part.surface}", "stated as printed")):
        rows.rows.append((GAP, name, spec, "-", "", src, why + "; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.faces", "params": {"body": "Bracket"}},
                {"command": "model.edges", "params": {"body": "Bracket"}}, {"command": "model.threads", "params": {}}]
    result = run_measure(design, commands, out, "nut-bracket")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"), _reply(result[3], "threads"))
