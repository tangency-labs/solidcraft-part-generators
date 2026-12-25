"""Spec check of an inserted HPSC photo sensor cam against MISUMI 2019 US p.2168, read from data/ on its own (never the design's tables).

The axis is X: x = 0 is the free face of the disc, the hub points toward +X. The front view of the page is seen from the hub side, +Z up and +Y to the
right: the slit is at +Z, the open sector starts at +Z and runs over -Y (to the left in the view), the set screws are at -Z and +Y. Sides are
measured with signs, so a mirrored cam fails. Every flat wall of the slit and the sector is looked for by its own normal and center.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .002


def middle(limits):
    return (limits[0] + limits[1]) / 2


def shown(places):
    return ", ".join(f"{v + 0.0:.3f}" for v in sorted(places)) or "none"


def flat_faces(faces):
    """(x of the faces that look to -X, x of those that look to +X, [(normal, center)] of the walls along the axis, number of others)."""
    back, front, walls, others = set(), set(), [], 0
    for face in faces:
        normal, center = face.get("plane_normal"), face.get("centroid")
        if face.get("surface_type") != "plane" or not normal or not center:
            continue
        if abs(normal[0]) > .999999:
            (back if normal[0] < 0 else front).add(round(center[0], 3) + 0.0)
        elif abs(normal[0]) < 1e-6:
            walls.append((normal, center))
        else:
            others += 1
    return back, front, walls, others


def expected_walls(part):
    """[(name, normal, center)] of the slit or the sector, from the printed values alone."""
    rim, hub, x = part.d / 2, part.b / 2, part.t / 2
    if part.form == "slit":
        half, floor = part.s / 2, rim - part.c
        z = (math.sqrt(rim ** 2 - half ** 2) + floor) / 2
        return [("slit wall at -Y", (0, 1, 0), (x, -half, z)), ("slit wall at +Y", (0, -1, 0), (x, half, z)), ("slit floor", (0, 0, 1), (x, 0, floor))]
    if part.form == "sector":
        turn, far = math.radians(part.z), (rim + hub) / 2
        return [("sector, first wall, at +Z", (0, -1, 0), (x, 0, far)),
                ("sector, second wall, Z further over -Y", (0, math.cos(turn), math.sin(turn)), (x, -far * math.sin(turn), far * math.cos(turn)))]
    return []


def slit_area(rim, floor, half):
    """Area of the slit between its floor and the round rim."""
    return half * math.sqrt(rim ** 2 - half ** 2) + rim ** 2 * math.asin(half / rim) - 2 * half * floor


def drilled(radius, inner, outer, steps=400):
    """Volume of a radial hole through the hub wall, from the shaft bore to the outside."""
    total = 0.0
    for i in range(steps):
        turn = math.pi * ((i + .5) / steps - .5)
        y = radius * math.sin(turn)
        total += 2 * (radius * math.cos(turn)) ** 2 * (math.sqrt(outer ** 2 - y ** 2) - math.sqrt(max(inner ** 2 - y ** 2, 0)))
    return total * math.pi / steps


def volume(part, bore, pilot):
    """The printed solid; the shaft bore and the tap drill as measured. The screw holes do not reach each other outside the bore, except for
    a sliver far below the tolerance at P 3."""
    rim, hub = part.d / 2, part.b / 2
    solid = math.pi * (rim ** 2 * part.t + hub ** 2 * part.a - bore ** 2 * (part.t + part.a))
    if part.form == "slit":
        solid -= part.t * slit_area(rim, rim - part.c, part.s / 2)
    if part.form == "sector":
        solid -= part.t * part.z / 360 * math.pi * (rim ** 2 - hub ** 2)
    return solid - 2 * drilled(pilot, bore, hub)


def evaluate(part, bodies, faces, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    rows.eq("closed bodies", "Main", ", ".join(str(b.get("name")) for b in bodies if b.get("closed")), src)
    back, front, walls, others = flat_faces(faces)
    rows.eq("flat faces that look to -X", shown([0.0]), shown(back), src, "the free face of the disc")
    rows.eq("flat faces that look to +X", shown([part.t, part.t + part.a]), shown(front), src, "the disc on the hub side, the end of the hub")
    ends = sorted(front) if len(front) == 2 and len(back) == 1 else [None, None]
    rows.num("t, thickness of the disc", part.t, ends[0] - min(back) if ends[0] is not None else None, TOL, src)
    rows.num("A, disc to the end of the hub", part.a, ends[1] - ends[0] if ends[0] is not None else None, TOL, src)
    rows.eq("slanted flat faces", 0, others, src)
    cylinders = hole_cylinders(faces)
    round_x = sorted((c for c in cylinders if abs(c["axis"][0]) > .999999), key=lambda c: c["radius"])
    rows.eq("round faces about the axis", 3, len(round_x), src, "shaft bore, hub and disc")
    rows.true("all three are on the axis", all(math.hypot(*c["origin"][1:]) < TOL for c in round_x), src)
    bore, hub, rim = [c["radius"] for c in round_x] if len(round_x) == 3 else (None, None, None)
    low, high = part.bore
    rows.num("P, shaft bore", middle(part.bore), None if bore is None else 2 * bore, (high - low) / 2, src, f"printed limits {low:g} to {high:g} mm")
    rows.num("B, outside of the hub", part.b, None if hub is None else 2 * hub, TOL, src)
    rows.num("D, outside of the disc", part.d, None if rim is None else 2 * rim, TOL, src)
    rims = [f["centroid"][0] for f in faces if f.get("cylinder") and f.get("centroid") and rim is not None
            and abs(f["cylinder"]["axis"][0]) > .999999 and abs(f["cylinder"]["radius"] - rim) < TOL]
    rows.true("D is the disc at x = 0", bool(rims) and all(abs(x - part.t / 2) < TOL for x in rims), src, "the middle of its rim lies at t/2")
    _walls(rows, src, part, walls, rim)
    pilot = _screws(rows, src, part, faces, cylinders, threads)
    known = None not in (bore, pilot) and pilot < part.b / 2
    want = volume(part, bore if known else part.bore[0] / 2, pilot if known else part.pilot / 2)
    rows.num("volume", want, bodies[0].get("volume_mm3") if len(bodies) == 1 and known else None, 2e-4 * want, src,
             "the printed sizes; shaft bore and tap drill as measured")
    for name, why in (("angle between the set screws", "drawn on the center lines, a quarter turn apart; not printed"),
                      ("place of the set screws against the slit or sector", "the page says it is not fixed; drawn as in the front view"),
                      ("set screws", "accessories, not modeled"), ("edge breaks", "not on the page")):
        rows.rows.append((GAP, name, "not printed", "-", "", src, why + "; never checked"))
    return rows


def _walls(rows, src, part, walls, rim):
    wanted = expected_walls(part)
    rows.eq("flat walls through the disc", len(wanted), len(walls), src, FORMS[part.form])
    found = {}
    for name, normal, center in wanted:
        got = [c for n, c in walls if math.dist(n, normal) < 1e-4 and math.dist(c, center) < TOL]
        found[name] = got[0] if len(got) == 1 else None
        rows.true(name, found[name] is not None, src, "looks to the open side, its middle where the printed sizes put it")
    if part.form == "slit":
        sides = [sorted(c[1] for n, c in walls if n[1] * sign > .999999) for sign in (1, -1)]
        floor = [c[2] for n, c in walls if n[2] > .999999]
        one = all(len(side) == 1 for side in sides)
        rows.num("S, width of the slit", part.s, sides[1][0] - sides[0][0] if one else None, TOL, src)
        rows.num("C, rim to the floor of the slit", part.c, rim - floor[0] if len(floor) == 1 and rim is not None else None, TOL, src)
    if part.form == "sector":
        others = [c for n, c in walls if math.dist(c, wanted[0][2]) >= TOL]
        got = math.degrees(math.atan2(-others[0][1], others[0][2])) % 360 if len(others) == 1 and len(walls) == 2 else None
        rows.num("Z, angle of the open sector in degrees", part.z, got, .01, src, "from +Z over -Y")


FORMS = {"solid": "none in a solid disc", "slit": "two sides and the floor of the slit", "sector": "both ends of the open sector"}


def _screws(rows, src, part, faces, cylinders, threads):
    """The two set screw holes and threads; returns the radius of the tap drill as measured, or None."""
    x, hub, bore = part.t + part.a / 2, part.b / 2, middle(part.bore) / 2
    across = [f for f in faces if f.get("cylinder") and f.get("centroid") and abs(f["cylinder"]["axis"][0]) < 1e-6]
    rows.eq("round faces across the axis", 2, len([c for c in cylinders if abs(c["axis"][0]) < 1e-6]), src, "2-M, one hole each")
    rows.eq("2-M, threads", 2, len(threads), src)
    radii = []
    for k, sign, label in ((2, -1, "-Z"), (1, 1, "+Y")):
        holes = [f["cylinder"] for f in across if abs(f["cylinder"]["axis"][k]) > .999999 and f["centroid"][k] * sign > 0
                 and abs(f["cylinder"]["origin"][3 - k]) < TOL]
        rows.eq(f"screw hole toward {label}", 1, len(holes), src)
        rows.num(f"A/2, end of the hub to the screw hole toward {label}", part.a / 2, part.t + part.a - holes[0]["origin"][0] if len(holes) == 1 else None, TOL, src)
        radius = holes[0]["radius"] if len(holes) == 1 else None
        radii.append(radius)
        rows.gap(f"tap drill toward {label}", part.pilot, None if radius is None else 2 * radius, src, "the page prints no tap drill diameter")
        seen = [t for t in threads if abs(t["axis"][k]) > .999999 and abs(t["axis_point"][0] - x) < TOL and abs(t["axis_point"][3 - k]) < TOL
                and sign * (t["axis_point"][k] + t["axis"][k] * (t["start"] + t["end"]) / 2) > 0]
        rows.eq(f"thread toward {label}", part.thread, ", ".join(str(t.get("designation")) for t in seen), src)
        low, high = sorted(sign * (seen[0]["axis_point"][k] + seen[0]["axis"][k] * seen[0][end]) for end in ("start", "end")) if len(seen) == 1 else (None, None)
        rows.true(f"thread toward {label} reaches the outside of the hub", high is not None and abs(high - hub) < 1, src, f"near {hub:g}: {high}")
        least = math.sqrt(max(bore ** 2 - (radius or 0) ** 2, 0))
        rows.true(f"thread toward {label} runs into the shaft bore", low is not None and least - .5 <= low <= bore + .5, src, f"near {bore:g}: {low}")
    return radii[0] if None not in radii and abs(radii[0] - radii[1]) < TOL else None


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "hpsc-sensor-cam")
    bodies = result[0].get("bodies", [])
    commands = [{"command": "model.faces", "params": {"body": body["name"]}} for body in bodies]
    geometry = run_measure(design, commands, out, "hpsc-sensor-cam-geometry") if commands else []
    geometry = geometry if isinstance(geometry, list) else [geometry]
    return evaluate(part, bodies, [face for reply in geometry for face in reply.get("faces", [])], result[1].get("threads", []))
