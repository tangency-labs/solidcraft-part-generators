"""Spec check of an inserted D cut compact collar against MISUMI 2019 US p.360, read from data/ on its own (never the designs' tables).

Frame as the front view is printed: axis Z, faces at z = 0 and z = B, +X right, +Y up. Checked: one body (slit) or two (split); the
outside circle, the flat on top at H and the width; the bore; the slit W and, on slit collars, its blind end Z on the right; the clamp
screw on the left (both sides on split collars) with its thread above the slit, its clearance hole d and its head seat at Y below; the
two M1 holes in the flat at P, threaded to h; the edge chamfers on the outside and the bore of both faces.
"""
import math

from runtime.check import Rows, run_measure

from .catalogue import DRILLS

TOL = .002


def _cylinders(faces, axis, radius):
    """(x, y, z) origins of cylinder faces along `axis` (0, 1 or 2) with this radius."""
    out = []
    for face in faces:
        c = face.get("cylinder")
        if c and abs(c["axis"][axis]) > .999999 and abs(c["radius"] - radius) < TOL:
            out.append(c["origin"])
    return out


def _planes(faces, axis):
    return [f["centroid"] for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][axis]) > .999999]


def _spread(values):
    out = []
    for v in sorted(values):
        if not out or v - out[-1] > TOL:
            out.append(v)
    return out


