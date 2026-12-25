"""Spec check of an inserted flanged oil-free bushing against MISUMI 2019 US p.465, read from data/ on its own (never the design's tables).

The bushing lies along X: the free face of the flange at x = 0, the sleeve toward +X, L long overall. The flats of the compact flange lie across
the Y axis, so its long side and its holes run along Z. Checked: one closed body; L, H, D + 6, T; the bore; D over L1 behind the flange and the
relief beyond it; the number, the centers and both diameters of the mounting holes, and that the counterbores are t deep from the free face.
The resin bushing, its seals and the housing are one body with one plain bore, so S and the seats of the seals are declared gaps.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

NEAR = .005


def circles(edges):
    """(x, (y, z), radius) of every full circle in a plane across X."""
    out = []
    for edge in edges:
        a, b, c = (edge.get(k) for k in ("start", "mid", "end"))
        if a is None or b is None or c is None or math.dist(a, c) > NEAR or math.dist(a, b) < NEAR or abs(a[0] - b[0]) > NEAR:
            continue
        out.append((a[0], ((a[1] + b[1]) / 2, (a[2] + b[2]) / 2), math.dist(a, b) / 2))
    return out


def limits(rows, name, bounds, got, src):
    low, high = bounds
    rows.num(name, (low + high) / 2, got, (high - low) / 2, src, f"printed limits {low:.6g} to {high:.6g} mm")


def ends(rings, center, radius):
    """The two places along X where a cylinder with this axis and radius ends, or (None, None)."""
    if radius is None:
        return None, None
    found = sorted(x for x, at, r in rings if math.dist(at, center) < NEAR and abs(r - radius) < NEAR)
    return (found[0], found[-1]) if len(found) == 2 else (None, None)


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    size = [hi[i] - lo[i] for i in range(3)] if lo and hi else [None] * 3
    middle = [(hi[i] + lo[i]) / 2 for i in range(3)] if lo and hi else [None] * 3
    rows.num("free face of the flange at x = 0", 0, lo[0] if lo else None, NEAR, src)
    rows.num("L overall length", part.length, size[0], NEAR, src, "nominal; printed limits +/-0.3 mm")
    names = ("H flange diameter over Y" if part.shape == "round" else "D+6 over the flats, Y", "H flange diameter over Z")
    for axis, name in enumerate(names, 1):
        rows.num(name, part.across[axis - 1], size[axis], NEAR, src)
        rows.num(name + ": centered on the bore", 0, middle[axis], NEAR, src)

    cylinders = [c for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999]
    coaxial = sorted(c["radius"] for c in cylinders if math.hypot(*c["origin"][1:]) < NEAR)
    rows.eq("coaxial cylinders (bore, relief, D, H)", 4, len(coaxial), src)
    bore, relief, pilot, rim = coaxial if len(coaxial) == 4 else (None,) * 4
    twice = lambda radius: None if radius is None else 2 * radius
    limits(rows, "d bore", part.inner_limits, twice(bore), src)
    limits(rows, "D sleeve next to the flange", part.pilot_limits, twice(pilot), src)
    limits(rows, "sleeve relief beyond L1", part.relief_limits, twice(relief), src)
    rows.num("H flange diameter", part.flange, twice(rim), NEAR, src)
    rings = circles(edges)
    start, stop = ends(rings, (0, 0), pilot)
    rows.num("T flange thickness", part.thickness, start, NEAR, src, "where D begins")
    rows.num("L1 length of D behind the flange", part.pilot_length, stop - start if start is not None else None, NEAR, src)
    first, last = ends(rings, (0, 0), bore)
    rows.true("the bore runs from end to end", first is not None and size[0] and abs(first) < NEAR and abs(last - size[0]) < NEAR, src)

    walls = [c for c in cylinders if math.hypot(*c["origin"][1:]) >= NEAR]
    rows.eq("mounting holes and counterbores", 2 * len(part.holes), len(walls), src)
    for number, center in enumerate(part.holes, 1):
        name = f"hole {number} at y {center[0]:+.4g} z {center[1]:+.4g}"
        here = sorted(c["radius"] for c in walls if math.dist(c["origin"][1:], center) < NEAR)
        small, large = here if len(here) == 2 else (None, None)
        rows.num(f"{name}: d1", part.hole, twice(small), NEAR, src)
        rows.num(f"{name}: d2", part.cbore, twice(large), NEAR, src)
        top, floor = ends(rings, center, large)
        rows.true(f"{name}: counterbore opens to the free face", top is not None and abs(top) < NEAR, src)
        rows.num(f"{name}: t", part.cbore_depth, floor - top if top is not None else None, NEAR, src)
        near, far = ends(rings, center, small)
        through = near is not None and floor is not None and abs(near - floor) < NEAR and abs(far - part.thickness) < NEAR
        rows.true(f"{name}: d1 runs on to the back of the flange", through, src)
    for name, value in (("S length of the resin bushing inside", f"{part.insert_length:g}"), ("seats of the two O-ring seals", "sizes not printed"),
                        ("groove at the flange and rounds at the far end", "sizes not printed"), ("material", part.material)):
        rows.rows.append((GAP, name, value, "-", "", src, "DECLARED GAP: not modeled; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "flanged-bushing")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
