"""Spec check of an inserted post clamp against MISUMI 2019 US pp.2270 and 2271, read from data/ (never the design's tables).

Every letter is measured on the feature its lines end at on the page, with its side.

Anti-rotation clamp (p.2270, front view: right +X, up +Y, toward the reader +Z; the origin is the middle of the shaft bore):
  D bore along Z    E left end to the bore axis    P bore axis to the right end    B up and down    C front to back
  d1 bore of the clamp piece, F LEFT of the bore axis, open at the BOTTOM    2-M in the RIGHT end, S apart up and down, thread M x 2 deep
  H top of the block to the top of the knurled screw, which is on TOP    D2 its head    D1 post flat to the opposite side; the flat faces LEFT

Square-bore clamp (p.2271, upper view: the same directions; the origin is the middle of the left bore):
  D square bore along Z at the left    second bore along Y, F to the right    2 left slit in the middle of B    W right slit in the middle of C
  H bore axis to the clamp screws, outward    left screws: M above the slit (+Y), d below    right screws: d in front (+Z), M behind (-Z)
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = .005
NOISE = 1e-6                   # a size exactly on a printed limit passes
X, Y, Z = 0, 1, 2
BLOCK, PIECE, KNOB, POST, CLAMP = "Clamp block", "Clamp piece", "Knurled screw", "Post", "Clamp"


def disk(diameter):
    return math.pi * diameter ** 2 / 4


# ---- measured features ----

def planes(faces, axis=None, sign=0):
    """Centroids of the flat faces, or of those whose outward normal is this direction."""
    out = []
    for f in faces:
        if f.get("surface_type") != "plane" or not f.get("centroid"):
            continue
        normal = f.get("plane_normal") or [0, 0, 0]
        if axis is None or normal[axis] * sign > .9999:
            out.append(f["centroid"])
    return out


def cylinders(faces, axis):
    """(diameter, a point of the axis, face centroid) of every cylindrical face along this axis."""
    out = []
    for f in faces:
        c = f.get("cylinder")
        if c and abs(c["axis"][axis]) > .9999:
            out.append((2 * c["radius"], c["origin"], f.get("centroid")))
    return out


def level(points, axis):
    """The one coordinate all these points share; None when there is none or more than one."""
    values = [p[axis] for p in points]
    return values[0] if values and max(values) - min(values) < TOL / 5 else None


def single(values):
    return values[0] if values and max(values) - min(values) < TOL / 5 else None


def ranges(threads, axis):
    """(designation, axis point, low, high) of the threads along this axis; start and end count along the thread's own axis."""
    out = []
    for t in threads:
        if abs(t["axis"][axis]) > .9999:
            ends = sorted(t["axis_point"][axis] + t["axis"][axis] * t[k] for k in ("start", "end"))
            out.append((t.get("designation"), t["axis_point"], *ends))
    return out


def near(items, place, at):
    """The items whose place is `at` (two coordinates), within 0.02 mm."""
    return [i for i in items if math.dist(place(i), at) < .02]


def bounds(body):
    box = (body or {}).get("bbox") or {}
    return box.get("min") or [None] * 3, box.get("max") or [None] * 3


def limits(rows, name, pair, got, src):
    low, high = pair
    rows.num(name, (low + high) / 2, got, (high - low) / 2 + NOISE, src, f"printed limits {low:.6g} to {high:.6g} mm")


def stated(rows, pairs, src):
    for name, value in pairs:
        rows.rows.append((GAP, name, value, "-", "", src, "DECLARED GAP: printed or stated, not geometry; never checked"))


# ---- volumes, from the letters ----

def crossing(bore, pin, pin_x, top, steps=4000):
    """Volume shared by the shaft bore (along Z) and the clamp piece bore (along Y, axis at pin_x, from far below up to y = top)."""
    big, r, total = bore / 2, pin / 2, 0.0
    for i in range(steps):
        turn = -math.pi / 2 + (i + .5) * math.pi / steps
        x = pin_x + r * math.sin(turn)
        if abs(x) < big:
            half = math.sqrt(big * big - x * x)
            total += 2 * (r * math.cos(turn)) ** 2 * max(0.0, min(top, half) + half)
    return total * math.pi / steps


def block_volume(a, b, c, bore, pin, pin_x, depth, pilot, tap_depth):
    return a * b * c - disk(bore) * c - disk(pin) * depth + crossing(bore, pin, pin_x, depth - b / 2) - 2 * disk(pilot) * tap_depth


