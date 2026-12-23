"""Spec check of an inserted knurled knob or handwheel against MISUMI 2019 US pp.3210 and 3211, read from data/ (never the design's tables).

Frame: the axis is X, the outer face of the head or rim is at x = 0 and the boss points to +X. For a handwheel +Z is the side of the set
screw (the top of the page), the handle is at -Z and in front of the rim (x below 0); +Y is the right side of the view from the boss end:
the second HC set screw and the M1 thread are there, the head of the clamp screw is at -Y. Every letter is measured on the feature its
extension lines end at. Knurls, edge chamfers and rounds are drawn without a size and are declared gaps.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 2e-3


def near(a, b, tol=TOL):
    return a is not None and b is not None and abs(a - b) <= tol


def circles(edges, axis, center=(0.0, 0.0)):
    """(radius, station) of every circular edge or arc around the line along `axis` through `center` (its two other coordinates)."""
    others, out = [i for i in range(3) if i != axis], []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < TOL:
            continue
        radii = [math.dist([p[i] for i in others], center) for p in points]
        stations = [p[axis] for p in points]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def ends(rings, diameter):
    """The first and the last station of the circles of this diameter."""
    found = [s for r, s in rings if abs(r - diameter / 2) < TOL]
    return (min(found), max(found)) if found else (None, None)


def minus(a, b):
    return None if a is None or b is None else a - b


def drilled(faces, axis, center, under):
    """Radii under `under`/2 of the cylinders along `axis` through `center` (its two other coordinates)."""
    others = [i for i in range(3) if i != axis]
    return [c["radius"] for c in hole_cylinders(faces) if abs(c["axis"][axis]) > .999999
            and math.dist([c["origin"][i] for i in others], center) < TOL and 2 * c["radius"] < under - TOL]


def planes(faces, axis):
    """Centroids of the flat faces across `axis`."""
    return [f["centroid"] for f in faces if f.get("surface_type", "plane") == "plane" and f.get("plane_normal") and f.get("centroid")
            and abs(f["plane_normal"][axis]) > .999999]


def reach(thread, axis):
    return sorted(thread["axis_point"][axis] + thread["axis"][axis] * thread[k] for k in ("start", "end"))


def threads_on(threads, axis, center):
    others = [i for i in range(3) if i != axis]
    return [t for t in threads if abs(t["axis"][axis]) > .999999 and math.dist([t["axis_point"][i] for i in others], center) < TOL]


def radial_tap(rows, label, m, axis, center, outside, faces, threads, src):
    """A set screw thread that runs from the outside of the boss, on the positive side of `axis`, into the bore."""
    rows.true(f"{label}: hole at its printed place", bool(drilled(faces, axis, center, m)), src, "under M; the drill size is not printed")
    found = threads_on(threads, axis, center)
    rows.eq(f"{label}: thread", f"M{m}", ", ".join(t.get("designation", "") for t in found), src)
    span = reach(found[0], axis) if len(found) == 1 else [None, None]
    rows.true(f"{label}: on its side, inside the boss wall", None not in span and span[0] > -TOL and span[1] <= outside + .01
              and span[1] > outside / 2, src, "the page names the side")


def box_of(body):
    box = (body or {}).get("bbox") or {}
    return box.get("min") or [None] * 3, box.get("max") or [None] * 3


def knob_rows(rows, part, body, faces, edges, threads, src):
    row, m = part.size, part.size["M"]
    low, high = box_of(body)
    rings = circles(edges, 0)
    boss = row["H"] if part.stepped else row["T"]
    seat = row["H"] if part.stepped else row["A"]
    rows.num("outer face at x = 0", 0, low[0], TOL, src)
    for axis in (1, 2):
        rows.num(f"D head diameter ({'XYZ'[axis]})", row["D"], minus(high[axis], low[axis]), TOL, src, "knurl not modeled")
    head = ends(rings, row["D"])
    rows.num("D head starts at the outer face", 0, head[0], TOL, src)
    rows.num("A head thickness", row["A"], head[1], TOL, src)
    step = ends(rings, row["d"])
    if not part.length or part.stepped:
        rows.num(f"{'H' if part.stepped else 'T'} outer face to the end of the boss", boss, step[1], TOL, src, "the boss of diameter d")
        rows.num("boss length behind the head", boss - row["A"], minus(step[1], head[1]), TOL, src,
                 "printed S" if part.stepped else "printed T less A")
        rows.num("d boss starts at the back of the head", row["A"], step[0], TOL, src)
    else:
        rows.true("no boss: the stud starts at the back of the head", step[0] is None, src)
    own = threads_on(threads, 0, (0.0, 0.0))
    rows.eq("M thread on the axis", f"M{m}", ", ".join(t.get("designation", "") for t in own), src)
    span = reach(own[0], 0) if len(own) == 1 else [None, None]
    if part.length:
        stud = ends(rings, m)
        rows.num("M stud starts at the seat", seat, stud[0], TOL, src, "the end of the boss" if part.stepped else "the back of the head")
        rows.num("L stud length outside the seat", part.length, minus(stud[1], seat), TOL, src)
        rows.num("overall length", seat + part.length, high[0], TOL, src)
        rows.num("l, seat to the start of the thread", row["l"], minus(span[0], seat), .01, src)
        rows.num("thread ends at the stud end", seat + part.length, span[1], .01, src)
        rows.true("no hole on the axis", not drilled(faces, 0, (0.0, 0.0), m), src)
    else:
        rows.num("overall length", boss, high[0], TOL, src)
        bore = drilled(faces, 0, (0.0, 0.0), m)
        rows.eq("one tapped hole on the axis", 1, len(bore), src)
        hole = ends(rings, 2 * bore[0]) if len(bore) == 1 else (None, None)
        for name, want, got, thread in (("outer face", 0, hole[0], span[0]), ("boss end", boss, hole[1], span[1])):
            rows.num(f"tapped hole is open at the {name}", want, got, TOL, src, "a through hole")
            rows.num(f"thread reaches the {name}", want, thread, .01, src)
    if part.side_m:
        radial_tap(rows, "MC set screw", part.side_m, 2, (row["H"] - row["S"] / 2, 0.0), row["d"] / 2, faces, threads, src)
    rows.eq("threads in all", 2 if part.side_m else 1, len(threads), src)


def square_rows(rows, part, faces, edges, total, src):
    half = math.sqrt(.5)
    flats = [f for f in faces if f.get("surface_type", "plane") == "plane" and f.get("plane_normal") and f.get("centroid")
             and abs(f["plane_normal"][0]) < 1e-6]
    away = lambda f: abs(sum(n * c for n, c in zip(f["plane_normal"], f["centroid"])))
    sides = [away(f) for f in flats if near(abs(f["plane_normal"][1]), half, 1e-6)]
    # A set screw hole cuts the top corner flat in two: one corner for each place, not for each face.
    places = {(round(f["plane_normal"][1], 3) + 0.0, round(f["plane_normal"][2], 3) + 0.0, round(away(f), 3)): away(f)
              for f in flats if abs(f["plane_normal"][1]) < 1e-6 or abs(f["plane_normal"][2]) < 1e-6}
    corners = list(places.values())
    rows.eq("square hole: four sides at 45 degrees", 4, len(sides), src, "corners up, down, left and right, as drawn")
    for i, value in enumerate(sides):
        rows.num(f"SC across the flats, side {i + 1}", part.square, 2 * value, TOL, src)
    rows.eq("C at four corners", 4, len(corners), src)
    for i, value in enumerate(corners):
        rows.num(f"C leg along the side, corner {i + 1}", part.corner, part.square - value / half, .005, src)
    lines = {}
    for e in edges:
        if e.get("start") and e.get("end") and math.dist(e["start"][1:], e["end"][1:]) < TOL and abs(e["start"][0] - e["end"][0]) > TOL:
            key = tuple(round(v, 3) + 0.0 for v in e["start"][1:])
            lines.setdefault(key, []).extend((e["start"][0], e["end"][0]))
    rows.true("square hole through from face to face", sum(near(min(v), 0) and near(max(v), total) for v in lines.values()) >= 8, src)


def key_rows(rows, part, faces, src):
    b, t = part.key
    wall = math.sqrt((part.bore / 2) ** 2 - (b / 2) ** 2)            # where the keyway walls meet the bore
    floor = sorted({round(c[2], 3) + 0.0 for c in planes(faces, 2)})
    rows.eq("one keyway floor", 1, len(floor), src)
    rows.num("t keyway depth from where its walls meet the bore", t, floor[0] - wall if len(floor) == 1 else None, TOL, src,
             "above the axis, under the set screw")
    sides = sorted({round(c[1], 3) + 0.0 for c in planes(faces, 1)})
    rows.num("b keyway width", b, sides[1] - sides[0] if len(sides) == 2 else None, TOL, src)
    rows.num("keyway centered on the axis", 0, (sides[0] + sides[1]) / 2 if len(sides) == 2 else None, TOL, src)


def slit_rows(rows, part, faces, edges, threads, total, src):
    row, z = part.size, part.slit
    walls = sorted({round(c[0], 3) for c in planes(faces, 0) if row["A"] + TOL < c[0] < total - TOL})
    floor = [c[2] for c in planes(faces, 2)]
    if part.slit_depth:
        two = walls if len(walls) == 2 else [None, None]
        rows.num("h1 hub end to the cross slit", z["h1"], minus(total, two[1]), TOL, src)
        rows.num("W cross slit width, toward the rim", z["W"], minus(two[1], two[0]), TOL, src)
        # The depth is scaled from the drawing: it is shown, never counted as verified.
        got = row["D1"] / 2 - floor[0] if floor else None
        if not near(got, part.slit_depth):
            rows.true("cross slit cut to the scaled depth", False, src)
        rows.rows.append((GAP, "cross slit depth", "not printed", "-" if got is None else f"{got:g}", "", src,
                          "scaled from the drawing; never checked against the catalog"))
    else:
        rows.num("slot ends h1 + W from the hub end", z["h1"] + z["W"], minus(total, walls[0]) if len(walls) == 1 else None, TOL, src)
        rows.true("no cross slit: its depth is not printed", not floor, src)
        rows.rows.append((GAP, "cross slit", "not printed", "-", "", src, "depth not printed; left out; never checked"))
    sides = [c for c in planes(faces, 1) if abs(c[1]) < z["Y"] - TOL]
    ys = sorted({round(c[1], 3) for c in sides})
    rows.eq("slot 1.5 wide, centered on the axis", [-part.slot_w / 2, part.slot_w / 2], ys, src)
    rows.true("slot on the top side only", bool(sides) and all(c[2] > 0 for c in sides), src)
    center = (total - z["h1"] / 2, float(z["X"]))
    rings = circles(edges, 1, center)
    seat, clear = ends(rings, z["d1"]), ends(rings, z["d2"])
    rows.num("Y screw seat, left of the axis", -z["Y"], seat[1], TOL, src, "d1 opens to the outside; X above the axis, h1/2 from the hub end")
    rows.num("d2 clearance hole starts at the seat", -z["Y"], clear[0], TOL, src)
    rows.num("d2 clearance hole ends in the slot", -part.slot_w / 2, clear[1], TOL, src)
    rows.true("d1 seat round", any(near(r, z["d1"] / 2) for r in drilled(faces, 1, center, z["d1"] + 1)), src)
    radial_tap(rows, "M1 clamp screw, right of the slot", z["M1"], 1, center, row["D1"] / 2, faces, threads, src)
    span = reach(threads[0], 1) if len(threads) == 1 else [None, None]
    rows.true("M1 thread starts at the slot", None not in span and abs(span[0] - part.slot_w / 2) < .01, src)
    rows.eq("threads in all", 1, len(threads), src)


def wheel_rows(rows, part, bodies, faces, edges, threads, src):
    row, big = part.size, int(part.size["key"])
    total, wheel = row["H"], faces.get("Handwheel", [])
    low, high = box_of(bodies.get("Handwheel"))
    rings = circles(edges.get("Handwheel", []), 0)
    rows.num("front face of the rim at x = 0", 0, low[0], TOL, src)
    rows.num("H front face to hub end", total, high[0], TOL, src)
    for axis in (1, 2):
        rows.num(f"D rim diameter ({'XYZ'[axis]})", big, minus(high[axis], low[axis]), TOL, src, "knurl not modeled")
    rim, hub = ends(rings, big), ends(rings, row["D1"])
    rows.num("rim starts at the front face", 0, rim[0], TOL, src)
    rows.num("A rim width", row["A"], rim[1], TOL, src)
    rows.num("D1 hub starts at the back of the rim", row["A"], hub[0], TOL, src)
    rows.num("S hub length behind the rim", row["S"], minus(hub[1], rim[1]), TOL, src)
    if part.kind == "SC":
        square_rows(rows, part, wheel, edges.get("Handwheel", []), total, src)
    else:
        bore = ends(rings, part.bore)
        blind = part.kind in ("tap", "plain")
        rows.num("bore opens in the hub end", total, bore[1], TOL, src, f"diameter {part.bore:g} mm, H8 drawn at its nominal value")
        rows.num("Lr bore depth from the hub end" if blind else "bore depth: through to the front face", row["Lr"] if blind else total,
                 minus(bore[1], bore[0]), TOL, src, "closed at the front face" if blind else "")
        rows.eq("bores on the axis", 1, len(drilled(wheel, 0, (0.0, 0.0), row["D1"])), src)
    if part.kind == "KC":
        key_rows(rows, part, wheel, src)
    if part.kind == "slit":
        slit_rows(rows, part, wheel, edges.get("Handwheel", []), threads, total, src)
    else:
        for side, m in part.taps:
            radial_tap(rows, f"set screw, {'top' if side == 'top' else 'right'}", m, 2 if side == "top" else 1, (total - row["h"], 0.0),
                       row["D1"] / 2, wheel, threads, src)
        rows.eq("threads in all", len(part.taps), len(threads), src)
    if part.handle:
        low, high = box_of(bodies.get("Handle"))
        rows.num("G handle end in front of the rim", -row["G"], low[0], TOL, src)
        rows.num("handle ends at the front face", 0, high[0], TOL, src)
        rows.num("B handle diameter", row["B"], minus(high[1], low[1]), TOL, src)
        rows.num("P handle axis below the wheel axis", -row["P"], (low[2] + high[2]) / 2 if None not in (low[2], high[2]) else None, TOL, src,
                 "opposite the set screw or the slot")
        rows.num("handle axis on the vertical center line", 0, (low[1] + high[1]) / 2 if None not in (low[1], high[1]) else None, TOL, src)


def names(part):
    if part.design.endswith("-knob"):
        return ["Knob"]
    return ["Handwheel", "Handle"] if part.handle else ["Handwheel"]


def evaluate(part, measurement, faces, edges, threads):
    """faces and edges: {body: model.faces / model.edges of it}; threads: model.threads."""
    rows, src = Rows(), f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", sorted(names(part)), sorted(str(n) for n, b in bodies.items() if b.get("closed")), src)
    if part.design.endswith("-knob"):
        knob_rows(rows, part, bodies.get("Knob"), faces.get("Knob", []), edges.get("Knob", []), threads, src)
    else:
        wheel_rows(rows, part, bodies, faces, edges, threads, src)
    gaps = ["knurl", "edge chamfers and rounds", "tap drill diameter"]
    if part.kind in ("tap", "plain"):
        gaps.append("drill point behind the bore depth Lr")
    if part.kind == "slit":
        gaps.append("relief slot below the bore, clamp screw")
    if part.handle:
        gaps.append("handle screw, its hole and the gap to the rim")
    for name in gaps:
        rows.rows.append((GAP, name, "not printed", "-", "", src, "drawn without a size; not modeled or appearance, approximate; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    listed = names(part)
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}]
    commands += [{"command": c, "params": {"body": n}} for n in listed for c in ("model.faces", "model.edges")]
    result = run_measure(design, commands, out, "knurled-knob")
    faces = {n: _reply(result[2 + 2 * i], "faces") for i, n in enumerate(listed)}
    edges = {n: _reply(result[3 + 2 * i], "edges") for i, n in enumerate(listed)}
    return evaluate(part, result[0], faces, edges, _reply(result[1], "threads"))
