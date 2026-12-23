"""Spec check of an inserted cover screw against MISUMI 2019 US p.2400 and p.2401, read from data/ on its own (never the design's tables).

The screw lies along X. The seat, the face that L is measured from, is at x = 0, the tip at x = +L and the head on the negative side; for
FRNCS the seat is the collar's face. Every station is measured with its sign, so a mirrored screw, or a thread next to the head, fails.
Checked: A, E, B, d inside its limits, M, L, the thread length and the end it lies at, the seat round r, the FRNCS collar, and the printed
limit of the socket depth (C is a minimum, t a maximum). Not printed, so never dimension-checked: the socket depth of FGUTM and FGUTS, the
flat floor of GUTBG, the curve of the button head.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

TOL = .005
BODY = "Screw"                      # the body_name of the three recipes; the inserted body keeps it


def rings(edges):
    """(radius, x) of every circular edge around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < 1e-6:
            continue                                      # a collapsed edge, not a circle
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < 1e-6 and max(stations) - min(stations) < 1e-6:
            out.append((radii[0], stations[0]))
    return out


def stations(circles, diameter):
    """Where circles of this diameter lie along X, sorted."""
    return uniq([x for r, x in circles if abs(2 * r - diameter) <= TOL])


def at(rows, name, wanted, got, src, note=""):
    """The circles of one diameter lie at exactly these stations."""
    same = len(wanted) == len(got) and all(abs(a - b) <= TOL for a, b in zip(sorted(wanted), got))
    rows.rows.append((same, name, " ".join(f"{x:g}" for x in sorted(wanted)), " ".join(f"{x:.4g}" for x in got) or "-", f"+-{TOL:g}", src, note))


def head(rows, part, circles, src):
    top = -part.E - part.collar_h
    if part.C_min:                                        # button head: widest at the seat, narrower at the top
        at(rows, "A widest circle of the head at the seat (x)", [0], stations(circles, part.A), src, "the button head's curve starts there")
        flat = [r for r, x in circles if abs(x - top) <= TOL]
        rows.true("the head narrows to its top face", flat and 2 * max(flat) < part.A - TOL, src)
    elif part.collar_d:
        at(rows, "A1 knurled head, from top to collar (x)", [top, -part.collar_h], stations(circles, part.A), src, "E1 is the knurled part only")
        at(rows, "d2 collar, 2 mm high, ending at the seat (x)", [-part.collar_h, 0], stations(circles, part.collar_d), src)
    else:
        at(rows, "A cylindrical head, from top to seat (x)", [top, 0], stations(circles, part.A), src)


def shank(rows, part, circles, src):
    low, high = part.d_limits
    necks = uniq([x for r, x in circles if low - TOL <= 2 * r <= high + TOL and x > -TOL])
    if part.neck <= 0:
        at(rows, "no relieved shank: the thread reaches the head (x)", [], necks, src, "thread length equal to L")
        return
    at(rows, "d relieved shank, from the head to the thread (x)", [part.seat_r, part.neck], necks, src,
       "starts at the end of the seat round" if part.seat_r else "no round printed for FRNCS")
    if part.seat_r:
        shank_r = [r for r, x in circles if abs(x - part.neck) <= TOL and low - TOL <= 2 * r <= high + TOL]
        foot = [r for r, x in circles if abs(x) <= TOL and shank_r and r > min(shank_r) + TOL and 2 * r < part.A - TOL]
        rows.num("r seat round, radial", part.seat_r, min(foot) - min(shank_r) if foot else None, TOL, src, "between the seat and the shank")


def socket(rows, part, faces, src):
    flats = [f for f in faces if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")]
    walls = [f for f in flats if abs(f["plane_normal"][0]) < .01]
    if not part.B:
        rows.eq("no hex socket", 0, len(walls), src, "none drawn on FRNCS")
        return
    rows.eq("hex socket flats", 6, len(walls), src)
    for i, f in enumerate(walls):
        n, c = f["plane_normal"], f["centroid"]
        rows.num(f"B across flats {i}", part.B, 2 * abs(n[1] * c[1] + n[2] * c[2]), TOL, src)
    # The centroid of a flat lies half way down the socket, so the floor is as far behind it as the head's top face is in front.
    depths = uniq([2 * (f["centroid"][0] + part.E) for f in walls])
    planes = [f["centroid"][0] for f in flats if abs(f["plane_normal"][0]) > .999]
    depth = depths[0] if len(depths) == 1 and depths[0] > TOL and any(abs(x + part.E - depths[0]) <= TOL for x in planes) else None
    rows.true("hex socket opens at the head's top face and has a flat floor", depth is not None, src, "in the head, not at the tip")
    if part.C_min:
        rows.true("C hexagon depth at least the printed minimum", depth is not None and depth >= part.C_min - TOL, src,
                  f"measured {depth}, printed minimum {part.C_min:g}, to the flat floor")
    elif part.family == "GUTBT":
        rows.true("t hexagon depth at most the printed maximum", depth is not None and depth <= part.t_max + TOL, src,
                  f"measured {depth}, printed maximum {part.t_max:g}, to the flat floor")
    elif part.family == "GUTBG":
        rows.true("t ends beyond the flat floor of the hexagon", depth is not None and depth < part.t_max - TOL, src,
                  f"measured {depth}; the printed maximum {part.t_max:g} ends at the tip of the cone, which is not modeled")
    else:
        rows.true("hexagon ends inside the head", depth is not None and depth < part.E - TOL, src, "depth scaled from the drawing, not printed")


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed screw body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    for axis, name in ((1, "A head diameter (Y)"), (2, "A head diameter (Z)")):
        rows.num(name, part.A, hi[axis] - lo[axis] if lo and hi else None, TOL, src)
    height = "E1 plus the 2 mm collar" if part.collar_d else "the model sits at the printed maximum" if part.E_kind == "max" else ""
    rows.num("E head height, seat to top face", part.E + part.collar_h, -lo[0] if lo else None, TOL, src, height)
    rows.num("L from the seat to the tip", part.length, hi[0] if hi else None, TOL, src, "the head is not part of L")
    circles = rings(edges)
    head(rows, part, circles, src)
    at(rows, "M thread, at the tip (x)", [part.neck, part.length], stations(circles, part.size), src,
       f"thread length {part.thread_length:g} mm; a plain cylinder at the major diameter")
    radii = sorted(c["radius"] for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999 and math.hypot(*c["origin"][1:]) < TOL)
    rows.true("M thread cylinder", any(abs(2 * r - part.size) <= TOL for r in radii), src)
    if part.neck > 0:
        low, high = part.d_limits                          # a limit itself passes, whatever noise the measurement adds
        rows.num("d shank diameter", (low + high) / 2, 2 * radii[0] if radii else None, (high - low) / 2 + 1e-6, src,
                 f"printed limits {low:.6g} to {high:.6g} mm")
    shank(rows, part, circles, src)
    socket(rows, part, faces, src)
    rows.rows.append((GAP, "thread helix, end chamfer, cone under the hexagon, knurl, head curve and edge chamfer", "not printed", "-", "", src,
                      "drawn without a number; never checked"))
    if part.family in ("FGUT", "GUTBG"):
        rows.rows.append((GAP, "depth of the hexagon to its flat floor", "not printed", "-", "", src, "scaled from the drawing; never checked"))
    if part.C_min:
        rows.rows.append((GAP, "diameter of the flat top of the button head", "not printed", "-", "", src, "scaled from the drawing; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.edges", "params": {"body": BODY}}], out, "cover-screw")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
