"""Spec check of an inserted external retaining ring or E-ring against the 2019 US p.2459 values, read from data/ on its own (never
the design's tables or recipe).

Frame: axis Z, lower face z = 0, the opening at -Y. Scaled values (data/scaled.csv) and every unsized outline (data/appearance.csv)
are GAP rows and are never checked. The shaft and groove values d1, d2, m, n and the clearance d4 are not part features.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = .005


def _never(rows, name, src, why="appearance, approximate; never checked"):
    rows.rows.append((GAP, name, "not printed", "-", "", src, why))


def _near(a, b, tol=TOL):
    return a is not None and abs(a - b) <= tol


def _cylinders(faces):
    """Distinct cylinders along Z: (radius, x, y)."""
    found = {}
    for face in faces:
        c = face.get("cylinder")
        if c and abs(c["axis"][2]) > .999:
            key = tuple(round(v, 3) + 0.0 for v in (c["radius"], c["origin"][0], c["origin"][1]))
            found[key] = (c["radius"], c["origin"][0], c["origin"][1])
    return list(found.values())


def _flats(faces):
    return [(f["plane_normal"], f["centroid"]) for f in faces if f.get("surface_type") == "plane" and f.get("plane_normal")]


def _c_ring(rows, part, box, faces, src):
    d = part.dims
    lo, hi = box
    inner = d["d3"] / 2
    cylinders = _cylinders(faces)
    centered = [c for c in cylinders if math.hypot(c[1], c[2]) <= TOL]
    rows.true("d3 free inner diameter on the ring axis", any(_near(c[0], inner) for c in centered), src,
              "the free ring, not the groove d2")
    bore = min((c[0] for c in centered), default=None)
    rows.true("free inner diameter is under the groove diameter d2", bore is not None and 2 * bore < d["d2"], src, "the ring grips the groove")
    rows.num("t thickness (Z)", d["t"], hi[2] - lo[2] if hi else None, TOL, src)
    rows.num("b radial width opposite the opening (+Y)", d["b"], None if not hi else hi[1] - inner, TOL, src, "printed as approximate")
    rows.num("a ears below the inner circle (-Y)", d["a"], None if not lo else -lo[1] - inner, TOL, src, "printed as approximate")
    ears = [c for c in cylinders if _near(c[0], d["d0"] / 2) and c[2] < -inner]
    rows.eq("d0 ear hole ends", 2, len(ears), src, "d0 is printed as a minimum and modeled at it")
    xs = sorted(c[1] for c in ears)
    rows.true("ears at the opening (-Y), one left and one right", len(ears) == 2 and xs[0] < 0 < xs[1] and _near(xs[0], -xs[1])
              and _near(ears[0][2], ears[1][2]), src)
    # the jaw faces look at each other across the opening, between the inner circle and the ear ends
    jaws = [(n[0], c[0]) for n, c in _flats(faces) if abs(n[0]) > .999 and -inner - d["a"] < c[1] < -inner + TOL]
    rows.true("ring open at -Y: a jaw face left and one right of the opening, facing each other",
              any(n > 0 and x < 0 for n, x in jaws) and any(n < 0 and x > 0 for n, x in jaws), src)
    # flat faces of a slot: facing +Y or -Y between the inner circle and the ear ends
    slot = sorted({round(c[1], 3) + 0.0 for n, c in _flats(faces)
                   if abs(n[1]) > .999 and -inner - d["a"] + TOL < c[1] < -inner - TOL})
    if part.design == "stwn-c-ring-slot":
        rows.num("d0 height of the slot across both ears", d["d0"], slot[-1] - slot[0] if len(slot) == 2 else None, TOL, src,
                 "No. 8 or less")
    else:
        rows.eq("two round holes, no slot", 0, len(slot), src, "No. 10 and up")
    if part.design == "stwn-c-ring-slot":
        _never(rows, "width across both ears, length of the slot", src, "scaled from the drawing (data/scaled.csv); never checked")
        _never(rows, "opening between the jaws", src, "drawn as one line; a chosen 0.1 mm slit stands for it; never checked")
    else:
        _never(rows, "opening between the jaws, spacing of the ear holes, width across both ears", src,
               "scaled from the drawing (data/scaled.csv); never checked")
    _never(rows, "height of the ear holes or slot, taper of the band, ear corners", src)


def _jaw_corner(normal, centroid, radius):
    """Where the line of a jaw face meets the inner circle d, on the side of the face."""
    size = math.hypot(normal[0], normal[1])
    nx, ny = normal[0] / size, normal[1] / size
    off = nx * centroid[0] + ny * centroid[1]
    if abs(off) >= radius:
        return None
    half = math.sqrt(radius * radius - off * off)
    points = [(off * nx - s * half * ny, off * ny + s * half * nx) for s in (1, -1)]
    return min(points, key=lambda p: math.hypot(p[0] - centroid[0], p[1] - centroid[1]))


def _e_ring(rows, part, box, faces, src):
    d = part.dims
    lo, hi = box
    outer, inner = d["D"] / 2, d["d"] / 2
    centered = [c[0] for c in _cylinders(faces) if math.hypot(c[1], c[2]) <= TOL]
    rows.num("D outer diameter (X)", d["D"], hi[0] - lo[0] if hi else None, TOL, src)
    rows.num("D/2 outer radius opposite the opening (+Y)", outer, hi[1] if hi else None, TOL, src)
    rows.true("D outer cylinder on the ring axis", any(_near(r, outer) for r in centered), src)
    rows.num("d inner diameter of the contact lands", d["d"], 2 * min(centered) if centered else None, TOL, src)
    rows.num("t thickness (Z)", d["t"], hi[2] - lo[2] if hi else None, TOL, src)
    jaws = [(n, c) for n, c in _flats(faces) if abs(n[0]) > .1 and abs(n[1]) > .1 and abs(n[2]) < .001 and c[1] < 0]
    corners = [p for p in (_jaw_corner(n, c, inner) for n, c in jaws) if p]
    width = None
    if len(corners) == 2:
        left, right = sorted(corners)
        if left[0] < 0 < right[0] and left[1] < 0 and _near(left[1], right[1]) and _near(left[0], -right[0]):
            width = right[0] - left[0]
    rows.num("H opening between the jaw corners (-Y)", d["H"], width, TOL, src)
    rows.true("opening at -Y (the ring does not reach -D/2)", bool(lo) and lo[1] > -outer + TOL, src)
    _never(rows, "diameter of the relief pockets", src, "scaled from the drawing (data/scaled.csv); never checked")
    _never(rows, "land angles and jaw face angle", src)


def evaluate(part, measurement, faces):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    bbox = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    box = bbox.get("min"), bbox.get("max")
    (_e_ring if part.design == "stwn-e-ring" else _c_ring)(rows, part, box, faces, src)
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}}]
    result = run_measure(design, commands, out, "external-ring")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
