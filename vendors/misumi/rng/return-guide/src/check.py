"""Spec check of an inserted return guide against MISUMI 2019 US p.1522, read from data/ (never the design's tables).

The sides are named from the page: the flat back with the two threads is x = 0, the flat bottom z = 0, and the rounded side with the groove looks
to +X and +Z. y = 0 is the middle of the width. Both arcs have their center G behind the back and G below the bottom.
"""
import math

from runtime.check import Rows, hole_cylinders, run_measure

TOL = 1e-3


def near(a, b, tol=TOL):
    return a is not None and b is not None and abs(a - b) <= tol


def mouths(edges, y, z):
    """{diameter: sorted x} of the circular edges around the X-direction axis through (y, z)."""
    out = {}
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points) or math.dist(points[0], points[1]) < TOL:
            continue
        radii = [math.hypot(p[1] - y, p[2] - z) for p in points]
        if max(radii) - min(radii) < TOL and all(near(p[0], points[0][0]) for p in points):
            out.setdefault(round(2 * radii[0], 3), set()).add(round(points[0][0], 3) + 0.0)
    return {d: sorted(places) for d, places in out.items()}


def _groove(rows, part, faces, src):
    plane = [f for f in faces if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")]
    for sign, name in ((-1, "-Y"), (1, "+Y")):
        sides = sorted(round(f["centroid"][1], 3) + 0.0 for f in plane if f["plane_normal"][1] * sign > .999999)
        rows.eq(f"flat faces that look to {name}: a groove wall at B/2 and the outside at A/2",
                sorted(round(v, 3) + 0.0 for v in (-sign * part.B / 2, sign * part.A / 2)), sides, src)
    round_faces = [f["cylinder"] for f in faces if f.get("cylinder") and abs(f["cylinder"]["axis"][1]) > .999999]
    center = [c for c in hole_cylinders([{"cylinder": c} for c in round_faces])]
    found = sorted(round(c["radius"], 3) for c in center if near(c["origin"][0], -part.G) and near(c["origin"][2], -part.G))
    rows.eq("round faces across the width: r and R, center G behind the back and G below the bottom", [part.r, part.R], found, src)
    rows.eq("no other round face across the width", 2, len(center), src)
    rows.num("D groove depth, R less r", part.D, found[-1] - found[0] if len(found) == 2 else None, TOL, src)
    for radius, name, wanted in ((part.r, "groove bottom r in the middle", [0.0]),
                                 (part.R, "outside R on both sides of the groove", [-(part.A + part.B) / 4, (part.A + part.B) / 4])):
        own = sorted(round(f["centroid"][1], 3) + 0.0 for f in faces if f.get("cylinder") and f.get("centroid")
                     and abs(f["cylinder"]["axis"][1]) > .999999 and near(f["cylinder"]["radius"], radius))
        rows.eq(name, [round(v, 3) + 0.0 for v in wanted], own, src)


def _threads(rows, part, edges, threads, src):
    height = part.height - part.E
    rows.eq("threads", 2, len(threads), src)
    for y in (-part.C / 2, part.C / 2):
        label = f"thread at y = {y:g}, E below the top edge of the back"
        found = mouths(edges, y, height)
        rows.eq(f"{label}: one hole from the back, F deep", [0.0, part.F], next(iter(found.values())) if len(found) == 1 else None, src)
        rows.gap(f"{label}: tap drill of {part.M}", part.pilot, next(iter(found), None), src, "not printed; approximate; never checked")
        own = [t for t in threads if abs(abs(t["axis"][0]) - 1) < 1e-6 and near(t["axis_point"][1], y) and near(t["axis_point"][2], height)]
        rows.eq(f"{label}: M", [part.M], [t.get("designation") for t in own], src)
        ends = sorted(own[0]["axis_point"][0] + own[0]["axis"][0] * own[0][k] for k in ("start", "end")) if len(own) == 1 else [None, None]
        rows.num(f"{label}: starts at the back", 0, ends[0], TOL, src)
        rows.num(f"{label}: ends at the depth F", part.F, ends[1], TOL, src)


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
    for name, spec, got in (("flat back at x = 0", 0, lo[0]), ("flat bottom at z = 0", 0, lo[2]), ("A/2 on the -Y side", -part.A / 2, lo[1]),
                            ("A/2 on the +Y side", part.A / 2, hi[1]), ("front edge, from R and G", part.height, hi[0]),
                            ("top edge of the back, from R and G", part.height, hi[2])):
        rows.num(name, spec, got, TOL, src)
    _groove(rows, part, faces, src)
    _threads(rows, part, edges, threads, src)
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}},
                                  {"command": "model.faces", "params": {"body": "Main"}}, {"command": "model.edges", "params": {"body": "Main"}}],
                         out, "return-guide")
    return evaluate(part, result[0], _reply(result[2], "faces"), _reply(result[3], "edges"), _reply(result[1], "threads"))
