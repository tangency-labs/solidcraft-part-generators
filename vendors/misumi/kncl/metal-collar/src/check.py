"""Spec check of an inserted metal collar against MISUMI 2019 US pp.2324-2325, read from data/ on its own (never the design's tables).

The collar lies along X from x = 0 to x = L. Checked: one closed body; the end faces, the bore cylinder and the outside cylinder against
their printed limits; the chamfer of both outer edges against its printed range, each leg on its own, from the circular edges of the
inserted body; the bore edge on both end faces, as drawn. With VKC the bore is H7, whose limits the page does not print: V is measured.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

TOL = 1e-6
BODY = "Collar"            # the recipe's name, whatever spelling of the code was typed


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


def limits(rows, name, bounds, got, src, note=""):
    low, high = bounds
    text = f"printed limits {low:.6g} to {high:.6g} mm"
    rows.num(name, (low + high) / 2, got, (high - low) / 2 + TOL, src, text + ("; " + note if note else ""))


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed collar body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    size = [hi[i] - lo[i] for i in range(3)] if lo and hi else [None] * 3
    limits(rows, "L length", part.length_limits, size[0], src, "end face to end face")
    for axis, name in ((1, "Y"), (2, "Z")):
        rows.num(f"D across {name}, drawn at its nominal value", part.d, size[axis], .005, src)
    radii = sorted({round(c["radius"], 6) for c in hole_cylinders(faces)
                    if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < TOL})
    rows.eq("coaxial cylinders (bore and outside)", 2, len(radii), src)
    bore, outside = radii if len(radii) == 2 else (None, None)
    across = 2 * bore if bore else None
    if part.v_limits:
        limits(rows, "V bore", part.v_limits, across, src)
    else:
        rows.num("V bore with VKC, drawn at V", part.v, across, .001, src, "H7: V is the lower limit; the upper one is not printed on the page")
        rows.rows.append((GAP, "upper limit of the H7 bore", "H7", "-", "", src, "the page prints no number; never checked"))
    limits(rows, "D outer diameter", part.d_limits, 2 * outside if outside else None, src)

    circles = rings(edges)
    low, high = part.chamfer
    note = f"printed C{low:g} to C{high:g}" if low else f"printed C{high:g} or less"
    for name, end, sign in (("start", lo, 1), ("far", hi, -1)):
        x = end[0] if end else None
        on_face = [r for r, s in circles if x is not None and abs(s - x) < TOL]
        rim = uniq([r for r in on_face if bore and abs(r - bore) > TOL], tol=TOL)
        radial = outside - rim[0] if outside and len(rim) == 1 else None
        # The ring where the chamfer meets the outside cylinder is the one nearest to this end face.
        walls = [sign * (s - x) for r, s in circles if x is not None and outside and abs(r - outside) < TOL]
        axial = min(walls) if walls else None
        for leg, got in (("radial", radial), ("axial", axial)):
            rows.num(f"C chamfer of the outer edge, {name} end, {leg} leg", (low + high) / 2,
                     got if got is not None and got > TOL else None, (high - low) / 2 + TOL, src, note)
        rows.true(f"bore edge on the {name} end face", bore and any(abs(r - bore) < TOL for r in on_face), src,
                  "as drawn: the bore runs to the end face without a chamfer")
    rows.rows.append((GAP, "surface roughness, hardness, material", "printed", "-", "", src, "not geometry; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.edges", "params": {"body": BODY}}], out, "metal-collar")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
