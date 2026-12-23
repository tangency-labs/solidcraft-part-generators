"""Spec check of an inserted indexing plunger against MISUMI 2019 US p.1770-1771, read from data/ on its own (never the design's tables).

The plunger lies along X with the pin fully out: pin tip at x = 0, body on +X. Levers point to +Y. On the plate mounted types the knob faces +Z.
Every printed size is measured on its own feature and side: flat faces by the way they face and how far out they lie, round walls by their axis,
diameters at an end by the circle on that end face. Scaled, chosen and appearance sizes are GAP rows and are never compared.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import SWING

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


def hexagon(planes, across):
    """The distance across flats when six faces around X, 60 degrees apart, lie `across` / 2 from the axis; the nearest reach otherwise."""
    around = [(n, d) for n, d in planes if abs(n[0]) < 1e-6 and d > 0]
    best = None
    for n, d in around:
        turned = [(0.0, n[1] * math.cos(t) - n[2] * math.sin(t), n[1] * math.sin(t) + n[2] * math.cos(t)) for t in (k * math.pi / 3 for k in range(6))]
        if all(any(math.dist(m, t) < 1e-5 and abs(e - d) < 1e-4 for m, e in around) for t in turned):
            best = 2 * d if best is None or abs(2 * d - across) < abs(best - across) else best
    return best


def never(rows, name, src, why="not printed; appearance, approximate, never checked"):
    rows.rows.append((GAP, name, "not printed", "-", "", src, why))


def _pin(rows, part, body, circles, src):
    v = part.values
    s = v["stroke"] if part.family == "plate" else v["s"]
    low, high = v["pin_low"], v["pin_high"]
    band = lambda name, got: rows.num(name, (low + high) / 2, got, (high - low) / 2 + 1e-6, src, f"printed limits {low:g} to {high:g} mm")
    walls = [2 * c["radius"] for c in hole_cylinders(body) if abs(c["axis"][0]) > .999999 and math.hypot(*c["origin"][1:]) < TOL]
    band("B pin diameter", near(walls, v["pin_d"]))
    band("B pin where it leaves the body face", ring_at(circles, s, v["pin_d"]))
    planes = flats(body)
    rows.num("S body face from the pin tip", s, None if (d := reach(planes, minus(X), -s)) is None else -d, TOL, src, "faces down, away from the lever or knob")
    if "r" not in v:
        rows.num("flat pin tip at x = 0", 0, reach(planes, minus(X), 0), TOL, src)
        band("B at the pin tip", ring_at(circles, 0, v["pin_d"]))
        return
    rows.eq("flat faces across the round pin tip", 0, sum(n[0] < -.999 and abs(d) <= TOL for n, d in planes), src)
    rows.eq("cones on the pin (its end is a ball)", 0, sum(f.get("surface_type") == "cone" and f.get("centroid", [0])[0] < s for f in body), src)
    caps = [(x, r) for r, x in circles if TOL < x < s - TOL and abs(2 * r - v["pin_d"]) <= .01]
    h, r = min(caps, default=(None, None))
    rows.num("R of the round pin end", v["r"], (h * h + r * r) / (2 * h) if h else None, .02, src, "from the circle where the round end meets the pin wall")


def _thread(rows, part, threads, printed, src):
    v = part.values
    rows.eq("threads", part.designation, ", ".join(sorted(str(t.get("designation")) for t in threads)), src)
    t = threads[0] if len(threads) == 1 else None
    ends = sorted(t["axis_point"][0] + t["axis"][0] * t[k] for k in ("start", "end")) if t else (None, None)
    rows.num("thread starts at the body face", v["s"], ends[0], .01, src)
    length = ends[1] - ends[0] if t else None
    if printed == "L1":
        rows.num("L1 thread length", v["l1"] + .75, length, .75 + 1e-6, src, "printed L1 +1.5/0")
    elif printed:
        rows.num("(L1) thread length", v["l1"], length, .01, src, "printed in parentheses, a reference")
    else:
        rows.rows.append((GAP, "length of the thread", "not printed", "-" if length is None else f"{length:.3f}", "", src, "scaled from the drawing; never checked"))


def _nut(rows, part, faces, thick, across, end, src):
    v = part.values
    planes = flats(faces)
    ends = [d if n[0] > 0 else -d for n, d in planes if abs(n[0]) > .999999]
    low, high = (min(ends), max(ends)) if len(ends) == 2 else (None, None)
    rows.num(f"{thick[0]} lock nut thickness", v[thick[1]], None if low is None else high - low, TOL, src)
    got = hexagon(planes, v[across[1]])
    rows.num(f"{across[0]} lock nut across flats", v[across[1]], got, TOL, src)
    bore = [2 * c["radius"] for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999]
    rows.num("M lock nut bore on the body", v["size"], near(bore, v["size"]), TOL, src, "drawn plain at the size M; no thread is drawn in the nut")
    rows.true("lock nut sits on the threaded body", low is not None and low >= v["s"] - TOL and high <= end + TOL, src)
    never(rows, "place of the lock nut along the thread", src, "adjustable; read from the drawing, never checked")
    return got


def _body(rows, part, planes, circles, src):
    rows.num("M body at its lower face", part.values["size"], ring_at(circles, part.values["s"], part.values["size"]), TOL, src)


def _lever(rows, part, planes, box, src):
    v = part.values
    top = v["s"] + v["l"]
    rows.num("L body face to the top of the lever", v["l"], None if (d := reach(planes, X, top)) is None else d - v["s"], TOL, src)
    rows.num("D pin axis to the lever end", v["d"], reach(planes, Y, v["d"]), TOL, src, "toward +Y")
    under = reach(planes, minus(X), v["h"] - top)
    rows.num("H lever top to its underside", v["h"], None if under is None else top + under, TOL, src)
    rows.num("lever on one side only: lowest Y", -v["size"] / 2, box[0][1] if box else None, TOL, src, "the body wall")
    never(rows, "lever width", src, "not printed and drawn in no view; chosen, never checked")
    never(rows, "split between lever and body, neck of the lever, corner rounds, chamfers", src)


def _upper_hexagon(rows, part, planes, src, reference):
    v = part.values
    low = v["s"] + v["l1"]
    bottom, top = reach(planes, minus(X), -low), reach(planes, X, low + v["l2"])
    rows.num("L1 body face to the underside of the upper hexagon", v["l1"], None if bottom is None else -bottom - v["s"], TOL, src)
    rows.num("L2 height of the upper hexagon", v["l2"], None if None in (top, bottom) else top + bottom, TOL, src)
    across = hexagon(planes, v["sw1"])
    rows.num("SW1 upper hexagon across flats", v["sw1"], across, TOL, src)
    corners = None if across is None else across * 2 / math.sqrt(3)
    if reference:
        rows.gap("(D1) upper hexagon across corners", v["d1"], corners, src, "printed in parentheses, a reference that follows from SW1")
    else:
        rows.num("D1 upper hexagon across corners", v["d1"], corners, .1, src, "printed with one decimal; follows from SW1")


def _switch(rows, part, planes, box, src):
    v = part.values
    s, c = math.sin(SWING), math.cos(SWING)
    pivot = v["s"] + v["l1"] + v["l3"]
    over = reach(planes, (c, -s, 0), pivot * c + v["p"] / 2)
    under = reach(planes, (-c, s, 0), v["p"] / 2 - pivot * c)
    end = reach(planes, (s, c, 0), pivot * s + v["a"])
    at = None if None in (over, under) else (over - under) / (2 * c)
    rows.num("P lever, upper to lower face", v["p"], None if at is None else over + under, TOL, src, "15 degrees above the horizontal, toward +Y")
    sides = [reach(planes, n, v["p"] / 2) for n in (Z, minus(Z))]
    rows.num("P lever, side to side", v["p"], None if None in sides else sum(sides), TOL, src)
    rows.num("L3 underside of the upper hexagon to the pivot", v["l3"], None if at is None else at - v["s"] - v["l1"], TOL, src)
    arm = None if None in (at, end) else end - at * s
    rows.num("A pivot to the lever end", v["a"], arm, TOL, src)
    rows.num("L pin tip to the top of the lever swing", v["l"], None if arm is None else at + arm, TOL, src)
    rows.gap("(D) pivot axis to the lever corner", v["d"], box[1][1] if box else None, src, "printed as a reference; it follows from A, P and the swing")
    for name in ("neck and stem diameters, length of the stem", "fork: width, top, slot, cheeks and pivot pin", "corner rounds, chamfers, marks ON and OFF"):
        never(rows, name, src)


def _push(rows, part, planes, circles, src):
    v = part.values
    low = v["s"] + v["l1"]
    top = reach(planes, X, low + v["l3"])
    rows.num("(L3) underside of the upper hexagon to the pressed button", v["l3"], None if top is None else top - low, TOL, src, "a reference in parentheses")
    rows.num("D button rim", v["d"], ring_at(circles, low + v["l3"], v["d"]), TOL, src, "circle on the top face")
    rows.num("D3 plastic body on the upper hexagon", v["d3"], ring_at(circles, low + v["l2"], v["d3"]), TOL, src, "circle on the hexagon's top face")
    rows.gap("(L) with the button released", v["l"], None if top is None else top - v["s"] + v["s1"], src, "a reference; the button is drawn pressed, (S1) lower")
    for name in ("neck and shaft diameters", "height of the plastic body, of the button and of its rim", "chamfers"):
        never(rows, name, src)


def _plate(rows, part, body, planes, src):
    v = part.values
    side = v["plate_side"]
    s, plate, free = v["stroke"], tuple(side * c + 0.0 for c in Y), tuple(-side * c + 0.0 for c in Y)
    left = "left" if side > 0 else "right"
    other = "right" if side > 0 else "left"
    get = lambda n, want: reach(planes, n, want)
    rows.num("42 block height", v["block_h"], None if (d := get(X, s + v["block_h"])) is None else d - s, TOL, src)
    rows.num(f"6 pin axis to the free side of the block, on the {other}", v["pin_side"], get(free, v["pin_side"]), TOL, src, "pin down, seen from the knob")
    rows.num(f"20 plate edge, on the {left}", v["total_w"] - v["pin_side"], get(plate, v["total_w"] - v["pin_side"]), TOL, src, "20 less 6 from the pin axis")
    rows.num("12 block across: its wall above the plate", v["block_w"] - v["pin_side"], get(plate, v["block_w"] - v["pin_side"]), TOL, src, "12 less 6")
    rows.num(f"4 catch piece beyond the block, on the {other}", v["pin_side"] + v["catch_out"], get(free, v["pin_side"] + v["catch_out"]), TOL, src)
    back = get(minus(Z), v["pin_back"])
    rows.num("6 pin axis to the back face", v["pin_back"], back, TOL, src)
    for name, want in (("4 plate thickness", v["plate_t"]), ("12 block depth", v["block_t"]), ("6 collar in front of the block", v["block_t"] + v["collar_t"]),
                       ("34.5 back face to the knob front", v["total_t"])):
        front = get(Z, want - v["pin_back"])
        rows.num(name, want, None if None in (front, back) else front + back, TOL, src, "from the back face")
    round_z = [(2 * c["radius"], c["origin"][0] - s, c["origin"][1]) for c in hole_cylinders(body) if abs(c["axis"][2]) > .999999]
    low = v["hole_low"]
    holes = sorted((x, y) for d, x, y in round_z if abs(d - v["hole_d"]) <= TOL)
    rows.eq("2 holes of diameter 4.5", 2, len(holes), src)
    for name, i, x in (("lower", 0, low), ("upper", -1, low + v["hole_pitch"])):
        rows.num(f"{name} hole above the lower face", x, holes[i][0] if holes else None, TOL, src)
        rows.num(f"{name} hole from the pin axis, toward the plate", v["hole_off"], side * holes[i][1] if holes else None, TOL, src)
    rim = [(x, y) for d, x, y in round_z if abs(d - v["knob_d"]) <= TOL]
    rows.eq("knob rim of diameter 18", 1, len(rim), src)
    rows.num("28 lower face to the knob axis", v["knob_x"], rim[0][0] if rim else None, TOL, src)
    rows.num("knob axis from the pin axis", 0, rim[0][1] if rim else None, TOL, src)
    for name in ("round of the collar", "height, length and hook of the catch piece", "knob hub, shaft and rim thickness, finger under the hub",
                 "corners of the plate, chamfers, collar screws"):
        never(rows, name, src)


def evaluate(part, measurement, faces, edges, threads=()):
    """faces and edges: {body name: list}, bodies Main and, with a lock nut, Nut."""
    rows, v = Rows(), part.values
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(part.bodies), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    main, bbox = faces.get("Main", []), bodies.get("Main", {}).get("bbox")
    box = (bbox["min"], bbox["max"]) if bbox else None
    planes, circles = flats(main), rings(edges.get("Main", []))
    rows.num("pin tip at x = 0", 0, box[0][0] if box else None, TOL, src)
    _pin(rows, part, main, circles, src)
    if part.family == "plate":
        _plate(rows, part, main, planes, src)
        rows.eq("threads", 0, len(threads), src)
        return rows
    _body(rows, part, planes, circles, src)
    if part.family in ("lever", "fine"):
        _thread(rows, part, threads, "L1" if part.family == "fine" else "(L1)", src)
        _lever(rows, part, planes, box, src)
        nut, end = (("L2", "l2"), ("Sw", "sw")), v["s"] + v["l1"]
    else:
        _thread(rows, part, threads, None, src)
        _upper_hexagon(rows, part, planes, src, part.family == "push")
        _switch(rows, part, planes, box, src) if part.family == "switch" else _push(rows, part, planes, circles, src)
        nut, end = (("L4", "l4"), ("SW2", "sw2")), v["s"] + v["l1"]
    if part.nut:
        across = _nut(rows, part, faces.get("Nut", []), *nut, end, src)
        if part.family == "push":
            rows.gap("(D2) lock nut across corners", v["d2"], None if across is None else across * 2 / math.sqrt(3), src, "a reference that follows from SW2")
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
