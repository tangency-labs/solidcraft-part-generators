"""Spec check of an inserted D5 rotary shaft against the 2019 US catalog values, read from data/ on their own (never the design's tables).

The shaft lies along X from x = 0 to x = L. A set screw flat is a plane on the +Y side, 0.5 mm below the surface, from x = FC to x = FC+G. Printed and checked:
D, L, the 2-C0.5 end chamfers, and for a flat its depth H, its distance FC from the end face and its length G. The tolerance band, the
chamfer angle and the shape of the flat's ends are not checked.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure


def evaluate(part, measurement, faces):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed shaft body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    d = part.size
    rows.num("L length", part.length, hi[0] - lo[0] if lo and hi else None, .005, src, "end face to end face")
    rows.num("D diameter (Z)", d, hi[2] - lo[2] if lo and hi else None, .005, src, "nominal; the printed tolerance band is not checked")
    rows.num("D diameter (Y)", d, hi[1] - lo[1] if lo and hi else None, .005, src,
             "a flat covers only FC to FC+G, so the full D remains elsewhere along the shaft")
    radii = sorted({round(c["radius"], 4) for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999})
    rows.num("D diameter (cylinder)", d, 2 * radii[0] if radii else None, .005, src)
    # The end faces lie at x = 0 and x = L; a flat's two step faces also face along X but sit at FC and FC+G.
    x0, x1 = (lo[0], hi[0]) if lo and hi else (None, None)
    ends = sorted((f for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) > .999
                   and x0 is not None and min(abs(f["centroid"][0] - x0), abs(f["centroid"][0] - x1)) < .001),
                  key=lambda f: f["centroid"][0])
    rows.eq("end faces", 2, len(ends), src)
    want = math.pi * (d / 2 - part.chamfer) ** 2
    for name, face in zip(("start", "end"), ends):
        rows.num(f"C{part.chamfer:g} chamfer: {name} face area", want, face.get("area"), .01, src,
                 "flat end disc left inside the chamfer")
    if part.fc is not None:
        fsrc = f"{part.source} 2019 US p.{part.flat_page}"
        flats = [f for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][1]) > .999]
        rows.eq("one set screw flat", 1, len(flats), fsrc)
        if len(flats) == 1:
            f = flats[0]
            rows.num("H flat depth", part.flat_h, d / 2 - f["centroid"][1], .005, fsrc, "below the cylinder surface")
        # Measured from the flat's step faces (X-facing planes between the end faces), not from the flat's area or centroid:
        # a flat that runs to x = L is trimmed by the end chamfer, which skews both.
        steps = sorted(f["centroid"][0] for f in faces if f.get("plane_normal") and f.get("centroid")
                       and abs(f["plane_normal"][0]) > .999 and f not in ends)
        start = steps[0] if steps else None
        stop = steps[1] if len(steps) > 1 else x1
        rows.num("FC distance from the end face to the flat", part.fc, start - x0 if start is not None else None, .005, fsrc,
                 "end face to the flat's first step face")
        rows.num("G flat length", part.g, stop - start if start is not None and stop is not None else None, .005, fsrc,
                 "first step face to the second, or to the end face when the flat runs off the end")
    rows.rows.append((GAP, "end chamfer angle, flat end shape", "not printed", "-", "", src, "appearance, approximate; never checked"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}}]
    result = run_measure(design, commands, out, "rotary-shaft")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
