"""Spec check of an inserted cap screw against the 2019 US catalog values, read from data/ on their own (never the design's tables).

The screw lies along X: the head's top face at x = -E, its seat at x = 0, the tip at x = L (cap and button heads, L under the head) or
at x = L - E (flat heads, whose L is the overall length including the head). Printed and checked: head diameter A, head
height E, hex socket B, L, the thread size M and, for BCB, the minimum socket depth C. Flat heads print a 45 degree angle between the countersink face and the axis: the cone
is measured from its two circular edges, and the rim above it must fill what E leaves. The other socket depths, the dome of the button head
and the thread helix are appearance and are never dimension-checked.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure


def rings(edges):
    """(radius, x) of every circular edge around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < 1e-6 and max(stations) - min(stations) < 1e-6 and math.dist(points[0], points[1]) > 1e-6:
            out.append((radii[0], stations[0]))
    return out


def countersink(part, edges):
    """(small-end x, large-end x, included angle) of the cone under a flat head, from the circles at both ends of it.

    The small end is the first circle of diameter M behind the head top; the large end is the circle of the largest diameter nearest to it.
    A cylindrical head has its largest circle level with the small end: an angle of 180 degrees.
    """
    circles = rings(edges)
    small = [x for r, x in circles if abs(r - part.size / 2) <= .005]
    if not small:
        return None
    start = min(small)
    wide = max((r for r, x in circles), default=0)
    large = [x for r, x in circles if wide - r <= .005 and x <= start + 1e-6]
    if not large or wide <= part.size / 2:
        return None
    end = max(large)
    return start, end, 2 * math.degrees(math.atan2(wide - part.size / 2, start - end))


def evaluate(part, measurement, faces, edges=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed screw body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    mid, half = (part.A_min + part.A_max) / 2, max((part.A_max - part.A_min) / 2, .005)
    range_note = "printed minimum to maximum: the model sits at the maximum" if part.A_max != part.A_min else ""
    for axis, name in ((1, "A head diameter (Y)"), (2, "A head diameter (Z)")):
        rows.num(name, mid, hi[axis] - lo[axis] if lo and hi else None, half, src, range_note)
    rows.num("E head height", part.E, -lo[0] if lo else None, .005, src,
             "head top to seat; the model sits at the printed maximum" if part.E_kind == "max" else "head top to seat")
    ends = [f["centroid"][0] for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) > .999]
    if part.part_type in ("FB", "SFB", "PACK-SFB"):
        rows.num("L overall length including the head", part.length, hi[0] - lo[0] if lo and hi else None, .005, src,
                 "flat heads: top face to tip")
    else:
        rows.true("seat face at x = 0", any(abs(x) <= .005 for x in ends), src, "the plane that E and L are measured from")
        rows.num("L length under the head", part.length, hi[0] if hi else None, .005, src, "seat plane to tip")
    radii = sorted({round(c["radius"], 4) for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999})
    rows.num("M thread size (plain cylinder at the major diameter)", part.size, 2 * radii[0] if radii else None, .005, src)
    if part.cone_half_deg:
        cone = countersink(part, edges)
        rows.eq("one conical face", 1, sum(f.get("surface_type") == "cone" for f in faces), src)
        rows.num("countersink included angle (degrees)", 2 * part.cone_half_deg, cone[2] if cone else None, .05, src,
                 f"printed {part.cone_half_deg:g} degrees to the axis; from the circles at both ends of the cone")
        rows.num("countersink meets the shank at the foot of the head (x)", 0, cone[0] if cone else None, .005, src, "E ends here")
        rows.num("cylindrical rim above the countersink", part.E - (part.A_max - part.size) / 2 / math.tan(math.radians(part.cone_half_deg)),
                 cone[1] - lo[0] if cone and lo else None, .005, src, "not drawn: what the printed E, A, M and angle leave")
    walls = [f for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) < .01]
    flats = [abs(f["plane_normal"][1] * f["centroid"][1] + f["plane_normal"][2] * f["centroid"][2]) for f in walls]
    rows.eq("hex socket flats", 6, len(flats), src)
    floor = [x for x in ends if -part.E + .005 < x < -.005]
    # A flat's centroid lies half way down the socket, so the flat starts at 2 * centroid - floor: the head's top face.
    rows.true("hex socket opens at the head top face",
              len(floor) == 1 and bool(walls) and all(abs(2 * f["centroid"][0] - floor[0] + part.E) <= .005 for f in walls), src,
              "the socket is in the head, not at the tip")
    for index, distance in enumerate(flats):
        rows.num(f"B across flats {index}", part.B, 2 * distance, .005, src)
    if part.C_min:
        depth = floor[0] + part.E if len(floor) == 1 else None
        rows.true("C socket depth at least the printed minimum", depth is not None and depth >= part.C_min - .005, src,
                  f"measured {depth}, printed minimum {part.C_min:g}")
    else:
        rows.rows.append((GAP, "socket depth", "not printed", "-", "", src, "appearance, approximate; never checked"))
    rows.rows.append((GAP, "thread helix, chamfers and dome shape", "not printed", "-", "", src,
                      "appearance, approximate; never checked"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}},
                {"command": "model.edges", "params": {"body": part.code}}]
    result = run_measure(design, commands, out, "cap-screw")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    edges = result[2]["edges"] if isinstance(result[2], dict) else result[2][0]["edges"]
    return evaluate(part, result[0], faces, edges)
