"""Spec check of an inserted guide against MISUMI 2019 US pp.614, 610 and 618, their facing pages and p.608, read from data/ on its own (never the design's tables).

The rail lies along X from x = 0 with its underside at z = 0. The reference side is +Y, the product ID side -Y, so the LLC (left) end is
x = 0 and the RLC (right) end the other one. Every distance is measured between two faces or axes of the inserted bodies.
"""
from runtime.check import Rows, hole_cylinders, run_measure, uniq

TOL = .005
SCALED = "scaled from the drawing, not a printed dimension: never checked"
SIDES = (("reference side (+Y)", 1), ("product ID side (-Y)", -1))


def _planes(faces):
    return [(f["plane_normal"], f["centroid"]) for f in faces if f.get("plane_normal") and f.get("centroid")]


def _chamfers(faces):
    """Centroids of the 45 degree faces that run along X."""
    return [c for n, c in _planes(faces) if abs(n[0]) < 1e-6 and abs(abs(n[1]) - abs(n[2])) < 1e-6]


def _floors(faces, axis, low, high):
    """Heights of the horizontal faces centered on a vertical axis, between the underside and the top of the body."""
    return [c[2] for n, c in _planes(faces) if abs(n[2]) > .999 and low + TOL < c[2] < high - TOL
            and abs(c[0] - axis[0]) < TOL and abs(c[1] - axis[1]) < TOL]


def _walls(faces, axis, floor):
    """Diameters of the vertical walls around an axis: (those above the floor, those below it)."""
    above, below = [], []
    for f in faces:
        c = f.get("cylinder")
        if c and abs(c["axis"][2]) > .999 and abs(c["origin"][0] - axis[0]) < TOL and abs(c["origin"][1] - axis[1]) < TOL:
            (above if f["centroid"][2] > floor else below).append(2 * c["radius"])
    return above, below


def _vertical(faces):
    return sorted((h for h in hole_cylinders(faces) if abs(h["axis"][2]) > .999), key=lambda h: (h["origin"][0], h["origin"][1]))


def _single(values):
    values = uniq(values)
    return values[0] if len(values) == 1 else None


def _diff(a, b):
    return None if a is None or b is None else a - b


def edge_breaks(rows, name, leg, faces, box, top, src):
    """The two long chamfers on the top or bottom edges, each leg measured from the center of its face, and none on the other edges."""
    found = _chamfers(faces)
    rows.eq(f"{name}, number of chamfered long edges", 2, len(found), src)
    for side, sign in SIDES:
        here = [c for c in found if c[1] * sign > 0]
        c = here[0] if len(here) == 1 else None
        outer = box["max" if sign > 0 else "min"][1] if box else None
        edge = box["max" if top else "min"][2] if box else None
        across = 2 * sign * (outer - c[1]) if c and box else None
        upright = 2 * (edge - c[2] if top else c[2] - edge) if c and box else None
        rows.num(f"{name}, {side}, leg across", leg, across, TOL, src)
        rows.num(f"{name}, {side}, leg upright", leg, upright, TOL, src)


