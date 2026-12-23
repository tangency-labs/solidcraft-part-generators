"""Spec check of an inserted bearing lock nut against MISUMI 2019 US p.1063, read from data/ on its own (never the design's tables).

The nut lies along X: the plain back face at x = 0, the collar end face at x = B. Checked, each on the measured feature itself: one closed
body; B; F on every pair of flats and the number and direction of the flats; the round D that cuts the corners of the square nut; the collar
diameter; the shoulder between the body and the collar (B - S, or b); the chamfer C of the hexagon nut, each leg; the bore at the thread size M;
every set-screw hole: its size, its distance from the back face, the side it is on, and that it breaks into the bore. The thread helix, the set
screw and the set piece are not modeled.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq
from .catalogue import DRAWING

TOL = 1e-6


def rings(edges):
    """(radius, x) of every whole circular edge around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < TOL:
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def flats(faces, bore):
    """{direction in degrees from +Y toward +Z: distance from the axis} of the plane faces parallel to X that lie outside the bore radius.

    The M3 nuts have two slivers beside the opening of the set-screw hole; their plane ends lie nearer to the axis than the bore wall."""
    out = {}
    for face in faces:
        normal, at = face.get("plane_normal"), face.get("centroid")
        if not normal or not at or abs(normal[0]) > TOL:
            continue
        distance = normal[1] * at[1] + normal[2] * at[2]
        if abs(distance) < bore:
            continue
        sign = 1 if distance >= 0 else -1
        angle = round(math.degrees(math.atan2(sign * normal[2], sign * normal[1])), 4) % 360
        out.setdefault(round(angle, 3) % 360, abs(distance))
    return out


