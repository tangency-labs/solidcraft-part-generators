"""Spec check of an inserted shoulder screw against the 2019 US pp.2414-2415 values, read from data/ (never from the design tables).

The axis is X and x = 0 is the seat, the face of the head (MSBY: of its collar) that looks at the thread. Every length is the place of a
flat face that the printed extension lines touch, and every diameter comes from the area of such a face and from a cylinder:
  -E socket end of the head, -E + C hex floor, -2 back of the MSBY disk, 0 seat, L shoulder end face, L + F thread tip.
With M = D the page draws no step at L: L is then only where the effective thread starts, F before the tip. With a step the page draws an
undercut without a size before the thread; we draw the thread over all of F, and that is compared as our simplification (a GAP row).
The hex has two flats across Y (left and right in the end view) and four at 60 degrees to them.
"""
from math import pi, sqrt

from runtime.check import GAP, Rows, hole_cylinders, run_measure
from .catalogue import DRAWING

TOL = .002
HALF = round(sqrt(3) / 2, 3)


def disk(d):
    return pi * d ** 2 / 4


def hexagon(af):
    return sqrt(3) / 2 * af ** 2


def planes(part):
    """[(sign of the normal along X, x, area, name)] of every flat face across the axis."""
    tip = part.L + part.F
    if part.collar_d:
        out = [(-1, -part.E, disk(part.A), "E: free end of the disk"),
               (1, -part.collar_w, disk(part.A) - disk(part.collar_d), "2: shoulder side of the disk"),
               (1, 0, disk(part.collar_d) - disk(part.D), "seat: face of the collar")]
    else:
        out = [(-1, -part.E, disk(part.A) - hexagon(part.B), "E: socket end of the head"),
               (-1, -part.E + part.C, hexagon(part.B), "C: floor of the hex socket"),
               (1, 0, disk(part.A) - disk(part.D), "seat: thread side of the head")]
    if not part.equal:
        out.append((1, part.L, disk(part.D) - disk(part.M), "L: end face of the shoulder"))
    return out + [(1, tip, disk(part.M), "L + F: tip of the thread")]


def side_faces(part):
    """{outward (y, z) normal: (distance from the axis along it, area)} of the flat faces along the axis."""
    if part.B is None:
        return {}
    keys = [(1.0, 0.0), (-1.0, 0.0)] + [(y, z) for y in (.5, -.5) for z in (HALF, -HALF)]
    return {key: (-part.B / 2, part.C * part.B / sqrt(3)) for key in keys}


def diameters(part):
    """The outside diameters of the part, by letter."""
    out = {"A head": part.A, "D shoulder": part.D}
    if part.collar_d:
        out["D + 4 collar"] = part.collar_d
    if not part.equal:
        out["M thread"] = part.M
    return out


def volume(part):
    if part.collar_d:
        head = disk(part.A) * (part.E - part.collar_w) + disk(part.collar_d) * part.collar_w
    else:
        head = disk(part.A) * part.E - hexagon(part.B) * part.C
    return head + disk(part.D) * part.L + disk(part.M) * part.F


def flat_faces(faces):
    """The measured {(sign, x): area}, and {outward (y, z) normal: [distance from the axis, area]} of the faces along the axis."""
    across, along = {}, {}
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        # SolidCraft gives a normal for a piece of a cylinder too; only a plane is a flat.
        if f.get("surface_type", "plane") != "plane" or not n or not c:
            continue
        if abs(n[0]) > .999999:
            sign = 1 if n[0] > 0 else -1
            at = next((x for s, x in across if s == sign and abs(x - c[0]) < TOL), round(c[0], 4))
            across[sign, at] = across.get((sign, at), 0) + f["area"]
        else:
            key = (round(n[1], 3) + 0.0, round(n[2], 3) + 0.0)
            distance = n[1] * c[1] + n[2] * c[2]
            row = along.setdefault(key, [distance, 0])
            if abs(row[0] - distance) > TOL or abs(n[0]) > 1e-6:
                row[0] = float("nan")
            row[1] += f["area"]
    return across, along


def thread_span(thread):
    return sorted(thread["axis_point"][0] + thread["axis"][0] * thread[k] for k in ("start", "end"))


def gap(rows, name, printed, src, why):
    rows.rows.append((GAP, name, printed, "-", "", src, "never checked: " + why))


