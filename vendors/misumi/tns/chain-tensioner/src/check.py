"""Spec check of an inserted chain tensioner link bar or slide plate against MISUMI 2019 US p.1530, read from data/ on its own
(never the design's tables).

Link bar: the pin axis is Z, the face of the bar toward the idler is z = 0, the second hole is at +X, and seen from the pin side the
clearance half of the clamp screw is at -Y, the tapped half at +Y. Slide plate: the tab is on the +Z face at x = 0, the outer face of the tab.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .005


def rings(edges):
    """(radius, z) of every circle or arc around the Z axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < 1e-6:
            continue
        radii, stations = [math.hypot(p[0], p[1]) for p in points], [p[2] for p in points]
        if max(radii) - min(radii) < 1e-4 and max(stations) - min(stations) < 1e-4:
            out.append((radii[0], stations[0]))
    return out


def stations(circles, diameter):
    """The z of every circle of this diameter, ascending."""
    out = []
    for z in sorted(z for r, z in circles if abs(2 * r - diameter) <= TOL):
        if not out or z - out[-1] > TOL:
            out.append(z)
    return out


def planes(faces, axis):
    """Centroids of the planar faces square to the axis (0, 1 or 2)."""
    return [f["centroid"] for f in faces
            if f.get("plane_normal") and f.get("centroid") and abs(abs(f["plane_normal"][axis]) - 1) < 1e-4]


def cylinders(faces, axis):
    return [c for c in hole_cylinders(faces) if abs(c["axis"][axis]) > .999]


def _near(values, want):
    return min(values, key=lambda v: abs(v - want), default=None)


def _box(rows, box, want, src):
    """want: (label, axis, end, value)."""
    for label, axis, end, value in want:
        rows.num(label, value, box[end][axis] if box else None, TOL, src)


def _pin(rows, part, box, faces, edges, src):
    y, f = part.Y, part.F
    _box(rows, box, [("pin tip: M x 2 behind the bar face", 2, "min", -part.tail),
                     ("H collar across X, from the pin axis", 0, "max", part.H / 2)], src)
    circles = rings(edges)
    for label, diameter, want in (
            ("P spigot and M thread diameter: tip to the bar face", part.P, [-part.tail, 0]),
            ("H collar: 5 thick on the bar face", part.H, [0, part.collar_t]),
            ("V boss: from the collar to Y", part.V, [part.collar_t, y]),
            ("D idler seat from Y to Y+F", part.D, [y, y + f]),
            ("d ring groove from Y+F", part.d, [y + f])):
        got = stations(circles, diameter)
        for i, z in enumerate(want):
            rows.num(f"{label}, z {i + 1} at diameter {diameter:g}", z, _near(got, z), TOL, src)
    flats = [c for c in planes(faces, 1) if -TOL < c[2] < part.collar_t + TOL]
    for name, sign in (("-Y", -1), ("+Y", 1)):
        got = _near([c[1] for c in flats], sign * part.W / 2)
        rows.num(f"W collar flat at {name}", sign * part.W / 2, got, TOL, src)
    round_ = sorted({round(2 * c["radius"], 3) for c in cylinders(faces, 2)})
    want = sorted({float(v) for v in (part.P, part.H, part.V, part.D, part.d)})
    rows.eq("pin diameters", ", ".join(f"{v:g}" for v in want), ", ".join(f"{v:g}" for v in round_), src)


def _pin_thread(rows, part, threads, src):
    """M from the tip, M x 2 behind the collar face, to the P spigot, which is 3 long: all printed."""
    size = f"M{part.M}"
    rows.eq("threads", size, ", ".join(str(t.get("designation")) for t in threads) or "none", src)
    spans = [sorted(t["axis_point"][2] + t["axis"][2] * t[k] for k in ("start", "end")) for t in threads
             if abs(t["axis"][2]) > .999999 and math.hypot(*t["axis_point"][:2]) < TOL]
    span = spans[0] if len(spans) == 1 else (None, None)
    rows.num("pin thread: from the tip, M x 2 behind the collar face", -part.tail, span[0], .01, src)
    rows.num("pin thread: to the P spigot, 3 behind the collar face", -part.spigot_l, span[1], .01, src)


def _bar(rows, part, box, faces, src):
    half = part.B / 2
    _box(rows, box, [(f"end before the pin hole: H/2+{part.end - part.H / 2:g}", 0, "min", -part.end),
                     ("far end: G beyond the second hole", 0, "max", part.L + part.G),
                     ("B, -Y side", 1, "min", -half), ("B, +Y side", 1, "max", half),
                     ("T behind the pin face", 2, "min", -part.T), ("pin face of the bar", 2, "max", 0)], src)
    rows.num("overall length of the bar, as the table prints it", part.ell, box["max"][0] - box["min"][0] if box else None, TOL, src)
    holes = [c for c in cylinders(faces, 2) if abs(2 * c["radius"] - part.P) <= TOL]
    rows.eq("P holes", 2, len(holes), src)
    for label, x in (("pin hole", 0), ("clamp hole, L from the pin hole", part.L)):
        near = min(holes, key=lambda c: abs(c["origin"][0] - x), default=None)
        rows.num(f"{label}: x", x, near["origin"][0] if near else None, TOL, src)
        rows.num(f"{label}: on the middle of B", 0, near["origin"][1] if near else None, TOL, src)
    slit = [c for c in planes(faces, 1) if c[0] > part.L and abs(c[1]) < part.slit_w]
    for name, sign in (("-Y", -1), ("+Y", 1)):
        rows.num(f"clamp slit wall at {name}", sign * part.slit_w / 2, _near([c[1] for c in slit], sign * part.slit_w / 2), TOL, src)
    across = [(f, f["cylinder"]) for f in faces if f.get("cylinder") and abs(f["cylinder"]["axis"][1]) > .999]
    for label, diameter, sign in (("N clearance hole, -Y half", part.N, -1), (f"tapped half for the M{part.tap_d} screw, +Y half", part.tap_d, 1)):
        found = [(f, c) for f, c in across if abs(2 * c["radius"] - diameter) <= TOL]
        rows.true(f"{label}: there, and only on that side", bool(found) and all(sign * f["centroid"][1] > 0 for f, _ in found), src,
                  f"diameter {diameter:g}")
        c = found[0][1] if found else None
        rows.num(f"{label}: E beyond the second hole", part.L + part.E, c["origin"][0] if c else None, TOL, src)


