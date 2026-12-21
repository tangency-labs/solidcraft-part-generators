"""Spec check of an inserted ball bearing against the 2019 US catalog values, read from data/ on their own (never the design's tables).

The bearing lies along X: one face at x = 0, the other at x = B (the flange, for FL and MFL, at the x = B end). Printed and
checked: d (the bore), D (the outside diameter of the ring), B (the overall width), and for the flanged types D1 (the flange
diameter) and C (the flange thickness). The balls, the cage, the shield sheets and the recess on each face are appearance and
are never dimension-checked.
"""
from runtime.check import GAP, Rows, hole_cylinders, run_measure


def evaluate(part, measurement, faces):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed bearing body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    widest = part.D1 if part.flanged else part.D
    for axis, name in ((1, "widest diameter (Y)"), (2, "widest diameter (Z)")):
        rows.num(name, widest, hi[axis] - lo[axis] if lo and hi else None, .005, src,
                 "flange diameter D1" if part.flanged else "outside diameter D")
    rows.num("B overall width", part.B, hi[0] - lo[0] if lo and hi else None, .005, src, "face to face, flange included")
    radii = sorted({round(c["radius"], 4) for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999})
    rows.num("d bore", part.d, 2 * radii[0] if radii else None, .005, src, "smallest cylinder")
    rows.true("D outside diameter of the ring present", any(abs(2 * r - part.D) <= .005 for r in radii), src,
              f"printed {part.D:g}; cylinders found at diameters {', '.join('%g' % (2 * r) for r in radii)}")
    if part.flanged:
        rows.num("D1 flange diameter", part.D1, 2 * radii[-1] if radii else None, .005, src, "largest cylinder")
        step = [f for f in faces if f.get("plane_normal") and f.get("centroid") and abs(abs(f["plane_normal"][0]) - 1) < .001
                and lo and abs(f["centroid"][0] - (lo[0] + part.B - part.C)) <= .005]
        rows.true("C flange thickness (step face at B - C from the ring face)", len(step) == 1, src,
                  f"printed {part.C:g}; {len(step)} planar face(s) found there")
    rows.rows.append((GAP, "balls, cage, shield sheets and the recess on each face", "not printed", "-", "", src,
                      "appearance, approximate; never checked"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}}]
    result = run_measure(design, commands, out, "ball-bearing")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
