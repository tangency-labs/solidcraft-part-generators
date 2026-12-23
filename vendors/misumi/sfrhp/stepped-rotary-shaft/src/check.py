"""Spec check of an inserted one end stepped rotary shaft against MISUMI 2019 US pp.870-871, read from data/ on its own.

The shaft lies along X: the end face of the step P at the start, the shoulder at F, the plain end of D at F + L. Every length is measured
between flat faces, counted from the start, so a mirrored shaft or swapped F and L fail. Diameters come from the circular edges on the side
of the shoulder they belong to. The slit cam groove (UC) and the wrench flats (SC) are measured from the shoulder.
"""
import math

from runtime.check import GAP, Rows, run_measure, uniq

TOL = 1e-6
BAND = .005


def edge_points(edges):
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            yield points


def rings(edges):
    """(radius, x) of every circular edge or arc around the X axis, from its start, middle and end points."""
    out = []
    for points in edge_points(edges):
        if max(math.dist(p, q) for p in points for q in points) < TOL:
            continue                                      # a collapsed edge, not a circle
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def planes(faces, axis):
    """Centroids of the flat faces square to an axis (0 = X, 1 = Y, 2 = Z)."""
    return [f["centroid"] for f in faces if f.get("surface_type", "plane") == "plane" and f.get("plane_normal") and f.get("centroid")
            and abs(f["plane_normal"][axis]) > .999999]


def largest(values):
    return max(values, default=None)


def smallest(values):
    return min(values, default=None)


def less(a, b):
    return None if a is None or b is None else a - b


def twice(a):
    return None if a is None else 2 * a


def chamfer(rows, name, spec, legs, src, up_to=False):
    for leg, got in zip(("radial", "axial"), legs):
        if up_to:                                         # printed "C0.2 or less": anything above 0 and up to 0.2
            rows.num(f"{name}, {leg} leg", spec / 2, got if got is None or got > TOL else None, spec / 2, src, f"printed C{spec:g} or less")
        else:
            rows.num(f"{name}, {leg} leg", spec, got, BAND, src, f"printed C{spec:g}")


def evaluate(part, measurement, faces, edges):
    from .catalogue import DRAWING
    rows = Rows()
    src, alt_src = f"{part.source} 2019 US p.870", f"{part.source} 2019 US p.871"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed shaft body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    if not lo or not hi:
        rows.true("the body has a bounding box", False, src)
        return rows
    start, end = lo[0], hi[0]
    circles = rings(edges)
    stations = uniq([c[0] for c in planes(faces, 0)], tol=TOL)
    shoulder = smallest([x for x in stations if x > start + TOL])
    if shoulder is None or shoulder > end - TOL:
        rows.true("a shoulder between the two ends", False, src)
        return rows
    on = lambda x: [r for r, s in circles if abs(s - x) < TOL]
    thin = [(r, s) for r, s in circles if start + TOL < s < shoulder - TOL]
    thick = [(r, s) for r, s in circles if shoulder + TOL < s < end - TOL]
    p, d = largest([r for r, _ in thin]), largest([r for r, _ in thick])

    rows.num("F step length, start end face to the shoulder", part.step_l, shoulder - start, BAND, src)
    rows.num("L thick part, shoulder to the far end face", part.length, end - shoulder, BAND, src, "F is not in L")
    rows.num("(Y) overall length", part.step_l + part.length, end - start, BAND, src, "F + L")
    rows.num("P diameter, start side of the shoulder", part.step_d, twice(p), BAND, src, "nominal; the printed limits are not checked")
    rows.num("D diameter, far side of the shoulder", part.d, twice(d), BAND, src, "nominal; the printed limits are not checked")
    for axis, letter in ((1, "Y"), (2, "Z")):
        rows.num(f"D diameter ({letter})", part.d, hi[axis] - lo[axis], BAND, src)

    wall = lambda section, radius: [s for r, s in section if radius is not None and abs(r - radius) < TOL]
    chamfer(rows, "C chamfer on the step end", DRAWING["chamfer"],
            (less(p, largest(on(start))), less(smallest(wall(thin, p)), start)), src)
    chamfer(rows, "C chamfer at the shoulder", DRAWING["chamfer_step" if part.small_step else "chamfer"],
            (less(d, largest(on(shoulder))), less(smallest(wall(thick, d)), shoulder)), src, up_to=part.small_step)
    collar = part.length - sum(part.groove[:2]) if part.groove else None
    if collar is not None and collar < DRAWING["chamfer"] - TOL:
        rows.rows.append((GAP, "C chamfer on the far end", "0.5", "-", "", src, "the slit cam groove ends inside this chamfer"))
    else:
        chamfer(rows, "C chamfer on the far end", DRAWING["chamfer"],
                (less(d, largest(on(end))), less(end, largest(wall(thick, d)))), src)

    corner = [f["torus"] for f in faces if f.get("torus") and abs(f["torus"]["center"][0] - (shoulder - f["torus"]["minor"])) < BAND]
    rows.num("R corner radius between P and the shoulder", DRAWING["round_r"], corner[0]["minor"] if corner else None, BAND, src)
    rows.num("R corner, axial leg on P", DRAWING["round_r"], less(shoulder, largest(wall(thin, p))), BAND, src)
    rows.num("R corner, radial leg on the shoulder", DRAWING["round_r"], less(smallest(on(shoulder)), p), BAND, src)

    walls = [x for x in stations if shoulder + TOL < x < end - TOL]
    sides = [c for axis in (1, 2) for c in planes(faces, axis)]
    if part.groove:
        groove(rows, part, walls, thick + [(r, end) for r in on(end)], shoulder, end, alt_src)
    elif not part.flats:
        rows.eq("no groove or other wall on D", 0, len(walls), src)
    if part.flats:
        flats(rows, part, planes(faces, 1), planes(faces, 2), edges, shoulder, alt_src)
    else:
        rows.eq("no flats along the shaft", 0, len(sides), src)
    gaps(rows, part, src, alt_src)
    return rows


