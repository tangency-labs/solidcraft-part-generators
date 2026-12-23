"""Spec check of an inserted smooth idler against MISUMI 2019 US p.1428, read from data/ on its own (never the design's tables).

The idler lies along X, its left end face as drawn on the page at x = 0 and its right end face at x = W. Every letter is measured at the feature
its extension lines end at on the page: D at the belt surface, F at the flange rim, A between the flanges where they meet the belt surface,
W at the end faces of the roller, S from an end face to the bearing beside it, B across a bearing, d at the bearing bore.
One side of the center bearing differs: the left opening is smaller than the bearing (the shoulder it sits against), the right one is as wide as
the bearing. That is checked with its side, so a mirrored part fails.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

TOL = .005


def body_names(part):
    return ("Idler", "Bearing 1", "Bearing 2") if part.double else ("Idler", "Bearing 1")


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


def _span(box, axis):
    return box["max"][axis] - box["min"][axis] if box else None


def _minus(a, b):
    return a - b if a is not None and b is not None else None


def _roller(rows, part, box, radii, circles, src):
    left, right = (box["min"][0], box["max"][0]) if box else (None, None)
    rows.num("left end face at x = 0", 0, left, TOL, src)
    rows.num("W length of the roller", part.W, _minus(right, left), TOL, src, "end face to end face; the flange rims stay inside")
    widest, what = (part.F, "F flange diameter") if part.flanged else (part.D, "D roller diameter, no flange")
    rows.num(f"{what} (Y)", widest, _span(box, 1), TOL, src)
    rows.num(f"{what} (Z)", widest, _span(box, 2), TOL, src)
    # The widest cylinder is the flange rim, the next one the belt surface; without flanges the widest one is the belt surface.
    below = [r for r in radii if box and (not part.flanged or r < box["max"][1] - TOL)]
    rows.num("D belt surface", part.D, 2 * max(below) if below else None, TOL, src,
             "the widest cylinder inside the flange rims" if part.flanged else "the widest cylinder")
    belt = stations(circles, part.D / 2)
    first = max((x for x in belt if x < part.W / 2), default=None)
    last = min((x for x in belt if x > part.W / 2), default=None)
    if part.flanged:
        rows.num("A clear width between the flanges at the belt surface", part.A, _minus(last, first), TOL, src)
        rows.num("A left flange: its inner side from the left end face", (part.W - part.A) / 2, _minus(first, left), TOL, src, "the section is centered in W")
        rims = stations(circles, part.F / 2)
        lean = lambda found, inner: len(found) == 2 and inner is not None and all(left - TOL <= x <= right + TOL for x in found) \
            and (max(found) <= inner + TOL if inner < part.W / 2 else min(found) >= inner - TOL)
        rows.true("F left flange rim: between A and the left end face", lean([x for x in rims if x < part.W / 2], first), src)
        rows.true("F right flange rim: between A and the right end face", lean([x for x in rims if x > part.W / 2], last), src)
    else:
        rows.num("W belt surface from end face to end face", part.W, _minus(last, first), TOL, src)


def _seats(rows, part, box, circles, src, bearing_src):
    """Where the bore of the roller has the bearing's outer diameter, and which end face it opens to."""
    left, right = (box["min"][0], box["max"][0]) if box else (None, None)
    want = [0, part.B, part.W - part.B, part.W] if part.double else [part.S, part.W]
    names = ["left end face", "inner end of the left seat", "inner end of the right seat", "right end face"] if part.double \
        else ["shoulder on the left, S from the left end face", "right end face"]
    got = [x - left for x in stations(circles, part.bearing_od / 2)] if box else []
    rows.eq("bearing seat: ends of the bore of the bearing's outer diameter", len(want), len(got), bearing_src)
    for i, (name, x) in enumerate(zip(names, want)):
        rows.num(f"bearing seat: {name}", x, got[i] if len(got) == len(want) else None, TOL, src)
    opening = lambda x: min((r for r, at in circles if x is not None and abs(at - x) <= TOL), default=None)
    for side, x in (("left", left), ("right", right)):
        r = opening(x)
        if part.double or side == "right":
            rows.num(f"{side} opening: as wide as the bearing", part.bearing_od, 2 * r if r else None, TOL, bearing_src)
        else:
            rows.true("left opening: smaller than the bearing, wider than its bore", bool(r) and part.d + TOL < 2 * r < part.bearing_od - TOL, src,
                      "the page draws the shoulder on the left and prints no size for the opening")


def _bearing(rows, part, name, box, radii, src, bearing_src):
    rows.num(f"{name}: B width", part.B, _span(box, 0), TOL, src)
    rows.num(f"{name}: d bore", part.d, 2 * radii[0] if radii else None, TOL, src)
    rows.num(f"{name}: outer diameter", part.bearing_od, _span(box, 1), TOL, bearing_src, f"bearing {part.bearing}")


def evaluate(part, measurement, faces, edges):
    """`faces` and `edges`: body name -> list of the model.faces and model.edges reply."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bearing_src = f"{part.bearing_source} 2019 US p.{part.bearing_page}"
    names = body_names(part)
    found = measurement.get("bodies", [])
    rows.eq("closed bodies", ", ".join(sorted(names)), ", ".join(sorted(str(b.get("name")) for b in found if b.get("closed"))), src)
    boxes = {b.get("name"): b.get("bbox") for b in found}
    roller = boxes.get("Idler")
    circles = rings(edges["Idler"])
    _roller(rows, part, roller, on_axis(faces["Idler"]), circles, src)
    _seats(rows, part, roller, circles, src, bearing_src)
    for name in names[1:]:
        _bearing(rows, part, name, boxes.get(name), on_axis(faces[name]), src, bearing_src)
    first, last = boxes.get("Bearing 1"), boxes.get(names[-1])
    before = first["min"][0] - roller["min"][0] if first and roller else None
    after = roller["max"][0] - last["max"][0] if last and roller else None
    if part.double:
        rows.num("left bearing: flush with the left end face", 0, before, TOL, src)
        rows.num("right bearing: flush with the right end face", 0, after, TOL, src)
    else:
        rows.num("S left: left end face to the bearing", part.S, before, TOL, src)
        rows.num("S right: bearing to the right end face", part.S, after, TOL, src)
        rows.rows.append((GAP, "retaining ring right of the bearing and its groove", part.ring, "-", "", src, "not modeled: the page prints no size"))
    if part.flanged:
        rows.rows.append((GAP, "flange thickness and lean, the shoulder that carries it", "not printed", "-", "", src, "appearance, approximate; never checked"))
    rows.rows.append((GAP, "size of the opening beside the bearing", "not printed", "-", "", src, "appearance, approximate; never checked"))
    rows.rows.append((GAP, "balls, cage, shields and edge radii of the bearing", "not printed", "-", "", src, "appearance, approximate; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    names = body_names(part)
    commands = [{"command": "inspect.measure", "params": {}}]
    commands += [{"command": f"model.{what}", "params": {"body": n}} for what in ("faces", "edges") for n in names]
    result = run_measure(design, commands, out, "smooth-idler")
    faces = {n: _reply(r, "faces") for n, r in zip(names, result[1:])}
    edges = {n: _reply(r, "edges") for n, r in zip(names, result[1 + len(names):])}
    return evaluate(part, result[0], faces, edges)
