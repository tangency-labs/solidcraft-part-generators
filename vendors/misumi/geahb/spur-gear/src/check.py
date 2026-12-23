"""Spec check of an inserted spur gear against MISUMI 2019 US p.1480, read from data/ on its own (never the design's tables).

The sides are named from the page, not from the recipe. The axis is X; the toothed zone starts at x = 0 and the hub of shapes K and B
lies toward +X. The keyway and the tapped hole are on the +Y side, where a tooth is centered. Shape A ends at x = B.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 1e-5
FLANK_TOL = 0.025          # the arc through three involute points is within 0.02 mm of the involute
THREAD_TOL = 0.5           # the tapped hole ends on two curved faces


def points(edge):
    out = [edge.get(k) for k in ("start", "mid", "end")]
    return out if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in out) else None


def radius(p):
    return math.hypot(p[1], p[2])


def tooth_offset(p, teeth):
    """(tooth number, angle in radians from the center of that tooth) of a point, tooth 0 centered on +Y."""
    pitch = 2 * math.pi / teeth
    angle = math.atan2(p[2], p[1])
    number = math.floor(angle / pitch + .5)
    return number % teeth, angle - number * pitch


def at_station(edges, x):
    return [ps for ps in map(points, edges) if ps and all(abs(p[0] - x) < TOL for p in ps)]


def tip_arcs(part, edges, x):
    """{tooth number: (lowest, highest angle)} of the arcs on the tip circle at this station."""
    out = {}
    for ps in at_station(edges, x):
        if not all(abs(radius(p) - part.tip_d / 2) < 1e-4 for p in ps) or max(math.dist(p, ps[1]) for p in ps) < TOL:
            continue
        number, mid = tooth_offset(ps[1], part.teeth)
        offsets = [mid] + [tooth_offset(p, part.teeth)[1] for p in (ps[0], ps[2])]
        low, high = out.get(number, (math.inf, -math.inf))
        out[number] = (min(low, *offsets), max(high, *offsets))
    return out


def flank_edges(part, edges):
    """The flank curves on the x = 0 face: one end where the involute starts, the other on the tip circle."""
    from .catalogue import DRAWING
    base = float(DRAWING["module"]) * part.teeth / 2 * math.cos(math.radians(float(DRAWING["pressure_angle"])))
    start = max(base, part.root_d / 2)
    out = []
    for ps in at_station(edges, 0.0):
        ends = sorted((radius(ps[0]), radius(ps[2])))
        if abs(ends[0] - start) < 1e-4 and abs(ends[1] - part.tip_d / 2) < 1e-4:
            out.append(ps)
    return out


def flank_error(part, flanks):
    """The largest distance, along the circle, of a flank point from the involute."""
    from .catalogue import half_angle
    worst = 0.0
    for ps in flanks:
        for p in ps:
            r = radius(p)
            worst = max(worst, abs(abs(tooth_offset(p, part.teeth)[1]) - half_angle(part.teeth, r)) * r)
    return worst


def planes(faces, axis):
    """Centroids of the flat faces whose normal is along this axis. A tip or root face also reports a normal, so the type decides."""
    return [f["centroid"] for f in faces if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")
            and abs(abs(f["plane_normal"][axis]) - 1) < 1e-9]


def cylinders(faces, axis):
    return [c for c in hole_cylinders(faces) if abs(c["axis"][axis]) > .999999]


def evaluate(part, measurement, faces, edges, threads=()):
    from .catalogue import half_angle
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed gear body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    rows.num("toothed zone starts at x = 0", 0, lo[0] if lo else None, TOL, src)
    rows.num("L overall length" if part.shape != "A" else "B face width (shape A)", part.length, hi[0] - lo[0] if lo else None, TOL, src)

    tips = tip_arcs(part, edges, 0.0)
    rows.eq("teeth on the x = 0 face", part.teeth, len(tips), src)
    half = half_angle(part.teeth, part.tip_d / 2)
    widths = [high - low for low, high in tips.values()]
    rows.num("tooth thickness on the tip circle D", 2 * half * part.tip_d / 2,
             max(widths, key=lambda w: abs(w - 2 * half)) * part.tip_d / 2 if widths else None, .005, src, "involute, no backlash")
    rows.true("a tooth is centered on +Y", 0 in tips and abs(sum(tips[0])) < 1e-6, src, "the page leaves the position open")
    flanks = flank_edges(part, edges)
    rows.eq("tooth flanks on the x = 0 face", 2 * part.teeth, len(flanks), src)
    rows.num("flank distance from the involute", 0, flank_error(part, flanks) if flanks else None, FLANK_TOL, src,
             "module 1.5, 20 degrees")
    round_faces = [c["radius"] for c in cylinders(faces, 0) if math.hypot(c["origin"][1], c["origin"][2]) < TOL]
    for label, diameter in (("G root diameter", part.root_d), ("D tip diameter", part.tip_d), ("P bore", part.bore)):
        got = [2 * r for r in round_faces if abs(2 * r - diameter) < 1e-4]
        rows.num(label, diameter, got[0] if got else None, 1e-4, src)
    if part.shape != "A":
        rows.true("teeth end at x = B", any(abs(c[0] - part.face) < TOL for c in planes(faces, 0)), src)
        rim = [radius(p) for ps in at_station(edges, part.length) for p in ps if radius(p) > part.bore / 2 + part.key_t + .5]
        rows.num("H hub diameter at x = L", part.hub_d, 2 * max(rim) if rim else None, 1e-4, src, "hub on the +X side")

    floor = [c for c in planes(faces, 1) if c[1] > 0 and abs(c[0]) < part.length + 1 and abs(c[2]) < TOL
             and part.bore / 2 < c[1] < part.bore / 2 + 4]
    walls = sorted(c[2] for c in planes(faces, 2) if 0 < c[1] < part.bore / 2 + 4)
    if part.key_b:
        rows.num("t keyway floor above the bore center line (+Y)", part.bore / 2 + part.key_t, floor[0][1] if floor else None, 1e-4, src)
        rows.num("b keyway width", part.key_b, walls[-1] - walls[0] if len(walls) >= 2 else None, 1e-4, src)
    else:
        rows.eq("no keyway", 0, len(walls), src)

    holes = cylinders(faces, 1)
    if part.screw:
        x = part.length - part.hub_off
        found = [c for c in holes if abs(c["origin"][0] - x) < 1e-4 and abs(c["origin"][2]) < 1e-4]
        rows.true("l2 tapped hole axis from the hub end", len(holes) >= 1 and len(found) == len(holes), src, f"x = {x:g}")
        rows.rows.append((GAP, "bore of the tapped hole (tap drill)", "not printed", "-", "", src, "appearance, approximate; never checked"))
        rows.eq("one tapped hole", 1, len(threads), src)
        thread = threads[0] if len(threads) == 1 else None
        ok = thread and thread.get("designation") == f"M{part.screw}" and abs(abs(thread["axis"][1]) - 1) < 1e-9
        ends = sorted(thread["axis_point"][1] + thread["axis"][1] * thread[k] for k in ("start", "end")) if ok else [None, None]
        rows.true(f"M{part.screw} thread", bool(ok), src)
        rows.num("thread ends at the hub surface (+Y)", part.hub_d / 2, ends[1], THREAD_TOL, src)
        rows.num("thread starts at the bore or keyway", part.bore / 2 + part.key_t, ends[0], THREAD_TOL, src)
    else:
        rows.eq("no tapped hole", 0, len(holes) + len(threads), src)
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": "Gear"}},
                                  {"command": "model.edges", "params": {"body": "Gear"}},
                                  {"command": "model.threads", "params": {}}], out, "spur-gear")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"), _reply(result[3], "threads"))
