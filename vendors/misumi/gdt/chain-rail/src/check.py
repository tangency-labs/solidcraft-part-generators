"""Spec check of an inserted raised track or channel against MISUMI 2019 US p.1533, read from data/ (never the design's tables).

The sides are named from the page: the flat base is z = 0, the rib of the raised track or the open side of the channel points to +Z, the rail
runs along X from x = 0 to x = L and y = 0 is the center line of the section.
"""
from runtime.check import GAP, Rows, run_measure

TOL = 1e-3
SIDES = ((-1, "-Y"), (1, "+Y"))


def flats(faces, axis, sign):
    """Centroids of the flat faces that look along +axis (sign 1) or -axis (sign -1)."""
    return [f["centroid"] for f in faces if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid")
            and f["plane_normal"][axis] * sign > .999999]


def _walls(rows, part, faces, src, inward, wanted):
    """The upright walls of the rib or the slot on both sides, from the top down: (letter, width, height of the wall's middle)."""
    for side, name in SIDES:
        found = [c for c in flats(faces, 1, -side if inward else side) if c[1] * side > 0 and abs(c[1]) < part.C / 2 - .01]
        found.sort(key=lambda c: -c[2])
        rows.eq(f"walls on the {name} side", len(wanted), len(found), src)
        for (letter, width, middle), at in zip(wanted, found if len(found) == len(wanted) else [None] * len(wanted)):
            rows.num(f"{letter}/2 on the {name} side", side * width / 2, at[1] if at else None, TOL, src)
            rows.num(f"{letter} middle of the wall height on the {name} side", middle, at[2] if at else None, TOL, src)


def _levels(rows, faces, src, sign, wanted):
    """The z of the level faces that look up (sign 1) or down (sign -1): (name, z, number of faces)."""
    found = [round(c[2], 3) + 0.0 for c in flats(faces, 2, sign)]
    rows.eq(f"level faces that look {'up' if sign > 0 else 'down'}", sum(n for _, _, n in wanted), len(found), src)
    for name, z, count in wanted:
        rows.eq(name, count, found.count(round(z, 3) + 0.0), src, f"at z = {z:g}")


def _track(rows, part, faces, src):
    _walls(rows, part, faces, src, False, [("A", part.A, part.D - part.B / 2)])
    _levels(rows, faces, src, 1, [("top of the rib at D", part.D, 1), ("shoulders at D - B, one on each side", part.D - part.B, 2)])
    _levels(rows, faces, src, -1, [("flat base", 0, 1)])


def _channel(rows, part, faces, src):
    A, B, D, E, F, G, H = part.A, part.B, part.D, part.E, part.F, part.G, part.H
    _walls(rows, part, faces, src, True, [("E", E, D - B / 2), ("F", F, D - (B + G) / 2), ("A", A, D - (G + H) / 2)])
    _levels(rows, faces, src, 1, [("lips at D, one on each side", D, 2), ("pocket floor at the depth G, one on each side of the groove", D - G, 2),
                                  ("groove floor at the depth H", D - H, 1)])
    _levels(rows, faces, src, -1, [("flat base", 0, 1), ("underside of the lips at the depth B, one on each side", D - B, 2)])


def evaluate(part, measurement, faces):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    if not lo or not hi:
        rows.true("the body has a size", False, src)
        return rows
    for name, spec, got in (("start end at x = 0", 0, lo[0]), ("L far end", part.length, hi[0]), ("C/2 on the -Y side", -part.C / 2, lo[1]),
                            ("C/2 on the +Y side", part.C / 2, hi[1]), ("flat base at z = 0", 0, lo[2]), ("D overall height", part.D, hi[2])):
        rows.num(name, spec, got, TOL, src)
    (_track if part.type == "GDT" else _channel)(rows, part, faces, src)
    rows.rows.append((GAP, "mass per meter", f"{part.mass_per_m:g}", "-", "", src, "the page prints no density; never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.faces", "params": {"body": "Main"}}], out, "chain-rail")
    reply = result[1][0] if isinstance(result[1], list) else result[1]
    return evaluate(part, result[0], reply.get("faces", []))