def groove(rows, part, walls, circles, shoulder, end, src):
    at, width, root = part.groove
    first = smallest(walls)
    second = walls[1] if len(walls) > 1 else end if walls else None         # the groove may run to the far end face
    rows.num("UC distance, shoulder to the near groove wall", at, less(first, shoulder), BAND, src)
    rows.num("l1 groove width", width, less(second, first), BAND, src, "from the near wall away from the shoulder")
    rows.num("d groove root diameter", root, twice(smallest([r for r, x in circles if first is not None and abs(x - first) < TOL])), BAND, src)


def flats(rows, part, across, other, edges, shoulder, src):
    """The two parallel flats of SC; their length is read from the edges that lie in the flat, so a chamfer they run into does not matter."""
    at, length, width = part.flats
    heights = uniq([c[1] for c in across], tol=TOL)
    rows.eq("two parallel wrench flats, none across them", [2, 0], [len(heights), len(other)], src)
    rows.num("W distance across the wrench flats", width, heights[-1] - heights[0] if len(heights) == 2 else None, BAND, src)
    for name, y in zip(("lower", "upper"), heights if len(heights) == 2 else (None, None)):
        xs = [q[0] for points in edge_points(edges) for q in points if y is not None and all(abs(v[1] - y) < TOL for v in points)
              and any(abs(v[2]) > TOL for v in points)]     # not the seam line of a step whose diameter is W
        rows.num(f"half of W, {name} flat to the axis", width / 2, abs(y) if y is not None else None, BAND, src)
        rows.num(f"SC distance, shoulder to the {name} flat", at, less(smallest(xs), shoulder), BAND, src)
        rows.num(f"l2 length of the {name} flat", length, less(largest(xs), smallest(xs)), BAND, src)


def gaps(rows, part, src, alt_src):
    def gap(name, spec, why, where=src):
        rows.rows.append((GAP, name, spec, "-", "", where, why))
    for letter, (name, upper, lower) in (("D", part.d_fit), ("P", part.p_fit)):
        gap(f"{letter} limits", f"{name} {upper:g}/{lower:g}", f"{letter} is drawn at its nominal size; never checked")
    if part.length_tolerance is None:
        gap("L tolerance", "none printed", "the page prints no tolerance above 800 mm")
    else:
        gap("L tolerance", f"+-{part.length_tolerance:g}", "L is drawn at its nominal value; never checked", alt_src if part.alteration == "LKC" else src)
    if part.alteration == "CKC":
        gap("concentricity 0.02", "printed", "a tolerance, not geometry; never checked", alt_src)
    gap("surface roughness, circularity, straightness", "printed", "not geometry; never checked")


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "stepped-rotary-shaft")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
