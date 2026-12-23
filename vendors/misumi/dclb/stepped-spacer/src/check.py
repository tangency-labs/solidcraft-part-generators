"""Spec check of an inserted spacer against MISUMI 2019 US p.2322 (DWSS) and p.2323 (DCL, MCL), read from data/ on its own.

The spacer lies along X from x = 0. A stepped spacer has its flange (H) at x = 0 to T and its spigot (D) from T to T + L, as drawn.
Every diameter is checked with the stations of its circular edges, so a part with the flange at the other end, or with swapped
lengths, fails. Chamfers, surface roughness and fit classes are not geometry here: declared gaps, never checked.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING

TOL = 1e-6


def rings(edges):
    """(radius, x) of every circular edge around the X axis, from its start, middle and end points."""
    out = set()
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < TOL:
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.add((round(radii[0], 5), round(stations[0], 5)))
    return out


def stations(circles, radius):
    return sorted({x for r, x in circles if radius and abs(r - radius) < 1e-4})


def span(rows, name, circles, radius, start, end, src):
    """The two end faces of one diameter: where it begins and how long it is."""
    xs = stations(circles, radius)
    both = len(xs) == 2
    rows.num(f"{name}: begins at x", start, xs[0] if both else None, .005, src)
    rows.num(f"{name}: length", end - start, xs[1] - xs[0] if both else None, .005, src)


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed spacer body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    total = part.total
    rows.num("first end face at x = 0", 0, lo[0] if lo else None, .005, src)
    rows.num("overall length" + (" T + L" if part.family == "stepped" else " L"), total, hi[0] - lo[0] if lo else None, .005, src)
    radii = sorted({round(c["radius"], 6) for c in hole_cylinders(faces)
                    if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < TOL})
    circles = rings(edges)
    bored = part.v > 0
    expected = 1 + bored + (part.family == "stepped") + part.relief
    rows.eq("coaxial cylinder diameters", expected, len(radii), src)
    ok = len(radii) == expected
    largest = radii[-1] if ok else None
    bore = radii[0] if ok and bored else None
    used = 0
    if part.family == "stepped":
        spigot = radii[-2] if ok else None
        rows.num("H flange diameter", part.h, 2 * largest if largest else None, .005, src, "nominal; printed H 0/-0.2")
        span(rows, "flange (H), T from the first end", circles, largest, 0, part.t, src)
        rows.num("D spigot diameter", part.d, 2 * spigot if spigot else None, .005, src, "nominal; printed h7")
        span(rows, "spigot (D), L after the flange", circles, spigot, part.t, total, src)
        rows.num("V bore diameter", part.v, 2 * bore if bore else None, .005, src, "nominal; printed H7")
        used = 4
    else:
        rows.num("D outer diameter", part.d, 2 * largest if largest else None, .005, src, "nominal; printed 0/-0.2")
        span(rows, "outside (D)", circles, largest, 0, total, src)
        used = 2
        if bored:
            low, high = DRAWING["grind_V_lower"], DRAWING["grind_V_upper"]
            rows.num("V bore diameter", part.v + (low + high) / 2, 2 * bore if bore else None, (high - low) / 2, src,
                     f"printed limits V +{low:g} to +{high:g}; drawn at their middle")
        else:
            rows.true("V 0: no bore", len(radii) == 1, src)
    if part.relief:
        land = DRAWING["relief_land"] * part.v
        relief = radii[1] if ok else None
        low, high = DRAWING["relief_lower"], DRAWING["relief_upper"]
        rows.num("central relief diameter", part.v + (low + high) / 2, 2 * relief if relief else None, (high - low) / 2, src,
                 f"printed limits V +{low:g} to +{high:g}; drawn at their middle")
        xs = stations(circles, relief)
        both = len(xs) == 2
        rows.num("H7 effective length, first end (V x 2)", land, xs[0] if both else None, .005, src)
        rows.num("H7 effective length, far end (V x 2)", land, total - xs[1] if both else None, .005, src)
        ends = stations(circles, bore)
        want = [0, land, total - land, total]
        rows.true("bore H7 lengths reach both end faces", len(ends) == 4 and all(abs(a - b) < .005 for a, b in zip(ends, want)), src)
        used += 2 + 4
    elif bored:
        span(rows, "bore (V), through", circles, bore, 0, total, src)
        used += 2
    rows.eq("circular edges, so no chamfer or extra step", used, len(circles), src)
    chamfer = "C0.5 or less" if part.family == "stepped" else "C0.1-0.2 for D 16 or less, C0.5 or less for D 20 or more"
    for name, printed, why in (("edge chamfers", chamfer, "not modeled; never checked"),
                               ("surface roughness", "printed", "not geometry; never checked"),
                               ("tolerances and fit classes", part.tolerances, "not geometry; never checked")):
        rows.rows.append((GAP, name, printed, "-", "", src, why))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "stepped-spacer")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