def post_volume(d, flat, length):
    r = d / 2
    return length * (disk(d) - (r * r * math.acos(flat / r) - flat * math.sqrt(r * r - flat * flat)))


def clamp_volume(a, b, c, e, left, right, is_round, slit, w, clear, pilot, screws):
    volume = a * b * c - left * left * c - (e - left / 2) * slit * c
    if is_round:
        r = right / 2
        volume -= disk(right) * b + b * (e * w - (w / 2 * math.sqrt(r * r - w * w / 4) + r * r * math.asin(w / 2 / r)))
    else:
        volume -= right * right * b + (e - right / 2) * w * b
    return volume - screws * (disk(clear) + disk(pilot)) * ((b - slit) / 2 + (c - w) / 2)


# ---- the anti-rotation clamp ----

def _block(rows, part, body, faces, threads, src):
    s, (lo, hi) = part.spec, bounds(body)
    for name, want, got in (("E left end to the bore axis", -s["E"], lo[X]), ("P bore axis to the right end", s["P"], hi[X]),
                            ("B bottom of the block", -s["B"] / 2, lo[Y]), ("B top of the block", s["B"] / 2, hi[Y]),
                            ("C back of the block", -s["C"] / 2, lo[Z]), ("C front of the block", s["C"] / 2, hi[Z])):
        rows.num(name, want, got, TOL, src)
    rows.num("A end to end", s["A"], hi[X] - lo[X] if body else None, TOL, src)
    bore = cylinders(faces, Z)
    rows.num("D shaft bore", s["D"], single([c[0] for c in bore]), TOL, src)
    rows.num("D bore axis: from left to right", 0, single([c[1][X] for c in bore]), TOL, src, "E and P start here")
    rows.num("D bore axis: middle of B", 0, single([c[1][Y] for c in bore]), TOL, src)
    pin = cylinders(faces, Y)
    rows.num("d1 bore of the clamp piece", s["d1"], single([c[0] for c in pin]), TOL, src)
    rows.num("F: d1 is left of the bore axis", -s["F"], single([c[1][X] for c in pin]), TOL, src)
    rows.num("d1 bore: middle of C", 0, single([c[1][Z] for c in pin]), TOL, src)
    floor = level([p for p in planes(faces, Y, -1) if lo[Y] is not None and p[Y] > lo[Y] + TOL], Y)
    rows.true("d1 bore: open at the bottom, blind at the top", floor is not None and hi[Y] is not None and floor < hi[Y] - TOL, src,
              "its end wall faces down")
    depth = None if floor is None else floor - lo[Y]
    rows.gap("depth of the d1 bore", s["bore_depth"], depth, src, "scaled from the drawing, not printed; never checked")

    taps = cylinders(faces, X)
    floors = [p for p in planes(faces, X, 1) if hi[X] is not None and p[X] < hi[X] - TOL]
    rows.eq("2-M: tapped holes in the right end", 2, len({(round(c[1][Y], 2) + 0.0, round(c[1][Z], 2) + 0.0) for c in taps}), src)
    found, drilled = ranges(threads, X), []
    for name, y in (("upper", s["S"] / 2), ("lower", -s["S"] / 2)):
        at = (y, 0)
        holes, mine = near(taps, lambda c: c[1][1:], at), near(found, lambda t: t[1][1:], at)
        rows.true(f"S / 2: {name} tapped hole in the middle of C", bool(holes), src, f"y {y:g}, z 0")
        rows.eq(f"{name} tapped hole: M", f"M{s['M']}", ", ".join(str(t[0]) for t in mine), src)
        rows.num(f"{name} tapped hole: thread starts at the right end", s["P"], mine[0][3] if len(mine) == 1 else None, .01, src)
        rows.num(f"{name} tapped hole: M x 2 thread depth", part.thread_depth, mine[0][3] - mine[0][2] if len(mine) == 1 else None, .01, src)
        end = level(near(floors, lambda p: p[1:], at), X)
        rows.true(f"{name} tapped hole: drilled at least as deep as the thread", end is not None and end <= s["P"] - part.thread_depth + TOL, src)
        rows.gap(f"{name} tapped hole: end of the tap drill from the right end", part.thread_depth, None if end is None else s["P"] - end, src,
                 "no depth is printed for the drill; drawn flat at the thread depth; never checked")
        drilled.append(None if end is None else s["P"] - end)
        rows.gap(f"{name} tapped hole: tap drill", part.pilot, single([c[0] for c in holes]), "S2 2019 US p.2409",
                 "thread size less the coarse pitch; not printed on p.2270, never checked")
    rows.eq("threads in all", 2, len(threads), src)
    pilot = single([c[0] for c in taps])
    drill = single([v for v in drilled if v is not None]) if None not in drilled else None
    if None not in (depth, pilot, drill):
        want = block_volume(s["A"], s["B"], s["C"], s["D"], s["d1"], -s["F"], depth, pilot, drill)
        rows.num("block volume", want, body.get("volume_mm3"), want * 1e-5, src, "from the printed letters, with the measured d1 depth and tap drill and its depth")
    else:
        rows.num("block volume", 0, None, 0, src, "the bores were not found")
    return floor


