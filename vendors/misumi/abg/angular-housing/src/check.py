"""Spec check of an inserted angular contact bearing housing against MISUMI 2019 US p.1014-1015, read from data/ on its own (never the
design's tables or rows).

The shaft axis lies along X: x = 0 is the housing face at the deep groove end, x = L the flange face at the angular contact end. Every
feature of this part is bounded by circles across that axis, so each body is checked as the set of those circles: the station x, the radius
and the center of each, named after the printed letter it shows. A missing circle and a circle that should not be there both fail, so a
swapped letter, a feature on the wrong side and the mirror image fail.

Two positions along the axis are not printed and not checked: the floor of the S cover's inner recess and the place of the R cover's
groove. Their circles are read from the model and only their printed diameters and the groove width Rt are compared.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = 1e-3
S45 = math.sqrt(0.5)


def body_names(part):
    return ["Housing", "Standard cover", f"{part.cover} cover", "Deep groove bearing", "Angular bearing 1", "Angular bearing 2",
            "Spacer", "Deep groove collar"] + (["Angular collar"] if part.angular_collar else [])


def stations(part):
    """The x positions that the page gives: see LANE-PR text and sources.toml for the two ends of every letter."""
    s, c, L = part.size, part.covers, part.length
    spigot = c["T2"] - c["T1"]
    deep = spigot + 1                                   # the deep groove bearing: spigot tip, then the printed 1 mm
    angular = L - c["T1"] - s["b2"]                     # b2 is measured from the bottom of the D2 recess
    return spigot, deep, angular


def unprinted(part, found):
    """(depth of the S cover's inner recess, wall beside the R cover's groove at the outer face) as the model has them, or None."""
    c, L = part.covers, part.length
    tip = L - c["T2"]

    def at(diameter):
        return [x for x, radius, y, z in found if abs(2 * radius - diameter) < TOL and abs(y) < TOL and abs(z) < TOL]

    if part.cover == "S":
        floors = [x for x in at(c["S2"]) if tip < x < L - c["St"] - TOL]
        return (floors[0] - tip if len(floors) == 1 else None), None
    if part.cover == "R":
        walls = [x for x in at(c["Ra"] - 2 * c["r"]) if tip + 1 < x < L]
        wall = L - max(walls) if walls else None
        return None, wall if wall is not None and tip + 1 < L - wall - c["Rt"] else None
    return None, None


def expected(part, recess=None, wall=None):
    """body name -> [(label, x, radius, center y, center z)]. `recess` and `wall` are the two unprinted positions (unprinted())."""
    s, c, inner, L, cover = part.size, part.covers, part.inner, part.length, part.cover
    spigot, deep, angular = stations(part)
    out = {name: [] for name in body_names(part)}

    def ring(body, label, x, diameter, y=0.0, z=0.0):
        out[body].append((label, x, diameter / 2, y, z))

    T, T1, b1, b2, B = s["T"], c["T1"], s["b1"], s["b2"], s["B"]
    floor = L - T1
    for label, x, dia in (("D H7 seat mouth, deep groove end", 0, s["D"]), ("D1 at the deep groove face", 0, s["D1"]),
                          ("L - T: D1 ends at the flange", L - T, s["D1"]), ("L - T: H starts, flange inner face", L - T, s["H"]),
                          ("H at the flange face x = L", L, s["H"]), ("D2 recess mouth at x = L", L, s["D2"]),
                          ("T1: D2 recess bottom", floor, s["D2"]), ("D H7 seat mouth at the recess bottom", floor, s["D"]),
                          ("b2: angular seat shoulder, D", angular, s["D"]), ("b2: angular seat shoulder, dh", angular, s["dh"]),
                          ("b1: deep groove shoulder, dh", b1, s["dh"]), ("b1: deep groove shoulder, D", b1, s["D"])):
        ring("Housing", label, x, dia)

    half = s["PCD"] / 2 * S45
    for y, z in ((half, half), (-half, half), (-half, -half), (half, -half)):
        where = f"at 45 degrees ({'+' if y > 0 else '-'}Y {'+' if z > 0 else '-'}Z)"
        ring("Housing", f"d2 flange hole, inner face, {where}", L - T, s["d2"], y, z)
        ring("Housing", f"d2 at the counterbore floor, H1, {where}", L - s["H1"], s["d2"], y, z)
        ring("Housing", f"d1 counterbore floor, H1, {where}", L - s["H1"], s["d1"], y, z)
        ring("Housing", f"d1 counterbore mouth at x = L, {where}", L, s["d1"], y, z)

    r = c["PCD"] / 2
    start, end = "Standard cover", f"{cover} cover"
    for y, z, side in ((r, 0, "+Y"), (0, r, "+Z"), (-r, 0, "-Y"), (0, -r, "-Z")):
        for body, outer, under, inner_face, name in ((start, -T1, -T1 + c["t2"], 0, "standard cover"),
                                                     (end, L, L - c["t2"], floor, "selected cover")):
            ring(body, f"d3 mouth on the outer face, {name}, {side}", outer, c["d3"], y, z)
            ring(body, f"d3 floor, t2, {name}, {side}", under, c["d3"], y, z)
            ring(body, f"d4 at the counterbore floor, {name}, {side}", under, c["d4"], y, z)
            ring(body, f"d4 on the inner flange face, {name}, {side}", inner_face, c["d4"], y, z)

    # (5) standard cover on the deep groove face: flange outside the housing, spigot in the bore, dh straight through
    for label, x, dia in (("T1: outer face, dh", -T1, c["dh"]), ("T1: outer face, D2", -T1, c["D2"]), ("D2 at the housing face", 0, c["D2"]),
                          ("D spigot root", 0, c["D"]), ("T2 - T1: spigot tip, D", spigot, c["D"]), ("spigot tip, dh", spigot, c["dh"])):
        ring(start, label, x, dia)

    tip = L - c["T2"]
    for label, x, dia in (("D2 at the outer face x = L", L, c["D2"]), ("T1: D2 inner flange face", floor, c["D2"]),
                          ("D spigot root", floor, c["D"])):
        ring(end, label, x, dia)
    if cover == "R":
        C, r_, Rt = 0.5, c["r"], c["Rt"]
        w = math.nan if wall is None else wall          # not printed: where the model has it
        near, far = L - w, L - w - Rt                    # groove walls: the one by the outer face, then Rt further in
        rows = [("C0.5 on the spigot tip, tip face", tip, c["D"] - 2 * C), ("C0.5 on the spigot tip, D", tip + C, c["D"]),
                ("dh recess mouth", tip, c["dh"]), ("dh recess bottom, 1", tip + 1, c["dh"]), ("Rb at the recess bottom", tip + 1, c["Rb"]),
                ("C0.5 on Rb, outer face", L, c["Rb"] + 2 * C), ("C0.5 on Rb, inner end", L - C, c["Rb"])]
        for wall, x, into in (("outer", near, 1), ("inner", far, -1)):
            rows += [(f"r at the Rb mouth of the groove, {wall} wall, on Rb", x + into * r_, c["Rb"]),
                     (f"r at the Rb mouth of the groove, {wall} wall, on the wall", x, c["Rb"] + 2 * r_),
                     (f"r at Ra, {wall} wall, on the wall", x, c["Ra"] - 2 * r_),
                     (f"r at Ra, {wall} wall, on Ra", x - into * r_, c["Ra"])]
    else:
        rows = [("spigot tip, D", tip, c["D"])]
        if cover == "N":
            rows += [("spigot tip, dh", tip, c["dh"]), ("3: dh bore floor", L - 3, c["dh"]), ("3: d5 at the dh floor", L - 3, c["d5"]),
                     ("d5 on the outer face", L, c["d5"])]
        else:
            e = math.nan if recess is None else recess   # not printed: where the model has it
            rows += [("dh recess mouth", tip, c["dh"]), ("dh recess bottom (position not checked)", tip + e, c["dh"]),
                     ("S2 at the recess bottom", tip + e, c["S2"]),
                     ("St: S2 at the seal seat", L - c["St"], c["S2"]), ("St: S1 at the seal seat", L - c["St"], c["S1"]),
                     ("S1 on the outer face", L, c["S1"])]
    for label, x, dia in rows:
        ring(end, label, x, dia)

    def tube(body, x, width, outside, bore, what):
        for face, station in (("toward x = 0", x), ("toward x = L", x + width)):
            ring(body, f"{what}: outer diameter, face {face}", station, outside)
            ring(body, f"{what}: bore, face {face}", station, bore)

    tube("Deep groove bearing", deep, B, s["D"], s["d"], "1 and B")
    tube("Angular bearing 1", angular, B, s["D"], s["d"], "B x 2, first")
    tube("Angular bearing 2", angular + B, B, s["D"], s["d"], "B x 2, second")
    spacer = L - inner["spacer_less"]
    tube("Spacer", deep + B, spacer, inner["spacer_od"], inner["spacer_id"], "spacer, L less the printed amount")
    tube("Deep groove collar", deep - inner["collar_t"], inner["collar_t"], inner["collar_od"], inner["collar_id"], "collar")
    if part.angular_collar:
        tube("Angular collar", angular + 2 * B, inner["collar_t"], inner["collar_od"], inner["collar_id"], "collar")
    return out


def circles(edges):
    """(x, radius, y, z) of every circular edge whose plane is across the X axis, each once."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        a, m, b = points
        if max(p[0] for p in points) - min(p[0] for p in points) > TOL:
            continue
        if math.dist(a, b) < TOL:                       # a whole circle: the middle point is opposite the start
            if math.dist(a, m) < TOL:
                continue
            y, z = (a[1] + m[1]) / 2, (a[2] + m[2]) / 2
        else:
            (ay, az), (by, bz), (cy, cz) = (a[1], a[2]), (m[1], m[2]), (b[1], b[2])
            d = 2 * (ay * (bz - cz) + by * (cz - az) + cy * (az - bz))
            if abs(d) < 1e-9:
                continue                                # a straight edge
            aa, bb, cc = ay * ay + az * az, by * by + bz * bz, cy * cy + cz * cz
            y = (aa * (bz - cz) + bb * (cz - az) + cc * (az - bz)) / d
            z = (aa * (cy - by) + bb * (ay - cy) + cc * (by - ay)) / d
        found = (a[0], math.hypot(a[1] - y, a[2] - z), y, z)
        if not any(max(abs(p - q) for p, q in zip(found, other)) < TOL for other in out):
            out.append(found)
    return out


