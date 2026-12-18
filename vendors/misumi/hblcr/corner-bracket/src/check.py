"""Spec check of an inserted HBLCR5 corner bracket against the 2019 US catalog drawing labels, read from data/ on their own.

The block fills x 0..19, y 0..18, z 0..19. Printed and checked: the three outline lengths, the 2 holes of 10 mm and the
3 holes of 5.1 mm (diameter and count). Hole positions and depths, the hollow inside, the cap and the screws are appearance or
separate items and are never dimension-checked.
"""
from runtime.check import GAP, Rows, hole_cylinders, run_measure


def evaluate(part, measurement, faces):
    rows = Rows()
    src = f"{part.source} {part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed bracket body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    for axis, name, value in ((0, "width X", part.width_x), (1, "depth Y", part.depth_y), (2, "height Z", part.height_z)):
        rows.num(name, value, hi[axis] - lo[axis] if lo and hi else None, .005, src, "outline label of the back-side view")
    holes = hole_cylinders(faces)
    for label, diameter, count in (("2-10 access holes", part.access_hole_d, part.access_hole_qty),
                                   ("3-5.1 screw holes", part.screw_hole_d, part.screw_hole_qty)):
        found = [h for h in holes if abs(2 * h["radius"] - diameter) <= .005]
        rows.eq(f"{label}: count", count, len(found), src)
        rows.num(f"{label}: diameter", diameter, 2 * found[0]["radius"] if found else None, .005, src)
    for name in ("hole positions and depths", "hollow inside, corner pocket and feet", "cap and screws"):
        rows.rows.append((GAP, name, "not printed", "-", "", src, "appearance, approximate or a separate item; never checked"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}}]
    result = run_measure(design, commands, out, "hblcr-bracket")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