def _piece(rows, part, body, faces, floor, src):
    s, (lo, hi) = part.spec, bounds(body)
    pin = cylinders(faces, Y)
    rows.gap("clamp piece: diameter", s["d1"], single([c[0] for c in pin]), src, "not printed: drawn as wide as its bore d1; never checked")
    rows.num("clamp piece: F left of the bore axis", -s["F"], single([c[1][X] for c in pin]), TOL, src)
    rows.num("clamp piece: middle of C", 0, single([c[1][Z] for c in pin]), TOL, src)
    flat = level(planes(faces, X, 1), X)
    rows.true("clamp piece: its flat faces the post, on the right of the piece", flat is not None and -s["F"] < flat < 0, src)
    rows.gap("clamp piece: its flat on the post side", -part.flat, flat, src, "chosen in contact with the flat of the post; never checked")
    rows.true("clamp piece: inside its bore", floor is not None and hi[Y] is not None and hi[Y] <= floor + NOISE and lo[Y] >= -s["B"] / 2 - NOISE, src)
    rows.gap("clamp piece: length", s["piece_l"], hi[Y] - lo[Y] if body else None, src, "scaled from the drawing, not printed; never checked")
    rows.gap("clamp piece: its lower end", -s["B"] / 2, lo[Y], src, "chosen flush with the block; it moves with the screw; never checked")


def _knob(rows, part, body, faces, src):
    s, (lo, hi) = part.spec, bounds(body)
    base = s["B"] / 2
    around = cylinders(faces, Y)
    rows.num("H: knurled screw starts at the top of the block", base, lo[Y], TOL, src)
    rows.num("H: top of the knurled screw above the block", base + s["H"], hi[Y], TOL, src)
    rows.num("D2 knurled head", s["D2"], max((c[0] for c in around), default=None), TOL, src)
    rows.num("knurled screw: F left of the bore axis", -s["F"], single([c[1][X] for c in around]), TOL, src)
    rows.num("knurled screw: middle of C", 0, single([c[1][Z] for c in around]), TOL, src)
    rows.gap("neck under the knurled head: diameter", s["neck_d"], min((c[0] for c in around), default=None), src,
             "scaled from the drawing, not printed; never checked")
    step = [p[Y] for p in planes(faces, Y, -1) if lo[Y] is not None and p[Y] > lo[Y] + TOL]
    rows.gap("neck under the knurled head: height", s["neck_h"], step[0] - lo[Y] if len(step) == 1 else None, src,
             "scaled from the drawing, not printed; never checked")


def _post(rows, part, body, faces, src):
    s, (lo, hi) = part.spec, bounds(body)
    bar, flat = cylinders(faces, Z), level(planes(faces, X, -1), X)
    rows.num("post: D", s["D"], single([c[0] for c in bar]), TOL, src)
    for name, axis in (("from left to right", X), ("up and down", Y)):
        rows.num(f"post: in the shaft bore, {name}", 0, single([c[1][axis] for c in bar]), TOL, src)
    rows.num("post: L", part.length, hi[Z] - lo[Z] if body else None, TOL, src)
    rows.num("post: D1, its left flat to the opposite side", s["D1"], hi[X] - flat if flat is not None and hi[X] is not None else None, TOL, src)
    rows.eq("post: flat faces (two ends and one flat)", 3, len(planes(faces)), src)
    want = post_volume(s["D"], part.flat, part.length)
    rows.num("post: volume", want, (body or {}).get("volume_mm3"), want * 1e-5, src, "one flat over the whole length")
    rows.gap("post: middle of its length", 0, (hi[Z] + lo[Z]) / 2 if body else None, src, "chosen: the page prints no place on the post; never checked")


