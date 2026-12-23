"""Spec check of an inserted TBN or TUN belt against 2019 US pp.1434-1435, read from data/ on its own (never the design's tables).

The belt lies along X from x = 0 to x = L (the printed belt circumference length), its total thickness H along +Y and its nominal
width along +Z. Printed and checked: L, H, the width and that L is the printed teeth count times the pitch. The teeth, their
profile and the loop are appearance and are never dimension-checked.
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
    rows.num("L belt circumference length (X)", part.length, hi[0] - lo[0] if lo and hi else None, .005, src,
             "straight strip of the printed length")
    if part.printed != part.length:
        rows.gap("L as the table prints it", part.printed, hi[0] - lo[0] if lo and hi else None, src,
                 "the table's teeth x pitch is taken instead")
    rows.num("H total thickness (Y)", part.H, hi[1] - lo[1] if lo and hi else None, .005, src)
    rows.num("nominal width (Z)", part.width, hi[2] - lo[2] if lo and hi else None, .005, src)
    rows.true("length is the printed teeth x pitch", abs(part.length - part.teeth * part.pitch) < .0101, src,
              f"{part.teeth} teeth x pitch {part.pitch:g}")
    rows.rows.append((GAP, "teeth, tooth profile and the loop", "not modeled", "-", "", src, "appearance, approximate; never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}], out, "timing-belt")
    return evaluate(part, result[0])
