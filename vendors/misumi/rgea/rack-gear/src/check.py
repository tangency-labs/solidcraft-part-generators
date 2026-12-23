"""Spec check of an inserted rack against MISUMI 2019 US p.1505 and p.1506, read from data/ on its own (never the design's tables).

The sides are named from the page, not from the recipe. The rack lies along X from the datum end x = 0 (the machined end, on the
left of the front view) to x = L. The teeth point to +Z from the flat bottom z = 0. The front view shows the face y = 0: the side
holes and counterbores start there. Holes are measured by their signed distance from x = 0, y = 0 and z = 0.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure
from .catalogue import THREADS

TOL = 1e-5
DEPTH_TOL = 0.01
MOST_THREADED = 3          # more holes than this are plain tap drill holes, the thread named in the description


def _points(edge):
    out = [edge.get(k) for k in ("start", "mid", "end")]
    return out if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in out) else None


def _straight_on_front(edges):
    """(start, end) of every straight edge of the front face y = 0."""
    for ps in map(_points, edges):
        if not ps or any(abs(p[1]) > TOL for p in ps):
            continue
        a, m, b = ps
        if math.dist(a, b) > TOL and all(abs(m[i] - (a[i] + b[i]) / 2) < TOL for i in range(3)):
            yield a, b


def lands(part, edges):
    """(from, to) along X of every tooth tip land on the front face."""
    return sorted(tuple(sorted((a[0], b[0]))) for a, b in _straight_on_front(edges)
                  if abs(a[2] - part.height) < TOL and abs(b[2] - part.height) < TOL)


def flanks(part, edges):
    """(x on the pitch line z = h, dx/dz) of every sloped straight edge of the front face."""
    out = []
    for a, b in _straight_on_front(edges):
        if abs(a[2] - b[2]) > TOL and abs(a[0] - b[0]) > TOL:
            slope = (b[0] - a[0]) / (b[2] - a[2])
            out.append((a[0] + (part.pitch_height - a[2]) * slope, slope))
    return out


def _teeth(rows, part, edges, src):
    pitch = math.pi * part.module
    tangent = math.tan(math.radians(20))
    land = pitch / 2 - 2 * part.module * tangent
    rows.num("P pitch (module x pi against the printed P)", part.pitch, pitch, 0.001, src)
    found = lands(part, edges)
    expected = []
    index = 0
    while (index + 0.5) * pitch - land / 2 < part.length - TOL:
        center = (index + 0.5) * pitch
        expected.append((center - land / 2, min(center + land / 2, part.length)))
        index += 1
    worst = max((max(abs(a - c), abs(b - d)) for (a, b), (c, d) in zip(found, expected)), default=None)
    rows.eq("tip lands on the front face", len(expected), len(found), src, "first crest P/2 from the datum end")
    rows.num("tip land ends from x = 0", 0, worst if len(found) == len(expected) else None, 1e-4, src,
             "crests at P/2 + i x P; tooth thickness P/2 on the pitch line")
    full = sum(1 for a, b in found if b - a > land - 1e-4)
    whole = abs(part.length - round(part.length / pitch) * pitch) < 0.05
    if part.form == "std" and part.teeth is not None and whole:
        rows.eq("printed number of effective teeth", part.teeth, full, src)
        far = part.length - (found[-1][0] + found[-1][1]) / 2 if found else None
        rows.num("P/2 from the last crest to the far end", part.pitch / 2, far, 0.02, src)
    elif part.teeth is not None:
        why = "the economy type prints no tooth position" if part.form == "economy" else \
            "the printed L is not a whole number of pitches, so P/2 cannot hold at both ends"
        rows.gap("printed number of effective teeth and the far end", part.teeth, full, src, why)
    sides = flanks(part, edges)
    rows.true("tooth flanks on the front face", len(sides) >= 2 * len(expected) - 1, src, f"{len(sides)} flanks")
    angle = max((abs(math.degrees(math.atan(abs(s))) - 20) for _, s in sides), default=None)
    rows.num("flank angle from upright: 20 deg pressure angle", 0, angle, 0.001, src)
    offsets = []
    for x, slope in sides:
        gap = round(x / pitch) * pitch                     # the nearest tooth gap; the first is centered on the datum end
        offsets.append(abs((x - gap) * math.copysign(1, slope) - pitch / 4))
    rows.num("flanks cross the pitch line h a quarter pitch from each gap center", 0, max(offsets, default=None), 1e-4, src)
    rows.rows.append((GAP, "tooth depth below the pitch line and root shape", "not printed", "-", "", src,
                      "standard tooth form (1.25 x module), not printed; never checked"))


def _placed(threads):
    """(axis index, the two other coordinates, low end, high end, designation) of every thread."""
    out = []
    for thread in threads:
        axis, at = thread["axis"], thread["axis_point"]
        i = max(range(3), key=lambda k: abs(axis[k]))
        if abs(abs(axis[i]) - 1) > 1e-9:
            continue
        ends = sorted(at[i] + axis[i] * thread[k] for k in ("start", "end"))
        out.append((i, tuple(at[k] for k in range(3) if k != i), ends[0], ends[1], thread.get("designation")))
    return out


def _wanted_threads(part):
    """(name, axis index, printed coordinates {other index: value}, low end, high end, M) of every tapped hole the code orders."""
    out = []
    threaded = len(part.positions) <= MOST_THREADED
    if threaded and part.holes in ("A", "HT"):
        out += [(f"bottom hole {n}", 2, {0: x}, 0.0, 1.5 * part.thread, part.thread) for n, x in enumerate(part.positions, 1)]
    if threaded and part.holes == "ST":
        out += [(f"side hole {n}", 1, {0: x, 2: part.pitch_height / 2}, 0.0, 1.5 * part.thread, part.thread)
                for n, x in enumerate(part.positions, 1)]
    if part.alteration:
        m = part.end_thread
        out.append(("datum end tap", 0, {2: part.pitch_height / 2}, 0.0, 2.0 * m, m))
    if part.alteration == "WMC":
        m = part.end_thread
        out.append(("far end tap", 0, {2: part.pitch_height / 2}, part.length - 2.0 * m, part.length, m))
    return out


def _threads(rows, part, threads, src):
    placed = _placed(threads)
    wanted = _wanted_threads(part)
    rows.eq("tapped holes", len(wanted), len(threads), src)
    for name, axis, printed, low, high, m in wanted:
        match = None
        for t in placed:
            others = dict(zip([k for k in range(3) if k != axis], t[1]))
            near = all(abs(others[k] - v) < 1e-3 for k, v in printed.items())
            if t[0] == axis and near and abs(t[2] - low) < DEPTH_TOL and abs(t[3] - high) < DEPTH_TOL:
                match = t
        rows.true(f"{name}: position and depth M x {2 if axis == 0 else 1.5}", match is not None, src,
                  ", ".join(f"{'xyz'[k]} = {v:g}" for k, v in printed.items()) + f", {'xyz'[axis]} {low:g} to {high:g}")
        rows.eq(f"{name}: thread", f"M{m}", match[4] if match else None, src)
    if wanted or part.positions and part.holes in ("A", "HT", "ST"):
        rows.rows.append((GAP, "tap drills, and the position of bottom and end holes across the width", "not printed", "-", "", src,
                          "appearance; never checked"))


def _rings(edges, axis_point, radius):
    """The y stations of the circular edges of this radius around the line along Y through (x, z)."""
    out = set()
    for ps in map(_points, edges):
        if not ps or math.dist(ps[0], ps[1]) < TOL:
            continue
        if all(abs(math.hypot(p[0] - axis_point[0], p[2] - axis_point[1]) - radius) < 1e-4 for p in ps) \
                and max(p[1] for p in ps) - min(p[1] for p in ps) < TOL:
            out.add(round(ps[0][1], 4))
    return sorted(out)


def _plain(rows, part, edges, src):
    """Four or more tapped holes: no thread features, so each hole's mouth and end are measured on its tap drill."""
    if len(part.positions) <= MOST_THREADED or part.holes not in ("A", "HT", "ST"):
        return
    radius = float(THREADS[f"M{part.thread}"]["tap_drill"]) / 2
    side = part.holes == "ST"
    for n, x in enumerate(part.positions, 1):
        found = _rings(edges, (x, part.pitch_height / 2), radius) if side else _floor_rings(edges, (x, part.width / 2), radius)
        rows.eq(f"{'side' if side else 'bottom'} hole {n}: position and depth M x 1.5 (plain hole)",
                [0.0, round(1.5 * part.thread, 4)], found, src, f"x = {x:g}")
    rows.rows.append((GAP, f"thread M{part.thread} of the {len(part.positions)} mounting holes", f"M{part.thread}", "-", "", src,
                      "named in the description; no thread feature"))


