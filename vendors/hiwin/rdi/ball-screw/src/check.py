"""Spec check of an inserted ball screw against HIWIN S99TE22-2009 pp.74-75, read from data/ on its own (never the design's tables).

Directions: the axis is X; +Z is up, where the keyways are; the nut has no left and right.
Every letter is measured on the feature its extension lines end at, and the features are picked by their place, never by their value, so
exchanged letters and a part turned the wrong way fail. Scaled, chosen and appearance values are GAP rows.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

from .catalogue import RULES

TOL = .002


def points(edge):
    found = [edge.get(k) for k in ("start", "mid", "end")]
    return found if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in found) else []


def rings(edges, y=0.0, z=0.0):
    """(radius, x) of every circular edge or arc around the line along X through y, z."""
    out = []
    for edge in edges:
        p = points(edge)
        if not p or max(math.dist(a, b) for a in p for b in p) < 1e-6:
            continue                                               # not a curve, or a collapsed one
        radii, stations = [math.hypot(q[1] - y, q[2] - z) for q in p], [q[0] for q in p]
        if max(radii) - min(radii) < 1e-4 and max(stations) - min(stations) < 1e-4:
            out.append((radii[0], stations[0]))
    return out


def minus(a, b):
    return None if a is None or b is None else a - b


def twice(value):
    return None if value is None else 2 * value


def corner(body, end, axis):
    return ((body.get("bbox") or {}).get(end) or [None] * 3)[axis]


def off_axis(faces):
    """The cylinders of a body that lie along X but not on the screw axis."""
    return [c for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) > .01]


def upright(faces):
    """The cylinders of a body that lie along Z."""
    return [c for c in hole_cylinders(faces) if abs(c["axis"][2]) > .999999]


def key_rows(rows, part, faces, edges, left, right, src):
    """The two keyways: slots along X with round ends, in one line, open at the outer surface on the +Z side."""
    n = part.nut
    ends = sorted(upright(faces), key=lambda c: c["origin"][0])
    rows.eq("round ends of the keyways", RULES["key_ends"] * RULES["keyways"], len(ends), src, "the drawing closes both keyways at both ends")
    ok = len(ends) == 4
    middle = None if left is None or right is None else (left + right) / 2
    for side, pair in (("left", ends[:2]), ("right", ends[2:])):
        a, b = pair if ok else (None, None)
        start = a["origin"][0] - a["radius"] if ok else None
        stop = b["origin"][0] + b["radius"] if ok else None
        rows.num(f"K: {side} keyway, length over the round ends", n["key_l"], minus(stop, start), TOL, src)
        for name, end in (("left", a), ("right", b)):
            rows.num(f"W: {side} keyway, width at its {name} round end", n["key_w"], twice(end["radius"]) if ok else None, TOL, src, "nominal, printed P9")
            rows.num(f"{side} keyway on the middle plane, {name} end", 0, end["origin"][1] if ok else None, TOL, src)
        inside = ok and middle is not None and (left < start and stop < middle if side == "left" else middle < start and stop < right)
        rows.true(f"{side} keyway lies in the {side} half of the nut", inside, src, "one keyway in each of the two nuts")
        # Edges at one height above the bore and inside this keyway: the rim of the floor is the lowest of them.
        level = [p[0][2] for e in edges for p in [points(e)] if p and ok and max(q[2] for q in p) - min(q[2] for q in p) < 1e-4
                 and p[0][2] > part.d / 2 + .01 and max(abs(q[1]) for q in p) < n["key_w"] / 2 + .01
                 and all(start - .01 < q[0] < stop + .01 for q in p)]
        rows.true(f"{side} keyway opens on the +Z side", bool(level), src)
        rows.num(f"H: {side} keyway, depth from the outer surface", n["key_h"], minus(n["nut_d"] / 2, min(level)) if level else None, TOL, src)
        gap = minus(start, left) if side == "left" else minus(right, stop)
        rows.gap(f"{side} end face to the {side} keyway", part.scaled["key_x"], gap, src, "scaled from the drawing; not a printed dimension")


def nut_rows(rows, part, body, faces, edges, threads, src):
    n = part.nut
    left, right = corner(body, "min", 0), corner(body, "max", 0)
    rows.num("L: length of the double nut", n["nut_l"], minus(right, left), TOL, src, "printed +-1.5")
    found = rings(edges)
    at = lambda v: sorted(r for r, q in found if v is not None and abs(q - v) < .001)
    first, last = at(left), at(right)
    for name, circles in (("left", first), ("right", last)):
        rows.num(f"D: nut diameter g6 at the {name} end", n["nut_d"], twice(circles[-1]) if circles else None, TOL, src, "nominal")
    rows.num("D: nut diameter across Y", n["nut_d"], minus(corner(body, "max", 1), corner(body, "min", 1)), TOL, src)
    rows.eq("places of circles along the nut", 2, len(uniq([q for r, q in found if r > part.d / 2 + .01], tol=.001)), src, "no flange and no step")
    key_rows(rows, part, faces, edges, left, right, src)
    rows.eq("cylinders along X off the axis in the nut", 0, len(off_axis(faces)), src, "no bolt hole")
    rows.eq("threads in the part", 0, len(threads), src, "no oil hole is drawn")
    rows.gap("nut bore", part.d, twice(first[0]) if first else None, src, "not printed; drawn at the nominal diameter of the shaft")
    return left, right


def screw_rows(rows, part, body, faces, edges, nut, src):
    left, right = corner(body, "min", 0), corner(body, "max", 0)
    rows.num("left end of the shaft at x = 0", 0, left, TOL, src)
    rows.num("total length of the shaft, from the code", part.length, minus(right, left), TOL, src)
    found = rings(edges)
    rows.eq("circles along the shaft, places", 2, len(uniq([q for _, q in found], tol=.001)), src, "a plain cylinder; no journal is printed")
    for name, x in (("left", left), ("right", right)):
        here = [r for r, q in found if x is not None and abs(q - x) < .001]
        rows.num(f"nominal diameter at the {name} end", part.d, twice(max(here)) if here else None, TOL, src, "the ball groove is left out")
    rows.eq("cylinders off the axis in the shaft", 0, len(off_axis(faces)) + len(upright(faces)), src)
    volume = math.pi / 4 * part.d ** 2 * part.length
    rows.num("volume of the plain shaft", volume, body.get("volume_mm3"), volume * 1e-5, src, "mm3")
    rows.true("nut inside the length of the shaft", None not in (*nut, left, right) and left - TOL <= nut[0] and nut[1] <= right + TOL, src)
    rows.gap("nut in the middle of the shaft", 0, minus(minus(nut[0], left), minus(right, nut[1])), "-", "a chosen place; not a catalog dimension")


def evaluate(part, measurement, faces, edges, threads):
    """faces and edges: {body: model.faces / model.edges of it}; threads: model.threads."""
    rows = Rows()
    src = f"{part.source} p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(names(part)), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    get = lambda replies, name: replies.get(name, [])
    nut = nut_rows(rows, part, bodies.get("Nut", {}), get(faces, "Nut"), get(edges, "Nut"), threads, src)
    if part.length:
        screw_rows(rows, part, bodies.get("Screw", {}), get(faces, "Screw"), get(edges, "Screw"), nut, src)
        rows.rows.append((GAP, "thread length and accuracy", f"{part.thread_l}, {part.accuracy}", "-", "", "S1 p.39", "stated on the part, not drawn"))
    for name, spec, why in (("edge chamfers and wiper recesses", "drawn without a size", "left out"),
                            ("ball groove, balls and ball return", "appearance", "left out; screw and nut meet in a plain cylinder"),
                            ("smallest nut diameter available", f"{part.nut['nut_d_min'] or 'none printed'}", "the larger printed diameter is drawn"),
                            ("groove between the two nuts", "drawn without a size", "left out: one body"),):
        rows.rows.append((GAP, name, spec, "-", "", src, why))
    return rows


def names(part):
    return ("Nut", "Screw") if part.length else ("Nut",)


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    bodies = names(part)
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}]
    commands += [{"command": c, "params": {"body": n}} for n in bodies for c in ("model.faces", "model.edges")]
    result = run_measure(design, commands, out, "ball-screw")
    faces = {n: _reply(result[2 + 2 * i], "faces") for i, n in enumerate(bodies)}
    edges = {n: _reply(result[3 + 2 * i], "edges") for i, n in enumerate(bodies)}
    return evaluate(part, result[0], faces, edges, _reply(result[1], "threads"))
