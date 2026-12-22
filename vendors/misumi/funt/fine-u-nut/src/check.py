"""Spec check of an inserted fine U nut against MISUMI 2019 US p.1061, read from data/ on its own (never the design's tables).

The nut lies along X: the seat face at x = 0, the clamp with the friction ring at x = H. Each printed letter is measured on the feature its
extension lines end at: D on the outside cylinder, D1 on the edge of the seat face, d and T on the bottoms of the four slots, S between the
slot walls, H end to end, h at the step where the clamp starts, 30 degrees on the seat side chamfer. The printed deviations are one-sided or
wide, and the nut is drawn at the nominal values, so the rows compare with the nominal value and only quote the printed limits.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

from .catalogue import DRAWING

TOL = 1e-6
FIT = .002         # mm: the model is drawn at the nominal values


def lines(edges):
    """[(start, middle, end)] of the edges SolidCraft describes with three points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            out.append(points)
    return out


def rings(edges):
    """(radius, x) of every circular edge around the X axis; an arc between two slots counts like a full circle."""
    out = []
    for points in lines(edges):
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(math.dist(p, q) for p in points for q in points) < TOL:
            continue                                      # a collapsed edge, not a circle
        chord = math.dist(points[0], points[2])
        middle = [(a + b) / 2 for a, b in zip(points[0], points[2])]
        if chord > TOL and math.dist(points[1], middle) < TOL:
            continue                                      # a straight edge
        if max(radii) - min(radii) < 1e-5 and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def slots(edges):
    """{direction: (distance of the bottom from the axis, width, first x, last x)} from the long edges in the corners of each slot bottom.

    Edges parallel to X on the sides +Y, -Y, +Z and -Z; of each side the pair nearest the axis bounds the slot bottom. An edge in the
    middle of a side is a seam of a round face and is left out.
    """
    corners = {}
    for a, _, b in lines(edges):
        if abs(a[0] - b[0]) < TOL or math.hypot(a[1] - b[1], a[2] - b[2]) > TOL:
            continue
        y, z = a[1], a[2]
        if min(abs(y), abs(z)) < TOL:
            continue
        name, out, across = ("Y", y, z) if abs(y) > abs(z) else ("Z", z, y)
        corners.setdefault(("+" if out > 0 else "-") + name, []).append((abs(out), across, min(a[0], b[0]), max(a[0], b[0])))
    found = {}
    for side, items in corners.items():
        low = min(i[0] for i in items)
        bottom = [i for i in items if i[0] - low < 1e-5]
        across = uniq([i[1] for i in bottom], tol=1e-5)
        if len(across) == 2 and abs(across[0] + across[1]) < 1e-4:
            found[side] = (low, across[1] - across[0], min(i[2] for i in bottom), max(i[3] for i in bottom))
    return found


def _minus(a, b):
    return None if a is None or b is None else a - b


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed nut", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = (box.get(k) or [None] * 3 for k in ("min", "max"))
    rows.num("seat face at x = 0", 0, lo[0], FIT, "recipe convention")
    rows.num("H overall height", part.height, _minus(hi[0], lo[0]), FIT, src, f"seat face to the end of the clamp; printed +-{part.height_tol:g}")

    radii = sorted({round(c["radius"], 6) for c in hole_cylinders(faces)
                    if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < TOL})
    outside, hole = (radii[-1], radii[0]) if len(radii) > 1 else (None, None)
    rows.num("D outer diameter", part.outer, 2 * outside if outside else None, FIT, src, f"printed 0/{DRAWING['D_lower']:g}")
    rows.num(f"M nominal thread hole ({part.thread})", part.m, 2 * hole if hole else None, FIT, src, "plain hole at the printed thread size")

    circles = rings(edges)
    seat = [r for r, x in circles if abs(x) < 1e-5]
    face = max(seat) if seat else None
    rows.num("D1 seat face diameter", part.face, 2 * face if face else None, FIT, src, f"printed 0/{DRAWING['D1_lower']:g}")
    rows.true("the thread hole opens in the seat face", hole and any(abs(r - hole) < 1e-5 for r in seat), src)
    crown = [x for r, x in circles if outside and abs(r - outside) < 1e-5]
    axial, radial = min(crown) if crown else None, _minus(outside, face)
    angle = math.degrees(math.atan2(axial, radial)) if axial is not None and radial and radial > TOL else None
    rows.num("30 degree chamfer, seat side", DRAWING["chamfer_angle"], angle, .05, src, "degrees from the plane of the seat face, D1 to D")

    # The step: the first ring beyond the outside cylinder. From there on the nut is the clamp.
    beyond = [x for r, x in circles if crown and hole and x > max(crown) + 1e-5 and r > hole + 1e-5 and hi[0] is not None and x < hi[0] - 1e-5]
    step = min(beyond) if beyond else None
    rows.num("h height of the main body", part.body, step, FIT, src, "seat face to the step where the clamp starts")
    through = [x for r, x in circles if hole and abs(r - hole) < 1e-5]
    rows.true("the thread hole runs through the main body", step is not None and through and max(through) >= step - 1e-5, src)

    cut = slots(edges)
    rows.eq("slots at 90 degrees", int(DRAWING["slots"]), len(cut), src)
    for side in ("+Y", "-Y", "+Z", "-Z"):
        low, width, first, last = cut.get(side, (None,) * 4)
        rows.num(f"T slot depth, {side}", part.slot_t, _minus(outside, low), FIT, src, "from the crown of D to the slot bottom")
        rows.num(f"S slot width, {side}", part.slot_w, width, FIT, src, f"printed +-{DRAWING['S_tol']:g}")
        # In a slot that runs through, the bottom ends on both chamfers of the main body, closer to the end faces than the crown.
        rows.true(f"the slot runs through the main body, {side}",
                  first is not None and crown and first < min(crown) + 1e-5 and last > max(crown) - 1e-5, src)
    for a, b in (("+Y", "-Y"), ("+Z", "-Z")):
        across = cut[a][0] + cut[b][0] if a in cut and b in cut else None
        rows.num(f"d across the slot bottoms, {a[1]}", part.slot_d, across, FIT, src, f"printed 0/{DRAWING['d_lower']:g}")

    # Appearance only: shown, never counted as a pass.
    clamp = max((r for r, x in circles if hi[0] is not None and abs(x - hi[0]) < 1e-5), default=None)
    opening = min((r for r, x in circles if hi[0] is not None and abs(x - hi[0]) < 1e-5), default=None)
    rows.gap("clamp outer diameter", part.face, 2 * clamp if clamp else None, src, "drawn equal to D1 without a size (appearance, approximate)")
    rows.gap("clamp opening", part.m + (part.face - part.m) / DRAWING["opening_parts"], 2 * opening if opening else None, src,
             "drawn without a size (appearance, approximate)")
    rows.gap("friction ring thickness", (part.height - part.body) / DRAWING["ring_parts"], _minus(max(through) if through else None, step), src,
             "drawn without a size (appearance, approximate)")
    rows.rows.append((GAP, "perpendicularity of the seat face", "0.05 max", "-", "", src, "a manufacturing tolerance; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "fine-u-nut")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))
