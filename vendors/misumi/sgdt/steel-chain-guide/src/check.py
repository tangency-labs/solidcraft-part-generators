"""Spec check of an inserted steel chain guide against MISUMI 2019 US p.1534, read from data/ (never the design's tables).

The sides are named from the page: the guide runs along X from x = 0 to x = L, the back is z = 0 and the top, with the slopes at both ends, z = H.
-Y is the side the reader looks at in the front view: the side tapped holes (ST) and the counterbores (Z) open there. The back tapped holes (HT)
open at z = 0. Every edge and thread is looked for on the axis of its own hole.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING

TOL = 1e-3


def near(a, b, tol=TOL):
    return a is not None and b is not None and abs(a - b) <= tol


def steps(edges, x, other, axis):
    """{diameter: sorted places along the axis} of the circular edges around the hole axis through (x, other); axis 1 is Y, 2 is Z."""
    out = {}
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points) or math.dist(points[0], points[1]) < TOL:
            continue
        radii = [math.hypot(p[0] - x, p[3 - axis] - other) for p in points]
        if max(radii) - min(radii) < TOL and all(near(p[axis], points[0][axis]) for p in points):
            out.setdefault(round(2 * radii[0], 3), set()).add(round(points[0][axis], 3) + 0.0)
    return {d: sorted(places) for d, places in out.items()}


def _top(rows, part, faces, src):
    rise = math.radians(DRAWING["cut_angle"])
    long, drop = DRAWING["cut_length"], DRAWING["cut_length"] * math.tan(rise)
    flat = [f for f in faces if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")]
    for sign, name, middle in ((-1, "x = 0", long / 2), (1, "x = L", part.length - long / 2)):
        slope = [f["centroid"] for f in flat if f["plane_normal"][2] > .1 and f["plane_normal"][0] * sign > .1]
        rows.eq(f"one slope at the {name} end of the top", 1, len(slope), src)
        normal = [f["plane_normal"] for f in flat if f["centroid"] in slope]
        rows.num(f"30 degrees between slope and top, {name} end", DRAWING["cut_angle"],
                 math.degrees(math.atan2(sign * normal[0][0], normal[0][2])) if normal else None, .01, src)
        rows.num(f"15 slope length, {name} end (middle of the slope)", middle, slope[0][0] if slope else None, TOL, src)
        rows.num(f"slope at the {name} end starts at the top H", part.H - drop / 2, slope[0][2] if slope else None, TOL, src)


def _holes(rows, part, edges, threads, src):
    kind, front = part.machining, -part.A / 2
    axis, other = (2, 0.0) if kind == "HT" else (1, part.H * DRAWING["side_height"])
    mouth = 0.0 if kind == "HT" else front
    where = "from the back up" if kind == "HT" else "from the -Y side, H/2 above the back"
    for n, x in enumerate(part.positions, 1):
        found = steps(edges, x, other, axis)
        label = f"hole {n} at x = {x:g}"
        if kind == "Z":
            rows.eq(f"{label}: d2 counterbore, Z1 deep from the -Y side", [round(front, 3), round(front + part.Z1, 3)], found.get(round(part.d2, 3)), src)
            rows.eq(f"{label}: d1 from the counterbore through to the +Y side", [round(front + part.Z1, 3), round(-front, 3)],
                    found.get(round(part.d1, 3)), src)
            continue
        places = next(iter(found.values())) if len(found) == 1 else None
        rows.eq(f"{label}: one hole, M x 1.5 deep {where}", [round(mouth, 3) + 0.0, round(mouth + part.depth, 3)], places, src,
                "goes through" if kind == "ST" and near(part.depth, part.A) else "")
        rows.gap(f"{label}: tap drill of {part.M}", part.pilot, next(iter(found), None), src, "not printed; approximate; never checked")
        own = [t for t in threads if abs(abs(t["axis"][axis]) - 1) < 1e-6 and near(t["axis_point"][0], x) and near(t["axis_point"][3 - axis], other)]
        rows.eq(f"{label}: thread", [part.M], [t.get("designation") for t in own], src)
        ends = sorted(own[0]["axis_point"][axis] + own[0]["axis"][axis] * own[0][k] for k in ("start", "end")) if len(own) == 1 else [None, None]
        rows.num(f"{label}: thread starts at the mouth", mouth, ends[0], TOL, src)
        rows.num(f"{label}: thread depth M x 1.5", part.depth, ends[1] - ends[0] if ends[0] is not None else None, TOL, src)


def evaluate(part, measurement, faces, edges, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    if not lo or not hi:
        rows.true("the body has a size", False, src)
        return rows
    for name, spec, got in (("start end at x = 0", 0, lo[0]), ("L far end", part.length, hi[0]), ("A/2 on the -Y side", -part.A / 2, lo[1]),
                            ("A/2 on the +Y side", part.A / 2, hi[1]), ("back at z = 0", 0, lo[2]), ("H height", part.H, hi[2])):
        rows.num(name, spec, got, TOL, src)
    _top(rows, part, faces, src)
    rows.eq("cylinders", len(part.positions) * (2 if part.machining == "Z" else 1), len(hole_cylinders(faces)), src)
    rows.eq("threads", len(part.positions) if part.M else 0, len(threads), src)
    _holes(rows, part, edges, threads, src)
    if part.machining == "HT":
        rows.rows.append((GAP, "back tapped holes in the middle of A", "not printed", "-", "", src, "drawn on the center line; never checked against a number"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}},
                                  {"command": "model.faces", "params": {"body": "Main"}}, {"command": "model.edges", "params": {"body": "Main"}}],
                         out, "steel-chain-guide")
    return evaluate(part, result[0], _reply(result[2], "faces"), _reply(result[3], "edges"), _reply(result[1], "threads"))
