"""Spec check of an inserted long nut against MISUMI 2019 US p.2763, read from data/ (never the design's tables).

The bar lies along +X from x = 0, the end the page measures N and XA from. Its back is z = 0, the neck points up (+Z), the width lies about y = 0.
The shoulders are compared on both sides with their height and both edges, so a bar with the neck at the back, swapped letters and a bar whose holes are counted
from the other end fail. The width of the back and the slope of the flanks are only drawn: a GAP row, never a pass.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 0.005


def flats(faces):
    """(unit normal, centroid) of every flat face."""
    out = []
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        if n and c and f.get("surface_type", "plane") == "plane":
            size = math.hypot(*n)
            out.append(([v / size for v in n], c))
    return out


def has_face(faces, axis, center):
    """A flat face square to an axis whose centroid is `center`."""
    return any(abs(abs(n[axis]) - 1) < 1e-6 and math.dist(c, center) < TOL for n, c in flats(faces))


def bounds(rows, measurement, part, source):
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, source)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    ends = box.get("min") or [None] * 3, box.get("max") or [None] * 3
    half = part.width / 2
    for name, end, axis, value in (("first end at x", 0, 0, 0), ("L, other end at x", 1, 0, part.length), ("B, left edge", 0, 1, -half),
                                   ("B, right edge", 1, 1, half), ("back at z", 0, 2, 0), ("T, top of the neck at z", 1, 2, part.plate_t)):
        rows.num(name, value, ends[end][axis], TOL, source)


def section(rows, faces, part, source):
    middle, a, b = part.length / 2, part.neck_w / 2, part.width / 2
    for side, sign in (("left", -1), ("right", 1)):
        rows.true(f"A, neck {side} face", has_face(faces, 1, (middle, sign * a, (part.flange_h + part.plate_t) / 2)), source, f"y = {sign * a:g}")
        rows.true(f"E, {side} shoulder from the neck to the edge", has_face(faces, 2, (middle, sign * (a + b) / 2, part.flange_h)), source, f"z = {part.flange_h:g}")
    backs = [c for n, c in flats(faces) if abs(abs(n[2]) - 1) < 1e-6 and abs(c[2]) < TOL]
    # a hole as wide as the back cuts it from edge to edge: M6 in the 6.0 mm back of the HNTAL types
    pieces = 1 + (len(part.holes) if part.thread >= part.back_w else 0)
    rows.eq("flat back: faces at z = 0", pieces, len(backs), source)
    sloped = [c for n, c in flats(faces) if abs(n[0]) < 1e-6 and min(abs(n[1]), abs(n[2])) > 1e-3]
    rows.eq("slanted flanks: count", 2, len(sloped), source)
    rows.rows.append((GAP, "width of the back between the flanks", "not printed", "-", "", source, "scaled from the drawing; never checked"))


def holes(rows, faces, part, source):
    found = hole_cylinders(faces)
    rows.eq("round faces: count", len(part.holes), len(found), source)
    if not part.holes:
        return
    radius = part.thread / 2
    ready = [h["origin"] for h in found if abs(h["axis"][2]) > .999999 and abs(h["radius"] - radius) < TOL]
    rows.eq(f"tapped holes of nominal dia {part.thread}: count", len(part.holes), len(ready), source)
    for i, want in enumerate(part.holes, 1):
        near = min(ready, key=lambda p: math.hypot(p[0] - want, p[1]), default=None)
        rows.num(f"hole {i} from the first end", want, near[0] if near else None, TOL, source)
        rows.num(f"hole {i} from the center line", 0, near[1] if near else None, TOL, source)
    floors = [c for n, c in flats(faces) if abs(abs(n[2]) - 1) < 1e-6 and TOL < c[2] < part.plate_t - TOL and abs(c[1]) < part.neck_w / 2 - TOL]
    rows.eq("holes go through the bar: floors found", 0, len(floors), source)
    rows.rows.append((GAP, "thread", f"M{part.thread}", "-", "", source, "holes are drawn at the nominal size, without a helix; the pitch is not printed"))


def evaluate(part, measurement, faces):
    rows = Rows()
    source = f"{part.source} 2019 US p.{part.page}"
    bounds(rows, measurement, part, source)
    section(rows, faces, part, source)
    holes(rows, faces, part, source)
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}}], out, "long-nut")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
