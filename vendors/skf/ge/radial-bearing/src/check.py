"""Spec check of an inserted GE bearing against the SKF catalog values, read from data/ on their own (never the design's tables).

The bearing lies along X: the inner ring from x = 0 to x = B, the outer ring centered on it (x from (B - C) / 2 to (B + C) / 2).
Printed and checked: d (the bore), D (the outside diameter), B (the inner ring width), C (the outer ring width) and dk (the sphere
diameter, on the facing page), the largest diameter of the inner ring.
"""
from runtime.check import GAP, Rows, hole_cylinders, run_measure


def evaluate(part, measurement, faces):
    rows = Rows()
    src = f"{part.source} SKF catalog p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("two closed bodies (inner ring, outer ring)", 2, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    lo = [min(b["bbox"]["min"][i] for b in bodies) for i in range(3)] if bodies else None
    hi = [max(b["bbox"]["max"][i] for b in bodies) for i in range(3)] if bodies else None
    for axis, name in ((1, "D outside diameter (Y)"), (2, "D outside diameter (Z)")):
        rows.num(name, part.D, hi[axis] - lo[axis] if lo and hi else None, .005, src, "outer ring")
    rows.num("B inner ring width", part.B, hi[0] - lo[0] if lo and hi else None, .005, src, "inner ring is the widest part")
    radii = sorted({round(c["radius"], 4) for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999})
    rows.num("d bore", part.d, 2 * radii[0] if radii else None, .005, src, "smallest cylinder")
    rows.true("D outside cylinder present", any(abs(2 * r - part.D) <= .005 for r in radii), src,
              f"printed {part.D:g}; cylinders found at diameters {', '.join('%g' % (2 * r) for r in radii)}")
    x0 = (part.B - part.C) / 2
    for name, x in (("C outer ring face", x0), ("C outer ring other face", x0 + part.C)):
        found = [f for f in faces if f.get("plane_normal") and f.get("centroid") and abs(abs(f["plane_normal"][0]) - 1) < .001
                 and lo and abs(f["centroid"][0] - (lo[0] + x)) <= .005]
        rows.true(name, len(found) >= 1, src, f"printed C {part.C:g}, ring centered on B {part.B:g}; {len(found)} planar face(s) at x = {x:g}")
    # The inner ring reaches out to the sphere, the outer ring to D.
    spheres = [b["bbox"]["max"][1] - b["bbox"]["min"][1] for b in bodies]
    rows.num("dk sphere diameter", part.dk, min(spheres) if len(spheres) == 2 else None, .005, f"{part.source} SKF catalog p.{part.dk_page}",
             "largest diameter of the inner ring")
    rows.rows.append((GAP, "edge chamfers, radii, groove and seals", "not modeled", "-", "", src, "never checked"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}]
    commands += [{"command": "model.faces", "params": {"body": name}} for name in ("Inner ring", "Outer ring")]
    result = run_measure(design, commands, out, "radial-bearing")
    faces = []
    for item in result[1:]:
        faces += item["faces"] if isinstance(item, dict) else item[0]["faces"]
    return evaluate(part, result[0], faces)
