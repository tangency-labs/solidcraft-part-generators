"""Spec check of an inserted retaining ring, hair pin or cotter pin against the 2019 US p.2460 values, read from data/ on their own
(never the design's tables or recipe).

Frames. Ring: axis Z, lower face z = 0, the opening at -Y. Cotter pin: the pin along +X, the eye at -X, the legs closing (tip of the
eye opening) at x = 0, the short leg at +Y and the long leg at -Y. Hair pin: the straight leg along X with the loop at -X, the bump and
the tail at +Y. Scaled values (data/scaled.csv) and appearance outlines are GAP rows and are never checked.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = .005
COS40, SIN40 = math.cos(math.radians(40)), math.sin(math.radians(40))


def _never(rows, name, src, why="appearance, approximate; never checked"):
    rows.rows.append((GAP, name, "not printed", "-", "", src, why))


def _near(a, b, tol=TOL):
    return a is not None and abs(a - b) <= tol


def _cylinders(faces):
    """Distinct cylinders: (axis letter, radius, origin)."""
    found = {}
    for face in faces:
        c = face.get("cylinder")
        if not c:
            continue
        letter = next((name for i, name in enumerate("XYZ") if abs(c["axis"][i]) > .999), "S")
        where = [0.0 if "XYZ"[i] == letter else c["origin"][i] for i in range(3)]
        if letter == "S":
            where = [*c["origin"][:2], c["axis"][0]]
        found[(letter, round(c["radius"], 4), *(round(v, 4) for v in where))] = (letter, c["radius"], c["origin"])
    return list(found.values())


def _tori(faces):
    found = {}
    for face in faces:
        t = face.get("torus")
        if t:
            found[(round(t["major"], 4), *(round(v, 4) for v in t["center"]))] = t
    return list(found.values())


def _planes(faces):
    return [(f["plane_normal"], f["centroid"]) for f in faces if f.get("plane_normal")]


def _spline_legs(faces, start, end, wire):
    """The straight leg where SolidCraft returns its tube as a spline face (No. 12 of RNPN): a side face whose area and centroid are those of
    a straight tube of the wire diameter running along X from under the loop center (start) to the end face at the right. A wrong length or
    diameter or a turned face does not fit."""
    ys = [c[1] for n, c in _planes(faces) if n[0] > .999 and _near(c[0], end)]
    for face in faces:
        c, area = face.get("centroid"), face.get("area")
        if face.get("surface_type") != "spline" or not c or not area:
            continue
        for y in ys:
            length = end - start
            if _near(c[0], (start + end) / 2) and _near(c[1], y) and _near(c[2], 0) and abs(area - math.pi * wire * length) <= 1e-4 * area:
                return [("X", wire / 2, [0, y, 0])]
    return []


def _ring(rows, part, box, faces, src):
    d = part.dims
    lo, hi = box
    outer = d["d3"] / 2
    cylinders = [c for c in _cylinders(faces) if c[0] == "Z"]
    centered = [c[1] for c in cylinders if math.hypot(c[2][0], c[2][1]) <= TOL]
    off = [c for c in cylinders if math.hypot(c[2][0], c[2][1]) > TOL]
    rows.num("d3 free outer diameter (X)", d["d3"], hi[0] - lo[0] if hi else None, TOL, src, "the free ring, not the groove d2")
    rows.num("d3/2 outer radius above the center (+Y)", outer, hi[1] if hi else None, TOL, src)
    rows.true("d3 outer cylinder on the ring axis", any(_near(r, outer) for r in centered), src)
    rows.true("free diameter d3 stands proud of the groove diameter d2", bool(hi) and hi[0] - lo[0] > d["d2"], src)
    rows.num("t thickness", d["t"], hi[2] - lo[2] if hi else None, TOL, src)
    rows.true("b radial width opposite the opening (inner diameter d3 - 2b)", any(_near(r, outer - d["b"]) for r in centered), src,
              "printed as approximate")
    holes = [c for c in off if _near(c[1], d["d0"] / 2)]
    ears = [c for c in off if not _near(c[1], d["d0"] / 2)]
    xs = sorted(c[2][0] for c in holes)
    rows.eq("d0 ear holes", 2, len(holes), src, "d0 is printed as a minimum and modeled at it")
    rows.true("ear holes at the opening side (-Y), one left and one right", len(holes) == 2 and all(c[2][1] < 0 for c in holes)
              and xs[0] < 0 < xs[1] and _near(xs[0], -xs[1]), src)
    reach = min((math.hypot(c[2][0], c[2][1]) - c[1] for c in ears), default=None)
    rows.num("a radial width of the ears", d["a"], None if reach is None else outer - reach, TOL, src, "printed as approximate")
    rows.true("opening at -Y (the ring does not reach -d3/2)", bool(lo) and lo[1] > -outer + TOL, src)
    _never(rows, "width of the opening", src, "scaled from the drawing (data/scaled.csv); never checked")
    _never(rows, "ear outline, hole position and taper of the band", src)


def _cotter(rows, part, box, faces, src):
    d = part.dims
    lo, hi = box
    length = part.length
    shanks = [c for c in _cylinders(faces) if c[0] == "X"]
    rows.true("d diameter across both legs", bool(shanks) and all(_near(c[1], d["d"] / 2) for c in shanks), src)
    rows.num("d thickness (Z)", d["d"], hi[2] - lo[2] if hi else None, TOL, src)
    rows.num("c eye diameter (Y)", d["c"], hi[1] - lo[1] if hi else None, TOL, src)
    planes = _planes(faces)
    # where each slanted side of the eye and neck meets the center plane: the innermost is the eye opening, closing where the legs start
    meets = [c[0] + n[1] * c[1] / n[0] for n, c in planes if abs(n[0]) > .05 and abs(n[1]) > .05 and abs(n[2]) < .001]
    tip = min(meets, default=None)
    ends = [c for n, c in planes if n[0] > .999]
    short = max((c[0] for c in ends if c[1] > 0), default=None)
    long = max((c[0] for c in ends if c[1] < 0), default=None)
    both = tip is not None and short is not None
    rows.num("b eye, from its end to where the legs close", d["b"], None if tip is None or not lo else tip - lo[0], TOL, src)
    rows.num("L from where the legs close to the short leg end (+Y)", length, short - tip if both else None, TOL, src)
    rows.num("a long leg (-Y) past the short leg", d["a"], None if short is None or long is None else long - short, TOL, src,
             "printed as approximate")
    rows.num("overall b + L + a (X)", d["b"] + length + d["a"], hi[0] - lo[0] if hi else None, TOL, src)
    _never(rows, "eye outline, neck, wall and the split between the legs", src)


def _hair(rows, part, box, faces, src):
    d = part.dims
    lo, hi = box
    wire = d["d"]
    tori, cylinders = _tori(faces), _cylinders(faces)
    if hi and tori and not any(c[0] == "X" for c in cylinders):
        loop_x = min(tori, key=lambda t: t["center"][0] - t["major"])["center"][0]
        cylinders += _spline_legs(faces, loop_x, hi[0], wire)
    rows.true("d wire diameter (every bend and straight)", bool(tori) and bool(cylinders)
              and all(_near(t["minor"], wire / 2) for t in tori) and all(_near(c[1], wire / 2) for c in cylinders), src)
    rows.num("d thickness (Z)", wire, hi[2] - lo[2] if hi else None, TOL, src)
    rows.num("L overall (X)", d["L"], hi[0] - lo[0] if hi else None, TOL, src)
    legs = [c for c in cylinders if c[0] == "X"]
    leg = legs[0][2][1] if len(legs) == 1 else None
    rows.true("one straight leg along X", leg is not None, src)
    planes = _planes(faces)
    rows.true("the straight leg runs to the right end", leg is not None and any(
        n[0] > .999 and _near(c[0], hi[0]) and _near(c[1], leg) for n, c in planes), src)
    loop = min(tori, key=lambda t: t["center"][0] - t["major"], default=None)
    bump = next((t for t in tori if t is not loop and _near(t["major"], d["R"] + wire / 2)), None)
    rows.num("R bump inside radius", d["R"], None if bump is None else bump["major"] - wire / 2, TOL, src)
    rows.num("L1 loop center to bump center", d["L1"], None if bump is None else bump["center"][0] - loop["center"][0], TOL, src)
    rows.num("h straight leg to the underside of the bump (+Y)", d["h"], None if bump is None or leg is None else
             bump["center"][1] + bump["major"] - wire / 2 - (leg + wire / 2), TOL, src)
    if part.part_type != "RNPN":
        rows.num("d1 loop inside diameter", d["d1"], None if loop is None else 2 * loop["major"] - wire, TOL, src)
        right = [t for t in tori if bump is not None and t["center"][0] > bump["center"][0]]
        valley = min(right, key=lambda t: t["center"][0], default=None)
        rows.num("S straight leg to the valley next to the tail", d["S"], None if valley is None or leg is None else
                 valley["center"][1] - valley["major"] - wire / 2 - (leg + wire / 2), TOL, src)
    tails = [(n, c) for n, c in planes if abs(n[0] - COS40) < .001 and abs(n[1] - SIN40) < .001]
    rows.eq("tail leaving at 40 degrees up to the right", 1, len(tails), src)
    rows.num("L2 tail end to the straight leg end", d["L2"], hi[0] - (tails[0][1][0] + wire / 2 * SIN40) if tails and hi else None,
             TOL, src)
    if part.part_type == "RNPN":
        _never(rows, "loop diameter and the gap under the valleys", src, "scaled from the drawing (data/scaled.csv); never checked")
    else:
        _never(rows, "loop center height and the gap under the first valley", src, "scaled from the drawing (data/scaled.csv); never checked")
    _never(rows, "bend radii of the valleys and jog, square cut ends", src)


def evaluate(part, measurement, faces):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    bbox = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    box = bbox.get("min"), bbox.get("max")
    kind = {"internal-ring": _ring, "cotter-pin": _cotter}.get(part.design, _hair)
    kind(rows, part, box, faces, src)
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}},
                {"command": "model.faces", "params": {"body": part.code}}]
    result = run_measure(design, commands, out, "ring-and-pin")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces)