def rings(edges):
    """(radius about Z, z) of every circular edge or arc centered on the collar axis."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < 1e-6:
            continue
        radii, stations = [math.hypot(p[0], p[1]) for p in points], [p[2] for p in points]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def evaluate(part, bodies, faces, edges, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    split = part.design == "split-collar"
    half_w, outer, bore = part.w / 2, part.d1 / 2, part.bore / 2
    closed = bodies and all(b.get("closed") for b in bodies)
    rows.eq("closed bodies", 2 if split else 1, len(bodies) if closed else 0, src)
    boxes = [b["bbox"] for b in bodies if b.get("bbox")]
    low = [min(b["min"][i] for b in boxes) for i in range(3)] if boxes else [None] * 3
    high = [max(b["max"][i] for b in boxes) for i in range(3)] if boxes else [None] * 3
    at_slit = math.sqrt(outer * outer - half_w * half_w)       # the widest point of a side the slit runs through
    rows.num("outside circle, left, at the slit", -at_slit, low[0], .001, src)
    rows.num("outside circle, right", at_slit if split else outer, high[0], .001, src, "" if split else "whole: the relief is blind")
    rows.num("outside circle, bottom (-D1/2)", -outer, low[1], .001, src)
    rows.num("flat on top at H", part.h_flat, high[1], .001, src, "the D cut")
    rows.num("face at z = 0", 0, low[2], .001, src)
    rows.num("B width", part.b, high[2], .001, src)
    rows.true("bore on the axis, D + 0.03", any(math.hypot(o[0], o[1]) < TOL for o in _cylinders(faces, 2, bore)), src,
              "middle of +0.01 to +0.05")
    walls = _planes(faces, 1)
    for label, side in (("upper", 1), ("lower", -1)):
        rows.true(f"slit W, {label} wall, on the left", any(abs(c[1] - side * half_w) < TOL and c[0] < 0 for c in walls), src)
        rows.true(f"slit W, {label} wall, on the right", any(abs(c[1] - side * half_w) < TOL and c[0] > 0 for c in walls), src)
    ends = _spread(c[0] for c in _planes(faces, 0) if abs(c[1]) < half_w + TOL)
    if split:
        rows.eq("no blind end of a slit", 0, len(ends), src)
    else:
        rows.num("Z, blind end of the slit, on the right", part.z, ends[0] if len(ends) == 1 else None, .001, src,
                 "lower bound of the printed Z")
    drill = DRILLS[part.m] / 2
    xs = [-part.x] + ([part.x] if split else [])
    for radius, name in ((drill, f"{part.m} tap drill above the slit"), (part.clearance / 2, "d clearance below the slit"),
                         (part.r, "R screw head seat")):
        found = _cylinders(faces, 1, radius)
        if radius == drill and part.m1 == part.m:            # the M1 holes have the same drill: those at P are checked below
            found = [o for o in found if abs(abs(o[0]) - part.p / 2) > TOL]
        if radius == part.r and not split:
            rows.true(f"{name} round", bool(found), src)
        rows.eq(f"{name}: clamp screw axes at x", " ".join(f"{v:g}" for v in xs),
                " ".join(f"{round(v, 3):g}" for v in _spread(o[0] for o in found)), src)
        rows.true(f"{name}: at B/2", found and all(abs(o[2] - part.b / 2) < TOL for o in found), src)
    seats = [c for c in walls if abs(c[1] + part.y) < TOL]
    rows.eq("screw head seat floors at y = -Y, their sides", " ".join(sorted("-" if x < 0 else "+" for x in xs)),
            " ".join(sorted({"-" if c[0] < 0 else "+" for c in seats})), src)
    if split:
        sides = _spread(c[2] for c in _planes(faces, 2) if c[1] < -part.y + TOL)
        rows.eq("seats open to the outside, walls 2R apart", f"{part.b / 2 - part.r:g} {part.b / 2 + part.r:g}",
                " ".join(f"{round(v, 3):g}" for v in sides if TOL < v < part.b - TOL), src)
    top = DRILLS[part.m1] / 2
    found = _cylinders(faces, 1, top)
    if part.m1 == part.m:                                  # the clamp holes have the same drill: keep those at P
        found = [o for o in found if all(abs(o[0] - x) > TOL for x in xs)]
    rows.eq(f"{part.m1} holes in the flat at -P/2 and +P/2", f"{-part.p / 2:g} {part.p / 2:g}",
            " ".join(f"{round(v, 3):g}" for v in _spread(o[0] for o in found)), src)
    wanted = sorted([(part.m, -part.x)] + ([(part.m, part.x)] if split else []) + [(part.m1, -part.p / 2), (part.m1, part.p / 2)],
                    key=lambda t: t[1])
    got = sorted(((t.get("designation"), round(t["axis_point"][0], 3)) for t in threads), key=lambda t: t[1])
    rows.eq("threads and their x", " ".join(f"{m}@{x:g}" for m, x in wanted), " ".join(f"{m}@{x:g}" for m, x in got), src)
    for thread in threads:
        x = thread["axis_point"][0]
        ys = sorted(thread["axis_point"][1] + thread["axis"][1] * thread[k] for k in ("start", "end"))
        if abs(abs(x) - part.p / 2) < TOL:
            rows.num(f"M1 thread at x = {x:g} starts at the flat", part.h_flat, ys[1], .01, src)
            rows.num(f"M1 thread at x = {x:g}, depth h", part.h, ys[1] - ys[0], .01, src)
        else:
            rows.true(f"clamp thread at x = {x:g} is above the slit", ys[0] > -TOL and ys[1] > half_w + 1, src)
    circles = rings(edges)
    c = part.chamfer
    for z, inward in ((0, c), (part.b, part.b - c)):
        for name, on_face, behind in (("outside", outer - c, outer), ("bore", bore + c, bore)):
            rows.true(f"C {c:g} chamfer, {name}, face z = {z:g}", any(abs(r - on_face) < TOL and abs(s - z) < TOL for r, s in circles)
                      and any(abs(r - behind) < TOL and abs(s - inward) < TOL for r, s in circles), src)
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out,
                         "d-cut-collar")
    bodies = result[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    geometry = run_measure(design, commands, out, "d-cut-collar-geometry") if commands else []
    return evaluate(part, bodies, [f for reply in geometry for f in reply.get("faces", [])],
                    [e for reply in geometry for e in reply.get("edges", [])], result[1].get("threads", []))
