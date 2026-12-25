"""Spec check of an inserted locating pin against MISUMI 2019 US pp.1586-1587, from the sizes of the code alone (never the design's tables).

The pin lies on the X axis, its shank end at x = 0 and its head toward +X. Checked: one closed body, its extents and volume, the chamfer on each
end, the shoulder, the R0.5 of RC at the shoulder, and the thread of MH in the head end with its size, place and depth.
"""
import math

from runtime.check import GAP, Rows, run_measure

from .catalogue import LIMITS

TOL = .003


def volume(part, head_c, pilot):
    """Shank and head less their 45 degree chamfers, the radius of RC, less the tap hole."""
    out = 0
    for radius, length, c in ((part.d / 2, part.l, part.c), (part.p / 2, part.b, head_c)):
        out += math.pi * (radius * radius * length - c * c * (radius - c / 3))
    if part.alteration == "RC":
        c = LIMITS["rc_radius"]                         # the area between the arc and its corner, turned about the axis (Pappus)
        area = c * c * (1 - math.pi / 4)
        out += 2 * math.pi * area * (part.d / 2 + c * (10 - 3 * math.pi) / (12 - 3 * math.pi))
    return out - math.pi * pilot * pilot * part.depth


def _points(edge):
    points = [edge.get(k) for k in ("start", "mid", "end")]
    return points if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points) else None


def evaluate(part, measurement, edges, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    lo, hi = body.get("bbox", {}).get("min"), body.get("bbox", {}).get("max")
    d, r, shoulder, end = part.d / 2, part.p / 2, part.l, part.l + part.b
    for i, (axis, low, high) in enumerate((("X", 0, end), ("Y", -r, r), ("Z", -r, r))):
        rows.num(f"from {axis}", low, lo[i] if lo else None, .005, src)
        rows.num(f"to {axis}", high, hi[i] if hi else None, .005, src)
    lines = [p for p in map(_points, edges) if p]

    def radii(x):
        """Radii of the round edges about the pin axis at x."""
        found = []
        for line in lines:
            sizes = [math.hypot(p[1], p[2]) for p in line]
            if all(abs(p[0] - x) < TOL for p in line) and max(sizes) - min(sizes) < TOL:
                found.append(sizes[0])
        return found

    def ring(x, radius):
        return any(abs(size - radius) < TOL for size in radii(x))

    rows.true("chamfer C on the shank end", ring(0, d - part.c) and ring(part.c, d), src)
    if part.alteration == "RC":
        c = LIMITS["rc_radius"]
        rows.true("R0.5 leaves the shank 0.5 before the shoulder", ring(shoulder - c, d), src)
        rows.true("R0.5 meets the shoulder", ring(shoulder, d + c), src)
        rows.true("no corner between shank and shoulder", not ring(shoulder, d), src)
    else:
        rows.true("shank D meets the shoulder at L", ring(shoulder, d), src)
    rows.true("shoulder at L, on P", ring(shoulder, r), src)
    head_c = part.head_c
    if part.alteration == "CN":
        # "0.5 or less": the size found is only held against the printed most.
        found = max((size for size in radii(end) if size < r), default=None)
        head_c = None if found is None else r - found
        small = head_c is not None and head_c <= LIMITS["cn_most"] + TOL
        rows.true("chamfer on the head end is at most C0.5, 45 degrees", small and ring(end - head_c, r), src)
        rows.rows.append((GAP, "size of the CN chamfer", "0.5 or less", "-" if head_c is None else f"{head_c:.4f}", "", src, "drawn as 0.5; never checked"))
    else:
        rows.true("chamfer C on the head end", ring(end, r - head_c) and ring(end - head_c, r), src)
    pilot = 0
    if part.alteration == "MH":
        # The bore under the thread (tap drill) is not printed: it is found at the bottom of the hole and only taken off the volume.
        pilot = min((size for size in radii(end - part.depth) if size < float(part.m[1:]) / 2), default=None)
        rows.true("tapped hole ends at its depth from the head end", pilot is not None, src)
        rows.rows.append((GAP, "bore of the tapped hole (tap drill)", "not printed", "-" if pilot is None else f"{2 * pilot:.4f}", "", src,
                          "appearance, approximate; never checked"))
    known = head_c is not None and pilot is not None
    want = volume(part, head_c if known else part.head_c, pilot if known else part.pilot / 2)
    rows.num("volume of the nominal shape", want, body.get("volume_mm3") if known else None, want * 2e-5 + .002, src,
             "derived from the code's sizes; mm3")
    if part.guide:
        rows.rows.append((GAP, "insertion guide of the p6 shank", f"{part.guide:g} long, D -0.01/-0.03", "-", "", src, "a tolerance step: not drawn, never checked"))
    rows.rows.append((GAP, "center holes, identification groove" + ("" if part.alteration == "RC" else ", relief at the shoulder"), "not printed", "-", "", src,
                      "no size on the page: not drawn, never checked"))

    rows.eq("threads", 1 if part.m else 0, len(threads), src)
    if part.m:
        one = threads[0] if len(threads) == 1 else {}
        axis, point = one.get("axis"), one.get("axis_point")
        rows.eq("thread size", part.m, one.get("designation"), src)
        on_axis = bool(axis and point) and abs(abs(axis[0]) - 1) < 1e-9 and math.hypot(point[1], point[2]) < TOL
        rows.true("thread on the pin axis", on_axis, src)
        ends = sorted(point[0] + axis[0] * one[k] for k in ("start", "end")) if on_axis else (None, None)
        rows.num("thread opens in the head end", end, ends[1], .01, src)
        rows.num("thread ends at its depth from there", end - part.depth, ends[0], .01, src)
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


BODY = "Main"            # the recipe's name, whatever spelling of the code was typed


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.edges", "params": {"body": BODY}},
                                  {"command": "model.threads", "params": {}}], out, "locating-pin")
    return evaluate(part, result[0], _reply(result[1], "edges"), _reply(result[2], "threads"))