def _plate(rows, part, box, faces, src):
    half = part.B / 2
    _box(rows, box, [("outer face of the tab", 0, "min", 0), ("A length", 0, "max", part.A), ("B, -Y side", 1, "min", -half),
                     ("B, +Y side", 1, "max", half), ("base face", 2, "min", 0), ("H over the tab", 2, "max", part.H)], src)
    xs = [c[0] for c in planes(faces, 0) if c[2] > part.T]
    rows.num("T thickness of the tab, on the x = 0 end", part.T, _near(xs, part.T), TOL, src)
    zs = [c[2] for c in planes(faces, 2)]
    rows.num("T thickness of the plate", part.T, _near(zs, part.T), TOL, src)
    ys = [c[1] for c in planes(faces, 1) if c[2] > part.T]
    for name, sign in (("-Y", -1), ("+Y", 1)):
        rows.num(f"C tab width, {name} side", sign * part.C / 2, _near(ys, sign * part.C / 2), TOL, src)
    upright = cylinders(faces, 2)
    bore = [c for c in upright if abs(2 * c["radius"] - part.D) <= TOL]
    rows.eq("D hole", 1, len(bore), src)
    at = "25.5, the footnote for D 10" if part.D == 10 else "A/2"
    rows.num(f"D hole: {at} from the tab face", part.hole_x, bore[0]["origin"][0] if bore else None, TOL, src)
    rows.num("D hole: B/2", 0, bore[0]["origin"][1] if bore else None, TOL, src)
    ends = [c for c in upright if abs(2 * c["radius"] - part.G) <= TOL]
    rows.eq("G slot ends", 4, len(ends), src)
    for side, y in (("-Y", -part.F / 2), ("+Y", part.F / 2)):
        for label, x in (("J", part.J), ("J + E", part.J + part.E)):
            near = min(ends, key=lambda c: math.hypot(c["origin"][0] - x, c["origin"][1] - y), default=None)
            rows.num(f"slot {side}: end center at {label} from the tab face", x, near["origin"][0] if near else None, TOL, src)
            rows.num(f"slot {side}: F/2 from the center", y, near["origin"][1] if near else None, TOL, src)
        for wall in (y - part.G / 2, y + part.G / 2):
            got = [c[1] for c in planes(faces, 1) if c[2] < part.T]
            rows.num(f"slot {side}: wall at y {wall:g}", wall, _near(got, wall), TOL, src)
    round_ = cylinders(faces, 1)
    label, x, z = "R0.5 top edge at the end away from the tab", part.A - part.edge_r, part.T - part.edge_r
    found = [c for c in round_ if abs(c["radius"] - part.edge_r) <= TOL]
    rows.eq(label, 1, len(found), src)
    rows.num(f"{label}: axis x", x, found[0]["origin"][0] if found else None, TOL, src)
    rows.num(f"{label}: axis z", z, found[0]["origin"][2] if found else None, TOL, src)


def body_names(part):
    return (part.code,) if part.part_type == "SDPT" else ("Link bar", "Tension pin")


def evaluate(part, measurement, faces, edges, threads):
    """`faces`, `edges`: body name -> model.faces / model.edges reply list; `threads`: model.threads."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    closed = [n for n, b in bodies.items() if b.get("closed")]
    if part.part_type == "SDPT":
        rows.eq("one closed plate body", 1, len(closed) if len(bodies) == 1 else 0, src)
        box = next(iter(bodies.values()), {}).get("bbox") if len(bodies) == 1 else None
        _plate(rows, part, box, faces[part.code], src)
        for name in ("inner radius at the tab", "corner rounds of the plate and tab outline"):
            rows.rows.append((GAP, name, "not printed", "-", "", src, "appearance, approximate; never checked"))
    else:
        rows.eq("closed bodies", "Link bar, Tension pin", ", ".join(sorted(str(n) for n in closed)), src)
        _bar(rows, part, bodies.get("Link bar", {}).get("bbox"), faces["Link bar"], src)
        _pin(rows, part, bodies.get("Tension pin", {}).get("bbox"), faces["Tension pin"], edges["Tension pin"], src)
        _pin_thread(rows, part, threads, src)
        for name in ("width of the ring groove and length of the pin end beyond it", "height of the clamp screw axis in T",
                     "idler, retaining ring, clamp screw, nuts, washers, chamfers"):
            rows.rows.append((GAP, name, "not printed", "-", "", src, "appearance, approximate or a separate item; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    names = body_names(part)
    commands = [{"command": "inspect.measure", "params": {}}]
    for name in names:
        commands += [{"command": "model.faces", "params": {"body": name}}, {"command": "model.edges", "params": {"body": name}}]
    commands.append({"command": "model.threads", "params": {}})
    result = run_measure(design, commands, out, "chain-tensioner")
    faces = {n: _reply(result[1 + 2 * i], "faces") for i, n in enumerate(names)}
    edges = {n: _reply(result[2 + 2 * i], "edges") for i, n in enumerate(names)}
    return evaluate(part, result[0], faces, edges, _reply(result[-1], "threads"))
