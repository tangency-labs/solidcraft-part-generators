"""Spec check of an inserted GPA pulley against the 2019 US catalog values, read from data/ on their own (never the design's tables).

The pulley lies along X from x = 0 to x = W, its axis through the origin. Printed and checked: the nominal belt width (the length of the tooth
zone A and the overall width W = A + 2 x 1.65), the flange thickness t, the flange diameter F, the O.D., the body diameter E and the shaft
bore d. The tooth profile (a plain cylinder at O.D.) and the flange rim are appearance and are never dimension-checked.
"""
from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq


def evaluate(part, measurement, faces):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed pulley body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    rows.num("W overall width (A + 2 x 1.65)", part.width_w, hi[0] - lo[0] if lo and hi else None, .005, src, "GT2%s: A %g" % (part.width, part.belt_a))
    for axis, name in ((1, "F flange diameter (Y)"), (2, "F flange diameter (Z)")):
        rows.num(name, part.flange_f, hi[axis] - lo[axis] if lo and hi else None, .005, src)
    radii = sorted({round(c["radius"], 4) for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999})
    want = [("d shaft bore", part.bore), ("E body diameter", part.body_e), ("O.D. outside diameter", part.od), ("F flange diameter", part.flange_f)]
    for index, (name, value) in enumerate(want):
        rows.num(name + " (cylinder face)", value, 2 * radii[index] if len(radii) == len(want) else None, .005, src)
    rows.eq("four coaxial cylinder faces (bore, body, O.D., flange)", len(want), len(radii), src)
    xs = uniq([f["centroid"][0] for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) > .999])
    expected = [("pulley end", 0), ("t flange thickness", part.flange_t), ("flange face to tooth zone 1.65", part.edge_gap),
                ("tooth zone end (1.65 + A)", part.edge_gap + part.belt_a), ("t flange thickness, far flange", part.width_w - part.flange_t),
                ("pulley far end", part.width_w)]
    for index, (name, value) in enumerate(expected):
        rows.num("x of " + name, value, xs[index] if len(xs) == len(expected) else None, .005, src)
    rows.rows.append((GAP, "tooth profile and flange rim", "not printed as a dimensioned shape", "-", "", src,
                      "appearance, approximate; never checked"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}}]
    result = run_measure(design, commands, out, "timing-pulley")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