def evaluate(part, measurement, edges):
    """`edges`: body name -> model.edges reply list."""
    rows = Rows()
    src = f"{part.source} 2019 US p.1014-1015"
    bodies = measurement.get("bodies", [])
    rows.eq("closed bodies", len(body_names(part)), sum(1 for b in bodies if b.get("closed")), src)
    end = f"{part.cover} cover"
    for body, wanted in expected(part, *unprinted(part, circles(edges.get(end, [])))).items():
        left = circles(edges.get(body, []))
        for label, x, radius, y, z in wanted:
            hit = next((c for c in left if max(abs(p - q) for p, q in zip(c, (x, radius, y, z))) < TOL), None)
            if hit:
                left.remove(hit)
            rows.true(f"{body}: {label} (x {x:.4g}, diameter {2 * radius:.4g})", hit is not None, src)
        extra = "; ".join(f"x {c[0]:.4g} diameter {2 * c[1]:.4g} at {c[2]:.3g}, {c[3]:.3g}" for c in left[:4])
        rows.true(f"{body}: no other circle", not left, src, extra)
    gaps = {"S": "S cover: depth of the recess in the inner face", "R": "R cover: place of the O-ring groove along the axis"}
    for name in [gaps[part.cover]] if part.cover in gaps else []:
        rows.rows.append((GAP, name, "not printed", "-", "", src, "scaled from the drawing, approximate; never checked"))
    rows.rows.append((GAP, "cover screw holes in the housing faces", "not printed", "-", "", src, "depth not printed; not modeled"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    names = body_names(part)
    commands = [{"command": "inspect.measure", "params": {}}] + [{"command": "model.edges", "params": {"body": n}} for n in names]
    result = run_measure(design, commands, out, "angular-housing")
    return evaluate(part, result[0], {n: _reply(result[i + 1], "edges") for i, n in enumerate(names)})
