"""Spec check of an inserted cap screw against the 2019 US catalog values, read from data/ on their own (never the design's tables).

The screw lies along X: the head's top face at x = -E, its seat at x = 0, the tip at x = L (cap and button heads, L under the head) or
at x = L - E (flat heads, whose L is the overall length including the head). Printed and checked: head diameter A, head
height E, hex socket B, L, the thread size M and, for BCB, the minimum socket depth C. The other socket depths, the dome of the button head, the cone of the flat head and the thread helix are appearance
and are never dimension-checked.
"""
from runtime.check import GAP, Rows, hole_cylinders, run_measure


def evaluate(part, measurement, faces):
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
        sockets = [f["centroid"][0] for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) < .01]
        rows.true("hex socket in the head (left end as drawn), not in the tip", bool(sockets) and -part.E < min(sockets) and max(sockets) < 0,
                  src, "the middle of each socket flat lies between the head's top face and its seat")
    else:
        rows.true("seat face at x = 0", any(abs(x) <= .005 for x in ends), src, "the plane that E and L are measured from")
        rows.num("L length under the head", part.length, hi[0] if hi else None, .005, src, "seat plane to tip")
    radii = sorted({round(c["radius"], 4) for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999})
    rows.num("M thread size (plain cylinder at the major diameter)", part.size, 2 * radii[0] if radii else None, .005, src)
    flats = [abs(f["plane_normal"][1] * f["centroid"][1] + f["plane_normal"][2] * f["centroid"][2])
             for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) < .01]
    rows.eq("hex socket flats", 6, len(flats), src)
    for index, distance in enumerate(flats):
        rows.num(f"B across flats {index}", part.B, 2 * distance, .005, src)
    if part.C_min:
        floor = [x for x in ends if -part.E + .005 < x < -.005]
        depth = floor[0] + part.E if len(floor) == 1 else None
        rows.true("C socket depth at least the printed minimum", depth is not None and depth >= part.C_min - .005, src,
                  f"measured {depth}, printed minimum {part.C_min:g}")
    else:
        rows.rows.append((GAP, "socket depth", "not printed", "-", "", src, "appearance, approximate; never checked"))
    rows.rows.append((GAP, "thread helix, chamfers, dome and cone shape", "not printed", "-", "", src,
                      "appearance, approximate; never checked"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}}]
    result = run_measure(design, commands, out, "cap-screw")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
