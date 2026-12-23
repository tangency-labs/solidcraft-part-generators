"""Spec check of an inserted adjusting bolt against MISUMI 2019 US pp.1710 and 1711, read from data/ on its own (never the design's tables).

The bolt lies along X: the collar face that L starts from at x = 0, the thread toward +X with its tip at x = L, the neck and the head
toward -X ("head end" is the outer end face of the head). Every length is taken between the flat faces square to the axis, in their order
from the head end to the tip and with the side each one faces; every diameter from the circles on those faces. So a mirrored bolt, or one
with two letters swapped, fails. Values that are read from the drawing or have no printed size are GAP rows, never passes.
"""
import math

from runtime.check import GAP, Rows, run_measure, uniq

TOL = 1e-5
BAND = .002
ROOT3 = math.sqrt(3)
HEXAGON = [(1, 0), (-1, 0), (.5, ROOT3 / 2), (.5, -ROOT3 / 2), (-.5, ROOT3 / 2), (-.5, -ROOT3 / 2)]     # flats left and right, a corner up


def rings(edges):
    """(radius, x) of every circular edge around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        found = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in found):
            continue
        if max(math.dist(p, q) for p in found for q in found) < TOL:
            continue                                      # a collapsed edge, not a circle
        radii, stations = [math.hypot(p[1], p[2]) for p in found], [p[0] for p in found]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def planes(faces):
    return [(f["plane_normal"], f["centroid"]) for f in faces
            if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")]


def end_faces(faces):
    """(x, the side it faces: 1 toward the tip, -1 toward the head end) of the faces square to the axis, from the head end to the tip."""
    found = {(round(c[0], 5) + .0, 1 if n[0] > 0 else -1) for n, c in planes(faces) if abs(n[0]) > .999999}
    return sorted(found)


def flats(faces):
    """(normal y, normal z, distance from the axis, x of the center) of the faces along the axis; the distance is negative in a socket."""
    return [(n[1], n[2], n[1] * c[1] + n[2] * c[2], c[0]) for n, c in planes(faces) if abs(n[0]) < 1e-6]


def across(found):
    """(across the flats, x of their center) of six flats of one hexagon with a corner up; (None, None) when they are not that."""
    if len(found) != 6:
        return None, None
    for y, z in HEXAGON:
        if sum(1 for f in found if math.hypot(f[0] - y, f[1] - z) < 1e-4) != 1:
            return None, None
    half, center = uniq([abs(f[2]) for f in found], tol=1e-4), uniq([f[3] for f in found], tol=1e-4)
    return (2 * half[0], center[0]) if len(half) == len(center) == 1 else (None, None)


def stations(part, faces):
    """The x of each named face, or {} when the faces do not follow each other as the drawing shows (a mirrored bolt has another order)."""
    order = [("head end", -1)]
    if has_socket(part):
        order.append(("socket floor", -1))
    order.append(("head inner face", 1))
    if part.shoulder_l:
        order.append(("shoulder face", 1))
    order += [("collar, neck side", -1), ("collar, thread side", 1), ("tip", 1)]
    found = end_faces(faces)
    if [side for _, side in found] != [side for _, side in order]:
        return {}
    return {name: x for (name, _), (x, _) in zip(order, found)}


def has_socket(part):
    return "l" in part.row


def between(at, far, near):
    return at[near] - at[far] if near in at and far in at else None


def twice(value):
    return None if value is None else 2 * value


def exact(rows, name, spec, got, src, note=""):
    rows.num(name, float(spec), got, BAND, src, note)


def limits(rows, name, bounds, got, src, note=""):
    low, high = bounds
    text = f"printed limits {low:.6g} to {high:.6g} mm"
    rows.num(name, round((low + high) / 2, 6), None if got is None else round(got, 6), round((high - low) / 2, 6), src,
             text + ("; " + note if note else ""))


def never(rows, name, spec, src, why):
    rows.rows.append((GAP, name, str(spec), "-", "", src, "DECLARED GAP: " + why + "; never checked"))


def chamfer_rows(rows, name, spec, at, side, wall, circles, src):
    """Both legs of a C chamfer on the rim of the end face at x = `at`; the wall of radius `wall` lies toward `side`."""
    rim = uniq([r for r, x in circles if at is not None and wall and abs(x - at) < 1e-4], tol=1e-4)
    near = [side * (x - at) for r, x in circles if at is not None and wall and abs(r - wall) < 1e-4 and side * (x - at) > -TOL]
    exact(rows, f"{name}, radial leg", spec, wall - rim[-1] if rim else None, src)
    exact(rows, f"{name}, axial leg", spec, min(near) if near else None, src)


def thread_rows(rows, part, threads, at, src):
    rows.eq("one thread on the bolt", 1, len(threads), src)
    thread = threads[0] if len(threads) == 1 else {}
    name = str(thread.get("designation", "")).replace(" ", "")
    size = f"M{part.m}"
    if part.fine:
        rows.true(f"thread {size} x {part.pitch:g}, fine", name == f"{size}x{part.pitch:g}", src, f"the thread reads {name or '-'}")
    elif part.pitch is None:
        rows.true(f"thread {size}, coarse", name == size, src, f"the thread reads {name or '-'}; the page prints no pitch for this type")
    else:
        rows.true(f"thread {size} x {part.pitch:g}, coarse", name in (size, f"{size}x{part.pitch:g}"), src, f"the thread reads {name or '-'}")
    ends = None
    if thread and "tip" in at:
        axis, point = thread["axis"], thread["axis_point"]
        ends = sorted(point[0] + axis[0] * thread[key] for key in ("start", "end"))
    rows.true("the thread is on the tip side of the collar", ends and ends[0] > at["collar, thread side"] - .01
              and abs(ends[1] - (at["tip"] - tip_chamfer())) < .01, src, "from the collar to the chamfer of the tip")
    never(rows, "thread run-out before the collar", "no size", src, "drawn without a size, so the thread is drawn up to the collar")


def tip_chamfer():
    from .catalogue import DRAWING
    return DRAWING["chamfer"]


def hexagon_rows(rows, name, letter, spec, found, at, far, near, src):
    """A hexagon: its size across the flats, a corner up, and its flats between the two named faces."""
    size, center = across(found)
    exact(rows, f"{letter} {name}, a corner up", spec, size, src)
    middle = (at[far] + at[near]) / 2 if far in at and near in at else None
    rows.true(f"{name}: the flats run from the {far} to the {near}", center is not None and middle is not None
              and abs(center - middle) < 1e-4, src)


def evaluate(part, measurement, faces, edges, threads):
    rows, r = Rows(), part.row
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed bolt body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    at, circles = stations(part, faces), rings(edges)
    rows.true("faces in the printed order from the head end to the tip", at, src, "each face square to the axis, with the side it faces")
    exact(rows, "collar face on the thread side at x = 0", 0, at.get("collar, thread side"), src, "L starts here; the tip is toward +X")

    def on(face):
        """Radii of the circles on a named face, smallest first."""
        return uniq([radius for radius, x in circles if face in at and abs(x - at[face]) < 1e-4], tol=1e-4)

    def pair(face):
        found = on(face)
        return found if len(found) == 2 else (None, None)

    exact(rows, "L collar face on the thread side to the tip", part.length, between(at, "collar, thread side", "tip"), src, "chamfer included")
    exact(rows, "B collar length", r["B"], between(at, "collar, neck side", "collar, thread side"), src)
    knob = bool(part.shoulder_l)
    stop = "shoulder face" if knob else "head inner face"
    limits(rows, f"T collar to the {stop}", part.T_limits, between(at, stop, "collar, neck side"), src, "the middle is drawn")
    exact(rows, ("A knob" if knob else "C hexagon head") + " length", r["A" if knob else "C"], between(at, "head end", "head inner face"), src,
          "without the shoulder" if knob else "")

    thread_r, collar_thread = pair("collar, thread side")
    neck_near, collar_neck = pair("collar, neck side")
    exact(rows, "M thread cylinder at the collar", part.m, twice(thread_r), src)
    limits(rows, "D collar diameter, thread side", part.D_limits, twice(collar_thread), src)
    limits(rows, "D collar diameter, neck side", part.D_limits, twice(collar_neck), src)
    limits(rows, "d neck diameter at the collar", part.d_limits, twice(neck_near), src, "the middle is drawn")
    if knob:
        neck_far, shoulder = pair("shoulder face")
        shoulder_back, knob_r = pair("head inner face")
    else:
        neck_far = (on("head inner face") or [None])[0] if len(on("head inner face")) == 1 else None
    limits(rows, f"d neck diameter at the {stop}", part.d_limits, twice(neck_far), src, "the middle is drawn")
    chamfer_rows(rows, "C1 tip chamfer", tip_chamfer(), at.get("tip"), -1, thread_r, circles, src)

    found = flats(faces)
    outer, inner = [f for f in found if f[2] > 0], [f for f in found if f[2] < 0]
    if knob:
        exact(rows, f"{part.shoulder_l} shoulder between the neck and the knob", part.shoulder_l, between(at, "head inner face", "shoulder face"), src)
        exact(rows, "F knob diameter", r["F"], twice(knob_r), src, "a smooth cylinder; no chamfer on its inner rim")
        chamfer_rows(rows, "C1 knob chamfer at the head end", tip_chamfer(), at.get("head end"), 1, knob_r, circles, src)
        rows.gap("shoulder diameter", part.shoulder_d, twice(shoulder), src, "not printed; drawn as wide as the collar D, never checked")
        rows.true("the shoulder is one cylinder, wider than the neck", shoulder and neck_far and shoulder_back
                  and abs(shoulder - shoulder_back) < 1e-4 and shoulder > neck_far, src, "T ends at it")
        rows.eq("no flats on the outside", 0, len(outer), src)
        never(rows, "crisscross knurl", "no size", src, "named on the drawing without a size, left out")
    else:
        hexagon_rows(rows, "hexagon head across the flats", "E", r["E"], outer, at, "head end", "head inner face", src)
        never(rows, "chamfer of the hexagon toward the neck", "no size", src, "drawn without a size, left out")
    if has_socket(part):
        letter = "E2" if knob else "E1"
        hexagon_rows(rows, "hex socket across the flats", letter, r[letter], inner, at, "head end", "socket floor", src)
        exact(rows, "l socket depth from the head end", r["l"], between(at, "head end", "socket floor"), src, "the full hexagon")
        never(rows, "cone below the hex socket", "no size", src, "drawn without a size, left out")
    else:
        rows.eq("no hex socket", 0, len(inner), src)
    thread_rows(rows, part, threads, at, src)
    never(rows, "surface roughness 25 and 1.6", "printed", src, "not geometry")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    measured = run_measure(design, [{"command": "inspect.measure", "params": {}}], out, "adjusting-bolt")[0]
    bodies = measured.get("bodies", [])
    if len(bodies) != 1:
        return evaluate(part, measured, [], [], [])
    body = {"body": bodies[0]["name"]}
    replies = run_measure(design, [{"command": "model.faces", "params": body}, {"command": "model.edges", "params": body},
                                   {"command": "model.threads", "params": {}}], out, "adjusting-bolt-faces")
    return evaluate(part, measured, _reply(replies[0], "faces"), _reply(replies[1], "edges"), _reply(replies[2], "threads"))
