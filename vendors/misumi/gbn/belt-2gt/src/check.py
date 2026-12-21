"""Spec check of an inserted GBN 2GT belt against the 2019 US catalog values, read from data/ on their own (never the design's tables).

The belt lies along X from x = 0 to x = L (the printed circumferential length), its total thickness H along Y and its nominal
width along Z. Printed and checked: L, H, the nominal width and that L is a whole number of pitches (the printed teeth count).
The teeth, the tooth height and the loop are appearance and are never dimension-checked.
"""
from runtime.check import GAP, Rows, run_measure


def evaluate(part, measurement):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed belt body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    rows.num("L circumferential length (X)", part.length, hi[0] - lo[0] if lo and hi else None, .005, src,
             "straight strip of the printed length")
    rows.num("H total thickness (Y)", part.H, hi[1] - lo[1] if lo and hi else None, .005, src)
    rows.num("nominal width (Z)", part.width, hi[2] - lo[2] if lo and hi else None, .005, src)
    rows.true("length is a whole number of pitches (printed teeth)", part.length == part.teeth * part.pitch, src,
              f"{part.teeth} teeth x pitch {part.pitch:g}")
    rows.rows.append((GAP, "tooth profile, tooth height h and the loop", "not printed as a shape", "-", "", src,
                      "appearance, approximate; never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}], out, "belt-2gt")
    return evaluate(part, result[0])
