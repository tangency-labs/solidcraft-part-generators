"""Spec check of an inserted magnet with holder against the printed 2019 US values, read from data/ (never from the design tables).

The back face is at z = 0 and the magnet face at z = L. Every body (Holder, Magnet and, as the page shows them, Ring, Cover or Pole) is
measured by itself: box, plane faces with their side and height, circle edges with their center, and volume. A part turned over or
mirrored along Z fails, and so does an HXE tapped hole on -X.

Two values of the model are not printed and are never judged as exact: the tap drill (read off the part, only held under the thread
size) and the recess or cover thickness inside its printed range (read off the part and checked as within). Everything that depends on
either is computed with the measured value.
"""
from math import dist, pi

from runtime.check import GAP, Rows, run_measure

TOL = .002


def body_names(part):
    extra = {"flush-magnet": ["Ring"], "ringed-magnet": ["Ring"], "covered-magnet": ["Cover"], "pole-magnet": ["Ring", "Pole"],
             "cup-magnet": ["Ring"]}
    return ["Holder", "Magnet"] + extra.get(part.design, [])


def extents(part, gap=None):
    """body -> (outer diameter, inner diameter, z low, z high) of every part inside the holder. `gap` is the recess of the magnet face,
    or the cover thickness, to use instead of the modeled one."""
    L = part.L
    gap = part.recess if gap is None else gap
    top = L - (part.W if part.design == "pole-magnet" else gap)
    found = {"Magnet": (part.d1, 0, L - part.seat, top)}
    names = body_names(part)
    if "Ring" in names:
        found["Ring"] = (part.d2, part.d1, L - part.step, L - gap)
    if "Cover" in names:
        found["Cover"] = (part.d2, 0, L - gap, L)
    if "Pole" in names:
        found["Pole"] = (part.d1, 0, L - part.W, L)
    return found


def two_steps(part):
    return part.seat - part.step > TOL


def holder_volume(part, drill=None):
    drill = part.drill if drill is None else drill
    R = part.D / 2
    volume = pi * R * R * part.L
    for leg in (part.back_c, part.front_c):
        volume -= pi * leg * leg * (R - leg / 3)
    volume -= pi * (part.d2 / 2) ** 2 * part.step
    if two_steps(part):
        volume -= pi * (part.d1 / 2) ** 2 * (part.seat - part.step)
    return volume - pi * (drill / 2) ** 2 * (part.L - part.seat if part.thread else 0)


def holder_circles(part, drill=None):
    """(z, x of the center, diameter) of every circle edge of the holder."""
    drill = part.drill if drill is None else drill
    L, D = part.L, part.D
    found = [(0, 0, D - 2 * part.back_c), (part.back_c, 0, D), (L - part.front_c, 0, D), (L, 0, D - 2 * part.front_c), (L, 0, part.d2)]
    if two_steps(part):
        found += [(L - part.step, 0, part.d2), (L - part.step, 0, part.d1), (L - part.seat, 0, part.d1)]
    else:
        found += [(L - part.seat, 0, part.d2)]
    if part.thread:
        found += [(0, part.S, drill), (L - part.seat, part.S, drill)]
    return sorted({(round(z, 2) + 0.0, round(x, 2) + 0.0, round(d, 2)) for z, x, d in found})


def holder_faces(part, drill=None):
    """(side along Z, height) -> area of every plane face of the holder."""
    drill = part.drill if drill is None else drill
    L, R = part.L, part.D / 2
    hole = pi * (drill / 2) ** 2
    found = {(-1, 0): pi * (R - part.back_c) ** 2 - hole, (1, L): pi * (R - part.front_c) ** 2 - pi * (part.d2 / 2) ** 2}
    if two_steps(part):
        found[(1, L - part.seat)] = pi * (part.d1 / 2) ** 2 - hole
        found[(1, L - part.step)] = pi * (part.d2 ** 2 - part.d1 ** 2) / 4
    else:
        found[(1, L - part.seat)] = pi * (part.d2 / 2) ** 2 - hole
    return found


def circle(edge):
    """(z, x, y, diameter) of a circular edge in a plane of constant z, else None."""
    points = [edge.get(k) for k in ("start", "mid", "end")]
    if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
        return None
    a, b, c = points
    if max(p[2] for p in points) - min(p[2] for p in points) > TOL or dist(a, b) < TOL:
        return None
    if dist(a, c) < TOL:                    # a full circle: the middle point is opposite the start
        x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    else:
        det = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
        if abs(det) < 1e-9:
            return None
        sq = [p[0] ** 2 + p[1] ** 2 for p in points]
        x = (sq[0] * (b[1] - c[1]) + sq[1] * (c[1] - a[1]) + sq[2] * (a[1] - b[1])) / det
        y = (sq[0] * (c[0] - b[0]) + sq[1] * (a[0] - c[0]) + sq[2] * (b[0] - a[0])) / det
    return a[2], x, y, 2 * dist((x, y), a[:2])


def circles(edges):
    return sorted({(round(z, 2) + 0.0, round(x, 2) + 0.0, round(d, 2)) for z, x, y, d in filter(None, map(circle, edges)) if abs(y) < TOL})


def measured_drill(part, found):
    """Diameter of the one hole at the back face on the tapped hole's axis that is smaller than the thread, else None."""
    if not part.thread:
        return None
    here = [d for z, x, d in found if z == 0 and x == round(part.S, 2) and 0 < d < float(part.thread[1:])]
    return here[0] if len(here) == 1 else None