def _parallel(rows, part, bodies, faces, threads, src):
    floor = _block(rows, part, bodies.get(BLOCK), faces.get(BLOCK, []), threads, src)
    _piece(rows, part, bodies.get(PIECE), faces.get(PIECE, []), floor, src)
    _knob(rows, part, bodies.get(KNOB), faces.get(KNOB, []), src)
    if part.post:
        _post(rows, part, bodies.get(POST), faces.get(POST, []), src)
    pairs = [("material and surface of the clamp", f"{part.kind['material']}, {part.kind['surface']}")]
    if part.post:
        pairs.append(("material and surface of the post", f"{part.kind['post_material']}, {part.kind['post_surface']}"))
    stated(rows, pairs + [("knurl, screw inside the block, edge breaks", "not modeled"), ("fits D H7 and g6, D1 0/-0.1, d1 and F +0.1/0", "nominal")], src)


# ---- the square-bore clamp ----

def _square_bore(rows, part, faces, name, axis, center, side, src):
    """A square bore: walls across X and across `axis`. `side` (-1 left, +1 right) is where its slit opens."""
    s = part.spec
    reach = s["F"] / 2
    here = lambda p: abs(p[X] - center) < reach
    across = {}
    for label, along, middle in (("left to right", X, center), ("across", axis, 0)):
        # Inner walls look at the bore: the wall on the high side has its normal down, the one on the low side up.
        high = [p for p in planes(faces, along, -1) if here(p) and p[along] > middle]
        low = [p for p in planes(faces, along, 1) if here(p) and p[along] < middle]
        if along == axis:                                      # the slit walls look the same way; they lie beside the bore
            high, low = ([p for p in g if (p[X] - center) * side < s["D"] / 4] for g in (high, low))
        a, b = level(low, along), level(high, along)
        across[label] = b - a if a is not None and b is not None else None
        limits(rows, f"D {name} square bore, {label}", part.bore_limits, across[label], src)
        what = "F: left bore axis to the right bore axis" if along == X and center else f"{name} square bore: middle, {label}"
        rows.num(what, middle, (a + b) / 2 if across[label] is not None else None, TOL, src)
    return across["left to right"]


def _slit(faces, axis, center, side, nominal):
    """(low wall, high wall) of a slit open to the left (side -1) or right end."""
    beside = lambda p: (p[X] - center) * side > nominal / 2 - TOL
    return (level([p for p in planes(faces, axis, 1) if beside(p) and p[axis] < 0 and abs(p[axis]) < nominal / 3], axis),
            level([p for p in planes(faces, axis, -1) if beside(p) and p[axis] > 0 and abs(p[axis]) < nominal / 3], axis))


def _screws(rows, part, faces, threads, spec, src):
    """The clamp screws of one end: `along` the screws' axis, `beside` the direction of S, `tapped` the side of the slit with the thread."""
    name, along, beside, x, tapped, inner, outer = spec
    s = part.spec
    sides = {(Y, 1): "above the slit", (Y, -1): "below the slit", (Z, 1): "in front of the slit", (Z, -1): "behind the slit"}
    holes = [c for c in cylinders(faces, along) if abs(c[1][X] - x) < s["H"] / 2]
    places = sorted({round(c[1][beside], 2) + 0.0 for c in holes})
    rows.eq(f"{name} clamp screws", s["screws"], len(places), src, "S is - for D 10 and 12: one screw")
    rows.num(f"H: {name} clamp screws, outward from the bore axis", x, single([c[1][X] for c in holes]), TOL, src)
    pilots = []
    for want in ([0] if s["screws"] == 1 else [-s["S"] / 2, s["S"] / 2]):
        tag = f"{name} clamp screw at {'XYZ'[beside].lower()} {want:g}"
        mine = [c for c in holes if abs(c[1][beside] - want) < .02]
        rows.true(f"{tag}: S / 2 from the middle", bool(mine), src)
        clear = [c[0] for c in mine if c[2] and c[2][along] * tapped < 0]
        drill = [c[0] for c in mine if c[2] and c[2][along] * tapped > 0]
        rows.num(f"{tag}: clearance hole d {sides[along, -tapped]}", s["d"], single(clear), TOL, src)
        rows.gap(f"{tag}: tap drill {sides[along, tapped]}", part.pilot, single(drill), "S2 2019 US p.2409",
                 "thread size less the coarse pitch; not printed on p.2271, never checked")
        pilots += drill
        found = [t for t in ranges(threads, along) if math.dist((t[1][X], t[1][beside]), (x, want)) < .02]
        rows.eq(f"{tag}: M", f"M{s['M']}", ", ".join(str(t[0]) for t in found), src)
        low, high = sorted((tapped * inner, tapped * outer)) if inner is not None else (None, None)
        got = found[0][2:] if len(found) == 1 else (None, None)
        rows.true(f"{tag}: thread {sides[along, tapped]}, from the slit to the outside",
                  low is not None and got[0] is not None and abs(got[0] - low) < .01 and abs(got[1] - high) < .01, src)
    return single(pilots)


