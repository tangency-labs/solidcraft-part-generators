"""Spec check of an inserted indexing plunger against MISUMI 2019 US p.1764-1767, read from data/ on its own (never the design's tables).

The plunger lies along X with the pin fully out: pin tip at x = 0, body and knob on +X. The long side of a flange lies along Y.
Every printed size is measured on its own feature and side: flat faces by the way they face and how far out they lie, round walls by their axis,
diameters at an end by the circle on that end face. Scaled, chosen and appearance sizes are GAP rows and are never compared.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .005
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
minus = lambda n: tuple(-c + 0.0 for c in n)
dot = lambda a, b: sum(p * q for p, q in zip(a, b))
near = lambda values, want: min(values, key=lambda v: abs(v - want), default=None)


def flats(faces):
    """(outward normal, distance from the origin along it) of every flat face."""
    out = []
    for f in faces:
        if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid"):
            size = math.hypot(*f["plane_normal"])
            n = tuple(c / size for c in f["plane_normal"])
            out.append((n, dot(n, f["centroid"])))
    return out


def reach(planes, normal, want):
    """How far out the flat face looking along `normal` lies: the nearest one to `want`."""
    return near([d for n, d in planes if math.dist(n, normal) < 1e-5], want)


def rings(edges):
    """(radius, x) of every circle around the X axis."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < 1e-5 and max(stations) - min(stations) < 1e-5 and math.dist(points[0], points[1]) > 1e-5:
            out.append((radii[0], stations[0]))
    return out


def ring_at(circles, x, diameter):
    """The diameter of the circle in the plane x that is nearest to `diameter`."""
    return near([2 * r for r, s in circles if abs(s - x) <= TOL], diameter)


def walls(faces):
    """The diameters of the round walls around the X axis."""
    return [2 * c["radius"] for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999 and math.hypot(*c["origin"][1:]) < TOL]


def hexagon(planes, across):
    """The distance across flats when six faces around X, 60 degrees apart and two of them facing +Z and -Z, lie `across` / 2 from the axis;
    the nearest hexagon otherwise."""
    around = [(n, d) for n, d in planes if abs(n[0]) < 1e-6 and d > 0]
    best = None
    for n, d in around:
        if math.dist(n, Z) > 1e-5:
            continue
        turned = [(0.0, math.sin(t), math.cos(t)) for t in (k * math.pi / 3 for k in range(6))]
        if all(any(math.dist(m, t) < 1e-5 and abs(e - d) < 1e-4 for m, e in around) for t in turned):
            best = 2 * d if best is None or abs(2 * d - across) < abs(best - across) else best
    return best


def never(rows, name, src, why="not printed; appearance, approximate, never checked"):
    rows.rows.append((GAP, name, "not printed", "-", "", src, why))


def _pin(rows, part, body, circles, src):
    v = part.values
    s, low, high = v["s"], v["pin_low"], v["pin_high"]
    band = lambda name, got: rows.num(name, (low + high) / 2, got, (high - low) / 2 + 1e-6, src, f"printed limits {low:g} to {high:g} mm")
    band("B pin diameter", near(walls(body), v["pin_d"]))
    band("B pin where it leaves the body face", ring_at(circles, s, v["pin_d"]))
    planes = flats(body)
    face = reach(planes, minus(X), -s)
    rows.num("S pin tip to the body face", s, None if face is None else -face, TOL, src, "the body face looks toward the pin tip")
    if "r" not in v:
        rows.num("flat pin tip at x = 0", 0, reach(planes, minus(X), 0), TOL, src)
        band("B at the pin tip", ring_at(circles, 0, v["pin_d"]))
        if part.nose is None:
            never(rows, "round or chamfer of the pin end", src, "drawn without a size; not modeled, the pin ends flat")
        return
    rows.eq("flat faces across the round pin tip", 0, sum(n[0] < -.999 and abs(d) <= TOL for n, d in planes), src)
    rows.eq("cones on the pin (its end is a ball)", 0, sum(f.get("surface_type") == "cone" and f.get("centroid", [0])[0] < s for f in body), src)
    caps = [(x, r) for r, x in circles if TOL < x < s - TOL and abs(2 * r - v["pin_d"]) <= .01]
    h, r = min(caps, default=(None, None))
    rows.num("R of the round pin end", v["r"], (h * h + r * r) / (2 * h) if h else None, .02, src, "from the circle where the round end meets the pin wall")


def _span(thread):
    """The two ends of a thread along X."""
    return sorted(thread["axis_point"][0] + thread["axis"][0] * thread[k] for k in ("start", "end"))


