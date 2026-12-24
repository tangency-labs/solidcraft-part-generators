"""Spec check of an inserted bushing against MISUMI 2019 US pp.1680 to 1683, read from data/ on its own.

The bushing lies along X. The entry end, where the locating pin goes in, has the bore round R and looks to -X; the plain end is at +X.
Straight: entry end at x = 0, plain end at L. Flanged: the back face of the flange at x = 0, the flange from -T to 0, the plain end at L.
Every feature is looked for only where it belongs, so a mirrored part, or one with swapped letters, fails. A diameter is read with the two
ends of its cylinder; the round and the cone from their edges in the axial half-section. Chosen and undrawn values are GAP rows, never PASS.
"""
import math

from runtime.check import GAP, Rows, run_measure

from .catalogue import DRAWING

TOL = 1e-6
AT = .003                         # how close an end of a feature lies to its place, mm


def points_of(edge):
    points = [edge.get(k) for k in ("start", "mid", "end")]
    return points if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points) else None


def rings(edges):
    """(x, radius) of every full circle around the X axis. A closed edge starts and ends in one point and is measured there and opposite."""
    out = set()
    for points in filter(None, map(points_of, edges)):
        start, mid, end = points
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if math.dist(start, mid) > TOL and max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.add((round(stations[0], 5) + 0.0, round(radii[0], 5) + 0.0))
    return sorted(out)


def meridians(edges):
    """The edges of the axial half-section: ({line (x, r) to (x, r)}, {arc ends, center x, center r, radius}). Ends in order of x."""
    lines, arcs = set(), set()
    for points in filter(None, map(points_of, edges)):
        a, b, c = [(round(p[0], 6) + 0.0, round(math.hypot(p[1], p[2]), 6) + 0.0) for p in points]
        if abs(a[0] - c[0]) < TOL:
            continue
        if a[0] > c[0]:
            a, c = c, a
        u, v, s, t = b[0] - a[0], b[1] - a[1], c[0] - a[0], c[1] - a[1]
        if abs(u * t - v * s) < 1e-5 * math.hypot(s, t):
            lines.add((a, c))
            continue
        det = 2 * (u * t - v * s)
        x = a[0] + ((u * u + v * v) * t - (s * s + t * t) * v) / det
        r = a[1] + (u * (s * s + t * t) - s * (u * u + v * v)) / det
        arcs.add((a, c, round(x, 5) + 0.0, round(r, 5) + 0.0, round(math.hypot(a[0] - x, a[1] - r), 5)))
    return lines, arcs


def cylinders(faces):
    """Radii of the cylinder faces around the X axis."""
    out = set()
    for face in faces:
        c = face.get("cylinder")
        if c and abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < TOL:
            out.add(round(c["radius"], 5))
    return sorted(out)


class Shape:
    """The measured part, asked for one feature in one place at a time; None when it is not there exactly once."""

    def __init__(self, faces, edges):
        self.radii, self.rings = cylinders(faces), rings(edges)
        self.lines, self.arcs = meridians(edges)

    def wall(self, start, end, inner=False):
        """Diameter of the outermost (or innermost) cylinder that reaches from start to end; each end only when it is given."""
        found = [r for r in self.radii if (start is None or self.has(start, r)) and (end is None or self.has(end, r))]
        return 2 * (min(found) if inner else max(found)) if found else None

    def has(self, x, radius):
        return any(abs(a - x) < AT and abs(r - radius) < 1e-4 for a, r in self.rings)

    def ends(self, diameter):
        return sorted({x for x, r in self.rings if diameter and abs(r - diameter / 2) < 1e-4})

    def round(self, tangent_x, radius):
        """The one bore round that starts from the bore wall (radius) at tangent_x."""
        found = [a for a in self.arcs for x, r in a[:2] if abs(x - tangent_x) < AT and abs(r - radius) < 1e-4]
        return found[0] if len(found) == 1 else None

    def slope(self, start, end):
        found = [(a, b) for a, b in self.lines if abs(a[0] - start) < AT and abs(b[0] - end) < AT and abs(a[1] - b[1]) > 1e-4]
        return found[0] if len(found) == 1 else None