def _square(rows, part, body, faces, threads, src):
    s, (lo, hi) = part.spec, bounds(body)
    for name, want, got in (("E left end to the left bore axis", -s["E"], lo[X]), ("F + E left bore axis to the right end", s["F"] + s["E"], hi[X]),
                            ("B bottom", -s["B"] / 2, lo[Y]), ("B top", s["B"] / 2, hi[Y]),
                            ("C back", -s["C"] / 2, lo[Z]), ("C front", s["C"] / 2, hi[Z])):
        rows.num(name, want, got, TOL, src)
    rows.num("A end to end", s["A"], hi[X] - lo[X] if body else None, TOL, src)
    left = _square_bore(rows, part, faces, "left", Y, 0, -1, src)
    pipes = [c for c in cylinders(faces, Y) if abs(c[1][X] - s["F"]) < s["H"] / 2]
    rows.eq("round bore through B on the right", "yes" if part.round else "no", "yes" if pipes else "no", src)
    if part.round:
        right = single([c[0] for c in pipes])
        limits(rows, "D1 round bore", part.round_limits, right, src)
        rows.num("F: left bore axis to the round bore axis", s["F"], single([c[1][X] for c in pipes]), TOL, src)
        rows.num("round bore: middle of C", 0, single([c[1][Z] for c in pipes]), TOL, src)
    else:
        right = _square_bore(rows, part, faces, "right", Z, s["F"], 1, src)
    low, high = _slit(faces, Y, 0, -1, s["D"])
    rows.num("2: left slit, lower wall", -part.slit / 2, low, TOL, src, "in the middle of B, open to the left end")
    rows.num("2: left slit, upper wall", part.slit / 2, high, TOL, src)
    back, front = _slit(faces, Z, s["F"], 1, s["D"])
    width = front - back if front is not None and back is not None else None
    rows.true("W: right slit in the middle of C, open to the right end", width is not None and abs(front + back) < TOL, src)
    rows.gap("W: width of the right slit", s["W"], width, src, "marked W without a number; scaled from the drawing, never checked")
    pilots = [_screws(rows, part, faces, threads, ("left", Y, Z, -s["H"], 1, part.slit / 2, s["B"] / 2), src),
              _screws(rows, part, faces, threads, ("right", Z, Y, s["F"] + s["H"], -1, front, s["C"] / 2), src)]
    rows.eq("threads in all", 2 * s["screws"], len(threads), src)
    pilot = single([p for p in pilots if p is not None])
    if None in (left, right, width, pilot):
        rows.num("volume", 0, None, 0, src, "a bore, slit or screw hole was not found")
    else:
        want = clamp_volume(s["A"], s["B"], s["C"], s["E"], left, right, part.round, part.slit, width, s["d"], pilot, s["screws"])
        rows.num("volume", want, body.get("volume_mm3"), want * 1e-5, src, "from the printed letters, with the measured bores, W and tap drill")
    stated(rows, [("material and surface", f"{part.kind['material']}, {part.kind['surface']}"), ("accessories, not modeled", part.kind["accessories"]),
                  ("squareness 0.05, F +-0.2, edge breaks", "nominal")], src)


# ---- entry ----

def body_names(part):
    if part.family == "square":
        return [CLAMP]
    return [BLOCK, PIECE, KNOB] + ([POST] if part.post else [])


def evaluate(part, measurement, faces, threads):
    """`faces`: body name -> model.faces reply list; `threads`: the model.threads reply list."""
    rows, src = Rows(), f"{part.source} 2019 US p.{part.page}"
    found = measurement.get("bodies", [])
    rows.eq("closed bodies", ", ".join(sorted(body_names(part))), ", ".join(sorted(str(b.get("name")) for b in found if b.get("closed"))), src)
    rows.eq("bodies in all", len(body_names(part)), len(found), src)
    bodies = {b.get("name"): b for b in found}
    if part.family == "square":
        _square(rows, part, bodies.get(CLAMP), faces.get(CLAMP, []), threads, src)
    else:
        _parallel(rows, part, bodies, faces, threads, src)
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    names = body_names(part)
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}]
    commands += [{"command": "model.faces", "params": {"body": name}} for name in names]
    result = run_measure(design, commands, out, "post-clamp")
    faces = {name: _reply(result[2 + i], "faces") for i, name in enumerate(names)}
    return evaluate(part, result[0], faces, _reply(result[1], "threads"))
