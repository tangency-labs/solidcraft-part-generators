"""Spec check of an inserted GPA pulley against the 2019 US catalog values, read from data/ on their own (never the design's tables).

The pulley lies along X from x = 0 to x = W, its axis through the origin. Printed and checked: the nominal belt width (the length of the tooth
zone A and the overall width W = A + 2 x 1.65), the clear width between the flanges (A: each flange lies directly against the tooth zone), the
flange thickness t, the flange diameter F, the O.D., the diameter E of the shoulder outside each flange and the shaft bore d. The tooth profile
(a plain cylinder at O.D.) and the slant of the flange rim are appearance and are never dimension-checked.
"""
from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq


def clear_width(faces, middle):
    """Distance between the two flange faces that look at each other, from the outward face normals alone.

    On the near half the face that looks along +X, and on the far half the one that looks along -X, belong to the flanges; a groove
    between flange and tooth zone moves these faces outward and shows here as a wider gap.
    """
    planes = [(f["centroid"][0], f["plane_normal"][0]) for f in faces if f.get("plane_normal") and f.get("centroid")]
    near = [x for x, n in planes if n > .999 and x < middle]
    far = [x for x, n in planes if n < -.999 and x > middle]
    return min(far) - max(near) if near and far else None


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
    want = [("d shaft bore", part.bore), ("E shoulder diameter", part.body_e), ("O.D. outside diameter", part.od), ("F flange diameter", part.flange_f)]
    for index, (name, value) in enumerate(want):
        rows.num(name + " (cylinder face)", value, 2 * radii[index] if len(radii) == len(want) else None, .005, src)
    rows.eq("four coaxial cylinder faces (bore, shoulder, O.D., flange)", len(want), len(radii), src)
    xs = uniq([f["centroid"][0] for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) > .999])
    tooth_end = part.edge_gap + part.belt_a
    expected = [("pulley end", 0), ("flange outer face (1.65 - t)", part.edge_gap - part.flange_t), ("tooth zone start 1.65", part.edge_gap),
                ("tooth zone end (1.65 + A)", tooth_end), ("far flange outer face (1.65 + A + t)", tooth_end + part.flange_t),
                ("pulley far end", part.width_w)]
    for index, (name, value) in enumerate(expected):
        rows.num("x of " + name, value, xs[index] if len(xs) == len(expected) else None, .005, src)
    rows.num("A clear width between the flanges", part.belt_a, clear_width(faces, (lo[0] + hi[0]) / 2) if lo and hi else None, .005, src,
             "each flange lies directly against the tooth zone")
    # The shoulder E is outside the flanges: its two cylinder faces are centered between the pulley end and the flange.
    shoulder = [f["centroid"][0] for f in faces if f.get("cylinder") and f.get("centroid") and len(radii) == len(want)
                and abs(f["cylinder"]["axis"][0]) > .999 and abs(f["cylinder"]["radius"] - radii[1]) < .001]
    middle = (part.edge_gap - part.flange_t) / 2
    for name, value, got in (("near", middle, min(shoulder, default=None)), ("far", part.width_w - middle, max(shoulder, default=None))):
        rows.num(f"x of the E shoulder center, {name} end", value, got, .005, src, "the shoulder lies outside the flange")
    rows.rows.append((GAP, "tooth profile and flange rim", "not printed as a dimensioned shape", "-", "", src,
                      "appearance, approximate; never checked"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}}]
    result = run_measure(design, commands, out, "timing-pulley")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
