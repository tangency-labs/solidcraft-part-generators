"""Spec check of an inserted belt fitting against MISUMI 2019 US p.1448, read from data/ (never the design's tables).

A runs along X (the belt), B along Y, the thickness along Z; x = y = 0 is the middle. The rack has its back at z = 0 and its toothed strip on the
upper side. The support plate lies on the shoulders of the rack, its channel toward the rack.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 1e-3


def near(a, b, tol=TOL):
    return a is not None and b is not None and abs(a - b) <= tol


def flats(faces, axis, sign):
    """Centroids of the flat faces that look along +axis (sign 1) or -axis (sign -1)."""
    return [f["centroid"] for f in faces if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")
            and f["plane_normal"][axis] * sign > .999999]


def heights(faces, sign, side):
    """The z of the level faces that look up (sign 1) or down (sign -1) at y < 0, y = 0 or y > 0 (side -1, 0, 1)."""
    return sorted(round(c[2], 3) + 0.0 for c in flats(faces, 2, sign) if (0 if abs(c[1]) < TOL else math.copysign(1, c[1])) == side)


def walls(faces, half):
    """{side: (y, way it looks)} of the upright faces along the belt, without the outside at half the width B."""
    out = []
    for sign in (-1, 1):
        out += [(round(c[1], 3) + 0.0, sign) for c in flats(faces, 1, sign) if not near(abs(c[1]), half)]
    return sorted(out)


def rings(edges, x, y):
    """{diameter: sorted z} of the circular edges around the upright axis through (x, y)."""
    out = {}
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points) or math.dist(points[0], points[1]) < TOL:
            continue
        if math.dist(points[0], points[2]) < TOL and math.hypot((points[0][0] + points[1][0]) / 2 - x, (points[0][1] + points[1][1]) / 2 - y) > TOL:
            continue            # a full circle gives two points only: they are as far from other axes too, so its center decides
        radii = [math.hypot(p[0] - x, p[1] - y) for p in points]
        if max(radii) - min(radii) < TOL and all(near(p[2], points[0][2]) for p in points):
            out.setdefault(round(2 * radii[0], 3), set()).add(round(points[0][2], 3) + 0.0)
    return {d: sorted(places) for d, places in out.items()}


def at(value):
    return round(value, 3) + 0.0


def thread(rows, label, part, x, y, low, high, threads, src):
    own = [t for t in threads if abs(abs(t["axis"][2]) - 1) < 1e-6 and near(t["axis_point"][0], x) and near(t["axis_point"][1], y)]
    rows.eq(f"{label}: thread M", [part.M], [t.get("designation") for t in own], src)
    ends = sorted(own[0]["axis_point"][2] + own[0]["axis"][2] * own[0][k] for k in ("start", "end")) if len(own) == 1 else [None, None]
    rows.num(f"{label}: thread starts", low, ends[0], TOL, src)
    rows.num(f"{label}: thread ends", high, ends[1], TOL, src)


def places(part):
    gaps = part.holes // 2 - 1
    return [(-part.L / 2 + part.L * i / gaps, y) for i in range(gaps + 1) for y in (-part.P / 2, part.P / 2)]


def _outline(rows, part, name, body, low, high, src):
    box = body.get("bbox") or {}
    lo, hi = box.get("min") or [None] * 3, box.get("max") or [None] * 3
    for label, spec, got in (("A/2 toward -X", -part.A / 2, lo[0]), ("A/2 toward +X", part.A / 2, hi[0]), ("B/2 toward -Y", -part.B / 2, lo[1]),
                             ("B/2 toward +Y", part.B / 2, hi[1]), ("lower side", low, lo[2]), ("upper side", high, hi[2])):
        rows.num(f"{name}: {label}", spec, got, TOL, src)


def _section(rows, part, faces, src):
    rack, plate, low = faces.get("Rack", []), faces.get("SupportPlate", []), part.shoulder
    for side, name in ((-1, "-Y"), (1, "+Y")):
        rows.eq(f"Rack: shoulder T1 - h over the back, {name} side", [at(low)], heights(rack, 1, side), src)
        rows.eq(f"SupportPlate: shoulder on the rack, {name} side", [at(low)], heights(plate, -1, side), src)
    rows.eq("Rack: strip at the tooth tips T1, in the middle", [at(part.T1)], heights(rack, 1, 0), src)
    rows.eq("Rack: strip W wide, h high", [(at(-part.W / 2), -1), (at(part.W / 2), 1)], walls(rack, part.B / 2), src)
    rows.eq("SupportPlate: channel floor T3 deep, in the middle", [at(low + part.T3)], heights(plate, -1, 0), src)
    rows.eq("SupportPlate: channel W+1 wide", [(at(-part.channel / 2), 1), (at(part.channel / 2), -1)], walls(plate, part.B / 2), src)


def evaluate(part, measurement, faces, edges, threads=()):
    """faces and edges: {body: list}."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ["Rack", "SupportPlate"], sorted(str(n) for n, b in bodies.items() if b.get("closed")), src)
    low = part.shoulder
    _outline(rows, part, "Rack", bodies.get("Rack", {}), 0, part.T1, src)
    _outline(rows, part, "SupportPlate", bodies.get("SupportPlate", {}), low, low + part.T2, src)
    _section(rows, part, faces, src)
    for name in ("Rack", "SupportPlate"):
        rows.eq(f"{name}: number of holes", part.holes, len(hole_cylinders(faces.get(name, []))), src)
    rows.eq("threads", part.holes, len(threads), src)
    for x, y in places(part):
        label = f"hole at x = {x:g}, y = {y:g}"
        rack, plate = rings(edges.get("Rack", []), x, y), rings(edges.get("SupportPlate", []), x, y)
        rows.eq(f"{label}: through the shoulder of the rack", [0.0, at(low)], next(iter(rack.values())) if len(rack) == 1 else None, src)
        rows.gap(f"{label}: tap drill of {part.M}", part.pilot, next(iter(rack), None), src, "not printed; approximate; never checked")
        rows.eq(f"{label}: d through the support plate", {part.d: [at(low), at(low + part.T2)]}, plate, src)
        thread(rows, label, part, x, y, 0, low, threads, src)
    for name, why in (("teeth", "no tooth form is printed; a smooth strip at the tooth tips instead"), ("included screws", f"{part.screw}; not modeled")):
        rows.rows.append((GAP, name, "not printed" if name == "teeth" else part.screw, "-", "", src, why + "; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}]
                         + [{"command": f"model.{kind}", "params": {"body": body}} for kind in ("faces", "edges") for body in ("Rack", "SupportPlate")],
                         out, "overpressure-clamp")
    faces = {"Rack": _reply(result[2], "faces"), "SupportPlate": _reply(result[3], "faces")}
    edges = {"Rack": _reply(result[4], "edges"), "SupportPlate": _reply(result[5], "edges")}
    return evaluate(part, result[0], faces, edges, _reply(result[1], "threads"))
