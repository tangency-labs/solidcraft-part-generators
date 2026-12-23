"""Spec check of an inserted nut against the printed 2019 US values, read from data/ (never from the design tables).

Axes: every nut but the cylindrical one has its thread on Z and its first face at z = 0. The flange is at z = 0, the hex socket is at
z = 0 with the thread from the far end, and the dome points to +Z. The cylindrical nut lies along X with the slot at x = 0 and the
tapped cross hole along Y. Each one-sided feature is measured on its own side, so a mirrored part fails.
"""
from math import atan2, degrees, pi, sqrt

from runtime.check import GAP, Rows, run_measure

from .catalogue import THREADS as THREAD_ROWS

TOL = .002
HALF = sqrt(3) / 2                     # area of a hexagon = HALF * across flats squared


def hex_area(across):
    return HALF * across ** 2


def planes(faces):
    """(normal, centroid, area) of every flat face."""
    return [(f["plane_normal"], f["centroid"], f["area"]) for f in faces
            if f.get("plane_normal") and f.get("centroid") and f.get("area") is not None]


def area_at(faces, axis, sign, at):
    """Total area of the flat faces that look toward sign * axis at that station; None when there is none."""
    found = [area for normal, centroid, area in planes(faces) if normal[axis] * sign > .999999 and abs(centroid[axis] - at) < TOL]
    return sum(found) if found else None


def flats(faces, center=(0, 0)):
    """(angle of the outward normal, signed distance from the Z axis) of the side faces parallel to Z."""
    out = []
    for normal, centroid, _ in planes(faces):
        if abs(normal[2]) > 1e-6:
            continue
        angle = round(degrees(atan2(normal[1], normal[0]))) % 360
        out.append((angle, (centroid[0] - center[0]) * normal[0] + (centroid[1] - center[1]) * normal[1]))
    return sorted(out)


def cylinders(faces, along):
    """(radius, origin, unit axis) of every cylinder face parallel to `along`."""
    out = []
    for face in faces:
        c = face.get("cylinder")
        if not c:
            continue
        length = sqrt(sum(v * v for v in c["axis"]))
        unit = [v / length for v in c["axis"]]
        if abs(sum(a * b for a, b in zip(unit, along))) > .999999:
            out.append((c["radius"], c["origin"], unit))
    return out


def on_line(origin, point, axis):
    """Is the point on the line through origin along the unit axis?"""
    delta = [p - o for p, o in zip(point, origin)]
    along = sum(d * a for d, a in zip(delta, axis))
    return sqrt(sum((d - along * a) ** 2 for d, a in zip(delta, axis))) < TOL


def span(thread, k):
    """The two ends of a thread along world axis k."""
    ends = [thread["axis_point"][k] + thread["axis"][k] * thread[name] for name in ("start", "end")]
    return sorted(ends)


def box_rows(rows, body, low, high, src):
    got_low, got_high = (body.get("bbox", {}).get(k) or [None] * 3 for k in ("min", "max"))
    for axis, name in enumerate("XYZ"):
        for label, want, got in (("from", low[axis], got_low[axis]), ("to", high[axis], got_high[axis])):
            rows.num(f"box {name} {label}", want, got, TOL, src)


def bore_rows(rows, faces, part, point, axis, src):
    radii = [r for r, origin, unit in cylinders(faces, axis) if on_line(origin, point, unit)]
    got = 2 * min(radii) if radii else None
    rows.num("bore under the thread (tap drill)", part.tap, got, TOL, src, "major diameter less pitch; not printed")


def thread_rows(rows, threads, part, k, low, high, src):
    """The thread on the nut's own axis: its size, and where it starts and ends."""
    found = [t for t in threads if t.get("designation") == part.thread and abs(abs(t["axis"][k]) - 1) < 1e-6]
    rows.eq(f"one {part.thread} thread", 1, len(found), src)
    ends = span(found[0], k) if len(found) == 1 else [None, None]
    rows.num("thread from", low, ends[0], .01, src)
    rows.num("thread to", high, ends[1], .01, src)


def hex_rows(rows, faces, across, src):
    got = flats(faces)
    rows.eq("six flats, corners on the X axis", [30, 90, 150, 210, 270, 330], [a for a, _ in got], src)
    for angle, distance in got:
        rows.num(f"B across flats at {angle} deg", across / 2, distance, TOL, src)


def hex_nut(rows, part, body, faces, threads, src):
    d = part.dims
    B, T = d["B"], d["T"]
    box_rows(rows, body, (-B / sqrt(3), -B / 2, 0), (B / sqrt(3), B / 2, T), src)
    hex_rows(rows, faces, B, src)
    for sign, z, name in ((-1, 0, "first face"), (1, T, "far face")):
        rows.num(f"{name}: hexagon less the bore", hex_area(B) - pi * part.tap ** 2 / 4, area_at(faces, 2, sign, z), .01, src)
    bore_rows(rows, faces, part, (0, 0, 0), (0, 0, 1), src)
    thread_rows(rows, threads, part, 2, 0, T, src)