def check_rail(rows, part, box, faces, src):
    size = part.size
    lo, hi = (box["min"], box["max"]) if box else ([None] * 3, [None] * 3)
    length_src = src if not part.alteration else f"{src} and p.{part.page2}"
    rows.num("L rail length", part.rail_length, _diff(hi[0], lo[0]), TOL, length_src, "less the cut of LLC or RLC" if part.alteration in ("LLC", "RLC") else "")
    rows.num("rail start (LLC end) at x = 0", 0, lo[0], TOL, src)
    rows.num("rail underside at z = 0", 0, lo[2], TOL, src)
    rows.num("rail reference side face", size["W1"] / 2, hi[1], TOL, src, "W1 is centered on the mounting holes")
    rows.num("W1 rail width", size["W1"], _diff(hi[1], lo[1]), TOL, src)
    rows.num("H1 rail height", size["H1"], _diff(hi[2], lo[2]), TOL, src)
    edge_breaks(rows, "Ca rail bottom edges", size["Ca"], faces, box, False, src)

    bores = _vertical(faces)
    by_x = {}
    for bore in bores:
        x = next((k for k in by_x if abs(k - bore["origin"][0]) < TOL), bore["origin"][0])
        by_x.setdefault(x, []).append(bore)
    xs = sorted(by_x)
    count_src = src if part.end_left == size["G"] else "S4 2019 US p.608"
    rows.eq("M number of rail holes", part.holes, len(xs), count_src)
    rows.num("G at the LLC end (x = 0)", part.end_left, _diff(xs[0], lo[0]) if xs else None, TOL, length_src, "end face to the first hole axis")
    rows.num("G at the RLC end", part.end_right, _diff(hi[0], xs[-1]) if xs else None, TOL, length_src, "end face to the last hole axis")
    for i in range(part.holes - 1):
        rows.num(f"F hole pitch {i + 1}", size["F"], xs[i + 1] - xs[i] if i + 1 < len(xs) else None, TOL, src)
    for i in range(part.holes):
        here = by_x[xs[i]] if i < len(xs) else []
        name = f"rail hole {i + 1}"
        rows.num(f"{name}, on the center line", 0, _single([b["origin"][1] for b in here]) if here else None, TOL, src)
        radii = sorted(b["radius"] for b in here)
        floors = uniq(_floors(faces, here[0]["origin"], lo[2], hi[2])) if here and box else []
        if part.tapped:
            rows.num(f"{name}, MC thread {part.tapped} (nominal)", float(part.tapped[1:]), 2 * radii[0] if len(radii) == 1 else None, TOL, f"{part.source} 2019 US p.{part.page2}")
            rows.eq(f"{name}, MC is one through hole", 0, len(floors) if here else None, f"{part.source} 2019 US p.{part.page2}")
            continue
        above, below = _walls(faces, here[0]["origin"], floors[0]) if len(floors) == 1 else ([], [])
        rows.eq(f"{name}, walls", 2, len(radii), src, "the counterbore and the hole through its floor")
        rows.num(f"{name}, d1 below the counterbore floor", size["d1"], _single(below), TOL, src)
        rows.num(f"{name}, d2 above the counterbore floor", size["d2"], _single(above), TOL, src)
        rows.num(f"{name}, h from the top face", size["h"], _diff(hi[2], floors[0]) if len(floors) == 1 else None, TOL, src,
                 "one floor only: the smaller hole goes through")


def check_block(rows, part, name, boxes, faces, rail, src):
    size = part.size
    body, start, end = boxes
    lo, hi = (body["min"], body["max"]) if body else ([None] * 3, [None] * 3)
    rlo, rhi = (rail["min"], rail["max"]) if rail else ([None] * 3, [None] * 3)
    rows.num(f"{name} H, rail underside to block top", size["H"], _diff(hi[2], rlo[2]), TOL, src)
    rows.num(f"{name} K, block top to block underside", size["K"], _diff(hi[2], lo[2]), TOL, src)
    rows.num(f"{name} W", size["W"], _diff(hi[1], lo[1]), TOL, src)
    rows.num(f"{name} W2, reference side (+Y)", size["W2"], _diff(hi[1], rhi[1]), TOL, src, "block side face to rail side face")
    rows.num(f"{name} W2, product ID side (-Y)", size["W2"], _diff(rlo[1], lo[1]), TOL, src, "block side face to rail side face")
    rows.num(f"{name} L2, metal body without end caps", size["L2"], _diff(hi[0], lo[0]), TOL, src)
    rows.num(f"{name} L1, with end caps", size["L1"], end["max"][0] - start["min"][0] if start and end else None, TOL, src)
    rows.num(f"{name} end cap joins the body at its start", 0, _diff(start["max"][0], lo[0]) if start else None, TOL, src)
    rows.num(f"{name} end cap joins the body at its end", 0, _diff(end["min"][0], hi[0]) if end else None, TOL, src)
    rows.num(f"{name} L2 centered in L1", 0, (start["min"][0] + end["max"][0] - lo[0] - hi[0]) / 2 if start and end and body else None, TOL, src, "as drawn")
    edge_breaks(rows, f"{name} Cb top edges", size["Cb"], faces, body, True, src)
    for label, cap in (("start", start), ("end", end)):
        inside = bool(cap and body) and cap["min"][1] >= lo[1] - TOL and cap["max"][1] <= hi[1] + TOL and cap["max"][2] <= hi[2] + TOL and cap["min"][2] >= lo[2] - TOL
        rows.true(f"{name} end cap at its {label} stays inside W and K", inside, src, "as drawn")
        rows.gap(f"{name} end cap at its {label}, width", part.scaled["cap_width"], _diff(cap["max"][1], cap["min"][1]) if cap else None, src, SCALED)
        rows.gap(f"{name} end cap at its {label}, below the block top", part.scaled["cap_step"], _diff(hi[2], cap["max"][2]) if cap else None, src, SCALED)

    threads = _vertical(faces)
    rows.eq(f"{name} number of mounting threads", 4 if size["C"] else 2, len(threads), src, "" if size["C"] else "one on each side, in the middle")
    middle = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2) if body else (None, None)
    for end_name, sx in ((("LLC end", -1), ("RLC end", 1)) if size["C"] else (("middle", 0),)):
        for side, sy in SIDES:
            label = f"{name} thread, {end_name}, {side}"
            near = [t for t in threads if body and (t["origin"][1] - middle[1]) * sy > 0 and (not sx or (t["origin"][0] - middle[0]) * sx > 0)]
            t = near[0] if len(near) == 1 else None
            rows.num(f"{label}, B/2 from the middle", size["B"] / 2, (t["origin"][1] - middle[1]) * sy if t else None, TOL, src)
            rows.num(f"{label}, C/2 from the middle" if sx else f"{label}, middle of the block", (size["C"] or 0) / 2,
                     (t["origin"][0] - middle[0]) * (sx or 1) if t else None, TOL, src)
            rows.num(f"{label}, {size['S']} (nominal)", float(size["S"][1:]), 2 * t["radius"] if t else None, TOL, src)
            floors = uniq(_floors(faces, t["origin"], lo[2], hi[2])) if t else []
            if size["S_depth"] is None:
                rows.eq(f"{label}, goes through", 0, len(floors) if t else None, src, "no depth is printed; both views draw it from the top face to the underside")
                continue
            opens_up = len(floors) == 1 and not _walls(faces, t["origin"], floors[0])[1]
            rows.num(f"{label}, l from the top face", size["S_depth"], _diff(hi[2], floors[0]) if opens_up else None, TOL, src)