def _floor_rings(edges, axis_point, radius):
    """The z stations of the circular edges of this radius around the line along Z through (x, y)."""
    flipped = [{k: [p[0], p[2], p[1]] for k, p in zip(("start", "mid", "end"), ps)} for ps in map(_points, edges) if ps]
    return _rings(flipped, axis_point, radius)


def _bores(rows, part, faces, src):
    """Every hole the code orders, counted by the direction of its cylinder faces, and no other."""
    count = len(part.positions)
    wanted = [1 if part.alteration else 0, {"Z": 2 * count, "ST": count}.get(part.holes, 0),
              count if part.holes in ("A", "HT") else 0]
    found = hole_cylinders(faces)
    for i, name in enumerate("XYZ"):
        rows.eq(f"cylinder faces along {name} (one per hole and diameter)", wanted[i],
                sum(1 for c in found if abs(c["axis"][i]) > .999999), src)


def _counterbores(rows, part, edges, src):
    z = part.pitch_height / 2
    for n, x in enumerate(part.positions if part.holes == "Z" else (), 1):
        rows.eq(f"counterbore hole {n}: d1 from the floor to the back face", [round(part.z1, 4), round(part.width, 4)],
                _rings(edges, (x, z), part.d1 / 2), src, f"x = {x:g}, z = h/2")
        rows.eq(f"counterbore hole {n}: d2 from the front face, Z1 deep", [0.0, round(part.z1, 4)],
                _rings(edges, (x, z), part.d2 / 2), src)


def evaluate(part, measurement, faces, edges, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed rack body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    rows.num("datum end at x = 0, front face at y = 0, bottom at z = 0", 0, max(map(abs, lo)) if lo else None, TOL, src)
    for name, spec, i in (("L overall length", part.length, 0), ("W width", part.width, 1), ("H height to the tips", part.height, 2)):
        rows.num(name, spec, hi[i] - lo[i] if lo and hi else None, TOL, src)
    _teeth(rows, part, edges, src)
    _threads(rows, part, threads, src)
    _plain(rows, part, edges, src)
    _bores(rows, part, faces, src)
    _counterbores(rows, part, edges, src)
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}},
                                  {"command": "model.threads", "params": {}}], out, "rack-gear")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"), _reply(result[3], "threads"))
