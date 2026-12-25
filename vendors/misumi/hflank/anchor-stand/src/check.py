"""Spec check of an inserted L-shaped anchor stand against MISUMI 2019 US p.2933, read from data/ (never the design's tables).

The foot lies on z = 0 and runs along +Y, the back of the upright is y = 0, the width lies along X about x = 0. Heights are compared from the underside and
the anchor hole from the back of the upright, so exchanged legs, a slot measured from the top and a hole measured from the tip of the foot fail.
A stand is its own mirror image.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 0.005


def flats(faces, axis):
    """(height along the axis, centroid) of the flat faces square to it."""
    return [(f["centroid"][axis], f["centroid"]) for f in faces if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")
            and abs(f["plane_normal"][axis]) / math.hypot(*f["plane_normal"]) > 0.999999]


def has(found, want):
    return any(abs(v - want) < TOL for v, _ in found)


def round_faces(faces, axis, radius):
    keep = [i for i in range(3) if i != axis]
    return sorted(tuple(round(h["origin"][i], 3) + 0.0 for i in keep) for h in hole_cylinders(faces) if abs(h["axis"][axis]) > 0.999999 and abs(h["radius"] - radius) < TOL)


def evaluate(part, measurement, faces):
    rows, s = Rows(), part.size
    src = f"{s['source']} 2019 US p.{s['page']}"
    half, thick = s["width"] / 2, s["plate_t"]
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    for name, axis, end, want in (("side -X", 0, "min", -half), ("side +X", 0, "max", half), ("back of the upright", 1, "min", 0), ("foot, 70: tip", 1, "max", s["foot"]),
                                  ("underside of the foot", 2, "min", 0), ("upright, 200: top", 2, "max", s["height"])):
        rows.num(name, want, (box.get(end) or [None] * 3)[axis], TOL, src)
    rows.true(f"foot {thick:g} thick: inner face", has(flats(faces, 2), thick), src)
    rows.true(f"upright {thick:g} thick: inner face", has(flats(faces, 1), thick), src)
    hole = round_faces(faces, 2, s["hole_d"] / 2)
    rows.eq(f"anchor hole of dia {s['hole_d']:g}: count", 1, len(hole), src)
    x, y = hole[0] if len(hole) == 1 else (None, None)
    rows.num("anchor hole from the side -X", s["hole_side"], None if x is None else x + half, TOL, src)
    rows.num("anchor hole from the back of the upright", s["hole_back"], y, TOL, src)
    places = [-s["slot_pitch"] / 2, s["slot_pitch"] / 2] if s["slot_pitch"] else [0]
    ends = [(x, z) for x in places for at in (s["lower_at"], s["upper_at"]) for z in (at, at + s["slot_long"])]
    found = round_faces(faces, 1, s["slot_w"] / 2)
    rows.eq(f"slot ends of radius {s['slot_w'] / 2:g}: count", 2 * s["slots"], len(found), src)
    for i, (x, z) in enumerate(ends):
        got = found[i] if len(found) == len(ends) else (None, None)
        rows.num(f"slot end {i + 1} from the center line", x, got[0], TOL, src)
        rows.num(f"slot end {i + 1} over the underside", z, got[1], TOL, src)
    walls = [c for v, c in flats(faces, 0) if abs(v) < half - TOL]
    for x in places:
        for name, at in (("lower", s["lower_at"]), ("upper", s["upper_at"])):
            middle = at + s["slot_long"] / 2
            sides = sorted(c[0] for c in walls if abs(c[2] - middle) < TOL and abs(c[0] - x) < s["slot_w"])
            rows.num(f"{name} slot at {x:g}: width between the flat sides", s["slot_w"], sides[1] - sides[0] if len(sides) == 2 else None, TOL, src)
    rows.eq("flat sides of slots: count", 2 * s["slots"], len(walls), src)
    rows.eq("no other round face", 1 + 2 * s["slots"], len(hole_cylinders(faces)), src)
    rows.rows.append((GAP, "bend", "sharp, as drawn", "-", "", src, "the photograph shows a bent plate; the page prints no bend radius; never checked"))
    rows.rows.append((GAP, "mass", f"{part.mass_g:g} g", "-", "", src, "the page gives no density; never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}}], out, "anchor-stand")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
