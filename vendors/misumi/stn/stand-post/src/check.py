"""Spec check of an inserted MISUMI post for stands against 2019 US p.2230, read from data/ on its own (never the design's tables).

The post lies along X as the page draws it: the end nearest to the groove at x = 0 (left), the other end at x = L. The groove is centered at
x = l, h wide at the diameter D. A hollow post has the bore (d) from end to end. MTC taps the end away from the groove, x = L.
Checked: one closed body; D and L; every circular edge with its place, so also l, h, (D1), (d), the depth of the tap and the end it is on;
the thread. (D1) and (d) are printed in parentheses. The slope of the groove flanks and the tap drill are not printed.
"""
import math

from runtime.check import GAP, Rows, run_measure, uniq

TOL = .002


def rings(edges):
    """(radius, x) of every circular edge or arc around the X axis."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < 1e-6:
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def walls(faces):
    """Radii of the cylinder faces around the X axis."""
    return uniq([c["radius"] for c in (f.get("cylinder") for f in faces)
                 if c and abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < TOL], tol=TOL)


def spelled(values):
    return ", ".join(f"{v + 0.0:.3f}" for v in values) or "none"


def evaluate(part, bodies, faces, edges, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    rows.eq("one closed body", 1, len(bodies) if bodies and all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min") or [None] * 3, box.get("max") or [None] * 3
    half = part.d / 2
    rows.num("end next to the groove at x = 0", 0, lo[0], TOL, src)
    rows.num("L, the other end", part.length, hi[0], TOL, src)
    for name, want, got in (("D/2 toward -Y", -half, lo[1]), ("D/2 toward +Y", half, hi[1]), ("D/2 toward -Z", -half, lo[2]), ("D/2 toward +Z", half, hi[2])):
        rows.num(name, want, got, TOL, src, f"nominal; printed limits of D {part.d_limits[0]:.6g} to {part.d_limits[1]:.6g}")

    found = rings(edges)

    def at(radius):
        return sorted({round(x, 3) + 0.0 for r, x in found if abs(r - radius) < TOL})

    rows.eq("edges of the diameter D at x", spelled(sorted([0.0, *part.groove, part.length])), spelled(at(half)), src,
            "both ends, and the two sides of the groove h wide about x = l" if part.groove else "MN: no groove")
    neck = part.neck_d / 2
    bottom = at(neck)
    if part.groove:
        inside = len(bottom) == 2 and part.groove[0] - TOL < bottom[0] < bottom[1] < part.groove[1] + TOL
        rows.true("groove bottom of the diameter (D1) inside the groove", inside, src, "a printed reference dimension")
    known = [half, neck] if part.groove else [half]
    if part.hollow:
        known.append(part.bore / 2)
        rows.eq("edges of the bore (d) at x", spelled([0.0, part.length]), spelled(at(part.bore / 2)), src, "a printed reference dimension; open from end to end")
    inner = [(r, x) for r, x in found if all(abs(r - v) > TOL for v in known)]
    if part.tap:
        m = float(part.tap)
        rows.eq(f"edges of the bore for M{part.tap} at x", spelled([part.length - part.tap_depth, part.length]),
                spelled(sorted({round(x, 3) + 0.0 for _, x in inner})), src, "MTC: only in the end away from the groove, M x 2 deep")
        rows.true(f"bore for M{part.tap}, smaller than the thread", inner and all(.375 * m < r < .5 * m - TOL for r, _ in inner), src)
        known.append(inner[0][0] if inner else 0.0)
    else:
        rows.eq("other round edges", 0, len(inner), src)
    rows.eq("radii of the cylinder faces", spelled(sorted(known)), spelled(walls(faces)), src)

    rows.eq("threads", 1 if part.tap else 0, len(threads), src)
    if part.tap:
        t = threads[0] if len(threads) == 1 else None
        span = sorted(t["axis_point"][0] + t["axis"][0] * t[k] for k in ("start", "end")) if t else (None, None)
        rows.eq("thread size", f"M{part.tap}", t.get("designation") if t else None, src)
        rows.num("thread from x", part.length - part.tap_depth, span[0], .01, src)
        rows.num("thread to x", part.length, span[1], .01, src)
        for name in ("tap drill diameter", "drill beyond the thread depth, and its point"):
            rows.rows.append((GAP, name, "not printed", "-", "", src, "never checked"))
    if part.groove:
        rows.rows.append((GAP, "slope of the groove flanks", "drawn at 45 degrees", "-", "", src, "measured from the drawing; never checked"))
    for name, value in (("fit g6 of D", "limits printed"), ("material and hardness", part.material)):
        rows.rows.append((GAP, name, value, "-", "", src, "never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "stand-post")
    bodies = result[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    geometry = run_measure(design, commands, out, "stand-post-geometry") if commands else []
    return evaluate(part, bodies, [f for reply in geometry for f in reply.get("faces", [])],
                    [e for reply in geometry for e in reply.get("edges", [])], result[1].get("threads", []))