def acorn_nut(rows, part, body, faces, threads, src):
    d = part.dims
    B, h, H, R, wall = d["B"], d["h"], d["H"], d["A"] / 2, d["wall"]
    box_rows(rows, body, (-B / sqrt(3), -B / 2, 0), (B / sqrt(3), B / 2, H), src)
    hex_rows(rows, faces, B, src)
    below = max(0, h - (H - R))                       # how far the sphere's center lies under the top of the hexagon
    outer, inner = R ** 2 - below ** 2, (R - wall) ** 2 - below ** 2
    rows.num("first face: hexagon less the bore", hex_area(B) - pi * part.tap ** 2 / 4, area_at(faces, 2, -1, 0), .01, src)
    floors = [area for n, c, area in planes(faces) if n[2] > .999999 and abs(c[2] - h) < TOL]
    rows.num("h: top of the hexagon around the dome (A)", hex_area(B) - pi * outer, max(floors) if len(floors) == 2 else None, .01, src)
    rows.num("floor of the dome cavity (T wall)", pi * (inner - part.tap ** 2 / 4), min(floors) if len(floors) == 2 else None, .01, src)
    rows.eq("two spherical faces, outside and inside of the dome", 2, sum(f.get("surface_type") == "sphere" for f in faces), src)
    bore_rows(rows, faces, part, (0, 0, 0), (0, 0, 1), src)
    thread_rows(rows, threads, part, 2, 0, h, src)


def tall_nut(rows, part, body, faces, threads, src):
    d = part.dims
    B, H, D1 = d["B"], d["H"], d["D1"]
    box_rows(rows, body, (-B / sqrt(3), -B / 2, 0), (B / sqrt(3), B / 2, H), src)
    hex_rows(rows, faces, B, src)
    for sign, z, name in ((-1, 0, "first"), (1, H, "far")):
        rows.num(f"D1 on the {name} face: its area less the bore", pi * (D1 ** 2 - part.tap ** 2) / 4,
                 area_at(faces, 2, sign, z), .01, src)
    rows.eq("two chamfer cones", True, sum(f.get("surface_type") == "cone" for f in faces) >= 2, src)
    bore_rows(rows, faces, part, (0, 0, 0), (0, 0, 1), src)
    thread_rows(rows, threads, part, 2, 0, H, src)


def knurled_nut(rows, part, body, faces, threads, src):
    d = part.dims
    D, T, E, B = d["D"], d["T"], d["E"], d["B"]
    total = T + 2 * E
    box_rows(rows, body, (-D / 2, -D / 2, 0), (D / 2, D / 2, total), src)
    for sign, z, name, area in ((-1, 0, "first boss face", B ** 2 - part.tap ** 2), (-1, E, "first disc face", D ** 2 - B ** 2),
                                (1, E + T, "far disc face", D ** 2 - B ** 2), (1, total, "far boss face", B ** 2 - part.tap ** 2)):
        rows.num(name, pi * area / 4, area_at(faces, 2, sign, z), .01, src)
    bore_rows(rows, faces, part, (0, 0, 0), (0, 0, 1), src)
    thread_rows(rows, threads, part, 2, 0, total, src)


def flange_nut(rows, part, body, faces, threads, src):
    d = part.dims
    D, B, T, T1 = d["D"], d["B"], d["T"], d["T1"]
    box_rows(rows, body, (-D / 2, -D / 2, 0), (D / 2, D / 2, T), src)
    hex_rows(rows, faces, B, src)
    rows.num("flange face at z = 0 (D less the bore)", pi * (D ** 2 - part.tap ** 2) / 4, area_at(faces, 2, -1, 0), .01, src)
    rows.num("T1: flange around the hexagon", pi * D ** 2 / 4 - hex_area(B), area_at(faces, 2, 1, T1), .01, src)
    rows.num("T: top of the hexagon", hex_area(B) - pi * part.tap ** 2 / 4, area_at(faces, 2, 1, T), .01, src)
    bore_rows(rows, faces, part, (0, 0, 0), (0, 0, 1), src)
    thread_rows(rows, threads, part, 2, 0, T, src)


def cylindrical_nut(rows, part, body, faces, threads, src):
    d = part.dims
    D, L, W, C = d["D"], d["L"], d["W"], d["C"]
    box_rows(rows, body, (0, -D / 2, -D / 2), (L, D / 2, D / 2), src)
    end = (D / 2 - C)
    slot = 2 * (W / 2 * sqrt(max(0, end ** 2 - (W / 2) ** 2)) + end ** 2 * atan2(W / 2, sqrt(max(0, end ** 2 - (W / 2) ** 2))))
    rows.num("end face at x = L (chamfer C)", pi * end ** 2, area_at(faces, 0, 1, L), .01, src)
    rows.num("end face at x = 0, less the slot", pi * end ** 2 - slot, area_at(faces, 0, -1, 0), .01, src)
    rows.true("W deep: the slot's floor at x = W", area_at(faces, 0, -1, W) is not None, src)
    for sign, z, name in ((1, -W / 2, "lower"), (-1, W / 2, "upper")):
        rows.true(f"W wide: the {name} slot wall", area_at(faces, 2, sign, z) is not None, src)
    bore_rows(rows, faces, part, (L / 2, 0, 0), (0, 1, 0), src)
    found = [t for t in threads if t.get("designation") == part.thread and abs(abs(t["axis"][1]) - 1) < 1e-6]
    rows.eq(f"one {part.thread} cross thread", 1, len(found), src)
    point = found[0]["axis_point"] if len(found) == 1 else [None] * 3
    rows.num("cross hole at mid L", L / 2, point[0], TOL, src, "drawn at the middle; no printed dimension")
    rows.num("cross hole on the axis", 0, point[2], TOL, src)


