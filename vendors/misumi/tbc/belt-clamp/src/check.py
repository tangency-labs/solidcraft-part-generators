"""Spec check of an inserted timing belt fitting against MISUMI 2019 US pp.1450-1451, read from data/ on its own (never the design's tables).

A runs along X (the belt), B along Y (across the belt), the thickness along Z. The toothed plate has its back face at z = 0 and its tooth face
at z = T (T1); the TBCS support plate lies on it, from z = T to z = T + T2. Hole axes are along Z. Checked on every plate: A, B, the
thickness, the number of holes, L along the belt with L/2 or L/3 between the columns, P across, d, and that each hole goes through. The teeth
are not modeled and the plate's place on the rack is appearance.
"""
from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .005


def body_names(part):
    return ("Rack", "SupportPlate") if part.part_type == "TBCS" else ("Plate",)


def columns(part):
    step = {4: 1, 6: 2, 8: 3}[part.holes]
    return [-part.L / 2 + part.L * i / step for i in range(step + 1)]


def evaluate(part, measurement, faces):
    """faces: {body: model.faces}."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    names = body_names(part)
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(sorted(names)), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    spans = [(0, part.T)] + ([(part.T, part.T + part.T2)] if part.part_type == "TBCS" else [])
    thickness = ("T1", "T2") if part.part_type == "TBCS" else ("T",)
    want = sorted((round(x, 3), round(y, 3)) for x in columns(part) for y in (-part.P / 2, part.P / 2))
    for name, (z0, z1), letter in zip(names, spans, thickness):
        box = bodies.get(name, {}).get("bbox") or {}
        lo, hi = box.get("min"), box.get("max")
        rows.num(f"{name}: A along the belt", part.A, hi[0] - lo[0] if box else None, TOL, src)
        rows.num(f"{name}: B across the belt", part.B, hi[1] - lo[1] if box else None, TOL, src)
        rows.num(f"{name}: {letter} thickness", z1 - z0, hi[2] - lo[2] if box else None, TOL, src)
        rows.num(f"{name}: face toward -Z", z0, lo[2] if box else None, TOL, src,
                 "appearance: the plate lies on the tooth face" if z0 else "back face")
        holes = [c for c in hole_cylinders(faces.get(name, [])) if abs(c["axis"][2]) > .999999]
        got = sorted((round(c["origin"][0], 3), round(c["origin"][1], 3)) for c in holes)
        rows.eq(f"{name}: number of holes", part.holes, len(holes), src)
        rows.true(f"{name}: L along the belt, equal columns, P across",
                  len(got) == len(want) and all(abs(a - c) <= TOL and abs(b - d) <= TOL for (a, b), (c, d) in zip(got, want)), src,
                  f"expected {want}")
        for i, c in enumerate(holes):
            rows.num(f"{name}: d of hole {i}", part.d, 2 * c["radius"], TOL, src)
        volume = (part.A * part.B - part.holes * 3.141592653589793 * part.d**2 / 4) * (z1 - z0)
        rows.num(f"{name}: volume with every hole through", volume, bodies.get(name, {}).get("volume_mm3"), volume * 1e-4, src,
                 "derived from the values above; mm3")
    rows.rows.append((GAP, "teeth", f"depth h {part.h:g}", "-", "", src, "not modeled: no tooth form is printed; flat at the tooth tips"))
    if part.part_type == "TBCS":
        rows.rows.append((GAP, "screws, nuts and assembled position", part.screw, "-", "", src, "not drawn; the plates touch"))
    return rows


def check(part, design, out):
    names = body_names(part)
    commands = [{"command": "inspect.measure", "params": {}}] + [{"command": "model.faces", "params": {"body": n}} for n in names]
    result = run_measure(design, commands, out, "belt-clamp")
    faces = {n: (r[0] if isinstance(r, list) else r).get("faces", []) for n, r in zip(names, result[1:])}
    return evaluate(part, result[0], faces)
