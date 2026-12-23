"""Spec check of an inserted extrusion screw against MISUMI 2019 US pp.2860-2861, read from data/ on its own (never the design's tables).

The screw lies along X with the head toward -X: the head's end face (the dome's top on a truss head) at x = -E or -H, the seat at x = 0.
Flat heads print L overall, so their tip is at x = L - E; button and truss heads print L under the head, so their tip is at x = L.
Printed and checked: head diameter A or D, head height E or H, hex socket across flats B, the minimum socket depth C of the button heads,
L, the thread size M and the flat heads' 45 degrees to the axis. The socket depth of the flat heads, the button and truss dome shapes, the
cross recess and the thread are appearance or not modeled and are never dimension-checked.
"""
from runtime.check import GAP, Rows, hole_cylinders, run_measure
from runtime.screw import flat_head_rows, hex_socket_rows, plane_stations, rings


def evaluate(part, measurement, faces, edges=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed screw body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    across, height = ("D", "H") if part.head == "truss" else ("A", "E")
    for axis, plane in ((1, "Y"), (2, "Z")):
        rows.num(f"{across} head diameter ({plane})", part.A, hi[axis] - lo[axis] if lo and hi else None, .005, src)
    rows.num(f"{height} head height", part.E, -lo[0] if lo else None, .005, src, "head end to seat")
    if part.head == "flat":
        rows.num("L overall length including the head", part.length, hi[0] - lo[0] if lo and hi else None, .005, src,
                 "flat heads: end face to tip")
    else:
        rows.true("seat face at x = 0", any(abs(x) <= .005 for x in plane_stations(faces)), src,
                  f"the plane that {height} and L are measured from")
        rows.num("L length under the head", part.length, hi[0] if hi else None, .005, src, "seat plane to tip")
    radii = sorted({round(c["radius"], 4) for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999})
    rows.num("M thread size (plain cylinder at the major diameter)", part.size, 2 * radii[0] if radii else None, .005, src)
    if part.head == "flat":
        flat_head_rows(rows, part.size, part.A, part.E, part.cone_half_deg, faces, edges, lo, src)
    if part.head == "truss":
        rows.true("D is at the seat", any(abs(2 * r - part.A) <= .005 and abs(x) <= .005 for r, x in rings(edges)), src,
                  "the dome ends in the flat underside of the head")
        rows.rows.append((GAP, "dome radius", "not printed", "-", "", src, "appearance, approximate; never checked"))
        rows.rows.append((GAP, "cross recess", "not printed", "-", "", src, "not modeled"))
    elif not hex_socket_rows(rows, part.E, part.B, part.C_min, faces, src):
        rows.rows.append((GAP, "socket depth", "not printed", "-", "", src, "appearance, approximate; never checked"))
    rows.rows.append((GAP, "thread helix, chamfers and head shape details", "not printed", "-", "", src,
                      "appearance, approximate; never checked"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}},
                {"command": "model.edges", "params": {"body": part.code}}]
    result = run_measure(design, commands, out, "extrusion-screw")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    edges = result[2]["edges"] if isinstance(result[2], dict) else result[2][0]["edges"]
    return evaluate(part, result[0], faces, edges)
