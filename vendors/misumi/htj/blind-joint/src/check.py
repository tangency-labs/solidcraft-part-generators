"""Spec check of an inserted screw joint or Torx bit against MISUMI 2019 US pp.2844-2845, read from data/ on its own (never the design's tables).

Screw joint: two bodies, Bolt and Plate, on the X axis. The bolt's head is toward -X, its seat at x = 0 and its tip at x = L. The plate
lies against the seat (x = 0 to t) with its two tabs toward +X and apart along Y; on No.8-60 the one bent leg is at the -Y end.
Torx bit: the lobed tip's end at x = 0, the butt at x = L, one lobe toward +Z.
Head forms, lobe form, scaled lengths, the plate's place on the bolt and the thread's form are GAP rows, never passes.
"""
import math

from runtime.check import GAP, Rows, run_measure
from runtime.screw import hex_socket_rows, plane_stations, rings

TOL = .005


def planes(faces, axis):
    """(coordinate, centroid) of every planar face across the given axis."""
    return [(f["centroid"][axis], f["centroid"]) for f in faces
            if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][axis]) > .999]


def has_plane(faces, axis, at, keep=lambda c: True):
    return any(abs(x - at) < TOL and keep(c) for x, c in planes(faces, axis))


def bore_radii(faces):
    """Radii of the cylinders along X."""
    return sorted({round(f["cylinder"]["radius"], 4) for f in faces if f.get("cylinder") and abs(f["cylinder"]["axis"][0]) > .999})


def box_rows(rows, box, wanted, src):
    lo, hi = (box or {}).get("min"), (box or {}).get("max")
    for name, spec, axis, end in wanted:
        got = None if not lo or not hi else (hi[axis] - lo[axis] if end is None else (lo if end == 0 else hi)[axis] + 0.0)
        rows.num(name, spec, got, TOL, src)


def gap(rows, what, spec, why, src):
    rows.rows.append((GAP, what, spec, "-", "", src, why))


def thread_rows(rows, s, threads, src):
    rows.eq("threads", 1, len(threads), src)
    one = (None, None, None)
    if len(threads) == 1:
        t = threads[0]
        axis, at = t["axis"], t["axis_point"]
        one = (t.get("designation"), *sorted(at[0] + axis[0] * t[key] for key in ("start", "end")))
    rows.eq("M thread size", f"M{s['m']:g}", one[0], src)
    rows.num("thread ends at L", s["l"], one[2], .01, src)
    rows.num("(e) thread starts this far from the seat", s["e_ref"], one[1], .01, src, "printed reference")


def bolt_rows(rows, part, box, faces, edges, threads, src):
    s = part.screw
    box_rows(rows, box, (("E head height (seat to head end)", -s["e"], 0, 0), ("L seat to tip", s["l"], 0, 1),
                         ("A head diameter (Y)", s["a"], 1, None), ("A head diameter (Z)", s["a"], 2, None)), src)
    rows.true("seat face at x = 0", any(abs(x) < TOL for x in plane_stations(faces)), src, "E and L are measured from it")
    circles = rings(edges)

    def ring(radius, x):
        return any(abs(r - radius) < TOL and abs(at - x) < TOL for r, at in circles)

    rows.true("A circle at the seat", ring(s["a"] / 2, 0), src, "the head is on the -X side of the seat")
    rows.true("thread diameter M at the tip", ring(s["m"] / 2, s["l"]), src)
    if s["d"]:
        rows.true("d neck from the seat", ring(s["d"] / 2, 0), src)
        rows.true("d neck ends (e) from the seat", ring(s["d"] / 2, s["e_ref"]) and ring(s["m"] / 2, s["e_ref"]), src,
                  "(e) is a printed reference")
        rows.true("no full thread diameter at the seat", not ring(s["m"] / 2, 0), src)
    else:
        rows.true("shank of diameter M from the seat", ring(s["m"] / 2, 0), src)
        gap(rows, "d and the flare under the head", "not printed", "the drawing shows a small flare over (e); not modeled", src)
    hex_socket_rows(rows, s["e"], s["b"], None, faces, src)
    floor = [x for x in plane_stations(faces) if -s["e"] + TOL < x < -TOL]
    rows.num("(C) socket depth", s["c"], floor[0] + s["e"] if len(floor) == 1 else None, TOL, src, "printed reference")
    thread_rows(rows, s, threads, src)


def tab_plate_rows(rows, part, box, faces, src):
    p = part.plate
    box_rows(rows, box, (("base face on the seat (x)", 0, 0, 0), ("T height over the tabs", p["height"], 0, 1),
                         ("L along Y", p["l"], 1, None), ("B along Z", p["b"], 2, None)), src)
    rows.true("t base thickness", has_plane(faces, 0, p["thk"]), src)
    above = lambda c: c[0] > p["thk"] + TOL
    for side, sign in (("+Y", 1), ("-Y", -1)):
        rows.true(f"K inner face of the {side} tab", has_plane(faces, 1, sign * p["k"] / 2, above), src, "tabs toward +X")
        rows.true(f"t thickness of the {side} tab", has_plane(faces, 1, sign * (p["k"] / 2 + p["thk"]), above), src)
    in_tab = lambda c: p["k"] / 2 < abs(c[1]) < p["k"] / 2 + p["thk"]
    for sign in (1, -1):
        rows.true(f"A tab width, side {sign:+d} Z", has_plane(faces, 2, sign * p["a"] / 2, in_tab), src)
        rows.true(f"E strip width, side {sign:+d} Z", has_plane(faces, 2, sign * (p["b"] / 2 - p["e"])), src)
    gap(rows, "tab bend radius", "not printed", "drawn sharp", src)


