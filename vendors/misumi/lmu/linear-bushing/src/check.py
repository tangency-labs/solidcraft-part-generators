"""Spec check of an inserted linear bushing against the 2019 US catalog values, read from data/ on their own (never the design's tables).

The bushing lies along X from x = 0 to x = L. Printed and checked: the shaft diameter dr (the bore), the outside diameter D and
the length L. The balls, the retainer, the seals and the retaining ring grooves are appearance and are never dimension-checked.
"""
from runtime.check import GAP, Rows, hole_cylinders, run_measure


def evaluate(part, measurement, faces):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed bushing body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    for axis, name in ((1, "D outside diameter (Y)"), (2, "D outside diameter (Z)")):
        rows.num(name, part.D, hi[axis] - lo[axis] if lo and hi else None, .005, src)
    rows.num("L length", part.L, hi[0] - lo[0] if lo and hi else None, .005, src)
    radii = sorted({round(c["radius"], 4) for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999})
    rows.num("dr bore (shaft diameter)", part.dr, 2 * radii[0] if radii else None, .005, src, "smallest cylinder")
    rows.rows.append((GAP, "balls, retainer, seals and retaining ring grooves", "not modeled", "-", "", src,
                      "appearance, approximate; never checked"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}}]
    result = run_measure(design, commands, out, "linear-bushing")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
