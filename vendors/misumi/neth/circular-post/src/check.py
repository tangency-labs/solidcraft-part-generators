"""Spec check of an inserted MISUMI circular post against 2019 US pp.2220-2221, read from data/ on its own (never the designs' tables).

The post lies along X as the page draws it. x = 0 is the left body face: the M stud runs from there to x = -F, the body to x = L and,
on the both-ends-threaded types, the N stud to x = L + its length. Wrench flats are at y = -W/2 and y = +W/2. Checked: one closed
body; the lengths and D; each stud's diameter and thread on its own end; R0.5 at the root of the M stud and the plain length A; the
tapped end's bore on the right end only and its thread with the printed depth (the drill itself is not printed); the flats, W, SC and l1.
"""
import math

from runtime.check import GAP, Rows, run_measure

from .catalogue import DRAWING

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


def _axial_cylinders(faces):
    """Radii of the cylinder faces on the X axis."""
    return [c["radius"] for c in (f.get("cylinder") for f in faces)
            if c and abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < TOL]


def _flat_edges(edges, half):
    """x of every edge point on a plane y = +half or -half that is off the X axis plane: the corners of a flat."""
    out = {1: [], -1: []}
    for edge in edges:
        for key in ("start", "end"):
            p = edge.get(key)
            if isinstance(p, (list, tuple)) and len(p) == 3 and abs(abs(p[1]) - half) < TOL and abs(p[2]) > .05:
                out[1 if p[1] > 0 else -1].append(p[0])
    return out


def evaluate(part, bodies, faces, edges, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    closed = bodies and all(b.get("closed") for b in bodies)
    rows.eq("one closed post body", 1, len(bodies) if closed else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    size = [hi[i] - lo[i] for i in range(3)] if lo and hi else [None] * 3
    end = part.length + part.tip
    rows.num("F, tip of the M stud (left end, x = -F)", -part.f, lo[0] if lo else None, .001, src)
    rows.num("right end at x = L" + (" + N stud length" if part.tip else ""), end, hi[0] if hi else None, .001, src)
    rows.num("D across the body (Y)", part.d, size[1], .001, src, "nominal; printed 0/-0.1")
    rows.num("D across the body (Z)", part.d, size[2], .001, src, "nominal; printed 0/-0.1")
    circles, radii = rings(edges), _axial_cylinders(faces)

    def ring(radius, x):
        return any(abs(r - radius) < TOL and abs(s - x) < TOL for r, s in circles)

    def cylinder(radius):
        return any(abs(r - radius) < TOL for r in radii)

    m, n = float(part.m) / 2, float(part.n) / 2
    fillet = DRAWING["root_fillet"]
    rows.true("body cylinder of diameter D", cylinder(part.d / 2), src)
    rows.true(f"M stud diameter {part.m}", cylinder(m) and ring(m, -part.f), src, "at the left tip")
    rows.true("R0.5 where the M stud meets the body", ring(m, -fillet) and ring(m + fillet, 0), src)
    if part.kind == "H":
        rows.true(f"tapped bore for M{part.n} opens on x = L", any(r < n - TOL and abs(s - part.length) < TOL for r, s in circles), src)
        rows.true("tapped bore reaches the printed thread depth, N x 2",
                  any(r < n - TOL and TOL < s <= part.length - part.drill_depth + TOL for r, s in circles), src)
        rows.true("no bore in the M end", not any(r < m - TOL and abs(s + part.f) < TOL for r, s in circles), src)
        rows.rows.append((GAP, "tap drill bore, its diameter and floor", "not printed", "-", "", src, "appearance, approximate; never checked"))
    else:
        rows.true(f"N stud diameter {part.n}", cylinder(n) and ring(n, end) and ring(n, part.length), src, "from x = L to the right tip")
        rows.rows.append((GAP, "relief neck at the root of the N stud", "drawn without a size", "-", "", src, "not modeled"))
    wanted = []
    if part.m != "2.6":
        wanted.append((f"M{part.m}", -part.f, -part.a))
    if part.n != "2.6":
        wanted.append((f"M{part.n}", part.length - DRAWING["tap_factor"] * float(part.n), part.length) if part.kind == "H"
                      else (f"M{part.n}", part.length, end))
    got = []
    for thread in threads:
        spot = sorted(thread["axis_point"][0] + thread["axis"][0] * thread[k] for k in ("start", "end"))
        got.append((thread.get("designation"), spot[0], spot[1]))
    got.sort(key=lambda t: t[1])
    rows.eq("threads", len(wanted), len(got), src)
    for index, (name, start, stop) in enumerate(wanted):
        label = "M thread, left" if start < 0 else "N thread, right"
        seen = got[index] if index < len(got) else (None, None, None)
        rows.eq(f"{label}: size", name, seen[0], src)
        rows.num(f"{label}: starts", start, seen[1], .01, src)
        rows.num(f"{label}: ends", stop, seen[2], .01, src, "A stays plain" if start < 0 else "")
    half = part.w / 2
    corners = _flat_edges(edges, half)
    walls = [f for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][1]) > .999999]
    if not part.flats:
        rows.eq("no wrench flats", 0, len(walls), src)
        return rows
    for side, name in ((-1, "-W/2"), (1, "+W/2")):
        rows.true(f"wrench flat at y = {name}", any(abs(f["centroid"][1] - side * half) < TOL for f in walls), src)
        rows.num(f"flat at y = {name}: SC from the left face", part.sc, min(corners[side], default=None), .001, src)
        rows.num(f"flat at y = {name}: l1 long", part.flat_length,
                 max(corners[side]) - min(corners[side]) if corners[side] else None, .001, src)
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out,
                         "circular-post")
    bodies = result[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    geometry = run_measure(design, commands, out, "circular-post-geometry") if commands else []
    return evaluate(part, bodies, [f for reply in geometry for f in reply.get("faces", [])],
                    [e for reply in geometry for e in reply.get("edges", [])], result[1].get("threads", []))
