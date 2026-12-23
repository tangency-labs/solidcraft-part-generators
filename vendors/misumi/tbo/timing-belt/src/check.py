"""Spec check of an inserted open end or long belt against 2019 US pp.1444-1445, read from data/ on its own (never the design's
tables).

The belt lies along X from x = 0 to the overall length (teeth x pitch), its total thickness H along +Y and its width along +Z. The
teeth, their profile, the core wire, the cloth and the joint are appearance and are never dimension-checked.
"""
from runtime.check import GAP, Rows, run_measure


def evaluate(part, measurement):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed belt body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    for axis, name in enumerate(("length starts at x = 0", "thickness starts at y = 0", "width starts at z = 0")):
        rows.num(name, 0, lo[axis] if lo else None, .005, src)
    rows.num("overall length, teeth x pitch (X)", part.teeth * part.pitch, hi[0] - lo[0] if lo and hi else None, .005, src,
             f"{part.teeth} teeth x {part.pitch:g}; straight strip")
    rows.num("H total thickness (Y)", part.H, hi[1] - lo[1] if lo and hi else None, .005, src)
    rows.num("belt width (Z)", part.width, hi[2] - lo[2] if lo and hi else None, .005, src)
    rows.rows.append((GAP, "teeth, tooth profile, core wire, cloth and joint", "not modeled", "-", "", src,
                      "appearance, approximate; never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}], out, "open-belt")
    return evaluate(part, result[0])
