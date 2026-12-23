"""Spec check of an inserted WF, WL, WT or WM spring against MISUMI 2019 US pp.2530 to 2533, read from data/ on its own.

The spring stands on z = 0 with its axis on Z and reaches z = L. It is drawn as one open helix of round wire, so each end is a flat disk of
the wire's own section, square to the way round the axis. Printed and checked: D over the outside of the coil, L from end to end, and d at
both ends, twice: from the outside of the coil to the middle of the disk (radially), and from the end of the spring to the middle of the disk
(axially). The turns are appearance and are never checked. The hand is not printed either: a right-hand coil is a GAP row, not a pass, and
the mirror image fails.
"""
import math

from runtime.check import GAP, Rows, run_measure

BOX = .05                  # the outside of a helix is a fitted surface; the smallest printed step of D is 1 mm
WIRE = .005                # half the smallest printed step of d (0.29 to 0.3)


def ends(faces):
    """(centroid, normal) of the flat faces, lower one first."""
    flat = [(f["centroid"], f["plane_normal"]) for f in faces
            if f.get("surface_type", "plane") == "plane" and f.get("plane_normal") and f.get("centroid")]
    return sorted(flat, key=lambda f: f[0][2])


def side(centroid, normal, which):
    """+1 when the end disk looks along a right-hand wire, -1 for a left-hand one, None when it does not look round the axis."""
    reach = math.hypot(centroid[0], centroid[1])
    if reach < 1e-6:
        return None
    along = (centroid[0] * normal[1] - centroid[1] * normal[0]) / reach          # + is counterclockwise seen from +Z
    if abs(along) < .9:
        return None
    return round(along) * (1 if which == "upper" else -1)


def evaluate(part, measurement, faces):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    lo, hi = body.get("bbox", {}).get("min"), body.get("bbox", {}).get("max")
    boxed = bool(lo and hi)
    rows.num("lower end at z = 0", 0, lo[2] if boxed else None, BOX, src)
    rows.num("L free length", part.length, hi[2] - lo[2] if boxed else None, BOX, src, "nominal; the tolerance is not modeled")
    for axis, name in ((0, "X"), (1, "Y")):
        rows.num(f"D outside diameter ({name})", part.outer_d, hi[axis] - lo[axis] if boxed else None, BOX, src,
                 "over the outside of the coil; nominal, the upper limit of the minus-only tolerance")
        rows.num(f"axis of the coil at {name} = 0", 0, (hi[axis] + lo[axis]) / 2 if boxed else None, BOX, src)
    found = ends(faces)
    rows.eq("flat end faces", 2, len(found), src)
    hands = []
    for i, which in enumerate(("lower", "upper")):
        c, normal = found[i] if len(found) == 2 else (None, None)
        rows.num(f"d wire diameter, {which} end, radially", part.wire_d, part.outer_d - 2 * math.hypot(c[0], c[1]) if c else None, WIRE, src,
                 "D less twice the radius of the middle of the wire")
        end = 0 if which == "lower" else part.length
        rows.num(f"d wire diameter, {which} end, axially", part.wire_d, 2 * abs(end - c[2]) if c else None, WIRE, src,
                 "twice the distance from the end of the spring to the middle of the wire")
        hands.append(side(c, normal, which) if c else None)
    right = hands == [1, 1]
    rows.rows.append((GAP if right else False, "hand of the coil", "right", "right" if right else "not right", "", src,
                      "appearance: the hand is not printed, the figures look right-hand; a left-hand coil fails"))
    area, mean = math.pi * part.wire_d**2 / 4, (part.outer_d - part.wire_d) / 2
    volume = body.get("volume_mm3")
    rows.gap("turns", part.turns, volume / (area * 2 * math.pi * mean) if volume is not None else None, src,
             "appearance: not printed; drawn from the solid length and d, measured from the volume; never checked")
    rows.rows.append((GAP, "closed ends", "drawn on the page", "-", "", src, "no dimension is printed for them; an open helix is drawn"))
    rows.rows.append((GAP, "spring constant, load, deflection, solid length", "printed", "-", "", src, "not geometry; never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": "Main"}}], out, "wfspring")
    reply = result[1][0] if isinstance(result[1], list) else result[1]
    return evaluate(part, result[0], reply.get("faces", []))
