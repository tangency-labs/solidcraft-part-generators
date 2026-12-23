"""Spec check of an inserted MISUMI hexagonal post against 2019 US pp.2208-2209, read from data/ on its own (never the designs' tables).

The post lies along X as the page draws it: the hexagon from x = 0 (left) to x = L (right), a stud from x = 0 to the left. M is the left
end, N the right end. The end view is drawn with two flats upright (B along Y) and a corner on top ((C) along Z). Measured: one closed
body; B on each of the six flats; L, the stud length and every end face, shoulder and bore floor from the flat faces across X; each bore
on its own end; the threads with their size, start and end.
"""
import math

from runtime.check import GAP, Rows, run_measure

from .catalogue import DRAWING

TOL = .002
SIDES = {0: "+Y", 60: "+Y +Z", 120: "-Y +Z", 180: "-Y", 240: "-Y -Z", 300: "+Y -Z"}


def rings(edges):
    """(radius, x) of every circular edge or arc around the X axis. A side of the hexagon is none: its middle lies nearer to the axis than its ends."""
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


def planes(faces):
    return [(f["plane_normal"], f["centroid"]) for f in faces
            if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")]


def across(faces, sign):
    """x of every flat face that looks along -X or +X."""
    return sorted({round(c[0], 3) + 0.0 for n, c in planes(faces) if n[0] * sign > .9999})


def sides(faces):
    """{direction in degrees from +Y toward +Z: distance from the axis} of the flat faces along the post."""
    out = {}
    for n, c in planes(faces):
        if abs(n[0]) < 1e-4:
            out.setdefault(round(math.degrees(math.atan2(n[2], n[1])), 2) % 360 + 0.0, []).append(n[1] * c[1] + n[2] * c[2])
    return out


def placed(threads):
    """(designation, low x, high x) by position."""
    out = []
    for t in threads:
        low, high = sorted(t["axis_point"][0] + t["axis"][0] * t[k] for k in ("start", "end"))
        out.append((t.get("designation"), low, high))
    return sorted(out, key=lambda t: t[1:])


def faces_across(part):
    """The flat faces across X the page asks for: those that look left (-X) and those that look right (+X)."""
    left, right = {0.0}, {part.length}
    if part.stud:
        left.add(-part.stud)
        return left, right | {part.length - part.n_depth}
    m, n = float(part.m), float(part.n)
    if not part.meets or m > n:
        left.add(part.m_depth)              # the floor of the M bore, or its shoulder around a smaller N bore
    if not part.meets or n > m:
        right.add(part.length - part.n_depth)
    return left, right


def evaluate(part, bodies, faces, edges, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    rows.eq("closed bodies", "Post", ", ".join(str(b.get("name")) for b in bodies if b.get("closed")), src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    size = [hi[i] - lo[i] for i in range(3)] if lo and hi else [None] * 3
    rows.num("left end, the stud tip" if part.stud else "left end face", -part.stud, lo[0] if lo else None, TOL, src)
    rows.num("L, right end face", part.length, hi[0] if hi else None, TOL, src)
    flats = sides(faces)
    rows.eq("flats along the post", 6, sum(len(v) for v in flats.values()), src)
    for angle, name in SIDES.items():
        near = [v for a, found in flats.items() for v in found if min(abs(a - angle), 360 - abs(a - angle)) < .05]
        rows.num(f"B/2, axis to the {name} flat", part.b / 2, near[0] if len(near) == 1 else None, TOL, src)
    rows.num("(C) across the corners (Z)", part.c, size[2], .06, src, "printed reference, rounded; the corners are drawn sharp")
    for name, sign, wanted in zip(("left", "right"), (-1, 1), faces_across(part)):
        rows.eq(f"flat faces that look {name}, x", ", ".join(f"{v + 0.0:.3f}" for v in sorted(wanted)),
                ", ".join(f"{v:.3f}" for v in across(faces, sign)), src, "end faces, bore floors and shoulders")
    circles = rings(edges)

    def ring(x, low, high):
        return any(low - TOL < r < high + TOL and abs(s - x) < TOL for r, s in circles)

    def bore(text, x):
        """An edge of a bore for this thread: under the thread size and above three quarters of it, which no other listed size meets."""
        return ring(x, .375 * float(text) + TOL, .5 * float(text) - 2 * TOL)

    if part.stud:
        half = float(part.m) / 2
        rows.true(f"stud M{part.m} on the left, tip to hexagon", ring(-part.stud, half, half) and ring(0, half, half), src)
        rows.true("no bore in the stud", not any(r < half - 2 * TOL and s < TOL for r, s in circles), src)
    else:
        rows.true(f"bore for M {part.m} opens on the left end", bore(part.m, 0), src)
    rows.true(f"bore for M {part.n} opens on the right end", bore(part.n, part.length), src)
    if part.meets and part.m == part.n:
        rows.true("one bore from end to end", not any(TOL < s < part.length - TOL for r, s in circles), src, "the thread depths meet")
    else:
        if not part.stud:
            rows.true("bore for M ends at the printed thread depth", bore(part.m, part.m_depth), src)
        rows.true("right bore ends at the printed thread depth", bore(part.n, part.length - part.n_depth), src)
    _threads(part, rows, src, threads)
    for name in _left_out(part):
        rows.rows.append((GAP, name, "not printed", "-", "", src, "never checked"))
    return rows


def _threads(part, rows, src, threads):
    wanted = []
    if part.m != "2.6" and part.stud:
        wanted.append(("stud thread, left", part.m, -part.stud, None))
    elif part.m != "2.6" and part.meets and part.m == part.n:
        wanted.append(("thread from end to end", part.m, 0, part.length))
    elif part.m != "2.6":
        wanted.append(("M thread, left", part.m, 0, part.m_depth))
    if part.n != "2.6" and not (part.meets and part.m == part.n):
        wanted.append(("right thread", part.n, part.length - part.n_depth, part.length))
    got = placed(threads)
    rows.eq("threads", len(wanted), len(got), src)
    for index, (label, name, start, stop) in enumerate(wanted):
        seen = got[index] if index < len(got) else (None, None, None)
        rows.eq(f"{label}: size", f"M{name}", seen[0], src)
        rows.num(f"{label}: starts", start, seen[1], .01, src)
        if stop is None:
            most = DRAWING["root_max"]
            rows.num(f"{label}: ends at most {most:g} mm from the hexagon", -most / 2, seen[2], most / 2 + 1e-3, src, "1 Max.")
        else:
            rows.num(f"{label}: ends", stop, seen[2], .01, src)


def _left_out(part):
    out = ["tap drill diameter"]
    if not part.meets:
        out.append("drill beyond the thread depth")
    out.append("end chamfers of the hexagon")
    if part.stud:
        out += ["chamfer at the stud tip", "neck under the stud thread"]
    if "2.6" in (part.m, part.n):
        out.append("M2.6 thread, no thread feature")
    return out


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "hex-post")
    bodies = result[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    geometry = run_measure(design, commands, out, "hex-post-geometry") if commands else []
    return evaluate(part, bodies, [f for reply in geometry for f in reply.get("faces", [])],
                    [e for reply in geometry for e in reply.get("edges", [])], result[1].get("threads", []))
