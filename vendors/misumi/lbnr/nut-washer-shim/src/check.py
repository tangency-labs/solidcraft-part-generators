"""Spec check of an inserted nut, washer or shim ring against the 2019 US catalog values, read from data/ on their own (never the design's tables).

Every part is a prism along Z with its lower face at z = 0. Nuts: a hexagon with two corners on the X axis, so the extent in Y is the
printed width across flats B; the height is the printed T (class 1) or T1 (class 3); the bore is a plain cylinder at the thread
size M. The printed (e) across corners is a reference value in parentheses and is shown as a declared gap. Washers and shim rings:
a round ring, the extent in X and Y is the printed D, the height is t (T for shim rings) and the bore is d. The thread helix,
chamfers, edge rounds and the printed tolerances are appearance or not modeled and are never dimension-checked.
"""
from runtime.check import GAP, Rows, hole_cylinders, run_measure


def evaluate(part, measurement, faces):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    span = lambda axis: hi[axis] - lo[axis] if lo and hi else None
    radii = sorted({round(c["radius"], 4) for c in hole_cylinders(faces) if abs(c["axis"][2]) > .999})
    bore = 2 * radii[0] if radii else None
    if part.design == "hex-nut":
        column = "T" if part.height_column == "T" else "T1"
        rows.num("B width across flats (Y)", part.af, span(1), .005, src, "two hexagon corners lie on the X axis")
        rows.num(f"{column} height", part.height, span(2), .005, src,
                 "JIS class 1 prints T, class 3 prints T1")
        rows.num("M thread size (plain bore at the major diameter)", float(part.size), bore, .005, src)
        if lo and hi:
            rows.gap("(e) across corners", part.e, span(0), src,
                     "printed in parentheses as a reference; the nut is a regular hexagon of the printed B")
    else:
        what = "t thickness" if part.design == "flat-washer" else "T thickness"
        rows.num("D outer diameter (X)", part.outer_d, span(0), .005, src)
        rows.num("D outer diameter (Y)", part.outer_d, span(1), .005, src)
        rows.num(what, part.thickness, span(2), .0005, src)
        rows.num("d inner diameter", part.inner_d, bore, .005, src)
    rows.rows.append((GAP, "thread helix, chamfers, edge rounds and tolerances", "not printed", "-", "", src,
                      "appearance, approximate; never checked"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}}]
    result = run_measure(design, commands, out, "nut-washer-shim")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
