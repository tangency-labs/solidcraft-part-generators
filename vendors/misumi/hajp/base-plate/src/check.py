"""Spec check of an inserted base plate against MISUMI 2019 US p.2921, read from data/ (never the design's tables).

The plate is seen as drawn: x to the right, y up, the drawn face at the top (+Z). Every place is measured from the edge its dimension line
starts at. The two counterbores of No. 6060 open at the drawn face. The slanted ends and the d holes of HAJPD are measured along the edges.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING, holes

TOL = 2e-3


def near(a, b, tol=TOL):
    return abs(a - b) <= tol


def points(edge):
    found = [edge.get(k) for k in ("start", "mid", "end")]
    return found if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in found) else []


def levels(edges, center, radius):
    """The heights z of the circular edges of this radius around the upright line through `center`."""
    found = set()
    for edge in edges:
        p = points(edge)
        if p and max(math.dist(p[0], q) for q in p) > TOL and all(near(q[2], p[0][2]) for q in p) \
                and all(near(math.hypot(q[0] - center[0], q[1] - center[1]), radius) for q in p):
            found.add(round(p[0][2], 3) + 0.0)
    return sorted(found)


def straight(edges, z):
    """[(start, end)] in x and y of the straight edges on the flat face at height z."""
    out = []
    for edge in edges:
        p = points(edge)
        if p and all(near(q[2], z) for q in p) and math.dist(p[0], p[2]) > TOL \
                and math.dist([(a + b) / 2 for a, b in zip(p[0], p[2])], p[1]) < TOL:
            out.append((p[0][:2], p[2][:2]))
    return out


class Frame:
    """The four sides of the measured plate."""
    def __init__(self, lo, hi):
        self.lo, self.hi = lo, hi

    def x(self, place):
        side, distance = place
        return {"left": self.lo[0] + distance, "right": self.hi[0] - distance, "center": (self.lo[0] + self.hi[0]) / 2 + distance}[side]

    def y(self, place):
        side, distance = place
        return {"bottom": self.lo[1] + distance, "top": self.hi[1] - distance}[side]


def spoken(hole):
    x, y = hole.across[0], hole.up[0]
    return f"{hole.kind} hole, {hole.letters} from the {x} {'line' if x == 'center' else 'edge'} and the {y} edge"


def plain(rows, name, src, cylinders, edges, at, diameter, want):
    """One hole of this diameter at the place, with its rims at the heights `want`."""
    found = [c for c in cylinders if near(math.dist(c["origin"][:2], at), 0) and near(2 * c["radius"], diameter)]
    rows.num(name, diameter, 2 * found[0]["radius"] if len(found) == 1 else None, TOL, src)
    rows.true(f"{name}: from z = {want[0]:g} to {want[1]:g}", levels(edges, at, diameter / 2) == [round(v, 3) + 0.0 for v in want], src)


def tapped(rows, name, src, cylinders, edges, threads, at, size, low, high):
    """A thread at the place through the whole plate. -> the measured tap drill diameter, or None."""
    mine = [t for t in threads if near(math.dist(t["axis_point"][:2], at), 0) and abs(t["axis"][2]) > .999999]
    rows.eq(f"{name}: thread", f"M{size}", ", ".join(t.get("designation", "") for t in mine), src)
    reach = sorted(t["axis_point"][2] + t["axis"][2] * t[k] for t in mine[:1] for k in ("start", "end"))
    rows.num(f"{name}: thread from the lower face", low, reach[0] if reach else None, .01, src)
    rows.num(f"{name}: thread to the drawn face", high, reach[1] if reach else None, .01, src)
    bore = [c for c in cylinders if near(math.dist(c["origin"][:2], at), 0)]
    drill = 2 * bore[0]["radius"] if len(bore) == 1 else None
    rows.true(f"{name}: its hole goes through", drill is not None and drill < float(size)
              and levels(edges, at, drill / 2) == [round(low, 3) + 0.0, round(high, 3) + 0.0], src)
    return drill


def slanted_ends(rows, part, src, frame, edges, cylinders, high):
    """The outline of HAJPD and the four d holes, each end on its own."""
    s, lo, hi = part.size, frame.lo, frame.hi
    lines = straight(edges, high)
    rows.eq("straight edges of the outline", 6, len(lines), src)
    middle = (lo[0] + hi[0]) / 2
    level = lambda y: [sorted((a[0], b[0])) for a, b in lines if near(a[1], y) and near(b[1], y)]
    ends = {}
    for name, letter, y in (("top", "L6", hi[1]), ("bottom", "L1", lo[1])):
        found = level(y)
        ends[name] = found[0] if len(found) == 1 else (None, None)
        x1, x2 = ends[name]
        rows.num(f"{letter} length of the {name} edge", s[letter], x2 - x1 if x1 is not None else None, TOL, src)
        rows.true(f"{name} edge centered", x1 is not None and near((x1 + x2) / 2, middle), src, "drawn symmetric, not dimensioned")
    for side, tip_x, index in (("left", lo[0], 0), ("right", hi[0], 1)):
        tips = {tuple(round(v, 4) for v in p) for line in lines for p in line if near(p[0], tip_x)}
        tip = next(iter(tips)) if len(tips) == 1 else None
        corner = lambda name, y: None if ends[name][index] is None else (ends[name][index], y)
        joins = lambda a, b: a and b and any(max(math.dist(a, p), math.dist(b, q)) < TOL or max(math.dist(a, q), math.dist(b, p)) < TOL
                                             for p, q in lines)
        foot, top = corner("bottom", lo[1]), corner("top", hi[1])
        rows.num(f"L2 short slanted edge, {side} end, tip to the bottom edge", s["L2"], math.dist(tip, foot) if joins(tip, foot) else None, TOL, src)
        rows.true(f"long slanted edge, {side} end, tip to the top edge", joins(tip, top), src)
        mine = sorted((c["origin"][:2] for c in cylinders if near(2 * c["radius"], s["D"]) and (c["origin"][0] - middle) * (tip_x - middle) > 0),
                      key=lambda p: p[1])
        rows.eq(f"d holes, {side} end", 2, len(mine), src)
        got = [None] * 4
        if tip and top and len(mine) == 2:
            length = math.dist(tip, top)
            u = [(b - a) / length for a, b in zip(tip, top)]
            along = [sum((v - t) * d for v, t, d in zip(p, tip, u)) for p in mine]
            off = [abs((p[0] - tip[0]) * u[1] - (p[1] - tip[1]) * u[0]) for p in mine]
            pitch = math.dist(*mine)
            rise = (mine[1][1] - mine[0][1]) / pitch
            got = [along[0], pitch if near(*off) else None, (hi[1] - mine[1][1]) / rise if rise > 0 else None, off[0]]
        rows.num(f"L3 tip to the lower d hole, along the slanted edge, {side} end", s["L3"], got[0], TOL, src)
        rows.num(f"L4 between the d holes, parallel to the slanted edge, {side} end", s["L4"], got[1], TOL, src)
        rows.num(f"L3 upper d hole to the top edge, on the line of the holes, {side} end", s["L3"], got[2], TOL, src)
        rows.rows.append((GAP if got[3] is not None else False, f"distance of the d holes from the slanted edge, {side} end", "no size",
                          "-" if got[3] is None else f"{got[3]:.3f}", "", src, "not printed; follows from L3 + L4 + L3; never checked"))
        for name, p in zip(("lower", "upper"), mine):
            plain(rows, f"D {name} d hole, {side} end", src, cylinders, edges, p, s["D"], (lo[2], hi[2]))


def outline_area(part):
    s = part.size
    if part.family != "HAJPD":
        return s["A"] * s["B"]
    foot, top = (s["A"] - s["L1"]) / 2, (s["A"] - s["L6"]) / 2
    tip = math.sqrt(s["L2"]**2 - foot**2)
    return s["A"] * s["B"] - foot * tip - top * (s["B"] - tip)


def evaluate(part, measurement, faces, edges, threads):
    """faces: model.faces of the plate; edges: its model.edges; threads: model.threads."""
    rows = Rows()
    s, src = part.size, f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("closed bodies", "Plate", ", ".join(sorted(str(b.get("name")) for b in bodies if b.get("closed"))), src)
    body = bodies[0] if len(bodies) == 1 else {}
    box = body.get("bbox") or {}
    lo, hi = box.get("min"), box.get("max")
    if not lo or not hi:
        rows.true("the plate has a bounding box", False, src)
        return rows
    for axis, (letter, side) in enumerate((("A", "left to right"), ("B", "bottom to top"), ("T", "thickness"))):
        rows.num(f"{letter} {side}", s[letter], hi[axis] - lo[axis], TOL, src)
        rows.num(f"{letter} starts at 0", 0, lo[axis], TOL, src)
    flats = [f for f in faces if f.get("surface_type") == "plane"]
    upright = [f for f in flats if abs(f["plane_normal"][2]) < 1e-6]
    rows.eq("flat side faces", 6 if part.family == "HAJPD" else 4, len(upright), src)

    frame, low, high = Frame(lo, hi), lo[2], hi[2]
    cylinders = [c for c in hole_cylinders(faces) if abs(c["axis"][2]) > .999999]
    wanted, drills, volume = holes(part), [], 0.0
    seat = high - DRAWING["cb_depth"]
    for hole in wanted:
        name, at = spoken(hole), (frame.x(hole.across), frame.y(hole.up))
        if hole.kind in ("D", "corner"):
            diameter = s["D"] if hole.kind == "D" else part.corner
            plain(rows, name, src, cylinders, edges, at, diameter, (low, high))
            volume += diameter**2 * s["T"]
        elif hole.kind == "counterbored":
            plain(rows, name + ", 9 through", src, cylinders, edges, at, DRAWING["cb_hole"], (low, seat))
            plain(rows, name + ", 14 counterbore 4 deep in the drawn face", src, cylinders, edges, at, DRAWING["cb_d"], (seat, high))
            volume += DRAWING["cb_hole"]**2 * (s["T"] - DRAWING["cb_depth"]) + DRAWING["cb_d"]**2 * DRAWING["cb_depth"]
        else:
            size = {"M1": part.m1, "M2": part.m2, "M12": f"{DRAWING['center_M']:g}"}[hole.kind]
            drills.append((hole.kind, size, tapped(rows, name, src, cylinders, edges, threads, at, size, low, high)))
    if part.family == "HAJPD":
        slanted_ends(rows, part, src, frame, edges, cylinders, high)
        volume += 4 * s["D"]**2 * s["T"]
    extra = 4 if part.family == "HAJPD" else sum(h.kind == "counterbored" for h in wanted)
    rows.eq("round walls in the plate", len(wanted) + extra, len(cylinders), src, "no hole that the page does not show")
    rows.eq("threads in the plate", len(drills), len(threads), src)
    volume += sum((d or 0)**2 for _, _, d in drills) * s["T"]
    want = outline_area(part) * s["T"] - math.pi / 4 * volume
    rows.num("volume of the nominal shape", want, body.get("volume_mm3"), want * 1e-4, src, "from the values above and the measured tap drills; mm3")
    for kind, size in dict.fromkeys((k, m) for k, m, _ in drills):
        got = next((d for k, _, d in drills if k == kind), None)
        rows.rows.append((GAP, f"tap drill of the {kind} thread M{size}", "no size", "-" if got is None else f"{got:.2f}", "", src,
                          "not printed on this page, nor is the pitch; never checked"))
    for name, spec, why in (("mass", f"{part.mass} kg", "quoted as printed; the page prints no density"),
                            ("edge chamfers and countersinks", "no size", "not drawn on the page"), ("material and surface", part.material, "stated as printed")):
        rows.rows.append((GAP, name, spec, "-", "", src, why + "; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.faces", "params": {"body": "Plate"}},
                {"command": "model.edges", "params": {"body": "Plate"}}, {"command": "model.threads", "params": {}}]
    result = run_measure(design, commands, out, "base-plate")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"), _reply(result[3], "threads"))
