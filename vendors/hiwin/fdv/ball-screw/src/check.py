"""Spec check of an inserted ball screw against HIWIN S99TE22-2009 pp.61-63, read from data/ on its own (never the design's tables).

Directions: the axis is X, the flange is on the left end of the nut and its barrel runs to +X; +Z is up, where the oil hole is.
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
    for i in range(RULES["holes"]):
        angle = RULES["hole_first"] + i * RULES["hole_step"]
        turn = math.radians(angle)
        out.append((angle, pcd / 2 * math.sin(turn) + 0.0, pcd / 2 * math.cos(turn) + 0.0))
    return out


def hole_rows(rows, n, faces, edges, left, back, src):
    bores, holes = off_axis(faces), bolt_holes(n["pcd"])
    for angle, y, z in holes:
        name = f"bolt hole {angle} degrees from the oil hole"
        here = sorted(twice(c["radius"]) for c in bores if math.dist(c["origin"][1:], (y, z)) < TOL)
        rows.num(f"{name}: X, on the hole circle E", n["hole_d"], here[0] if here else None, TOL, src)
        circles = rings(edges, y, z)
        level = lambda d: uniq([q for r, q in circles if abs(twice(r) - d) < TOL], tol=.001)
        through = level(n["hole_d"])
        rows.num(f"{name}: X opens on the barrel side of the flange", 0, minus(through[-1], back) if through else None, TOL, src)
        if n["cb_d"]:
            seat = level(n["cb_d"])
            rows.num(f"{name}: Y counterbore", n["cb_d"], here[1] if len(here) == 2 else None, TOL, src)
            rows.num(f"{name}: Y opens in the flange face away from the barrel", 0, minus(seat[0], left) if seat else None, TOL, src)
            rows.num(f"{name}: Z counterbore depth from that face", n["cb_depth"], minus(seat[-1], left) if seat else None, TOL, src)
        else:
            rows.eq(f"{name}: no counterbore, Y and Z are printed 0", 1, len(here), src)
            rows.num(f"{name}: X opens in the flange face away from the barrel", 0, minus(through[0], left) if through else None, TOL, src)
    rows.eq("cylinders along X off the axis in the nut", len(holes) * (2 if n["cb_d"] else 1), len(bores), src)


def oil_rows(rows, part, faces, edges, threads, left, back, src):
    bores, want = upright(faces), part.oil
    along = [t for t in threads if abs(t["axis"][2]) > .999999]
    rows.eq("threads in the part", 1 if want["designation"] else 0, len(threads), src, want["meaning"])
    rows.eq("bores along Z", 1, len(bores), src, "the oil hole in the rim of the flange")
    x, y = bores[0]["origin"][:2] if len(bores) == 1 else (None, None)
    radius = bores[0]["radius"] if len(bores) == 1 else None
    wall = [p for e in edges if radius for p in [points(e)] if p and all(abs(math.hypot(q[0] - x, q[1] - y) - radius) < 1e-3 for q in p)]
    low = min((q[2] for p in wall for q in p), default=None)
    rows.num("oil hole in the middle between two bolt holes", 0, y, TOL, src)
    rows.true("oil hole enters the rim of the flange from +Z", low is not None and low > 0, src)
    rows.true("oil hole lies inside the flange", None not in (x, left, back) and left < x - radius and x + radius < back, src)
    if want["designation"]:
        rows.eq("oil hole thread", want["designation"], ", ".join(str(t.get("designation")) for t in along), src, part.nut["oil"])
    rows.gap("oil hole from the flange face", part.scaled["oil_x"], minus(x, left), src, "scaled from the drawing; not a printed dimension")
    rows.gap("oil hole depth from the top of the rim", part.scaled["oil_depth"], minus(part.nut["flange_d"] / 2, low), src,
             "scaled from the drawing; not a printed dimension")
    rows.gap("oil hole bore", want["drill"], twice(radius), src, want["meaning"])


def tube_rows(rows, part, edges, back, src):
    """The block of the return tubes: every edge point behind the flange that is higher than the barrel."""
    n = part.nut
    above = [p for e in edges for p in points(e) if back is not None and p[0] > back + .001 and p[2] > n["nut_d"] / 2 + .01]
    top = max((p[2] for p in above), default=None)
    rows.num("H: axis to the top of the return tubes, on the oil hole's side", n["tube_h"], top, TOL, src, "printed as a maximum")
    level = [p[1] for p in above if abs(p[2] - top) < TOL]
    rows.num("W: width of the return tubes", n["tube_w"], minus(max(level), min(level)) if level else None, TOL, src, "printed as a maximum")
    rows.num("W: return tubes in the middle", n["tube_w"] / 2, max(level) if level else None, TOL, src)
    rows.gap("return tubes, length from the flange", part.scaled["tube_l"], minus(max(p[0] for p in above), back) if above else None, src,
             "scaled from the drawing; not a printed dimension")


def nut_rows(rows, part, body, faces, edges, threads, src):
    n = part.nut
    left, right = corner(body, "min", 0), corner(body, "max", 0)
    rows.num("L: nut length, flange face to barrel end", n["nut_l"], minus(right, left), TOL, src, "printed +-1.5")
    found = rings(edges)
    at = lambda v: sorted(uniq([r for r, q in found if v is not None and abs(q - v) < .001], tol=1e-4))   # the tubes split a circle into arcs
    first, last = at(left), at(right)
    rows.num("F: flange diameter at the left face of the nut", n["flange_d"], twice(first[-1]) if first else None, TOL, src,
             "the flange is on the left end of the nut")
    rim = uniq([q for r, q in found if first and abs(r - first[-1]) < TOL], tol=.001)
    back = rim[-1] if len(rim) == 2 else None                      # the barrel side of the flange
    rows.num("T: flange thickness, left face to the barrel side", n["flange_t"], minus(back, left), TOL, src)
    rows.num("F: flange, from the axis down to the rim", n["flange_d"] / 2, minus(0, corner(body, "min", 2)), TOL, src)
    step = at(back)
    fit = step[0] if len(step) == 2 else None
    low, high = n["nut_d"] + RULES["barrel_low"], n["nut_d"] + RULES["barrel_high"]
    limits = f"printed D {RULES['barrel_high']}/{RULES['barrel_low']}"
    if n["fit_l"]:
        rows.num("D: fit diameter g6 next to the flange", n["nut_d"], twice(fit), TOL, src, "nominal")
        ends = [q for r, q in found if fit and abs(r - fit) < 1e-4]
        rows.num("S: fit length, barrel side of the flange to the step", n["fit_l"], minus(max(ends), back) if ends else None, TOL, src)
    else:
        rows.true("no fit length, S is printed 0: the whole barrel within the wider limits", fit is not None and low < 2 * fit < high, src, limits)
    end = twice(last[-1]) if last else None
    rows.true("barrel diameter at the right end of the nut", end is not None and low < end < high, src, limits)
    rows.eq("steps along the outside of the nut", 5,
            len(uniq([q for r, q in found if fit and (r > part.d / 2 + .01)], tol=.001)), src, "flange faces, end of S, end of the return tubes, barrel end")
    hole_rows(rows, n, faces, edges, left, back, src)
    oil_rows(rows, part, faces, edges, threads, left, back, src)
    tube_rows(rows, part, edges, back, src)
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
    for name, spec, why in (("neck behind the flange, edge chamfers, wiper recesses", "drawn without a size", "left out"),
                            ("ball groove, balls and ball return", "appearance", "left out; screw and nut meet in a plain cylinder"),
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