def socket_nut(rows, part, body, faces, threads, src):
    d = part.dims
    D, L, B, b, C = d["D"], d["L"], d["B"], d["b"], d["C"]
    box_rows(rows, body, (-D / 2, -D / 2, 0), (D / 2, D / 2, L), src)
    got = flats(faces)
    rows.eq("six socket flats", [30, 90, 150, 210, 270, 330], [a for a, _ in got], src)
    for angle, distance in got:
        rows.num(f"B socket across flats at {angle} deg", -B / 2, distance, TOL, src)
    end = pi * (D / 2 - C) ** 2
    rows.num("socket end at z = 0", end - hex_area(B), area_at(faces, 2, -1, 0), .01, src)
    rows.num("far end at z = L", end - pi * part.tap ** 2 / 4, area_at(faces, 2, 1, L), .01, src)
    rows.num("b: socket floor at z = L - b", hex_area(B) - pi * part.tap ** 2 / 4, area_at(faces, 2, -1, L - b), .01, src)
    bore_rows(rows, faces, part, (0, 0, 0), (0, 0, 1), src)
    thread_rows(rows, threads, part, 2, L - b, L, src)


def side_hole_nut(rows, part, body, faces, threads, src):
    d = part.dims
    D, T, hole, depth, M1, C = d["D"], d["T"], d["d"], d["b"], int(d["M1"]), d["C"]
    box_rows(rows, body, (-D / 2, -D / 2, 0), (D / 2, D / 2, T), src)
    for sign, z, name in ((-1, 0, "first face"), (1, T, "far face")):
        rows.num(f"{name} (chamfer C)", pi * ((D / 2 - C) ** 2 - part.tap ** 2 / 4), area_at(faces, 2, sign, z), .01, src)
    floor = D / 2 - depth
    for axis, sign, name in ((0, 1, "+X"), (1, 1, "+Y"), (0, -1, "-X"), (1, -1, "-Y")):
        rows.num(f"wrench hole {name}: flat bottom at b from the rim", pi * hole ** 2 / 4,
                 area_at(faces, axis, sign, sign * floor), .01, src)
    for axis, name in (((1, 0, 0), "X"), ((0, 1, 0), "Y")):
        radii = [r for r, origin, unit in cylinders(faces, axis) if on_line(origin, (0, 0, T / 2), unit)]
        rows.num(f"d wrench holes on the {name} axis", hole, 2 * radii[0] if radii else None, TOL, src)
    tap = THREADS[f"M{M1}"]
    side = [t for t in threads if t.get("designation") == f"M{M1}" and abs(t["axis"][2]) < 1e-6]
    angles = sorted(round(degrees(atan2(t["axis"][1], t["axis"][0]))) % 180 for t in side)
    rows.eq(f"four M{M1} side threads at 45 degrees to the wrench holes", [45, 45, 135, 135], angles, src)
    for k, (ux, uy) in enumerate(((1, 1), (-1, 1))):
        unit = (ux / sqrt(2), uy / sqrt(2), 0)
        radii = [r for r, origin, axis in cylinders(faces, unit) if on_line(origin, (0, 0, T / 2), axis)]
        rows.num(f"M1 tap drill, diagonal {k + 1}", tap, 2 * min(radii) if radii else None, TOL, src)
    bore_rows(rows, faces, part, (0, 0, 0), (0, 0, 1), src)
    thread_rows(rows, threads, part, 2, 0, T, src)


THREADS = {key: float(row["tap"]) for key, row in THREAD_ROWS.items()}
DESIGNS = {"hex-nut": hex_nut, "acorn-nut": acorn_nut, "tall-nut": tall_nut, "knurled-nut": knurled_nut, "flange-nut": flange_nut,
           "cylindrical-nut": cylindrical_nut, "socket-nut": socket_nut, "side-hole-nut": side_hole_nut}
GAPS = {"hex-nut": ["drawn chamfers"], "acorn-nut": ["radius r, 30 degree chamfer and weld"], "tall-nut": [],
        "knurled-nut": ["knurl", "edge chamfers"], "flange-nut": ["drawn chamfers and the fillet at the flange"],
        "cylindrical-nut": [], "socket-nut": [], "side-hole-nut": ["knurl", "drill point of the wrench holes"]}


def evaluate(part, measurement, faces, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    DESIGNS[part.design](rows, part, body, faces, threads, src)
    for name in GAPS[part.design]:
        rows.rows.append((GAP, name, "drawn", "-", "", src, "no printed size; not modeled"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.threads", "params": {}}], out, "nut")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "threads"))