def angle_plate_rows(rows, part, box, faces, src):
    p = part.plate
    x = p["hole_x"]
    box_rows(rows, box, (("base face on the seat (x)", 0, 0, 0), ("12 height of the bent leg", p["height"], 0, 1),
                         ("34.5 length (Y)", p["l"], 1, None), ("18 width (Z)", p["b"], 2, None)), src)
    rows.true("2 base thickness", has_plane(faces, 0, p["thk"]), src)
    rows.true("10 leg beyond the base", has_plane(faces, 0, p["thk"] + p["leg_in"]), src)
    lo, hi = (box or {}).get("min"), (box or {}).get("max")
    # The hole axis is at y = 0; where it lies along the 34.5 is scaled, so the faces are measured from the leg's outer face.
    base = None if not lo else lo[1]
    rows.true("2 leg thickness at the -Y end", base is not None and has_plane(faces, 1, base + p["thk"], lambda c: c[0] > p["thk"]), src)
    for sign in (1, -1):
        rows.true(f"10 leg width, side {sign:+d} Z", has_plane(faces, 2, sign * p["a"] / 2, lambda c: c[1] < 0), src)
    rows.true("the far end of the base is flat, only the base reaches it",
              hi is not None and has_plane(faces, 1, hi[1], lambda c: c[0] < p["thk"]), src)
    gap(rows, "hole center from the leg's outer face", f"{x:g}", "not printed: scaled from the plate views", src)
    gap(rows, "bend radius", "not printed", "drawn sharp", src)


def joint_rows(part, measurement, faces, edges, threads=()):
    rows, src = Rows(), f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ["Bolt", "Plate"], sorted(n for n, b in bodies.items() if b.get("closed")), src)
    box = {n: b.get("bbox") for n, b in bodies.items()}
    bolt_rows(rows, part, box.get("Bolt"), faces.get("Bolt", []), edges.get("Bolt", []), list(threads), src)
    plate, p = faces.get("Plate", []), part.plate
    radii = bore_radii(plate)
    rows.num("N plate hole diameter", p["n"], 2 * radii[0] if len(radii) == 1 else None, TOL, src)
    (angle_plate_rows if part.angle else tab_plate_rows)(rows, part, box.get("Plate"), plate, src)
    gap(rows, "plate position on the bolt", "not printed", "drawn against the head; a chosen display position", src)
    gap(rows, "head outline, tip chamfer and thread form", "not printed", "appearance, approximate; never checked", src)
    return rows


def bit_rows(part, measurement, faces, edges):
    b, rows, src = part.bit, Rows(), f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(x.get("closed") for x in bodies) else 0, src)
    box = bodies[0].get("bbox") if len(bodies) == 1 else None
    box_rows(rows, box, (("tip end at x = 0", 0, 0, 0), ("L overall", b["l"], 0, 1)), src)
    points = [p for e in edges for p in (e.get("start"), e.get("end")) if p and abs(p[0]) < TOL]
    lobe = max((math.hypot(p[1], p[2]) for p in points), default=None)
    rows.num("(B) across the lobes", b["tip_b"], None if lobe is None else 2 * lobe, TOL, src, "printed reference; the tip end")
    rows.true("one lobe toward +Z", any(abs(p[1]) < TOL and abs(p[2] - b["tip_b"] / 2) < TOL for p in points), src)
    # The flats of the hex shank, away from the lobed tip (which is shorter than a fifth of L).
    flats = [abs(f["plane_normal"][1] * f["centroid"][1] + f["plane_normal"][2] * f["centroid"][2]) for f in faces
             if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) < .01 and f["centroid"][0] > b["l"] / 5]
    rows.true("F across flats of the hex shank", bool(flats) and all(abs(2 * d - b["f"]) < TOL for d in flats), src,
              f"{len(flats)} flat faces")
    walls = sorted({round(x, 3) + 0.0 for x in plane_stations(faces) if b["l"] / 5 < x < b["l"] - TOL})
    middle = (walls[0] + walls[-1]) / 2 if len(walls) == 2 else None
    rows.num("E butt end to groove center", b["e"], None if middle is None else b["l"] - middle, TOL, src)
    gap(rows, "length of the lobed tip", "not printed", "scaled from the drawing", src)
    gap(rows, "groove width and bottom diameter", "not printed", "scaled from the drawing", src)
    gap(rows, "lobe form", "not printed", "appearance, approximate; never checked", src)
    return rows


def evaluate(part, measurement, faces, edges, threads=()):
    """Screw joints take faces and edges as {body name: list}; the bit takes the lists of its one body."""
    if part.part_type == "HTJXL":
        return bit_rows(part, measurement, faces, edges)
    return joint_rows(part, measurement, faces, edges, threads)


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    bodies = ["Bit"] if part.part_type == "HTJXL" else ["Bolt", "Plate"]
    commands = [{"command": "inspect.measure", "params": {}}]
    for name in bodies:
        commands += [{"command": "model.faces", "params": {"body": name}}, {"command": "model.edges", "params": {"body": name}}]
    commands.append({"command": "model.threads", "params": {}})
    result = run_measure(design, commands, out, "blind-joint")
    faces = {name: _reply(result[1 + 2 * i], "faces") for i, name in enumerate(bodies)}
    edges = {name: _reply(result[2 + 2 * i], "edges") for i, name in enumerate(bodies)}
    if part.part_type == "HTJXL":
        return evaluate(part, result[0], faces["Bit"], edges["Bit"])
    return evaluate(part, result[0], faces, edges, _reply(result[-1], "threads"))
