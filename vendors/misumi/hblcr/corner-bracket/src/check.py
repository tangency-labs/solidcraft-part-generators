"""Spec check of an inserted HBLCR5 corner bracket against the 2019 US catalog drawing labels, read from data/ on their own.

The block fills x 0..19, y 0..18, z 0..19. Printed and checked: the three outline lengths, the 2 holes of 10 mm and the
3 holes of 5.1 mm (diameter and count). Scaled and checked: every hole ends one wall (data/scaled.csv) behind its face. Hole
positions, the hollow inside, the cap and the screws are appearance or separate items and are never dimension-checked.
"""
from pathlib import Path

from runtime.check import GAP, Rows, hole_cylinders, run_measure
from runtime.table import num, read_csv

WALL = {r["name"]: num(r["value"]) for r in read_csv(Path(__file__).resolve().parent.parent / "data/scaled.csv")}["wall"]


def floor_at(faces, axis, point):
    """A flat face across `axis` centered on `point`: the bottom of a hole."""
    for face in faces:
        normal, center = face.get("plane_normal"), face.get("centroid")
        if normal and center and abs(normal[axis]) > .999 and all(abs(a - b) <= .01 for a, b in zip(center, point)):
            return True
    return False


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
    x, y, z = part.width_x, part.depth_y, part.height_z
    for name, axis, point in (("screw hole X", 0, (WALL, y / 2, z / 2)), ("screw hole Y", 1, (x / 2, WALL, z / 2)),
                              ("screw hole Z", 2, (x / 2, y / 2, WALL)), ("access hole X", 0, (x - WALL, y / 2, z / 2)),
                              ("access hole Z", 2, (x / 2, y / 2, z - WALL))):
        rows.true(f"{name}: ends one wall ({WALL} mm) behind its face", floor_at(faces, axis, point), src,
                  "wall scaled from the drawing, data/scaled.csv")
    for name in ("hole positions", "hollow inside, corner pocket and feet", "cap and screws"):
        rows.rows.append((GAP, name, "not printed", "-", "", src, "appearance, approximate or a separate item; never checked"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}}]
    result = run_measure(design, commands, out, "hblcr-bracket")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