def holes(faces):
    """(radius, x, direction in degrees, distance from the axis line, nearest wall point) of every hole square to the X axis."""
    walls = [f for f in faces if f.get("cylinder") and abs(f["cylinder"]["axis"][0]) < TOL]
    out = []
    for hole in hole_cylinders(walls):
        mine = [f["centroid"] for f in walls if f.get("centroid") and len(hole_cylinders([f, {"cylinder": hole}])) == 1]
        axis, origin = hole["axis"], hole["origin"]
        if not mine:
            continue
        side = 1 if sum(c[1] * axis[1] + c[2] * axis[2] for c in mine) > 0 else -1
        angle = math.degrees(math.atan2(side * axis[2], side * axis[1])) % 360
        out.append((hole["radius"], origin[0], angle, math.hypot(origin[1], origin[2])))
    return sorted(out, key=lambda h: h[2])


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed nut body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    square = part.form == "square"
    rows.num("plain back face at x", 0, lo[0] if lo else None, .005, src, "the collar is on the other end")
    rows.num("B thickness", part.width, hi[0] - lo[0] if lo and hi else None, .005, src, "plain back face to collar end face")

    # Round walls about the X axis, from the inside out: the bore, the collar and, on the square nut, the round D. A flat's direction is its
    # normal: the square nut has its corners on the Y and Z axes, the hexagon nut on the Y axis.
    want = [45, 135, 225, 315] if square else [30, 90, 150, 210, 270, 330]
    central = sorted({round(c["radius"], 6) for c in hole_cylinders(faces)
                      if abs(c["axis"][0]) > 1 - TOL and math.hypot(c["origin"][1], c["origin"][2]) < TOL})
    found = flats(faces, central[0] if central else 0)
    rows.eq("directions of the flats", want, sorted(round(a, 3) for a in found), src, "degrees from +Y toward +Z")
    for angle in want[:len(want) // 2]:
        pair = (found.get(angle), found.get(angle + 180))
        rows.num(f"F across flats, {angle} degrees", part.flats, sum(pair) if None not in pair else None, .005, src)
        rows.num(f"flat at {angle} degrees from the axis", part.flats / 2, pair[0], .005, src, "half of F: the bore is in the middle")

    names = 3 if square else 2
    rows.eq("round walls about the axis", names, len(central), src, "bore, collar" + (", round corners" if square else ""))
    bore, collar, corner = (central + [None] * 3)[:3] if len(central) == names else (None, None, None)
    rows.num("M bore", part.thread_d, 2 * bore if bore else None, .005, src,
             f"printed thread {part.thread}; drawn as a plain bore at the major diameter")
    if square:
        rows.num("d collar", part.collar_d, 2 * collar if collar else None, .005, src)
        rows.num("D over the rounded corners", part.corner_d, 2 * corner if corner else None, .005, src)
        for axis, label in ((1, "Y"), (2, "Z")):
            rows.num(f"D over the rounded corners ({label})", part.corner_d, hi[axis] - lo[axis] if lo and hi else None, .005, src)
    else:
        upper, lower = DRAWING["d_upper"], DRAWING["d_lower"]
        rows.num("d collar", part.collar_d + (upper + lower) / 2, 2 * collar if collar else None, (upper - lower) / 2, src,
                 f"printed {part.collar_d:g} {upper:g}/{lower:g}; drawn at the nominal value")
        rows.num("(e) across corners", part.across_corners, hi[1] - lo[1] if lo and hi else None, .0501, src,
                 "a reference dimension, printed to 0.1 mm")

    # The shoulder is the plane face square to X between the two end faces.
    steps = uniq([f["centroid"][0] for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) > 1 - TOL
                  and lo and lo[0] + TOL < f["centroid"][0] < hi[0] - TOL], tol=1e-4)
    shoulder = steps[0] if len(steps) == 1 else None
    if square:
        rows.num("S collar height", part.width - part.body_w, hi[0] - shoulder if shoulder is not None else None, .005, src,
                 "shoulder to collar end face")
    else:
        rows.num("b hexagon thickness", part.body_w, shoulder - lo[0] if shoulder is not None else None, .005, src,
                 "plain back face to shoulder")
    circles = rings(edges)
    rim = max((r for r, x in circles if hi and abs(x - hi[0]) < TOL), default=None)
    wall = max((x for r, x in circles if collar and abs(r - collar) < TOL), default=None)
    radial = collar - rim if collar and rim else None
    axial = hi[0] - wall if hi and wall is not None else None
    if square:
        rows.num("no chamfer on the collar edge", 0, radial, .0005, src, "none is printed for the square nut")
    else:
        rows.num("C chamfer on the collar edge, radial leg", part.chamfer, radial, .005, src)
        rows.num("C chamfer on the collar edge, axial leg", part.chamfer, axial, .005, src)

    screws = holes(faces)
    letter = "m" if square else "M1"
    rows.eq(f"{letter} set-screw holes", len(part.hole_angles), len(screws), src)
    for index, angle in enumerate(part.hole_angles, 1):
        radius, x, got, off = screws[index - 1] if len(screws) == len(part.hole_angles) else (None,) * 4
        name = f"{letter} set-screw hole {index}"
        rows.num(f"{name}, size", part.hole_d, 2 * radius if radius else None, .005, src, "drawn as a plain hole at the major diameter")
        if square:
            rows.num(f"{name}, C to the collar end face", part.width - part.hole_x, hi[0] - x if hi and x is not None else None, .005, src)
        else:
            rows.num(f"{name}, b/2 from the back face", part.hole_x, x - lo[0] if lo and x is not None else None, .005, src)
        rows.num(f"{name}, direction", angle, got, .001, src,
                 "degrees from +Y toward +Z: through a corner" if square else
                 "degrees from +Y toward +Z: through a flat; the 120 degrees between the holes are measured from the drawing")
        rows.num(f"{name}, axis meets the nut axis", 0, off, .005, src)
        # The bottom of a blind hole is a plane face on the hole's own axis, between the bore and the outside.
        ray = (math.cos(math.radians(angle)), math.sin(math.radians(angle)))
        bottom = [f for f in faces if f.get("plane_normal") and f.get("centroid")
                  and abs(abs(f["plane_normal"][1] * ray[0] + f["plane_normal"][2] * ray[1]) - 1) < TOL
                  and math.dist(f["centroid"][1:], [v * (f["centroid"][1] * ray[0] + f["centroid"][2] * ray[1]) for v in ray]) < .05
                  and (bore or 0) < f["centroid"][1] * ray[0] + f["centroid"][2] * ray[1] < part.flats / 2 - .05]
        rows.eq(f"{name}, opens into the bore", 0, len(bottom), src, "no flat bottom between the outside and the bore")
    rows.rows.append((GAP, "bevel of the bore edge at the collar end", "drawn", "-", "", src,
                      "drawn on the square nut without a size; left out" if square else "none drawn"))
    rows.rows.append((GAP, "thread helix, set screw and set piece", part.thread, "-", "", src, "not modeled; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "bearing-nut")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