def _threads(rows, part, threads, circles, src):
    v = part.values
    want = [part.designation] + ([part.nose] if part.nose else [])
    rows.eq("threads", ", ".join(sorted(want)), ", ".join(sorted(str(t.get("designation")) for t in threads)), src)
    one = lambda name: next((_span(t) for t in threads if t.get("designation") == name), (None, None))
    low, high = one(part.designation)
    rows.num("thread M starts at the body face", v["s"], low, .01, src)
    length = None if low is None else high - low
    if "l3" in v and part.family not in ("short_aluminum", "short_plastic"):
        rows.num("L3 thread length", v["l3"], length, .01, src)
    else:
        rows.rows.append((GAP, "length of the thread", "not printed", "-" if length is None else f"{length:.3f}", "", src, "scaled from the drawing; never checked"))
    if part.nose:
        low, high = one(part.nose)
        rows.num("M1 thread starts at the pin tip", 0, low, .01, src)
        rows.true("M1 hole is open at the pin tip", any(abs(x) <= TOL and 2 * r < v["m1"] for r, x in circles), src)
        never(rows, "depth and tap drill of the M1 hole", src, "the depth is scaled from the drawing, the drill is chosen; never checked")


def _nut(rows, part, faces, src):
    """The lock nut: thickness, across flats, bore; -> the x of its face toward the knob."""
    v = part.values
    planes = flats(faces)
    ends = [d if n[0] > 0 else -d for n, d in planes if abs(n[0]) > .999999]
    low, high = (min(ends), max(ends)) if len(ends) == 2 else (None, None)
    letter = "L3" if part.family in ("short_aluminum", "short_plastic") else "L4"
    rows.num(f"{letter} lock nut thickness", v[letter.lower()], None if low is None else high - low, TOL, src)
    rows.num("SW2 lock nut across flats", v["sw2"], hexagon(planes, v["sw2"]), TOL, src)
    rows.num("M lock nut bore on the body", v["size"], near(walls(faces), v["size"]), TOL, src, "drawn plain at the size M; no thread is drawn in the nut")
    rows.true("lock nut between the body face and the upper hexagon", low is not None and low >= v["s"] - TOL and high <= v["s"] + v["l1"] + TOL, src)
    never(rows, "place of the lock nut along the thread", src, "adjustable; read from the drawing, never checked")
    return high


def _hexagon_and_knob(rows, part, body, planes, circles, src):
    v = part.values
    low = v["s"] + v["l1"]
    rows.num("M body at its lower face", v["size"], ring_at(circles, v["s"], v["size"]), TOL, src)
    bottom = reach(planes, minus(X), -low)
    rows.num("L1 body face to the underside of the upper hexagon", v["l1"], None if bottom is None else -bottom - v["s"], TOL, src)
    if part.family == "compact":
        rows.num("SW hexagon across flats", v["sw"], hexagon(planes, v["sw"]), TOL, src)
        rows.num("D1 circle that ends the corners of the hexagon", v["d1"], near(walls(body), v["d1"]), TOL, src)
        never(rows, "length of the hexagon", src, "it follows from L, S, L1 and the scaled height of the knob's rim")
    else:
        letter = "L5" if part.family == "coarse" and v["rest"] else "L2"
        top = reach(planes, X, low + v[letter.lower()])
        rows.num(f"{letter} height of the upper hexagon", v[letter.lower()], None if None in (top, bottom) else top + bottom, TOL, src)
        across = hexagon(planes, v["sw1"])
        rows.num("SW1 upper hexagon across flats", v["sw1"], across, TOL, src)
        rows.num("D1 upper hexagon across corners", v["d1"], None if across is None else across * 2 / math.sqrt(3), .1, src, "printed with one decimal; follows from SW1")
    rows.num("L pin tip to the top of the knob", v["l"], reach(planes, X, v["l"]), TOL, src)
    rows.num("D knob", v["d"], ring_at(circles, v["l"], v["d"]), TOL, src, "circle on the top face")
    rows.eq("round walls wider than D", 0, sum(w > v["d"] + TOL for w in walls(body)), src)
    never(rows, "knob: height of the rim, stem, flare, dome and knurl", src)
    if part.family in ("tapped", "short_aluminum", "short_plastic", "long"):
        never(rows, "diameter of the neck under the upper hexagon", src)
    if v["rest"]:
        never(rows, "notch and tongue of the rest position type", src, "drawn without sizes; not modeled")