def limits(rows, name, bounds, got, src, note=""):
    low, high = bounds
    rows.num(name, (low + high) / 2, got, (high - low) / 2, src, f"printed limits {low:.6g} to {high:.6g} mm" + note)


def same(got, *wanted):
    return got is not None and len(got) == len(wanted) and all(abs(a - b) < AT for a, b in zip(got, wanted))


def runs_out(part, bore):
    """RC on a wall thinner than R at the guide part: the round ends on the outside of the guide part instead of on an end face."""
    return bool(part.far_round and bore) and bore / 2 + part.R > guide_middle(part) / 2


def guide_middle(part):
    return part.D + (DRAWING["guide_lower"] + DRAWING["guide_upper"]) / 2


def entry_end(rows, part, shape, front, bore, src):
    arc = shape.round(front + part.R, bore / 2) if bore else None
    note = "chosen; the page prints only 2 or less here" if part.round_chosen else "bore round at the entry end"
    if part.round_chosen:
        got = arc[4] if arc else None
        rows.true("R at the entry end: over 0, at most 2 mm", got is not None and 0 < got <= DRAWING["round_limit"], src)
        rows.gap("R at the entry end as drawn", part.R, got, src, note)
    else:
        rows.num("R at the entry end", part.R, arc[4] if arc else None, .005, src, note)
    rows.true("R is a full quarter round, from the bore to the entry end face",
              arc is not None and abs(arc[0][0] - front) < AT and abs(arc[0][1] - arc[1][1] - arc[4]) < AT and abs(arc[2] - arc[1][0]) < AT, src)


def flange(rows, part, shape, src):
    chamfer = DRAWING["flange_chamfer"]
    wide = shape.wall(-part.T + chamfer, 0)
    rows.num("H flange diameter, up to the sharp back edge", part.H, wide, .005, src)
    slope = shape.slope(-part.T, -part.T + chamfer)
    rows.num("C0.5 on the flange front edge: axial leg", chamfer, slope[1][0] - slope[0][0] if slope else None, .005, src)
    rows.num("C0.5 on the flange front edge: radial leg", chamfer, slope[1][1] - slope[0][1] if slope else None, .005, src)


def stock_end(rows, part, shape, end, src):
    """The outside cylinder and the lead-in cone at the plain end."""
    long = DRAWING["lead_length"]
    outer = shape.wall(0, end - long)
    limits(rows, "D outside diameter, up to the lead-in", part.D_limits, outer, src)
    cone = shape.slope(end - long, end)
    drop = cone[0][1] - cone[1][1] if cone else None
    rows.num("lead-in at the plain end: axial length", long, cone[1][0] - cone[0][0] if cone else None, .005, src)
    rows.num("lead-in at the plain end: angle, degrees", DRAWING["lead_angle"],
             math.degrees(math.atan2(drop, cone[1][0] - cone[0][0])) if cone else None, .01, src)
    rows.true("lead-in starts on the outside diameter", bool(cone and outer) and abs(cone[0][1] - outer / 2) < 1e-4, src)
    return 3