def thread_rows(rows, part, threads, src):
    name = f"M{part.M:g}"
    rows.eq("one thread", 1, len(threads), src)
    found = [t for t in threads if t.get("designation") == name and abs(abs(t["axis"][0]) - 1) < 1e-9
             and abs(t["axis_point"][1]) < TOL and abs(t["axis_point"][2]) < TOL]
    rows.eq(f"thread {name} on the axis", 1, len(found), src, "coarse pitch, as printed")
    start, end = thread_span(found[0]) if found else (None, None)
    rows.num(f"{name}: ends at the tip, L + F", part.L + part.F, end, .01, src)
    if part.equal:
        rows.num(f"{name}: starts at L", part.L, start, .01, src, "M = D: F is the effective thread")
    else:
        right = start is not None and abs(start - part.L) <= .01
        rows.rows.append((GAP if right else False, f"{name}: runs from the shoulder, over all of F", f"{part.L:g}", "-" if start is None else f"{start:.4f}",
                          "+-0.01", src, "our simplification: the page draws an undercut here without a size; compared with our drawing, not the "
                          "catalog; a thread that starts later or on the shoulder fails"))
        gap(rows, "undercut between shoulder and thread", "no size", src, "drawn without a size and left out; the thread is drawn over all of F")


def evaluate(part, measurement, faces, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    low, high = (body.get("bbox", {}).get(k) or [None] * 3 for k in ("min", "max"))
    rows.num("E: free end of the head at -E", -part.E, low[0], TOL, src, "x = 0 is the seat")
    rows.num("L + F: thread tip at +(L + F)", part.L + part.F, high[0], TOL, src)
    for i, axis in ((1, "Y"), (2, "Z")):
        known = low[i] is not None
        rows.num(f"A: head diameter along {axis}", part.A, high[i] - low[i] if known else None, TOL, src)
        rows.num(f"head centered in {axis}", 0, (low[i] + high[i]) / 2 if known else None, TOL, "recipe convention")

    across, along = flat_faces(faces)
    expected = planes(part)
    for sign, x, area, name in expected:
        got = next((a for (s, at), a in across.items() if s == sign and abs(at - x) < TOL), None)
        rows.num(f"{name}, x = {x:g} looking {'+' if sign > 0 else '-'}X", area, got, max(.01, area * 2e-5), src, "mm2")
    rows.eq("no other faces across the axis", len(expected), len(across), src)
    if part.T:
        seat = next((a for (s, at), a in across.items() if s == 1 and abs(at) < TOL), None)
        inner = sqrt(max(0.0, part.A ** 2 - 4 * seat / pi)) if seat is not None else None
        rows.true("max T: the seat is flat from T outward", inner is not None and inner <= part.T + TOL, src, f"T {part.T:g}")

    sides = side_faces(part)
    rows.eq("flat faces along the axis: their normals", sorted(sides), sorted(along), src)
    for key, (distance, area) in sorted(sides.items()):
        got = along.get(key, [None, None])
        rows.num(f"B / 2: hex flat {key}", distance, got[0], TOL, src, "negative: the wall of a socket")
        rows.num(f"B, C: area of hex flat {key}", area, got[1], max(.01, area * 2e-4), src, "mm2")

    radii = sorted(round(c["radius"], 3) + 0.0 for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999)
    wanted = diameters(part)
    rows.eq("cylinders along the axis", len(wanted), len(radii), src, ", ".join(wanted))
    for name, d in wanted.items():
        got = min(radii, key=lambda r: abs(r - d / 2)) * 2 if radii else None
        rows.num(name + " diameter", d, got, TOL, src, "nominal")
    total = volume(part)
    rows.num("volume", total, body.get("volume_mm3"), max(.001, total * 2e-6), "derived from the printed values", "cosmetic threads")
    thread_rows(rows, part, threads, src)

    gap(rows, f"D limits {part.tolerance}", f"{part.D_upper:+g} / {part.D_lower:+g}", src, "the model has the nominal diameter")
    if part.collar_d:
        gap(rows, "knurl of the disk", "no size", src, "a plain disk of diameter A; the necks beside the shoulder have no size either")
        gap(rows, "limits of A and E", f"0 / {float(DRAWING['head_lower']):g}", src, "drawn at the nominal value")
    else:
        gap(rows, "undercut under the head", f"width {float(DRAWING['undercut_w']):g} max", src, "only its largest width and T are printed; left out")
        gap(rows, "drill point of the socket", "no size", src, "left out; the floor is flat at C")
    if part.identification:
        gap(rows, "identification", part.identification, src, "drawn without a size; stated in the part, not drawn")
    gap(rows, "chamfers of head and thread tip, thread helix", "no size", src, "left out")
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}},
                {"command": "model.threads", "params": {}}]
    measured, found, threads = run_measure(design, commands, out, "shoulder-screw")
    faces = found["faces"] if isinstance(found, dict) else found[0]["faces"]
    return evaluate(part, measured, faces, threads["threads"])
