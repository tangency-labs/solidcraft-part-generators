"""Spec check of an inserted dowel pin against MISUMI 2019 US pp.2450-2451, read from data/ on its own (never the designs' tables).

The pin lies along X. x = 0 is the end drawn on the left: the l2 end of MSV and MSVC, the tapped end of every other type (the large
end of MTT). x = L is the other end: the l1 end, or the small end of MTT, where the crown starts. Checked: one closed body; the
lengths; D across the pin and the air vent flat; each end's chamfer or radius, its radial and axial sizes separately and on its own
end; the tapped bore, its depth l and its thread at x = 0 only (the tap drill is not printed); the through hole of THS and THSS; the taper and crown of MTT.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING, K15, crown

TOL = 1e-6


def rings(edges):
    """(radius, x) of every circular edge or arc around the X axis, from its start, middle and end points."""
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


def _at(circles, x):
    return [r for r, s in circles if abs(s - x) < 1e-4]


def _nearest(values, wanted):
    return min(values, key=lambda v: abs(v - wanted)) if values else None


def _end(rows, src, circles, x, sign, outside, label, radial, axial, tol=.001):
    """One end: the radius of the end face's rim and where the full diameter starts, seen from that end."""
    face = _at(circles, x)
    rim = max(face) if face else None
    got_radial = outside - rim if rim is not None else None
    walls = [sign * (s - x) for r, s in circles if abs(r - outside) < 1e-4]
    got_axial = min((w for w in walls if w > -1e-4), default=None)
    rows.num(f"{label}, radial", radial, got_radial, tol, src)
    rows.num(f"{label}, axial", axial, got_axial, tol, src)


def evaluate(part, measurement, faces, edges, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed pin body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    size = [hi[i] - lo[i] for i in range(3)] if lo and hi else [None] * 3
    circles = rings(edges)
    taper = part.design == "taper-pin"
    vented = part.design in ("radius-tapped-pin", "tapped-pin")
    half = part.d / 2
    rows.num("left end face at x = 0", 0, lo[0] if lo else None, .001, src)
    if taper:
        height, radius = crown(part.d)
        big = half + part.length / (2 * DRAWING["taper"])
        rows.num("overall length, L and the crown", part.length + height, size[0], .001, src, "R = D; L ends where the crown starts")
        rows.num("diameter across the large end (Y)", 2 * big, size[1], .001, src, "D + L/50")
        rows.num("diameter across the large end (Z)", 2 * big, size[2], .001, src, "D + L/50")
        rows.num("large end at x = 0, no chamfer", big, max(_at(circles, 0), default=None), .001, src)
        rows.num("D at the small end, x = L", half, _nearest(_at(circles, part.length), half), .001, src, "taper 1:50 on the diameter")
        rows.true("crown on the small end, x = L", hi and abs(hi[0] - part.length - height) < .001, src)
    else:
        rows.num("L length", part.length, size[0], .001, src, "end face to end face")
        rows.num("D across the pin (Y)", part.d, size[1], .001, src)
        if vented:
            rows.num("D less the air vent flat (Z)", part.d - DRAWING["vent_depth"], size[2], .001, src, "printed 0.15 +-0.05")
        else:
            rows.num("D across the pin (Z)", part.d, size[2], .001, src)
        outer = [c for c in hole_cylinders(faces) if abs(c["radius"] - half) < 1e-4]
        rows.eq("outside cylinder of diameter D", 1, len(outer), src)
        _end(rows, src, circles, part.length, -1, half, "l1 chamfer at x = L", part.l1 * K15, part.l1)
        if part.design == "radius-tapped-pin":
            low, high = DRAWING["radius_min"], DRAWING["radius_max"]
            mid, band = (low + high) / 2, (high - low) / 2 + .001
            _end(rows, src, circles, 0, 1, half, "R0.1~0.2 at x = 0", mid, mid, band)
        else:
            _end(rows, src, circles, 0, 1, half, "l2 chamfer at x = 0", part.l2_radial, part.l2)
    inner = sorted(round(c["radius"], 4) for c in hole_cylinders(faces)
                   if abs(c["axis"][0]) > .999999 and c["radius"] < half - 1e-4 and math.hypot(c["origin"][1], c["origin"][2]) < 1e-4)
    through = DRAWING["through_hole"] / 2
    expected = [part.thread] if part.thread else []
    if part.design == "hollow-pin":
        expected.append(through)
    rows.eq("coaxial holes", len(expected), len(inner), src)
    if part.design == "hollow-pin":
        rows.num(f"hole diameter {2 * through:g}", 2 * through, 2 * _nearest(inner, through) if inner else None, .002, src,
                 "printed through hole")
    if not part.thread:
        rows.eq("no thread", 0, len(threads), src)
        return rows
    r = max(inner, default=0)                        # the tapped bore as measured: its tap drill is not printed
    rows.true("tapped bore opens on x = 0", any(abs(v - r) < .001 for v in _at(circles, 0)), src)
    rows.true("no tapped bore on x = L", all(abs(v - r) > .001 for v in _at(circles, part.length)), src)
    rows.true(f"tapped bore ends at l = {part.depth:g}", any(abs(v - r) < .001 for v in _at(circles, part.depth)), src)
    rows.rows.append((GAP, "tap drill bore diameter", "not printed", "-", "", src, "appearance, approximate; never checked"))
    if part.design == "hollow-pin":
        rows.true("through hole reaches x = L", any(abs(v - 1) < .001 for v in _at(circles, part.length)), src)
    designation = part.thread.split("x")[0]
    rows.eq("one thread", 1, len(threads), src)
    thread = threads[0] if len(threads) == 1 else {}
    rows.eq("thread size", designation, thread.get("designation"), src)
    if thread:
        ends = sorted(thread["axis_point"][0] + thread["axis"][0] * thread[k] for k in ("start", "end"))
    else:
        ends = [None, None]
    rows.num("thread starts at x = 0", 0, ends[0], .01, src)
    rows.num("thread ends at l", part.depth, ends[1], .01, src)
    rows.rows.append((GAP, "pilot hole and drill point beyond l", "not dimensioned", "-", "", src, "not modeled"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}},
                                  {"command": "model.threads", "params": {}}], out, "dowel-pin")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"), _reply(result[3], "threads"))