def made_end(rows, part, shape, end, src):
    """The outside cylinder, the groove behind the flange and the guide part at the plain end."""
    near = end - DRAWING["guide_max"] - AT
    guide = shape.wall(None, end)
    starts = [x for x in shape.ends(guide) if near <= x < end - AT]
    long = end - starts[0] if len(starts) == 1 else None
    first = DRAWING["groove_width"] if part.flanged else 0
    outer = shape.wall(first, end - long) if long else None
    limits(rows, "D outside diameter, up to the guide part", part.D_limits, outer, src)
    limits(rows, "guide part diameter at the plain end", (part.D + DRAWING["guide_lower"], part.D + DRAWING["guide_upper"]), guide, src)
    low, high = DRAWING["guide_min"], DRAWING["guide_max"]
    full = part.length - starts[0] if long else None         # from L, so that a round that runs out does not shorten it
    rows.num("guide part length", (low + high) / 2, full, (high - low) / 2 + AT, src, f"printed range {low} to {high} mm")
    rows.gap("guide part length as drawn", DRAWING["guide_drawn"], full, src, "a choice inside the printed range")
    if part.flanged:
        groove = shape.wall(0, first)
        limits(rows, "groove behind the flange: diameter", (part.D + DRAWING["groove_lower"], part.D + DRAWING["groove_upper"]), groove, src)
        rows.true("groove behind the flange: 1.0 mm wide, from the flange back face", same(shape.ends(groove), 0, first), src)
        rows.true("groove is under the outside diameter", bool(groove and outer) and groove < outer - .001, src)
        return 6
    return 4


def plain_end(rows, part, shape, end, bore, src):
    """The bore edge at the plain end: sharp, or with RC the round R again. -> the number of circles there on the bore side."""
    if not part.far_round:
        rows.true("the bore edge at the plain end is sharp", bool(bore) and shape.has(end, bore / 2), src)
        return 1
    arc = shape.round(part.length - part.R, bore / 2) if bore else None
    rows.num("RC: R at the plain end", part.R, arc[4] if arc else None, .005, src)
    rows.true("RC: the round is tangent to the bore", arc is not None and abs(arc[2] - arc[0][0]) < AT, src)
    if runs_out(part, bore):
        rows.true("RC: wider than the wall at the guide part, so it runs out into the guide part",
                  arc is not None and abs(arc[1][0] - end) < AT and shape.has(end, arc[1][1]), src)
        return 1
    rows.true("RC: the round ends on the plain end face", arc is not None and abs(arc[1][0] - end) < AT and abs(arc[1][1] - arc[0][1] - arc[4]) < AT, src)
    return 2


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    front, end = -part.T, hi[0] if hi else part.length
    shape = Shape(faces, edges)
    rows.num("T, flange front face before the flange back face" if part.flanged else "entry end face at x = 0", -front, -lo[0] if lo else None, .005, src)
    limits(rows, "L, from the flange back face to the plain end" if part.flanged else "L, end face to end face", part.length_limits, end if hi else None, src)
    bore = shape.wall(front + part.R, part.length - part.R if part.far_round else end, inner=True)
    limits(rows, "P bore" if part.made else "d bore", part.d_limits, bore, src)
    if part.flanged:
        flange(rows, part, shape, src)
    entry_end(rows, part, shape, front, bore, src)
    circles = (made_end if part.made else stock_end)(rows, part, shape, end, src)
    circles += 2 + plain_end(rows, part, shape, end, bore, src) + (3 if part.flanged else 0)
    if part.flanged and not part.made:
        rows.true("the barrel starts at the flange back face", any(shape.has(0, r) for r in shape.radii[1:-1]), src)
    rows.eq("cylinder diameters", 2 + part.made + 2 * part.flanged - (part.flanged and not part.made), len(shape.radii), src)
    rows.eq("circular edges, so nothing extra", circles, len(shape.rings), src)
    if not part.made:
        outer = shape.wall(0, end - DRAWING["lead_length"])
        rows.num("N wall", part.N, (outer - bore) / 2 if bore and outer else None, .02, src, "reference dimension, (D - d)/2")
    undrawn = [("material, surface treatment and hardness", part.material), ("surface roughness and concentricity", "printed")]
    if part.flanged and not part.made:
        undrawn.append(("undercut behind the flange", "drawn, no size"))
    for name, printed in undrawn:
        rows.rows.append((GAP, name, printed, "-", "", src, "not modeled; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "locating-bushing")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
