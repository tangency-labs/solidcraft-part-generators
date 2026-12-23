"""Spec check of an inserted outer ring spacer against MISUMI 2019 US p.1064 and p.1065, read from data/ on its own (never the design's tables).

The spacer lies along X from x = 0 to x = L. Checked: one closed body; L, the outer diameter and the bore inside their printed limits;
a chamfer on both ends of the bore, its radial and axial legs separately, from the circular edges of the inserted body; no chamfer on the
outer edges, as drawn. (Dh) is a reference dimension and the surface roughness is not geometry: declared gaps.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

TOL = 1e-6


def rings(edges):
    """(radius, x) of every circular edge around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < TOL:
            continue                                      # a collapsed edge, not a circle
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def _single(values):
    values = uniq(values, tol=TOL)
    return values[0] if len(values) == 1 else None


def limits(rows, name, bounds, got, src, note=""):
    low, high = bounds
    text = f"printed limits {low:.6g} to {high:.6g} mm"
    rows.num(name, (low + high) / 2, got, (high - low) / 2, src, text + ("; " + note if note else ""))


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    drawn = f"{part.source} 2019 US p.{part.drawing_page}"
    src = f"{drawn} and p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed spacer body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, drawn)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    size = [hi[i] - lo[i] for i in range(3)] if lo and hi else [None] * 3
    limits(rows, "L length", part.length_limits, size[0], src, "end face to end face")
    limits(rows, "D outer diameter (Y)", part.outer_limits, size[1], src)
    limits(rows, "D outer diameter (Z)", part.outer_limits, size[2], src)
    radii = sorted({round(c["radius"], 6) for c in hole_cylinders(faces)
                    if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < TOL})
    rows.eq("coaxial cylinders (bore and outside)", 2, len(radii), drawn)
    bore, outside = (radii[0], radii[1]) if len(radii) == 2 else (None, None)
    limits(rows, "d bore", part.d_limits, 2 * bore if bore else None, src)
    limits(rows, "D outer diameter (cylinder)", part.outer_limits, 2 * outside if outside else None, src)

    circles = rings(edges)
    note = "printed C0.2 or less for L less than 3 mm" if part.short else "printed C0.5"
    for name, end, sign in (("start", lo, 1), ("far", hi, -1)):
        x = end[0] if end else None
        on_face = [r for r, s in circles if x is not None and abs(s - x) < TOL]
        rim = _single([r for r in on_face if outside and abs(r - outside) > TOL])
        radial = rim - bore if bore and rim is not None else None
        # The ring where the chamfer meets the bore is the one nearest to this end face.
        walls = [sign * (s - x) for r, s in circles if x is not None and bore and abs(r - bore) < TOL]
        axial = min(walls) if walls else None
        for leg, got in (("radial", radial), ("axial", axial)):
            label = f"C bore chamfer, {name} end, {leg} leg"
            if part.short:
                rows.num(label, part.chamfer / 2, got if got is None or got > TOL else None, part.chamfer / 2, drawn, note)
            else:
                rows.num(label, part.chamfer, got, .005, drawn, note)
        rows.true(f"no chamfer on the outside, {name} end", outside and any(abs(r - outside) < TOL for r in on_face), drawn,
                  "as drawn: the outside cylinder reaches the end face")
    rows.gap("(Dh) bore diameter at the end face", part.rim_d, 2 * (bore + radial) if bore and radial is not None else None, src,
             "a reference dimension in parentheses; it is d plus two 0.5 mm chamfers and leaves out the tolerance of d")
    rows.rows.append((GAP, "surface roughness 6.3 on the ends", "printed", "-", "", drawn, "not geometry; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "bearing-spacer")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