def _flange(rows, part, faces, nut_top, src):
    v = part.values
    planes = flats(faces)
    ends = [d if n[0] > 0 else -d for n, d in planes if abs(n[0]) > .999999]
    low, high = (min(ends), max(ends)) if len(ends) == 2 else (None, None)
    rows.num("6 flange thickness", v["flange_t"], None if low is None else high - low, TOL, src)
    sides = {n: reach(planes, n, v[c] / 2) for n, c in ((Y, "w"), (minus(Y), "w"), (Z, "a"), (minus(Z), "a"))}
    for name, column, n in (("W long side of the flange, along Y", "w", Y), ("A short side of the flange, along Z", "a", Z)):
        a, b = sides[n], sides[minus(n)]
        rows.num(name, v[column], None if None in (a, b) else a + b, TOL, src)
        rows.num(name[0] + " plunger in the middle", 0, None if None in (a, b) else a - b, TOL, src)
    half = math.sqrt(.5)
    cuts = [d for n, d in planes if abs(n[0]) < 1e-6 and abs(abs(n[1]) - half) < 1e-5 and abs(abs(n[2]) - half) < 1e-5]
    rows.eq("4-C4 corners cut at 45 degrees", 4, len(cuts), src)
    rows.num("C4 size of the corner cuts", v["corner_c"], None if not cuts else near([v["w"] / 2 + v["a"] / 2 - d * math.sqrt(2) for d in cuts], 0), TOL, src,
             "the smallest of the four; the page prints C4 and draws the corners smaller")
    rows.num("C4 largest of the corner cuts", v["corner_c"], None if not cuts else max(v["w"] / 2 + v["a"] / 2 - d * math.sqrt(2) for d in cuts), TOL, src)
    round_x = [(2 * c["radius"], *c["origin"][1:]) for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999]
    holes = sorted((y, z) for d, y, z in round_x if abs(d - v["hole_d"]) <= TOL and math.hypot(y, z) > TOL)
    rows.eq("2-d through holes", 2, len(holes), src)
    pair = holes if len(holes) == 2 else None
    rows.num("P distance of the holes, along Y", v["p"], pair[1][0] - pair[0][0] if pair else None, TOL, src)
    rows.num("holes on both sides of the plunger", 0, pair[1][0] + pair[0][0] if pair else None, TOL, src)
    rows.num("holes on the middle line", 0, max(abs(z) for _, z in pair) if pair else None, TOL, src)
    rows.num("M flange bore on the body", v["size"], near([d for d, y, z in round_x if math.hypot(y, z) <= TOL], v["size"]), TOL, src,
             "a tapped hole on the page, drawn plain at the size M")
    rows.true("flange between the body face and the upper hexagon", low is not None and low >= v["s"] - TOL and high <= v["s"] + v["l1"] + TOL, src)
    if part.nut:
        rows.num("flange on the lock nut's face toward the knob", 0, None if None in (low, nut_top) else low - nut_top, TOL, src, "the nut is on the side of the pin")
    never(rows, "place of the flange along the thread", src, "adjustable; read from the drawing, never checked")


def evaluate(part, measurement, faces, edges, threads=()):
    """faces and edges: {body name: list}, bodies Main and, where the type has them, Nut and Flange."""
    rows, v = Rows(), part.values
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(sorted(part.bodies)), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    main, bbox = faces.get("Main", []), bodies.get("Main", {}).get("bbox")
    planes, circles = flats(main), rings(edges.get("Main", []))
    rows.num("pin tip at x = 0", 0, bbox["min"][0] if bbox else None, TOL, src)
    rows.num("L overall length", v["l"], bbox["max"][0] - bbox["min"][0] if bbox else None, TOL, src)
    _pin(rows, part, main, circles, src)
    _threads(rows, part, threads, circles, src)
    _hexagon_and_knob(rows, part, main, planes, circles, src)
    nut_top = _nut(rows, part, faces.get("Nut", []), src) if part.nut else None
    if part.family == "flanged":
        _flange(rows, part, faces.get("Flange", []), nut_top, src)
    never(rows, "spring and inside of the body, spring load, mass", src, "not modeled; never checked")
    return rows


def _reply(result, key):
    return (result[0] if isinstance(result, list) else result).get(key, [])


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}]
    # A single body carries the name of the inserted part, several keep their own.
    names = {n: n if len(part.bodies) > 1 else part.code for n in part.bodies}
    commands += [{"command": f"model.{what}", "params": {"body": names[n]}} for n in part.bodies for what in ("faces", "edges")]
    result = run_measure(design, commands, out, "indexing-plunger")
    measured = result[0]
    if len(part.bodies) == 1 and len(measured.get("bodies", [])) == 1:
        measured = {"bodies": [dict(measured["bodies"][0], name="Main")]}
    faces = {n: _reply(result[2 + 2 * i], "faces") for i, n in enumerate(part.bodies)}
    edges = {n: _reply(result[3 + 2 * i], "edges") for i, n in enumerate(part.bodies)}
    return evaluate(part, measured, faces, edges, _reply(result[1], "threads"))
