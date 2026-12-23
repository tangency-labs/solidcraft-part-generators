"""Spec check of an inserted toothed idler against MISUMI 2019 US pp.1424-1425, read from data/ on its own (never the design's tables).

The idler lies along X, the end face away from the retaining ring at x = 0 and the other at x = W. Each letter is measured at the feature its
extension lines end at on the page: O.D. on the tooth zone, F at the flange rim, E on the shoulder that carries a flange, A between the inner
faces of the flanges, W at the end faces of the shoulder, D at the bearing seats, d and B on a bearing, S from an end face to the bearing
beside it, Dh on the bore between two bearings. A center bearing has one handed feature: the opening on the x = 0 side is smaller than the
bearing (its shoulder), the one on the x = W side is as wide as the bearing (the ring side). A mirrored part fails.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

TOL = .005


def body_names(part):
    return ("Idler",) + tuple(f"Bearing {i + 1}" for i in range(part.n))


def rings(edges):
    """(radius, x) of every circular edge around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < 1e-6:
            continue                                      # a collapsed edge, not a circle
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < 1e-6 and max(stations) - min(stations) < 1e-6:
            out.append((radii[0], stations[0]))
    return out


def on_axis(faces):
    """Radii of the cylinders whose axis is the X axis."""
    return uniq([c["radius"] for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < TOL])


def stations(circles, radius):
    return uniq([x for r, x in circles if abs(r - radius) <= TOL])


def _minus(a, b):
    return a - b if a is not None and b is not None else None


def _span(box, axis):
    return box["max"][axis] - box["min"][axis] if box else None


def _idler(rows, part, box, radii, circles, src):
    left, right = (box["min"][0], box["max"][0]) if box else (None, None)
    rows.num("W from end face to end face", part.W, _minus(right, left), TOL, src)
    rows.num("F flange diameter (Y)", part.F, _span(box, 1), TOL, src)
    rows.num("F flange diameter (Z)", part.F, _span(box, 2), TOL, src)

    def diameter(name, value):
        got = next((2 * r for r in radii if abs(2 * r - value) <= 2 * TOL), None)
        rows.num(name, value, got, TOL, src)

    def places(name, radius, wanted):
        got = [x - left for x in stations(circles, radius)] if box else []
        rows.eq(f"{name}: number of edges along the axis", len(wanted), len(got), src)
        for i, (where, x) in enumerate(wanted):
            rows.num(f"{name}: {where}", x, got[i] if len(got) == len(wanted) else None, TOL, src)

    edge = (part.W - part.A) / 2
    diameter("O.D. of the tooth zone", part.od)
    diameter("E shoulder diameter", part.E)
    diameter("D bearing seat diameter", part.D)
    places("O.D.", part.od / 2, [("A left end, from the left end face", edge), ("A right end, from the left end face", part.W - edge)])
    # the flange thickness is appearance: of the four edges at F only the two inner faces are checked
    rims = [x - left for x in stations(circles, part.F / 2)] if box else []
    rows.eq("F: two flanges, two edges each", 4, len(rims), src)
    rows.num("A: inner face of the left flange", edge, rims[1] if len(rims) == 4 else None, TOL, src)
    rows.num("A: inner face of the right flange", part.W - edge, rims[2] if len(rims) == 4 else None, TOL, src)
    shoulders = [x - left for x in stations(circles, part.E / 2)] if box else []
    rows.num("E left: the shoulder begins at the left end face", 0, min(shoulders, default=None), TOL, src)
    rows.num("E right: the shoulder ends at the right end face", part.W, max(shoulders, default=None), TOL, src)
    if part.double:
        places("D", part.D / 2, [("left seat at the left end face", 0), ("B deep left seat", part.B),
                                 ("B deep right seat", part.W - part.B), ("right seat at the right end face", part.W)])
        diameter("Dh bore between the bearings", part.Dh)
        places("Dh", part.Dh / 2, [("starts at the left bearing", part.B), ("ends at the right bearing", part.W - part.B)])
    else:
        places("D", part.D / 2, [("shoulder on the left, S from the left end face", part.S), ("open to the right end face", part.W)])
        opening = min((r for r, at in circles if box and abs(at - left) <= TOL), default=None)
        rows.true("left opening: smaller than the bearing, wider than its bore", bool(opening) and part.d + TOL < 2 * opening < part.D - TOL, src,
                  "the page draws the shoulder on the side away from the retaining ring and prints no size for the opening")
        widest = min((r for r, at in circles if box and abs(at - right) <= TOL), default=None)
        rows.num("right opening: as wide as the bearing", part.D, 2 * widest if widest else None, TOL, src)


def evaluate(part, measurement, faces, edges):
    """`faces` and `edges`: body name -> list of the model.faces and model.edges reply."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    names = body_names(part)
    found = measurement.get("bodies", [])
    rows.eq("closed bodies", ", ".join(sorted(names)), ", ".join(sorted(str(b.get("name")) for b in found if b.get("closed"))), src)
    boxes = {b.get("name"): b.get("bbox") for b in found}
    idler = boxes.get("Idler")
    _idler(rows, part, idler, on_axis(faces["Idler"]), rings(edges["Idler"]), src)
    first_at = [0, part.W - part.B] if part.double else [part.S + i * part.B for i in range(part.n)]
    for name, at in zip(names[1:], first_at):
        box, radii = boxes.get(name), on_axis(faces[name])
        rows.num(f"{name}: B width", part.B, _span(box, 0), TOL, src)
        rows.num(f"{name}: d bore", part.d, 2 * radii[0] if radii else None, TOL, src)
        rows.num(f"{name}: D outer diameter", part.D, _span(box, 1), TOL, src, f"bearing {part.bearing}")
        rows.num(f"{name}: first face from the left end face", at, box["min"][0] - idler["min"][0] if box and idler else None, TOL, src)
    if not part.double:
        rows.rows.append((GAP, "retaining ring right of the bearing and its groove", "not printed", "-", "", src, "not modeled: the page prints no size"))
        rows.rows.append((GAP, "size of the opening beside the bearing", "not printed", "-", "", src, "appearance, approximate; never checked"))
    rows.rows.append((GAP, "tooth grooves", "not printed", "-", "", src, "not modeled: plain cylinder at O.D."))
    rows.rows.append((GAP, "flange thickness and lean", "not printed", "-", "", src, "appearance, approximate; never checked"))
    rows.rows.append((GAP, "balls, cage, shields and edge radii of the bearing", "not printed", "-", "", src, "appearance, approximate; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    names = body_names(part)
    commands = [{"command": "inspect.measure", "params": {}}]
    commands += [{"command": f"model.{what}", "params": {"body": n}} for what in ("faces", "edges") for n in names]
    result = run_measure(design, commands, out, "toothed-idler")
    faces = {n: _reply(r, "faces") for n, r in zip(names, result[1:])}
    edges = {n: _reply(r, "edges") for n, r in zip(names, result[1 + len(names):])}
    return evaluate(part, result[0], faces, edges)
