"""Spec check of an inserted ball screw against HIWIN S99TE22-2009 p.86, read from data/ on its own (never the design's tables).

Directions: the axis is X, the longer side S of the nut runs from the flange to +X; +Z is up, where the oil hole is.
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


def bolt_holes(pcd):
    """(degrees from the oil hole, y, z) of the bolt holes, clockwise and counterclockwise alike: the pattern is its own mirror image."""
    out = []
    for i in range(1, RULES["holes"] + 1):
        angle = RULES[f"hole_{i}"]
        turn = math.radians(angle)
        out.append((angle, pcd / 2 * math.sin(turn) + 0.0, pcd / 2 * math.cos(turn) + 0.0))
    return out


def sides(faces):
    """The plane faces along the axis; a cone or another curved face is not a flat."""
    return [f for f in faces if f.get("surface_type", "plane") == "plane" and f.get("plane_normal") and abs(f["plane_normal"][0]) < 1 - 1e-6]


def hole_rows(rows, n, faces, edges, front, back, src):
    bores, holes = off_axis(faces), bolt_holes(n["pcd"])
    for angle, y, z in holes:
        name = f"bolt hole {angle} degrees from the oil hole"
        here = [twice(c["radius"]) for c in bores if math.dist(c["origin"][1:], (y, z)) < TOL]
        rows.num(f"{name}: X, on the hole circle E", n["hole_d"], here[0] if len(here) == 1 else None, TOL, src)
        ends = uniq([q for r, q in rings(edges, y, z) if abs(twice(r) - n["hole_d"]) < TOL], tol=.001)
        rows.num(f"{name}: X opens in the left face of the flange", 0, minus(ends[0], front) if ends else None, TOL, src)
        rows.num(f"{name}: X goes through the flange", 0, minus(ends[-1], back) if ends else None, TOL, src)
    rows.eq("cylinders along X off the axis in the nut", len(holes), len(bores), src, "no counterbore is printed")


def oil_rows(rows, part, faces, edges, threads, front, back, src):
    bores, want = upright(faces), part.oil
    along = [t for t in threads if abs(t["axis"][2]) > .999999]
    rows.eq("threads in the part", 1, len(threads), src, want["meaning"])
    rows.eq("bores along Z", 1, len(bores), src, "the oil hole in the rim of the flange")
    x, y = bores[0]["origin"][:2] if len(bores) == 1 else (None, None)
    radius = bores[0]["radius"] if len(bores) == 1 else None
    wall = [p for e in edges if radius for p in [points(e)] if p and all(abs(math.hypot(q[0] - x, q[1] - y) - radius) < 1e-3 for q in p)]
    low = min((q[2] for p in wall for q in p), default=None)
    rows.num("oil hole in the middle between two bolt holes", 0, y, TOL, src)
    rows.true("oil hole enters the round rim of the flange from +Z", low is not None and low > 0, src)
    rows.true("oil hole lies inside the flange", None not in (x, front, back) and front < x - radius and x + radius < back, src)
    rows.eq("oil hole thread", want["designation"], ", ".join(str(t.get("designation")) for t in along), src, part.nut["oil"])
    rows.gap("oil hole from the left face of the flange", part.scaled["oil_x"], minus(x, front), src, "scaled from the drawing; not a printed dimension")
    rows.gap("oil hole depth from the top of the rim", part.scaled["oil_depth"], minus(part.nut["flange_d"] / 2, low), src,
             "scaled from the drawing; not a printed dimension")
    rows.gap("oil hole bore", want["drill"], twice(radius), src, want["meaning"])


def nut_rows(rows, part, body, faces, edges, threads, src):
    n = part.nut
    left, right = corner(body, "min", 0), corner(body, "max", 0)
    rows.num("L: nut length, end face to end face", n["nut_l"], minus(right, left), TOL, src)
    found = rings(edges)
    at = lambda v: sorted(uniq([r for r, q in found if v is not None and abs(q - v) < .001], tol=1e-4))
    top = max((r for r, _ in found), default=None)                 # the flange is the widest part of the nut
    rim = uniq([q for r, q in found if abs(r - top) < TOL], tol=.001)
    front, back = rim if len(rim) == 2 else (None, None)
    rows.num("F: flange diameter", n["flange_d"], twice(top), TOL, src, "on the two round sides of the flange")
    rows.num("F: flange, from the axis up to the rim", n["flange_d"] / 2, corner(body, "max", 2), TOL, src)
    rows.num("F: flange, from the axis down to the rim", n["flange_d"] / 2, minus(0, corner(body, "min", 2)), TOL, src)
    rows.num("T: flange thickness", n["flange_t"], minus(back, front), TOL, src)
    rows.num("S: right side of the flange to the right end of the nut", n["fit_l"], minus(right, back), TOL, src)
    rows.num("left end of the nut to the flange, printed L - T - S", n["nut_l"] - n["flange_t"] - n["fit_l"], minus(front, left), TOL, src)
    first, last, step, other = at(left), at(right), at(back), at(front)
    rows.num("D: nut diameter g6 at the right end of the nut", n["nut_d"], twice(last[-1]) if last else None, TOL, src, "nominal")
    rows.num("D: nut diameter g6 at the right side of the flange", n["nut_d"], twice(step[0]) if len(step) == 2 else None, TOL, src, "nominal")
    rows.num("D: nut diameter at the left end of the nut", n["nut_d"], twice(first[-1]) if first else None, TOL, src, "printed without a fit; nominal")
    rows.num("D: nut diameter at the left side of the flange", n["nut_d"], twice(other[0]) if len(other) == 2 else None, TOL, src, "nominal")
    rows.eq("steps along the outside of the nut", 4, len(uniq([q for r, q in found if r > part.d / 2 + .01], tol=.001)), src, "nut ends and flange sides")
    rows.num("H: width over the flats of the flange", n["flange_w"], minus(corner(body, "max", 1), corner(body, "min", 1)), TOL, src)
    rows.num("H: flats of the flange at equal distances from the axis", n["flange_w"] / 2, corner(body, "max", 1), TOL, src)
    planes = sides(faces)
    rows.eq("flats of the flange, facing +Y and -Y", 2, len([f for f in planes if abs(f["plane_normal"][1]) > 1 - 1e-6]), src,
            "a quarter turn from the oil hole")
    rows.eq("other flat faces along the axis", 1, len([f for f in planes if abs(f["plane_normal"][1]) <= 1 - 1e-6]), src, "the floor of the oil hole")
    hole_rows(rows, n, faces, edges, front, back, src)
    oil_rows(rows, part, faces, edges, threads, front, back, src)
    rows.gap("nut bore", part.d, twice(first[0]) if first else None, src, "not printed; drawn at the nominal diameter of the shaft")
    rows.rows.append((GAP, "M: heads of the end cap screws beyond both ends", f"{n['head_l']:g}", "-", "", src, "drawn without a diameter; left out"))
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
    for name, spec, why in (("undercut beside the flange, edge chamfers, joints of the end caps", "drawn without a size", "left out"),
                            ("ball groove, balls and ball return", "appearance", "left out; screw and nut meet in a plain cylinder"),):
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
