"""Spec check of an inserted bearing cover against MISUMI 2019 US p.1058 and p.1059, read from data/ on its own (never the design's tables).

The cover lies along X: outer face with the counterbores at x = 0, the side toward the bearing at x = T, the pilot on it toward +X.
Every printed size is measured on its own feature and side: flat faces by the way they face and how far along X they lie, round walls by their
axis, and which wall reaches which face by the circle on that face.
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


def stations(planes, side):
    """The x of every flat face that looks along +X (side 1) or -X (side -1), equal ones once."""
    out = []
    for x in sorted(d * side for n, d in planes if math.dist(n, (side, 0, 0)) < 1e-5):
        if not out or x - out[-1] > 1e-4:
            out.append(x)
    return out


def rings(edges):
    """(diameter, x) of every circle or arc around the X axis."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        radii, places = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < 1e-5 and max(places) - min(places) < 1e-5 and math.dist(points[0], points[1]) > 1e-5:
            out.append((2 * radii[0], places[0]))
    return out


def circles(edges):
    """The three points of every circle or arc that lies square to the X axis."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points) and max(p[0] for p in points) - min(p[0] for p in points) < 1e-5:
            out.append(points)
    return out


def walls(faces):
    """(diameter, y, z) of every round wall parallel to X."""
    return [(2 * c["radius"], *c["origin"][1:]) for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999]


def central(round_walls):
    return [d for d, y, z in round_walls if math.hypot(y, z) < TOL]


class Reading:
    """What the rows of one body are measured on."""

    def __init__(self, rows, faces, edges, src):
        self.rows, self.src = rows, src
        self.planes, self.walls, self.rings, self.circles = flats(faces), walls(faces), rings(edges), circles(edges)

    def faces_along_x(self, side, wanted):
        """Exactly these flat faces look that way: {letter: x}. A face too many is a face the page does not draw."""
        got = stations(self.planes, side)
        for name, x in wanted.items():
            self.rows.num(name, x, near(got, x), TOL, self.src)
        where = "+X (toward the bearing)" if side > 0 else "-X (outward)"
        self.rows.eq(f"flat faces that look toward {where}", len({round(x, 6) for x in wanted.values()}), len(got), self.src)

    def wall(self, name, diameter, *ends, low=None, high=None, note=""):
        """A round wall around the X axis, and the circle where it ends on each of the faces `ends`."""
        tolerance = TOL if low is None else (high - low) / 2 + 1e-6
        target = diameter if low is None else (low + high) / 2
        self.rows.num(name, target, near(central(self.walls), diameter), tolerance, self.src, note)
        for x in ends:
            self.rows.num(f"{name}, where it ends at x = {x:g}", target, near([d for d, at in self.rings if abs(at - x) <= TOL], diameter), tolerance, self.src, note)

    def holes(self, name, diameter, places, *ends, letter="P.C.D."):
        """Round walls of this diameter stand at exactly these places, and each ends in a circle at every x of `ends`: a counterbore on the
        wrong side, or as deep as its through hole should be, has its circles elsewhere."""
        got = [(y, z) for d, y, z in self.walls if abs(d - diameter) <= TOL and math.hypot(y, z) > TOL]
        spots = []
        for p in got:
            if all(math.dist(p, q) > TOL for q in spots):
                spots.append(p)
        self.rows.eq(f"{name}: number", len(places), len(spots), self.src)
        self.rows.num(f"{letter} of {name}", 2 * math.hypot(*places[0]), near([2 * math.hypot(*p) for p in spots], 2 * math.hypot(*places[0])), TOL, self.src)
        self.rows.true(f"{name}: at the drawn places", len(spots) == len(places) and all(any(math.dist(p, q) <= TOL for q in spots) for p in places), self.src)
        for x in ends:
            open_there = sum(any(abs(c[0][0] - x) <= TOL and all(abs(math.dist(p[1:], place) - diameter / 2) <= TOL for p in c) for c in self.circles)
                             for place in places)
            self.rows.eq(f"{name}: circles at x = {x:g}", len(places), open_there, self.src)


def never(rows, name, src, why):
    rows.rows.append((GAP, name, "not modeled", "-", "", src, why))


def _others(rows, reading, allowed, src):
    """No round wall that the page does not draw."""
    rows.eq("round walls that the page does not draw", 0, sum(all(abs(d - a) > .5 for a in allowed) for d, *_ in reading.walls), src)


def _cover(rows, part, main, src):
    """p.1058: BVFCC and BVFPC types."""
    v, t, end = part.values, part.values["flange_t"], part.overall
    seal = part.family == "sealed"
    if seal:
        main.faces_along_x(-1, {"outer face": 0, "t2 counterbore depth": v["cbore_t"], "St depth of the oil seal seat": v["seat_t"]})
        main.faces_along_x(1, {"T flange thickness": t, "2 pilot above the flange face": end, "1 depth of the dh recess, from the pilot end": end - v["recess_t"],
                               "0.8 depth of the gasket groove, from the flange face": t - v["groove_t"]})
        main.wall("S1 oil seal seat", v["seat_d"], 0, v["seat_t"])
        main.wall("S2 bore behind the seal", v["lip_d"], v["seat_t"], end - v["recess_t"])
        main.wall("d6 gasket groove outside", v["groove_out"], t, t - v["groove_t"])
        main.wall("d5 gasket groove inside", v["groove_in"], t - v["groove_t"])
        main.wall("dh recess in the pilot", v["recess_d"], end, end - v["recess_t"])
    else:
        main.faces_along_x(-1, {"outer face": 0, "t2 counterbore depth": v["cbore_t"]})
        main.faces_along_x(1, {"T flange thickness": t, "2 pilot above the flange face": end, "3 web between the outer face and the dh recess": v["web_t"]})
        main.wall("d2 bore", v["bore_d"], 0, v["web_t"])
        main.wall("dh recess in the pilot", v["recess_d"], end, v["web_t"])
    main.wall("D2 flange", v["flange_d"], 0, t)
    main.wall("D pilot", v["pilot_d"], end, note=f"h7, printed 0/{v['pilot_lower']:g}; drawn at D")
    main.holes("d4 through holes", v["hole_d"], part.hole_places, v["cbore_t"], t - v["groove_t"] if seal else t)      # sealed: they open into the gasket groove
    main.holes("d3 counterbores", v["cbore_d"], part.hole_places, 0, v["cbore_t"])
    central_d = ("seat_d", "lip_d", "groove_in", "groove_out") if seal else ("bore_d",)
    _others(rows, main, [v[c] for c in ("flange_d", "pilot_d", "recess_d", "hole_d", "cbore_d", *central_d)], src)


def _gasket(rows, part, gasket, src):
    v = part.values
    bottom = v["flange_t"] - v["groove_t"]
    gasket.faces_along_x(-1, {"gasket on the bottom of its groove": bottom})
    gasket.faces_along_x(1, {"1 gasket thickness, from the bottom of the groove": bottom + v["gasket_t"]})
    gasket.wall("d5 gasket inside", v["groove_in"], bottom, bottom + v["gasket_t"])
    gasket.wall("d6 ( ) gasket outside", v["gasket_out"], bottom, bottom + v["gasket_t"])
    gasket.holes("d4 gasket holes", v["hole_d"], part.hole_places, bottom, bottom + v["gasket_t"])


def _bore(rows, part, main, faces, src):
    v, end = part.values, part.overall
    band = dict(low=v["bore_low"], high=v["bore_high"], note=f"printed V +{v['bore_low'] - v['v']:.1f}/+{v['bore_high'] - v['v']:.1f}")
    main.wall("V hole", v["bore_d"], end, **band)
    open_out = [d for d, x in main.rings if abs(x) <= TOL and d < v["bore_high"] + TOL]
    rounds = [f for f in faces if f.get("surface_type") == "torus"]
    if part.fc:
        rows.eq("FC the hole is closed at the outer face", 0, len(open_out), src)
        wall = near(central(main.walls), v["bore_d"])
        foot = near([d for d, x in main.rings if abs(x - (end - part.fc)) <= TOL], v["bore_d"] - 2 * v["corner_r"])
        rows.num("R0.5 at the bottom of the FC hole", v["corner_r"], None if None in (wall, foot) else (wall - foot) / 2, TOL, src)
        rows.eq("round corners", 1, len(rounds), src)
    else:
        main.wall("V hole at the outer face", v["bore_d"], 0, **band)
        rows.eq("round corners", 0, len(rounds), src)


def _plate(rows, part, main, faces, src):
    """p.1059: flat and pilot types, with their alterations."""
    v, t, end, c = part.values, part.values["flange_t"], part.overall, part.values["chamfer_c"]
    main.faces_along_x(-1, {"outer face": 0} | ({} if part.plain else {"h (=d) counterbore depth": v["hole_d"]}))
    toward = {"T flange thickness": t}
    if part.pilot:
        toward["S pilot above the flange face"] = end
    if part.fc:
        toward["FC depth of the blind hole, from the side of the bearing"] = end - part.fc
    main.faces_along_x(1, toward)
    main.wall("H flange", v["flange_d"], c, t - c)
    rows.num("C0.5 rim at the outer face", v["flange_d"] - 2 * c, near([d for d, x in main.rings if abs(x) <= TOL], v["flange_d"] - 2 * c), TOL, src)
    rows.num("C0.5 rim toward the bearing", v["flange_d"] - 2 * c, near([d for d, x in main.rings if abs(x - t) <= TOL], v["flange_d"] - 2 * c), TOL, src)
    if part.pilot:
        main.wall("D pilot", v["pilot_d"], t, end - c, note="h7; drawn at D")
        rows.num("C0.5 at the end of the pilot", v["pilot_d"] - 2 * c, near([d for d, x in main.rings if abs(x - end) <= TOL], v["pilot_d"] - 2 * c), TOL, src)
        never(rows, "max R0.5 where the pilot meets the flange", src, "a largest value; drawn sharp")
    sides = {n: near([d for m, d in main.planes if math.dist(m, n) < 1e-5], v["flat_w"] / 2) for n in (Y, minus(Y), Z, minus(Z))}
    around = sum(abs(n[0]) < 1e-6 for n, _ in main.planes)
    if part.square:
        for name, n in (("W across the flats, along Y", Y), ("W across the flats, along Z", Z)):
            a, b = sides[n], sides[minus(n)]
            rows.num(name, v["flat_w"], None if None in (a, b) else a + b, TOL, src)
            rows.num(name[-1] + ": flats the same distance from the axis", 0, None if None in (a, b) else a - b, TOL, src)
        rows.eq("flats around the flange", 4, around, src)
        never(rows, "chamfer along the four flats", src, "the page shows C0.5 in the side view at H; drawn on the round corners only")
    else:
        rows.eq("flats around the flange", 0, around, src)
    _bore(rows, part, main, faces, src)
    main.holes("d through holes", v["hole_d"], part.hole_places, 0 if part.plain else v["hole_d"], t)      # printed h (=d)
    if part.plain:
        rows.eq("NC no counterbores", 0, sum(abs(d - v["cbore_d"]) <= TOL and math.hypot(y, z) > TOL for d, y, z in main.walls), src)
    else:
        main.holes("d1 counterbores", v["cbore_d"], part.hole_places, 0, v["hole_d"])
    _others(rows, main, [v[k] for k in ("flange_d", "bore_d", "hole_d")] + ([v["pilot_d"]] if part.pilot else []) + ([] if part.plain else [v["cbore_d"]]), src)


def evaluate(part, measurement, faces, edges):
    """faces and edges: {body name: list}, bodies Main and, on the BVFPC types, Gasket."""
    rows, v = Rows(), part.values
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(sorted(part.bodies)), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    bbox = bodies.get("Main", {}).get("bbox")
    rows.num("outer face at x = 0", 0, bbox["min"][0] if bbox else None, TOL, src)
    rows.num("overall length along X", part.overall, bbox["max"][0] - bbox["min"][0] if bbox else None, TOL, src)
    main = Reading(rows, faces.get("Main", []), edges.get("Main", []), src)
    if part.page == "1058":
        _cover(rows, part, main, src)
        if "Gasket" in part.bodies:
            _gasket(rows, part, Reading(rows, faces.get("Gasket", []), edges.get("Gasket", []), src), src)
            never(rows, "oil seal", src, f"{v['seal']}, included loose; the page draws no section with sizes")
        never(rows, "mounting screws", src, f"4 included, {v['screw']}")
    else:
        _plate(rows, part, main, faces.get("Main", []), src)
    never(rows, "material, surface, roughness", src, "stated as printed; never checked")
    return rows


def _reply(result, key):
    return (result[0] if isinstance(result, list) else result).get(key, [])


def check(part, design, out):
    # A single body carries the name of the inserted part, several keep their own.
    names = {n: n if len(part.bodies) > 1 else part.code for n in part.bodies}
    commands = [{"command": "inspect.measure", "params": {}}]
    commands += [{"command": f"model.{what}", "params": {"body": names[n]}} for n in part.bodies for what in ("faces", "edges")]
    result = run_measure(design, commands, out, "bearing-cover")
    measured = result[0]
    if len(part.bodies) == 1 and len(measured.get("bodies", [])) == 1:
        measured = {"bodies": [dict(measured["bodies"][0], name="Main")]}
    faces = {n: _reply(result[1 + 2 * i], "faces") for i, n in enumerate(part.bodies)}
    edges = {n: _reply(result[2 + 2 * i], "edges") for i, n in enumerate(part.bodies)}
    return evaluate(part, measured, faces, edges)
