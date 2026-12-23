"""Spec check of an inserted UL or UTT spring against MISUMI 2019 US pp.2540-2541, read from data/ on its own.

The spring stands on z = 0 with its axis on Z and reaches z = L. It is drawn as one open helix of round wire whose two ends are cut in a plane
through the axis, so the two flat faces are circles of the wire diameter: the lower one at +X, the upper one turned from it by the fraction of
the turns, counterclockwise seen from +Z (right-hand, which the page does not print). Their outward normals tell the hand, so a mirrored spring
fails. The number of turns is derived (solid length / wire - 1) and shows in the volume and in the place of the upper end.
"""
import math

from runtime.check import GAP, Rows, run_measure

NEAR = .05                 # a helix is a fitted surface; every printed step between two sizes is larger than this


def ends(faces):
    """(area, centroid, normal) of the flat faces, lower one first."""
    flat = [(f.get("area"), f["centroid"], f["plane_normal"]) for f in faces if f.get("plane_normal") and f.get("centroid")]
    return sorted(flat, key=lambda f: f[1][2])


def evaluate(part, measurement, faces):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    lo, hi = body.get("bbox", {}).get("min"), body.get("bbox", {}).get("max")
    rows.num("lower end at z = 0", 0, lo[2] if lo else None, NEAR, src)
    rows.num("L free length", part.length, hi[2] - lo[2] if lo and hi else None, NEAR, src, "nominal; the tolerance is not modeled")
    for axis, name in ((0, "X"), (1, "Y")):
        rows.num(f"D outside diameter ({name})", part.outer_d, hi[axis] - lo[axis] if lo and hi else None, NEAR, src,
                 "over the outside of the coil")
    mean = (part.outer_d - part.wire_d) / 2
    angle = 2 * math.pi * (part.turns % 1)
    area = math.pi * part.wire_d**2 / 4
    found = ends(faces)
    rows.eq("flat end faces", 2, len(found), src)
    want = (("lower", 0.0, part.wire_d / 2, (0.0, -1.0, 0.0)),
            ("upper", angle, part.length - part.wire_d / 2, (-math.sin(angle), math.cos(angle), 0.0)))
    for i, (which, turn, z, normal) in enumerate(want):
        got_area, centroid, got_normal = found[i] if len(found) == 2 else (None, None, None)
        rows.num(f"d wire, area of the {which} end", area, got_area, area * 2e-3, src, "a circle of diameter d; mm2")
        place = (mean * math.cos(turn), mean * math.sin(turn), z)
        rows.true(f"{which} end in its place", centroid is not None and math.dist(centroid, place) < NEAR, src,
                  "on the mean diameter D - d, turned by the derived turns")
        rows.true(f"{which} end faces along the wire (right-hand)", got_normal is not None and math.dist(got_normal, normal) < 1e-2, src,
                  "hand is not printed; right-hand is drawn")
    volume = area * 2 * math.pi * mean * part.turns
    rows.num("volume of the wire", volume, body.get("volume_mm3"), volume * 2e-3, src, "d, D and the derived turns; mm3")
    rows.rows.append((GAP, "closed and ground ends" if part.ground else "closed ends", "drawn on the page", "-", "", src,
                      "no dimension is printed for them; an open helix is drawn"))
    rows.rows.append((GAP, "spring constant, load, deflection, solid length", "printed", "-", "", src, "not geometry; never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": "Spring"}}], out, "round-wire-spring")
    reply = result[1][0] if isinstance(result[1], list) else result[1]
    return evaluate(part, result[0], reply.get("faces", []))
