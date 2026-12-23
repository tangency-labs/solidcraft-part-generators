"""Spec check of an inserted cam follower against MISUMI 2019 US p.1070, read from data/ on its own (never the design's tables).

The follower lies along X: the head face at x = 0, the thread end at x = L. Checked: one closed body; L, D, B1 and B; the shank
diameter and its ends; the outer ring rounds r and, on a crowned ring, where the printed crown radius puts them; the grease hole in the
head face and none at the thread end; the thread, its size, length and end. The side plate diameter and the hole depth are not printed: GAP rows.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = 1e-6


def rings(edges):
    """(radius, x) of every circular edge around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < TOL:
            continue                                      # a collapsed edge, not a circle
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def round_points(part):
    """[(radius, x)] where the outer ring round of the head side meets the side face and the outer surface."""
    gap, half, r = (part.overall - part.width) / 2, part.width / 2, part.round_r
    outer = part.outer / 2
    if not part.crown_r:
        return [(outer - r, gap), (outer, gap + r)]
    big = part.crown_r
    ux = (half - r) / (big - r)
    uy = math.sqrt(1 - ux * ux)
    center = outer - big
    return [(center + (big - r) * uy, gap), (center + big * uy, gap + half - big * ux)]


def along_shaft(threads):
    """[(designation, first x, last x)]. SolidCraft gives start and end along the thread's own axis, counted from its axis point."""
    out = []
    for thread in threads:
        axis, at = thread["axis"], thread["axis_point"]
        if abs(abs(axis[0]) - 1) < 1e-9:
            out.append((thread.get("designation"), *sorted(at[0] + axis[0] * thread[key] for key in ("start", "end"))))
    return out


def evaluate(part, measurement, edges, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    size = [hi[i] - lo[i] for i in range(3)] if lo and hi else [None] * 3
    rows.num("head face at x = 0", 0, lo[0] if lo else None, .001, src)
    rows.num("L head face to thread end", part.length, size[0], .001, src)
    rows.num("D outer diameter (Y)", part.outer, size[1], .001, src)
    rows.num("D outer diameter (Z)", part.outer, size[2], .001, src)
    circles = rings(edges)

    def has(radius, x):
        return any(abs(r - radius) < .002 and abs(s - x) < .002 for r, s in circles)

    gap, hole = (part.overall - part.width) / 2, part.hole_d / 2
    for name, x in (("head face", 0), ("head side of the ring", gap), ("thread side of the ring", part.overall - gap),
                    ("B1 far face", part.overall)):
        rows.true(f"side plate face, {name}", any(r > hole + .002 and abs(s - x) < .002 for r, s in circles), src, f"x = {x:g}")
    head, far = round_points(part), [(r, part.overall - x) for r, x in round_points(part)]
    for name, points in (("head side", head), ("thread side", far)):
        rows.true(f"r round meets the ring side face, {name}", has(*points[0]), src, f"B {part.width:g} centered in B1; r {part.round_r:g}")
        surface = f"crown R{part.crown_r:g}" if part.crown_r else "flat outer surface"
        rows.true(f"r round meets the {surface}, {name}", has(*points[1]), src)
    ring = [s for r, s in circles if r >= head[0][0] - .002]       # from the r rounds out
    rows.num("B outer ring width", part.width, max(ring) - min(ring) if ring else None, .001, src)
    shank = part.d / 2
    rows.true("d shank starts at the B1 face", has(shank, part.overall), src)
    rows.true("d shank ends at L", has(shank, part.length), src)
    rows.true("d1 grease hole opens in the head face", has(hole, 0), src)
    rows.true("no hole at the thread end", not any(r < shank - .002 and abs(s - part.length) < .002 for r, s in circles), src,
              "the page: grease hole on the head only")
    placed = along_shaft(threads)
    rows.eq("threads", 1, len(threads), src)
    one = placed[0] if len(placed) == 1 else (None, None, None)
    rows.eq("thread size", part.thread, one[0], src)
    rows.num("thread ends at L", part.length, one[2], .01, src)
    rows.num("l thread length", part.thread_length, None if one[1] is None else one[2] - one[1], .01, src)
    for name in ("side plate diameter", "grease hole depth"):
        rows.rows.append((GAP, name, "not printed", "-", "", src, "appearance, approximate; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.edges", "params": {"body": part.code}},
                                  {"command": "model.threads", "params": {}}], out, "cam-follower")
    return evaluate(part, result[0], _reply(result[1], "edges"), _reply(result[2], "threads"))
