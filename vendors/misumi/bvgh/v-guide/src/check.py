"""Spec check of an inserted V-guide part against MISUMI 2019 US pp.724, 725 and 2378, read from data/ on its own (never the design's tables).

Every printed letter is measured between the faces or edges it ends at on the page. The frames, which name the sides:
wheel      axis X, the middle of the V at x = 0
bushing    axis X, end face of the head at x = 0; a corner of the hexagon and the eccentric bore toward +Z
track      along X from x = 0; single-sided: bottom at z = 0, 90 degree edge up, lip at the front (-Y); double-sided: edges at -Y and +Y
set        rail as the double-sided track, underside at z = 0; plate above it; fixed bushings at +Y, adjusting bushings at -Y
The parts of a set are turned into the frames of the single parts first, so the same measurements serve both.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

from .catalogue import BUSHING, DOUBLE, DRAWING, SINGLE, WHEEL

TOL = .005
SAME = 1e-5                 # two places that are one place of an exact body


# ---- measuring ----

def single(values):
    values = uniq(values, tol=SAME)
    return values[0] if len(values) == 1 else None


def less(a, b):
    return None if a is None or b is None else a - b


def twice(a):
    return None if a is None else 2 * a


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def planes(faces):
    return [(f["plane_normal"], f["centroid"]) for f in faces
            if f.get("surface_type", "plane") == "plane" and f.get("plane_normal") and f.get("centroid")]


def across(faces, axis):
    """Places along an axis of the flat faces that stand square to it."""
    return uniq([c[axis] for n, c in planes(faces) if abs(n[axis]) > .999999], tol=SAME)


def points_of(edge):
    points = [edge.get(k) for k in ("start", "mid", "end")]
    return points if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points) else []


def rings(edges, axis=0, center=(0, 0)):
    """(radius, place along the axis) of every circular edge around the line through `center` parallel to an axis."""
    others, out = [i for i in range(3) if i != axis], []
    for edge in edges:
        points = points_of(edge)
        if not points or max(math.dist(p, q) for p in points for q in points) < SAME:
            continue
        radii = [math.hypot(*(p[i] - c for i, c in zip(others, center))) for p in points]
        places = [p[axis] for p in points]
        if max(radii) - min(radii) < SAME and max(places) - min(places) < SAME and radii[0] > SAME:
            out.append((radii[0], places[0]))
    return out


def bores(faces, axis):
    """One cylinder per axis line and radius that runs along an axis."""
    return [c for c in hole_cylinders(faces) if abs(c["axis"][axis]) > .999999]


def moved(faces, edges, turn, origin):
    """The faces and edges in the frame whose axes are the rows of `turn` and whose zero is `origin`."""
    vector = lambda v: [dot(row, v) for row in turn]
    point = lambda p: vector([a - b for a, b in zip(p, origin)])
    new_faces = []
    for f in faces:
        g = dict(f)
        if f.get("centroid"):
            g["centroid"] = point(f["centroid"])
        if f.get("plane_normal"):
            g["plane_normal"] = vector(f["plane_normal"])
        if f.get("cylinder"):
            g["cylinder"] = dict(f["cylinder"], origin=point(f["cylinder"]["origin"]), axis=vector(f["cylinder"]["axis"]))
        new_faces.append(g)
    return new_faces, [{k: point(e[k]) for k in ("start", "mid", "end")} for e in edges if points_of(e)]


def limits(rows, name, nominal, lower, upper, got, src, note=""):
    rows.num(name, nominal + (lower + upper) / 2, got, (upper - lower) / 2 + 1e-6, src,
             f"printed limits {nominal + lower:.6g} to {nominal + upper:.6g} mm" + ("; " + note if note else ""))


# ---- wheel ----

def half_wheel(circles, sign):
    """The corners of one half of the wheel, x counted away from the middle of the V:
    (land radius, land outer x, land inner x, side face x, bevel corner radius, relief x, flank foot radius, relief wall end radius)."""
    half = [(r, sign * x) for r, x in circles if sign * x > SAME]
    if not half:
        return None
    tip, side = max(r for r, _ in half), max(x for _, x in half)
    land = uniq([x for r, x in half if abs(r - tip) < SAME], tol=SAME)
    corner = max(r for r, x in half if abs(x - side) < SAME)
    if len(land) != 2:
        return None
    inside = [(r, x) for r, x in half if x < land[0] - SAME]
    if not inside:
        return None
    foot, relief = max(inside)
    wall = [r for r, x in inside if abs(x - relief) < SAME]
    return tip, land[1], land[0], side, corner, relief, foot, min(wall)


def wheel_rows(rows, name, size, faces, edges, src, round_floor=True):
    circles = rings(edges)
    for label, sign in (("front half (-X)", -1), ("back half (+X)", 1)):
        half = half_wheel(circles, sign)
        tip, land_out, land_in, side, corner, relief, foot, wall = half or [None] * 8
        bevel = (tip - corner) / (side - land_out) if half and side - land_out > SAME else None
        flank = (tip - foot) / (land_in - relief) if half and land_in - relief > SAME else None
        at = f"{name}{label}, "
        rows.num(at + "A over the land", size["A"], twice(tip), TOL, src)
        rows.num(at + "B/2, middle of the V to the side face", size["B"] / 2, side, TOL, src)
        rows.num(at + "MDW Inside, where the inner flanks meet", size["mdw_inside"], foot - flank * relief if flank else None, TOL, src)
        rows.num(at + "MDW Outside, where the extended outer bevels meet", size["mdw_outside"], tip + bevel * land_out if bevel else None, TOL, src)
        rows.num(at + "inner flank, half of the 90 degrees", 45, math.degrees(math.atan(1 / flank)) if flank else None, .1, src)
        rows.num(at + "outer bevel, 45 degrees", 45, math.degrees(math.atan(1 / bevel)) if bevel else None, .1, src)
        rows.gap(at + "D at the corner of bevel and side face", size["D"], twice(corner), src, "the page dimensions D between E and F, not at this corner")
        if round_floor:
            rows.num(at + "D between E and F, where the relief walls end", size["D"], twice(wall), DRAWING["wheel_D_tolerance"], src, "printed +-0.051")
        rows.gap(at + "K land", size["K"], less(land_out, land_in), src,
                 "one K is printed for all sizes; A, MDW Inside and MDW Outside give MDW Inside + MDW Outside - A, and these fit sizes are kept")
        rows.gap(at + "(G)/2 relief groove", size["G"] / 2, relief, src, "a printed reference size, subject to change")
        ends = [r for r, x in circles if side is not None and abs(x - sign * side) < SAME]
        limits(rows, at + "d at the side face", size["d"], DRAWING["wheel_d_lower"], 0, twice(min(ends)) if len(ends) > 1 else None, src)
    inner = [c for c in bores(faces, 0) if math.hypot(c["origin"][1], c["origin"][2]) < SAME]
    limits(rows, name + "d bore wall", size["d"], DRAWING["wheel_d_lower"], 0, twice(min((c["radius"] for c in inner), default=None)), src)


# ---- bushing ----

def bushing_rows(rows, name, size, faces, edges, src):
    eccentric, offset = size["spec"] == "E", size["X"] or 0
    places = across(faces, 0)
    rows.eq(name + "flat faces square to the axis", 3, len(places), src, "two ends and the back of the head")
    start, back, end = places if len(places) == 3 else [None] * 3
    rows.num(name + "head end face at x = 0", 0, start, TOL, src)
    rows.num(name + "L end face to end face", size["L"], less(end, start), TOL, src)
    rows.num(name + "l1 head, from its end face to its back", size["l1"], less(back, start), TOL, src)
    around = rings(edges)
    at = lambda x: [r for r, place in around if x is not None and abs(place - x) < SAME]
    rows.num(name + "D shank at the back of the head", size["D"], twice(min(at(back), default=None)), TOL, src)
    rows.num(name + "D shank at its free end (+X)", size["D"], twice(max(at(end), default=None)), TOL, src)
    if eccentric:
        flats = [(n, c) for n, c in planes(faces) if abs(n[0]) < 1e-6]
        rows.eq(name + "hexagon, number of flats", 6, len(flats), src)
        for side, sign in (("-Y", -1), ("+Y", 1)):
            here = [abs(c[1]) for n, c in flats if abs(n[1]) > .999999 and c[1] * sign > 0]
            rows.num(f"{name}B/2, flat of the hexagon at {side}", size["B"] / 2, single(here), TOL, src, "a corner points to +Z, as drawn")
        rows.true(name + "every flat at B/2 from the shank axis", flats and all(abs(abs(dot(n, c)) - size["B"] / 2) < TOL for n, c in flats), src)
        rows.true(name + "the flats belong to the head", back is not None and flats and all(start < c[0] < back for _, c in flats), src)
    else:
        rows.num(name + "B round head at its end face", size["B"], twice(max(at(start), default=None)), TOL, src)
        rows.num(name + "B round head at its back", size["B"], twice(max(at(back), default=None)), TOL, src)
    inner = min(bores(faces, 0), key=lambda c: c["radius"], default=None)
    y, z = inner["origin"][1:] if inner else (None, None)
    limits(rows, name + "d bore", size["d"], 0, size["d_upper"], twice(inner["radius"]) if inner else None, src)
    rows.num(name + "X bore axis above the shank axis (+Z)", offset, z, TOL, src, "eccentric" if eccentric else "fixed bushing: no X is printed")
    rows.num(name + "bore axis beside the shank axis (Y)", 0, y, TOL, src)
    holes = rings(edges, 0, (y, z)) if inner else []
    open_at = uniq([x for r, x in holes if abs(r - inner["radius"]) < SAME], tol=SAME) if inner else []
    rows.true(name + "the bore goes through", len(open_at) == 2 and start is not None and abs(open_at[0] - start) < SAME
              and abs(open_at[1] - end) < SAME, src)


# ---- tracks ----

def meet(first, second):
    """(y, z) where two flat faces that run along X meet."""
    (n, c), (m, d) = first, second
    det = n[1] * m[2] - n[2] * m[1]
    if abs(det) < 1e-9:
        return None, None
    a, b = n[1] * c[1] + n[2] * c[2], m[1] * d[1] + m[2] * d[2]
    return (a * m[2] - b * n[2]) / det, (n[1] * b - m[1] * a) / det


def flanks(faces):
    """The flat faces along X that stand at 45 degrees."""
    return [(n, c) for n, c in planes(faces) if abs(n[0]) < 1e-6 and abs(abs(n[1]) - abs(n[2])) < 1e-6]


def hole_rows(rows, name, part, faces, edges, axis, faces_at, place, diameter, box, src):
    """The row of plain holes: count, N at both ends, P, diameter, place across the track, and through from face to face."""
    end, pitch = DRAWING["hole_end"], DRAWING["hole_pitch"]
    other = 3 - axis                                  # Y and Z: the direction across the row
    found = sorted(bores(faces, axis), key=lambda c: c["origin"][0])
    rows.eq(name + "number of holes, (L - 40)/50 + 1", part.holes, len(found), src)
    xs = [c["origin"][0] for c in found]
    rows.num(name + "N at the start (x = 0)", end, less(xs[0], box["min"][0]) if xs and box else None, TOL, src)
    rows.num(name + "N at the far end", end, less(box["max"][0], xs[-1]) if xs and box else None, TOL, src)
    for i in range(1, part.holes):
        rows.num(f"{name}P hole {i} to hole {i + 1}", pitch, xs[i] - xs[i - 1] if i < len(xs) else None, TOL, src)
    for i, c in enumerate(found, 1):
        at = c["origin"][other]
        rows.num(f"{name}hole {i}, diameter", diameter, 2 * c["radius"], TOL, src)
        rows.num(f"{name}hole {i}, {place[0]}", place[1], place[2](at), TOL, src)
        center = (c["origin"][0], at)
        mouths = uniq([s for r, s in rings(edges, axis, center) if abs(r - c["radius"]) < SAME], tol=SAME)
        rows.true(f"{name}hole {i} goes through, plain", len(mouths) == 2 and None not in faces_at
                  and all(abs(a - b) < SAME for a, b in zip(mouths, faces_at)), src)


def single_rows(rows, part, box, faces, edges, src):
    size = part.size
    lo, hi = (box["min"], box["max"]) if box else ([None] * 3, [None] * 3)
    rows.num("L length", part.length, less(hi[0], lo[0]), TOL, src)
    rows.num("track start at x = 0", 0, lo[0], TOL, src)
    rows.num("bottom at z = 0", 0, lo[2], TOL, src)
    rows.num("F front of the lip to the back face", size["F"], less(hi[1], lo[1]), TOL, src)
    pair = sorted(flanks(faces), key=lambda p: p[1][1])
    rows.eq("45 degree flanks", 2, len(pair), src)
    y, z = meet(*pair) if len(pair) == 2 else (None, None)
    rows.num("90 degree point at y = 0", 0, y, TOL, src)
    rows.num("E bottom to the 90 degree point", size["E"], less(z, lo[2]), TOL, src)
    under = [c for n, c in planes(faces) if abs(n[2]) > .999999 and lo[2] is not None and c[2] > lo[2] + SAME]
    lip = under[0] if len(under) == 1 else None
    rows.eq("undersides above the bottom: one lip", 1, len(under), src)
    rows.num("MD 90 degree point to the underside of the lip", size["MD"], less(z, lip and lip[2]), TOL, src)
    fronts = across(faces, 1)
    rows.eq("upright long faces: lip, leg and back", 3, len(fronts), src)
    lip_y, leg_y, back_y = fronts if len(fronts) == 3 else [None] * 3
    rows.true("the lip is at the front (-Y)", lip and leg_y is not None and lip[1] < leg_y, src)
    rows.num("J front of the lip to the front of the leg", size["J"], less(leg_y, lip_y), TOL, src)
    rows.num("G front of the leg to the 90 degree point", size["G"], less(y, leg_y), TOL, src)
    hole_rows(rows, "", part, faces, edges, 1, (leg_y, back_y),
              ("B1 below the underside of the lip", size["B1"], lambda at: less(lip and lip[2], at)), size["D"], box, src)
    rows.gap("round nose, top below the 90 degree point", part.nose, less(z, hi[2]), src, "scaled from the drawing; no size is printed")
    rows.rows.append((GAP, "inner corner under the lip", f"R<={DRAWING['lip_radius_max']:g}", "sharp", "", src, "a largest radius; drawn sharp; never checked"))


def double_rows(rows, name, part, box, faces, edges, src):
    size = part.size
    lo, hi = (box["min"], box["max"]) if box else ([None] * 3, [None] * 3)
    rows.num(name + "L length", part.length, less(hi[0], lo[0]), TOL, src)
    rows.num(name + "start at x = 0", 0, lo[0], TOL, src)
    rows.num(name + "underside at z = 0", 0, lo[2], TOL, src)
    rows.num(name + "T thickness", size["T"], less(hi[2], lo[2]), TOL, src)
    found, points = flanks(faces), {}
    rows.eq(name + "45 degree flanks", 4, len(found), src)
    for side, sign in (("-Y", -1), ("+Y", 1)):
        pair = [p for p in found if p[1][1] * sign > 0]
        y, z = meet(*pair) if len(pair) == 2 else (None, None)
        points[sign] = y
        rows.num(f"{name}W1/2, center line to the 90 degree point at {side}", size["W1"] / 2, sign * y if y is not None else None, TOL, src)
        rows.num(f"{name}90 degree point at {side}, middle of T", size["T"] / 2, less(z, lo[2]), TOL, src)
        edge = f"{name}W/2, center line to the round edge at {side}", size["W"] / 2, sign * (hi if sign > 0 else lo)[1] if box else None
        if part.design == DOUBLE:
            rows.gap(*edge, src, "p.725 prints W in parentheses, a reference size")
        else:                       # p.724 prints W of a set's rail as a plain dimension
            rows.num(*edge, TOL, src)
    rows.num(name + "W1 between the 90 degree points", size["W1"], less(points[1], points[-1]), TOL, src)
    hole_rows(rows, name, part, faces, edges, 2, (lo[2], hi[2]), ("on the center line", 0, lambda at: at), size["d"], box, src)
    rows.rows.append((GAP, name + "radius of the round edges", "not printed", "-", "", src, "drawn tangent to both flanks at W; never checked"))


# ---- sets ----

def plate_rows(rows, name, part, box, faces, edges, under, src):
    """The plate; its middle in the plan view is the zero of every place on it."""
    size = part.size
    lo, hi = (box["min"], box["max"]) if box else ([None] * 3, [None] * 3)
    rows.num(name + "A along the rail", size["A"], less(hi[0], lo[0]), TOL, src)
    rows.num(name + "B across the rail", size["B"], less(hi[1], lo[1]), TOL, src)
    rows.num(name + "E plate thickness", size["E"], less(hi[2], lo[2]), TOL, src)
    rows.num(name + "F middle of the V up to the underside", size["F"], less(lo[2], under), TOL, src)
    if not box:
        rows.true(name + "is there", False, src)
        return
    middle = [(a + b) / 2 for a, b in zip(lo, hi)]
    rows.num(name + "middle over the rail (Y)", 0, middle[1], TOL, src)
    cut = [c for n, c in planes(faces) if abs(n[2]) < 1e-6 and abs(abs(n[0]) - abs(n[1])) < 1e-6]
    rows.eq(name + "4-C2, number of cut corners", 4, len(cut), src)
    for i, c in enumerate(sorted(cut), 1):
        rows.num(f"{name}C corner {i}, leg along the rail", DRAWING["corner"], 2 * (size["A"] / 2 - abs(c[0] - middle[0])), TOL, src)
        rows.num(f"{name}C corner {i}, leg across the rail", DRAWING["corner"], 2 * (size["B"] / 2 - abs(c[1] - middle[1])), TOL, src)
    found = bores(faces, 2)
    rows.eq(name + "6 holes d1 and 4 holes d2", 10, len(found), src)
    order = (("d1", -.5), ("d2", -.5), ("d1", 0), ("d2", .5), ("d1", .5))          # along the rail: X1 is longer than X2
    for side, sign in (("fixed side (+Y)", 1), ("adjusting side (-Y)", -1)):
        here = sorted((c for c in found if (c["origin"][1] - middle[1]) * sign > 0), key=lambda c: c["origin"][0])
        for i, (letter, at) in enumerate(order):
            c = here[i] if len(here) == 5 else None
            along, wide = ("X1", "Y1") if letter == "d1" else ("X2", "Y2")
            label = f"{name}{side}, hole {i + 1} ({letter}), "
            rows.num(label + f"{along} along the rail", at * size[along], c["origin"][0] - middle[0] if c else None, TOL, src)
            rows.num(label + f"{wide}/2 across the rail", size[wide] / 2, (c["origin"][1] - middle[1]) * sign if c else None, TOL, src)
            rows.num(label + f"{size[letter]} (nominal)", float(size[letter][1:]), 2 * c["radius"] if c else None, TOL, src)
            mouths = uniq([s for r, s in rings(edges, 2, c["origin"][:2]) if abs(r - c["radius"]) < SAME], tol=SAME) if c else []
            rows.true(label + "through", len(mouths) == 2 and abs(mouths[0] - lo[2]) < SAME and abs(mouths[1] - hi[2]) < SAME, src)


DOWN = ([0, 0, -1], [0, -1, 0], [-1, 0, 0])          # frame of a bushing or screw under the plate: +X down, +Z against the rail direction
ALONG = ([0, 0, 1], [1, 0, 0], [0, 1, 0])            # frame of a wheel on the rail: its axis X is up


def screw_rows(rows, name, part, faces, edges, src):
    """Frame: x = 0 at the underside of the plate, +X down."""
    screw, places = part.screw, across(faces, 0)
    rows.eq(name + "flat faces square to the axis", 3, len(places), src)
    tip, seat, end = places if len(places) == 3 else [None] * 3
    rows.num(name + "H underside of the plate to the end of the head", part.size["H"], end, TOL, f"{part.kind['source']} 2019 US p.{part.page}")
    rows.num(name + "head height", screw["E"], less(end, seat), TOL, src)
    rows.num(name + "screw length under the head", screw["L"], less(seat, tip), TOL, src)
    around = rings(edges)
    for label, x, size in (("head diameter", end, screw["A"]), ("thread diameter (nominal)", tip, screw["M"])):
        rows.num(name + label, size, twice(single([r for r, place in around if x is not None and abs(place - x) < SAME])), TOL, src)


def carriage_rows(rows, part, number, boxes, faces, edges, middle_z, src):
    name, size = f"Carriage {number}", part.size
    plate = boxes.get(f"{name} plate")
    plate_rows(rows, f"carriage {number}, ", part, plate, faces.get(f"{name} plate", []), edges.get(f"{name} plate", []), middle_z, src)
    if not plate or middle_z is None:
        return
    x0, y0 = ((plate["min"][i] + plate["max"][i]) / 2 for i in (0, 1))
    under, other = plate["min"][2], f"{part.kind['source']} 2019 US p.725"
    for i, (sx, sy) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1)), 1):
        bushing = part.fixed if sy > 0 else part.adjusting
        hole = [x0 + sx * size["X2"] / 2, y0 + sy * size["Y2"] / 2]
        axle = [hole[0] + (bushing["X"] or 0), hole[1]]          # the wheel turns about the shank, the screw stands in the bore
        get = lambda kind: (faces.get(f"{name} {kind} {i}", []), edges.get(f"{name} {kind} {i}", []))
        label = f"carriage {number}, {'fixed' if sy > 0 else 'adjusting'} side, "
        wheel_rows(rows, f"{label}wheel {i}, ", part.wheel, *moved(*get("wheel"), ALONG, [*axle, middle_z]), src, round_floor=False)
        bushing_rows(rows, f"{label}bushing {i}, ", bushing, *moved(*get("bushing"), DOWN, [*axle, under]), other)
        screw_rows(rows, f"{label}screw {i}, ", part, *moved(*get("screw"), DOWN, [*hole, under]), f"{part.screw['source']} 2019 US p.{part.screw['page']}")


def set_rows(rows, part, boxes, faces, edges, src):
    rail = boxes.get("Rail")
    double_rows(rows, "rail, ", part, rail, faces.get("Rail", []), edges.get("Rail", []), src)
    middle_z = (rail["min"][2] + rail["max"][2]) / 2 if rail else None
    for number in range(1, part.carriages + 1):
        carriage_rows(rows, part, number, boxes, faces, edges, middle_z, src)
    plates = [boxes.get(f"Carriage {n} plate") for n in range(1, part.carriages + 1)]
    if rail and all(plates):
        axles = [(p["min"][0] + p["max"][0]) / 2 + s * part.size["X2"] / 2 for p in plates for s in (-1, 1)]
        rows.true("every wheel axis is over the rail", min(axles) > rail["min"][0] and max(axles) < rail["max"][0], src, "the places are an illustration")
        rows.true("the plates do not touch", all(a["max"][0] < b["min"][0] for a, b in zip(plates, plates[1:])), src)
    for item, spec, why in (("threads of the plate", f"{part.size['d1']}, {part.size['d2']}", "plain holes of the nominal diameter"),
                            ("(H) relief groove of the wheels", "reference", "a flat floor of the printed width and depth"),
                            ("washers and hexagon sockets", "no size on the page", "not drawn")):
        rows.rows.append((GAP, item, spec, "-", "", src, why + "; never checked"))


# ---- entry ----

def names(part):
    if part.design == WHEEL:
        return ["Wheel"]
    if part.design == BUSHING:
        return ["Bushing"]
    if part.design in (SINGLE, DOUBLE):
        return ["Track"]
    out = ["Rail"]
    for n in range(1, part.carriages + 1):
        out += [f"Carriage {n} plate"] + [f"Carriage {n} {kind} {i}" for i in range(1, 5) for kind in ("wheel", "bushing", "screw")]
    return out


def evaluate(part, measurement, faces, edges):
    """faces and edges: {body: model.faces / model.edges of it}."""
    rows, src = Rows(), f"{part.size['source']} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(sorted(names(part))), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed", True))), src)
    boxes = {n: b.get("bbox") for n, b in bodies.items()}
    body = names(part)[0]
    own = faces.get(body, []), edges.get(body, [])
    if part.design == WHEEL:
        wheel_rows(rows, "", part.size, *own, src)
        rows.rows.append((GAP, "(H) relief groove, balls, inner ring, shields", "reference or not printed", "-", "", src, "never checked"))
    elif part.design == BUSHING:
        bushing_rows(rows, "", part.size, *own, src)
        rows.rows.append((GAP, "chamfers of head and shank", "drawn, no size printed", "-", "", src, "left out; never checked"))
    elif part.design == SINGLE:
        single_rows(rows, part, boxes.get(body), *own, src)
    elif part.design == DOUBLE:
        double_rows(rows, "", part, boxes.get(body), *own, src)
    else:
        set_rows(rows, part, boxes, faces, edges, src)
    rows.rows.append((GAP, "material, hardness, surface", part.kind["material"], "-", "", src, "stated as printed; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    bodies = names(part)
    commands = [{"command": "inspect.measure", "params": {}}]
    commands += [{"command": c, "params": {"body": n}} for n in bodies for c in ("model.faces", "model.edges")]
    result = run_measure(design, commands, out, part.design)
    faces = {n: _reply(result[1 + 2 * i], "faces") for i, n in enumerate(bodies)}
    edges = {n: _reply(result[2 + 2 * i], "edges") for i, n in enumerate(bodies)}
    return evaluate(part, result[0], faces, edges)