def evaluate(part, bodies, faces):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    boxes = {b["name"]: b.get("bbox") for b in bodies}
    expected = ["Rail"] + [f"{kind} {i + 1}{end}" for i in range(part.blocks) for kind, end in (("Block", ""), ("End cap", " start"), ("End cap", " end"))]
    rows.eq("bodies", len(expected), len(bodies), src, "rail, and a metal body with two end caps per block")
    rows.true("every body is closed", bodies and all(b.get("closed", True) for b in bodies), src)
    check_rail(rows, part, boxes.get("Rail"), faces.get("Rail", []), src)
    rail, previous = boxes.get("Rail"), None
    for i in range(part.blocks):
        own = [boxes.get(n) for n in expected[1 + 3 * i:4 + 3 * i]]
        check_block(rows, part, f"block {i + 1}", own, faces.get(f"Block {i + 1}", []), rail, src)
        first, last = own[1] and own[1]["min"][0], own[2] and own[2]["max"][0]
        limit = previous if i else rail and rail["min"][0]
        rows.true(f"block {i + 1} is on the rail and clear of its neighbor", None not in (first, last, limit) and first >= limit - TOL
                  and last <= rail["max"][0] + TOL, src, "the position along the rail is an illustration")
        previous = last
    volume = {b["name"]: b.get("volume_mm3") for b in bodies}
    rows.gap("block mass, kg (volume in mm3 shown)", part.size["block_kg"], volume.get("Block 1"), src,
             "end caps, balls and raceways are not modeled and no density is printed; the volume is no mass check")
    rows.gap("rail mass, kg/m (volume in mm3 shown)", part.size["rail_kgm"], volume.get("Rail"), src,
             "the ball grooves are drawn without dimensions and not modeled, and no density is printed; the volume is no mass check")
    return rows


def check(part, design, out):
    names = ["Rail"] + [f"Block {i + 1}" for i in range(part.blocks)]
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}]
                         + [{"command": "model.faces", "params": {"body": n}} for n in names], out, "miniature-guide")
    replies = [r[0] if isinstance(r, list) else r for r in result[1:]]
    return evaluate(part, result[0]["bodies"], {n: r.get("faces", []) for n, r in zip(names, replies)})
