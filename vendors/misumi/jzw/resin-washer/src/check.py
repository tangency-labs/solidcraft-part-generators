"""Spec check of an inserted resin washer against MISUMI 2019 US p.465, read from data/ on its own (never the design's table).

The washer lies along X, from x = 0 to x = T, with its axis on X. Checked: one closed body; T; the hole d and the outside diameter D, each on its
own cylinder and each inside its printed limits; both end faces flat and as large as the ring between d and D; no other cylinder.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

NEAR = .005


def evaluate(part, measurement, faces):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    printed = lambda letter: f"printed limits +/-{part.limits[letter]:g} mm"
    rows.num("first end face at x = 0", 0, lo[0] if lo else None, NEAR, src)
    rows.num("T thickness", part.thickness, hi[0] - lo[0] if lo and hi else None, part.limits["T"], src, printed("T"))
    cylinders = [c for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999 and math.hypot(*c["origin"][1:]) < NEAR]
    radii = sorted(c["radius"] for c in cylinders)
    rows.eq("coaxial cylinders (hole, outside)", 2, len(radii), src)
    inner, outer = radii if len(radii) == 2 else (None, None)
    rows.num("d hole", part.hole, 2 * inner if inner else None, part.limits["d"], src, printed("d"))
    rows.num("D outside diameter", part.outer, 2 * outer if outer else None, part.limits["D"], src, printed("D"))
    for axis, name in ((1, "Y"), (2, "Z")):
        rows.num(f"D over {name}", part.outer, hi[axis] - lo[axis] if lo and hi else None, part.limits["D"], src, printed("D"))
    ring = math.pi * (outer ** 2 - inner ** 2) if inner else None
    flats = [f for f in faces if f.get("surface_type") == "plane" and f.get("plane_normal")]
    for name, sign in (("first", -1), ("far", 1)):
        areas = [f.get("area") for f in flats if f["plane_normal"][0] * sign > .999999]
        whole = len(areas) == 1 and areas[0] is not None and ring is not None and abs(areas[0] - ring) < 1e-3 * ring
        rows.true(f"{name} end face flat from the hole to the outside", whole, src, "no chamfer is drawn")
    for name, value in (("gate cut on the outside", "0.5 mm or less; its place and width are not printed"), ("material", part.material)):
        rows.rows.append((GAP, name, value, "-", "", src, "DECLARED GAP: never checked"))
    return rows


def _faces(reply):
    return (reply[0] if isinstance(reply, list) else reply).get("faces", [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}}], out, "resin-washer")
    return evaluate(part, result[0], _faces(result[1]))