def measured_gap(part, bodies):
    """(the recess of the magnet face or the cover thickness as measured, or None; whether it is inside the printed range)."""
    name, side = ("Cover", "min") if part.design == "covered-magnet" else ("Magnet", "max")
    end = (bodies.get(name, {}).get("bbox") or {}).get(side)
    if not end:
        return None, False
    gap = part.L - end[2]
    return gap, part.recess_min - TOL <= gap <= part.recess_max + TOL


def plane_areas(faces):
    found = {}
    for f in faces:
        normal, centre = f.get("plane_normal"), f.get("centroid")
        if f.get("surface_type") != "plane" or not normal or not centre or abs(normal[2]) < .999999:
            continue
        key = (1 if normal[2] > 0 else -1, round(centre[2], 2) + 0.0)
        found[key] = found.get(key, 0) + (f.get("area") or 0)
    return found


def _box(rows, name, body, diameter, low, high, src):
    box = body.get("bbox") or {}
    lo, hi = box.get("min") or [None] * 3, box.get("max") or [None] * 3
    for axis, letter in ((0, "X"), (1, "Y")):
        rows.num(f"{name}: diameter along {letter}", diameter, None if lo[axis] is None else hi[axis] - lo[axis], TOL, src)
        rows.num(f"{name}: centered along {letter}", 0, None if lo[axis] is None else hi[axis] + lo[axis], TOL, "recipe convention")
    rows.num(f"{name}: back face height", low, lo[2], TOL, src)
    rows.num(f"{name}: front face height", high, hi[2], TOL, src)


def evaluate(part, measurement, faces, edges, threads):
    """`faces` and `edges`: body name -> list of the model.faces and model.edges reply."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    names = body_names(part)
    found = measurement.get("bodies", [])
    rows.eq("closed bodies", ", ".join(sorted(names)), ", ".join(sorted(str(b.get("name")) for b in found if b.get("closed"))), src)
    bodies = {b.get("name"): b for b in found}

    holder = bodies.get("Holder", {})
    _box(rows, "Holder", holder, part.D, 0, part.L, src)
    got = plane_areas(faces.get("Holder", []))
    round_edges = circles(edges.get("Holder", []))
    drill = measured_drill(part, round_edges)
    want = holder_faces(part, drill)
    rows.eq("Holder: flat faces (side along Z, height)", sorted((s, round(z, 2) + 0.0) for s, z in want), sorted(got), src)
    for (side, z), area in want.items():
        key = (side, round(z, 2) + 0.0)
        rows.num(f"Holder: flat face {'+' if side > 0 else '-'}Z at z = {z:g}", area, got.get(key), .02, src)
    rows.eq("Holder: circle edges (z, center x, diameter)", holder_circles(part, drill), round_edges, src)
    cones = sum(f.get("surface_type") == "cone" for f in faces.get("Holder", []))
    rows.eq("Holder: chamfer cones", 2 if part.front_c else 1, cones, src)
    rows.num("Holder: volume", holder_volume(part, drill), holder.get("volume_mm3"), .05, src)

    gap, within = measured_gap(part, bodies)
    if part.design != "pole-magnet":
        what = "Cover: thickness" if part.design == "covered-magnet" else "Magnet: face behind the front face"
        rows.num(f"{what}, within the printed range", (part.recess_min + part.recess_max) / 2, gap,
                 (part.recess_max - part.recess_min) / 2 + TOL, src, f"{part.recess:g} modeled")
    for name, (outer, inner, low, high) in extents(part, gap if within else None).items():
        body = bodies.get(name, {})
        _box(rows, name, body, outer, low, high, src)
        ends = plane_areas(faces.get(name, []))
        area = pi * (outer ** 2 - inner ** 2) / 4
        rows.num(f"{name}: back face area", area, ends.get((-1, round(low, 2) + 0.0)), .02, src)
        rows.num(f"{name}: front face area", area, ends.get((1, round(high, 2) + 0.0)), .02, src)
        rows.num(f"{name}: volume", area * (high - low), body.get("volume_mm3"), .05, src)

    if not part.thread:
        rows.eq("no thread", 0, len(threads), src)
    else:
        rows.eq("one thread", 1, len(threads), src)
        thread = threads[0] if len(threads) == 1 else {}
        rows.eq("thread size", part.thread, thread.get("designation"), src)
        at = thread.get("axis_point") or [None] * 3
        rows.num("thread axis x (HXE: S toward +X)", part.S, at[0], .01, src)
        rows.num("thread axis y", 0, at[1], .01, src)
        ends = sorted(at[2] + thread["axis"][2] * thread[k] for k in ("start", "end")) if thread else [None, None]
        rows.num("thread starts at the back face", 0, ends[0], .01, src)
        rows.num("thread ends at the magnet seat", part.L - part.seat, ends[1], .01, src)
        rows.rows.append((GAP, "tap drill diameter", "not printed", "-" if drill is None else f"{drill:g}", "", src,
                          "appearance, approximate; never checked"))
    rows.rows.append((GAP, "magnetization, N and S marking", "printed", "-", "", src, "not modeled"))
    rows.rows.append((GAP, "tolerances, materials, plating and forces", "printed", "-", "", src, "nominal values only"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    names = body_names(part)
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}]
    commands += [{"command": f"model.{what}", "params": {"body": n}} for what in ("faces", "edges") for n in names]
    result = run_measure(design, commands, out, "magnet-with-holder")
    faces = {n: _reply(r, "faces") for n, r in zip(names, result[2:])}
    edges = {n: _reply(r, "edges") for n, r in zip(names, result[2 + len(names):])}
    return evaluate(part, result[0], faces, edges, _reply(result[1], "threads"))
