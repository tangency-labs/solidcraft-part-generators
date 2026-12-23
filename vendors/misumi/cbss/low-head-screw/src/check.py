"""Spec check of an inserted low head screw against MISUMI 2019 US p.2394 and p.2395, read from data/ on its own.

The screw lies along X: the head's top face at x = -E, its underside (seat) at x = 0, the tip at x = L. Checked: A, the head height,
L, M, the socket depth at its printed limit, the hex width B, the underside fillet r at its printed limit and, on the ultra low
heads, that the chamfer on the outer edge of the TOP face stands 20 to 42 degrees to that face. Widths and heights the page does not
size are scaled or appearance values and are only reported, never verified.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .005


def rings(edges):
    """(radius, x) of every circular edge around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < 1e-6:
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < 1e-6 and max(stations) - min(stations) < 1e-6:
            out.append((radii[0], stations[0]))
    return out


def _one(values):
    values = sorted(set(round(v, 6) for v in values))
    return values[0] if len(values) == 1 else None


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    size, ultra, lobe = float(part.size), part.design != "extra-low-screw", part.design == "ultra-low-lobe-screw"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed screw body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    rows.num("A head diameter (Y)", part.A, hi[1] - lo[1] if lo and hi else None, TOL, src)
    rows.num("A head diameter (Z)", part.A, hi[2] - lo[2] if lo and hi else None, TOL, src)
    rows.num("head height, top face to underside", part.head_h, -lo[0] if lo else None, TOL, src, "the head is toward -X")
    rows.num("L underside to tip", part.length, hi[0] if hi else None, TOL, src, "the thread is toward +X")

    circles = rings(edges)
    radii = sorted({round(c["radius"], 6) for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999})
    rows.num("M thread size (plain cylinder at the major diameter)", size, 2 * radii[0] if radii else None, TOL, src)
    rows.true("the thread cylinder ends at the tip", any(abs(r - size / 2) <= TOL and abs(x - part.length) <= TOL for r, x in circles), src)
    start = _one(x for r, x in circles if abs(r - size / 2) <= TOL and TOL < x < part.length - TOL)
    note = f"built at the printed {part.r_limit}"
    rows.num("r underside fillet, along the shank", part.r, start, TOL, src, note)
    foot = _one(r for r, x in circles if abs(x) <= TOL and size / 2 + TOL < r < part.A / 2 - TOL)
    rows.num("r underside fillet, on the seat", part.r, None if foot is None else foot - size / 2, TOL, src, note)

    walls = [f for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) < .01]
    depth = _one(2 * (f["centroid"][0] + part.head_h) for f in walls)
    flat_x = [f["centroid"][0] for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) > .999]
    # A socket as deep as the head ends in the plane of the seat: then that plane needs two faces, the seat and the floor.
    floor_x = None if depth is None else depth - part.head_h
    rows.true("socket opens at the head top face and has a floor",
              floor_x is not None and sum(abs(x - floor_x) <= TOL for x in flat_x) >= (2 if abs(floor_x) <= TOL else 1), src,
              "the socket is in the head, not at the tip")
    rows.num("t socket depth", part.depth, depth, TOL, src, f"built at the printed {part.depth_limit}")
    if not lobe:
        rows.eq("hex socket flats", 6, len(walls), src)
        flats = [abs(f["plane_normal"][1] * f["centroid"][1] + f["plane_normal"][2] * f["centroid"][2]) for f in walls]
        for index, distance in enumerate(flats):
            rows.num(f"B across flats {index}", part.B, 2 * distance, TOL, src)

    if ultra:
        top = _one(r for r, x in circles if abs(x + part.head_h) <= TOL and r > size / 2 * .9 and r > part.A / 4)
        rim_x = [x for r, x in circles if abs(r - part.A / 2) <= TOL]
        rise = min(rim_x) + part.head_h if rim_x else None
        angle = None
        if top is not None and rise is not None and part.A / 2 - top > TOL and rise > TOL:
            angle = math.degrees(math.atan2(rise, part.A / 2 - top))
        rows.true("top face edge angle within 20 to 42 degrees", angle is not None and 20 - 1e-6 <= angle <= 42 + 1e-6, src,
                  f"measured {angle}; from the face plane, on the outer edge of the top face")
        rows.rows.append((GAP, "top chamfer width" if not lobe else "dome height and width", "scaled from the drawing", "-", "", src,
                          "never checked"))
    if lobe:
        rows.rows.append((GAP, "hexalobular recess diameter and outline", "not printed", "-", "", src,
                          "diameter scaled, outline appearance; never checked"))
    else:
        rows.rows.append((GAP, "(e) thread run-out", "printed maximum", "-", "", src, "not modeled; never checked"))
    rows.rows.append((GAP, "thread helix and tip chamfer", "not sized", "-", "", src, "not modeled; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "low-head-screw")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
