"""Spec check of an inserted MISUMI plastic knob against the 2019 US pp.3220-3221 tables, read from data/ on its own.

The knob lies along X: the mounting face (the end of the boss or neck) is at x = 0, the face of the head at -H, the stud at +X and the
tapped hole from x = 0 into -X. A drawing's "up" is +Y. Checked from the inserted body: one closed body, H and the stud length from the
bounding box, d on the mounting face, D (or the span), the boss length S from the back of the head, the wing and butterfly thickness,
the number and places of the lobe notches (and the printed D1), the stud or the tapped hole and their thread. The outline of the head
has no printed size and is not checked.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = 1e-5


def points(edges):
    out = []
    for edge in edges:
        for key in ("start", "mid", "end"):
            p = edge.get(key)
            if isinstance(p, (list, tuple)) and len(p) == 3:
                out.append(p)
    return out


def rings(edges):
    """(radius, x) of every circular edge around the X axis."""
    out = []
    for edge in edges:
        pts = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in pts):
            continue
        if max(math.dist(p, q) for p in pts for q in pts) < TOL:
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in pts], [p[0] for p in pts]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def x_cylinders(faces):
    """(radius, y, z) of every cylinder face along X, once per axis line and radius."""
    out = []
    for face in faces:
        c = face.get("cylinder")
        if not c or abs(c["axis"][0]) < .999999:
            continue
        item = (c["radius"], c["origin"][1], c["origin"][2])
        if not any(math.dist(item, other) < TOL for other in out):
            out.append(item)
    return out


def along_x(threads):
    """(designation, first x, last x) of every thread along X."""
    out = []
    for thread in threads:
        axis, at = thread["axis"], thread["axis_point"]
        if abs(abs(axis[0]) - 1) < 1e-9:
            out.append((thread.get("designation"), *sorted(at[0] + axis[0] * thread[key] for key in ("start", "end"))))
    return out


def _ring_at(circles, radius, x):
    return any(abs(r - radius) < TOL and abs(s - x) < TOL for r, s in circles)


def head_rows(rows, part, cyls, pts, lo, hi, src):
    """D (or the span), S and the thickness, by family."""
    size = [hi[i] - lo[i] for i in range(3)] if lo else [None] * 3
    coaxial = [r for r, y, z in cyls if math.hypot(y, z) < TOL]
    across = 2 * max(coaxial) if coaxial else None
    back = None
    if part.family == "mushroom":
        rows.num("D head diameter (rim)", part.D, across, .002, src)
        rows.num("D head extent (Y)", part.D, size[1], .002, src)
        rows.num("D head extent (Z)", part.D, size[2], .002, src)
    elif part.family == "butterfly":
        rows.num("wing span 18 (Y)", part.D, size[1], .002, src)
        rows.num("centered on the axis (Y)", 0, (lo[1] + hi[1]) / 2 if lo else None, .002, "recipe convention")
        rows.num("boss diameter across the thickness (Z)", part.d, size[2], .002, src)
        wing = [p[2] for p in pts if abs(p[1]) > part.d / 2 + .5]
        rows.num("wing thickness 7 (Z)", part.B, max(wing) - min(wing) if wing else None, .002, src)
        back = [p[0] for p in pts if abs(math.hypot(p[1], p[2]) - part.d / 2) < TOL and p[0] < -TOL]
        back = min(back) if back else None
    elif part.family == "wing":
        tips = [(r, y, z) for r, y, z in cyls if abs(y) > TOL and abs(z) < TOL]
        rows.eq("two rounded wing tips on the Y axis", [-1, 1], sorted(int(math.copysign(1, y)) for r, y, z in tips), src)
        radius = tips[0][0] if tips else None
        rows.num("B wing thickness (Z, twice R)", part.B, 2 * radius if radius else None, .002, src)
        rows.num("R = B/2 tip radius", part.B / 2, radius, .002, src)
        rows.num("D wing span (Y)", part.D, size[1], .002, src)
        rows.num("centered on the axis (Y)", 0, (lo[1] + hi[1]) / 2 if lo else None, .002, "recipe convention")
        ends = [p[0] for p in pts if abs(p[1]) >= (part.D - part.B) / 2 - TOL]
        back = max(ends) if ends else None
    else:
        rows.num("D head diameter (the lobes)", part.D, across, .002, src)
        outer = [p[0] for p in pts if abs(math.hypot(p[1], p[2]) - part.D / 2) < TOL]
        back = max(outer) if outer else None
    if part.part_type == "NPEF":            # no S is printed for NPEF
        rows.rows.append((GAP, "S boss, mounting face to the back of the head (-X)", "not printed", "-", "", src,
                          "scaled from the drawing; never checked"))
    elif part.family != "mushroom":
        rows.num("S boss, mounting face to the back of the head (-X)", part.S, -back if back is not None else None, .002, src)


def notch_rows(rows, part, cyls, src):
    # The notch radius is not printed, so the notches are found by their place off the axis, never by their size.
    found = [(r, y, z) for r, y, z in cyls if math.hypot(y, z) > TOL]
    rows.eq("lobe notches", part.lobes, len(found), src)
    radii = [r for r, y, z in found]
    rows.gap("notch radius (appearance, approximate)", part.notch_r, radii[0] if radii and max(radii) - min(radii) < .002 else None,
             src, "the page prints no size for the lobe outline")
    start = {3: 60, 4: 45, 5: 36, 6: 30}[part.lobes]
    first = 180 if part.lobes in (3, 5) else start
    want = sorted(round((first + k * 360 / part.lobes) % 360, 2) for k in range(part.lobes))
    got = sorted(round(math.degrees(math.atan2(z, y)) % 360, 2) % 360 for r, y, z in found)
    rows.eq("notch directions from +Y (drawing up) toward +Z, degrees", want, got, "the front view")
    bottoms = [2 * (math.hypot(y, z) - r) for r, y, z in found]
    bottom = bottoms[0] if bottoms and max(bottoms) - min(bottoms) < .002 else None
    if part.D1:
        rows.num("D1 across the notch bottoms", part.D1, bottom, .002, src)
    else:
        rows.gap("diameter at the notch bottoms (appearance, approximate)", part.bottom_d, bottom, src,
                 "the page prints no size for the lobe outline")


def end_rows(rows, part, cyls, circles, threads, src):
    """The stud or the tapped hole, and the thread."""
    # The bore of a tapped hole (tap drill) is not printed: it is found as the one round face on the axis inside the thread size.
    radius = part.m / 2
    if part.tapped:
        inside = [r for r, y, z in cyls if math.hypot(y, z) < TOL and r < part.m / 2 - TOL]
        radius = inside[0] if len(inside) == 1 else -1.0
    there = any(abs(r - radius) < TOL and math.hypot(y, z) < TOL for r, y, z in cyls)
    placed = along_x(threads)
    mine = [t for t in placed if t[0] == f"M{part.m}"]
    rows.eq("one thread", 1, len(threads), src)
    if part.tapped:
        rows.true(f"M{part.m} tapped hole on the axis", there, src)
        rows.rows.append((GAP, "bore of the tapped hole (tap drill)", "not printed", "-", "", src, "appearance, approximate; never checked"))
        rows.true("Lf hole bottom, depth from the mounting face (-X)", _ring_at(circles, radius, -part.Lf), src)
        rows.true("hole opens on the mounting face", _ring_at(circles, radius, 0), src)
        want = (-part.Lf, 0)
    else:
        rows.true(f"M{part.m} stud on the +X side", there and _ring_at(circles, radius, part.L), src)
        want = (0, part.L)
    rows.num(f"M{part.m} thread from x", want[0], mine[0][1] if len(mine) == 1 else None, .002, src)
    rows.num(f"M{part.m} thread to x", want[1], mine[0][2] if len(mine) == 1 else None, .002, src)


def evaluate(part, measurement, faces, edges, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    rows.num("H face of the head (-X) to the mounting face", part.H, -lo[0] if lo else None, .002, src)
    rows.num("L stud beyond the mounting face (+X)", part.L, hi[0] if hi else None, .002, src)
    cyls, circles, pts = x_cylinders(faces), rings(edges), points(edges)
    face = [r for r, x in circles if abs(x) < TOL]
    rows.num("d boss diameter at the mounting face", part.d, 2 * max(face) if face else None, .002, src)
    head_rows(rows, part, cyls, pts, lo, hi, src)
    if part.lobes:
        notch_rows(rows, part, cyls, src)
    end_rows(rows, part, cyls, circles, threads, src)
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}},
                                  {"command": "model.threads", "params": {}}], out, "plastic-knob")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"), _reply(result[3], "threads"))
