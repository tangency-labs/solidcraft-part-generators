"""Spec check of an inserted spring pin or plunger against the values of 2019 US p.1760-1761.

The part lies along X with the pin fully out: pin nose at x = 0, body on +X. Every surface is expected at its own place and side: plane
faces across the axis by position and the side they face, coaxial cylinders by diameter and the middle of their length (the PJTP pin by the area of its wall), flats and hexagon
faces by their distance from the axis, whether they face away from it, and position along it. Threads by size and both ends. Springs are not drawn. A size the page does
not print (scaled or appearance) is never compared: a surface that has one is found by its place or type, and the size is a GAP row.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = .005


def expected(part):
    """(cylinders [(name, diameter, from, to)], planes [(name, x, side)], flats [(name, distance, outward, faces, middle x)])."""
    v, end = part.values, part.overall
    cylinders, planes, flats = [], [("far end", end, 1)], []
    if part.family != "pjr":        # a ball end meets the axis in a point, not in a face
        planes.insert(0, ("pin nose at the near end", 0, -1))
    if part.family == "jjppn":
        head, collar = v["m"] + v["b"], v["m"] + v["b"] + v["l1"]
        sleeve = collar + v["t"]
        boss = sleeve + v["l"]
        cylinders = [("D tip and pin head", v["tip_d"], 0, head), ("pin rod under the spring", None, head, collar),
                     ("H collar", v["h"], collar, sleeve), ("M sleeve", v["size"], sleeve, boss),
                     ("d boss", v["boss_d"], boss, boss + v["st"]), ("d1 pin tail (L2)", v["pin_d"], boss + v["st"], end)]
        planes += [("end of the pin head at m + B", head, 1), ("near face of the collar at L1", collar, -1),
                   ("far face of the collar", sleeve, 1), ("end of the sleeve", boss, 1), ("end of the boss", boss + v["st"], 1)]
        flats = [("H - 0.5 collar flats", v["collar_af"] / 2, True, 2, collar + v["t"] / 2)]
        return cylinders, planes, flats
    s, start, thread_end = v["stroke"], v["stroke"], v["stroke"] + v["l1"]
    pin = v.get("pin_d")
    planes.append(("near face of the body at S", start, -1))
    if part.family != "pjr":
        cylinders.append(("d pin, out by S", pin, 0, s))
    cylinders.append(("M body to the end of the threaded length", v["size"], start, thread_end))
    if v["reduced"]:
        cylinders.append(("reduced far end", None, thread_end, end))
        planes.append(("end of the threaded length, L1 from the body face", thread_end, 1))
    if part.family == "pjtp":
        planes += [("end of the flats at T", v["t"], -1), ("floor of the tapped hole at L2", v["l2"], -1)]
        flats = [("W pin flats", v["w"] / 2, True, 2, v["t"] / 2)]
    if part.family == "pjr":
        flats = [("H hex nose pin", v["h"] / 2, True, 6, None), ("B hex socket", v["b"] / 2, False, 6, None)]
    return cylinders, planes, flats


def wanted_threads(part):
    """[(what, designation, from, to, printed)] along X. The page prints L1 as the threaded length of the body and L2 as the depth of the tapped
    pin end. On JJPPN it prints the length L of the M sleeve, not how far the thread runs on it: that is our drawing. Sizes for which it
    prints no coarse pitch are plain."""
    v = part.values
    if part.family == "pjlh" or part.family == "jjppn" and v["size"] == 2:
        return []
    size = f"M{v['size']:g}"
    if part.family == "jjppn":
        start = v["m"] + v["b"] + v["l1"] + v["t"]
        return [("thread over the M sleeve", size, start, start + v["l"], False)]
    found = [("body thread, L1 long from the body face", size, v["stroke"], v["stroke"] + v["l1"], True)]
    if part.family == "pjtp":
        found.append(("thread in the pin end, L2 deep", v["tap"], 0, v["l2"], True))
    return found


def thread_rows(rows, part, threads, src):
    wanted = wanted_threads(part)
    text = lambda names: ", ".join(sorted(names)) or "none"
    rows.eq("threads, where the page prints a coarse pitch", text(w[1] for w in wanted), text(str(t.get("designation")) for t in threads), src)
    for what, size, start, stop, printed in wanted:
        spans = [sorted(t["axis_point"][0] + t["axis"][0] * t[k] for k in ("start", "end")) for t in threads
                 if t.get("designation") == size and abs(t["axis"][0]) > .999999 and math.hypot(*t["axis_point"][1:]) < TOL]
        span = spans[0] if len(spans) == 1 else (None, None)
        if printed:
            rows.num(f"{what}: {size} starts at x", start, span[0], .01, src)
            rows.num(f"{what}: {size} ends at x", stop, span[1], .01, src)
            continue
        right = None not in span and abs(span[0] - start) <= .01 and abs(span[1] - stop) <= .01
        rows.rows.append((GAP if right else False, f"{what}: {size} from x to x", f"{start:g} to {stop:g}",
                          "-" if None in span else f"{span[0]:.3f} to {span[1]:.3f}", "+-0.01", src,
                          "the page prints the length of the sleeve, not of its thread; compared with our drawing, not the catalog; a shorter "
                          "thread fails"))


def surfaces(faces):
    cylinders, planes, flats = [], [], []
    for face in faces:
        cylinder, normal, at = face.get("cylinder"), face.get("plane_normal"), face.get("centroid")
        if cylinder and at and abs(cylinder["axis"][0]) / math.hypot(*cylinder["axis"]) > .999:
            cylinders.append((2 * cylinder["radius"], at[0]))
        elif normal and at and abs(normal[0]) > .999:
            planes.append((at[0], 1 if normal[0] > 0 else -1))
        elif normal and at and abs(normal[0]) < .001:
            reach = at[1] * normal[1] + at[2] * normal[2]
            flats.append((abs(reach), reach > 0, at[0]))
    return cylinders, planes, flats


def walls(faces, diameter):
    """The areas of the round faces of this diameter."""
    return [f["area"] for f in faces if f.get("cylinder") and f.get("area") is not None and abs(2 * f["cylinder"]["radius"] - diameter) <= TOL]


def nearest(values, want):
    return min(values, key=lambda v: abs(v - want), default=None)


def pin_wall_area(part, start, stop):
    """The round wall of the PJTP pin: the whole way round, less the share 2 acos(W / d) / pi that the two W flats take over T.
    (The face's centroid is not used: SolidCraft takes it from facets, 0.03 out on the longest pin; its area is exact.)"""
    v = part.values
    share = 2 * math.acos(min(1, v["w"] / v["pin_d"])) / math.pi     # no flat when W is the pin itself
    return math.pi * v["pin_d"] * (stop - start - share * v["t"])


def nose_radius(part, edges):
    """Where the arcs on the hexagon faces begin, nearest to the nose: R - sqrt(R^2 - (H/2)^2) for a ball end of radius R."""
    half = part.values["h"] / 2
    xs = [e["mid"][0] for e in edges if abs(math.hypot(*e["mid"][1:]) - half) < .01 and -TOL <= e["mid"][0] < part.values["r"]]
    return min(xs, default=None)


def evaluate(part, measurement, faces, edges, threads):
    rows, v = Rows(), part.values
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    rows.num("x of the pin nose", 0, lo[0] if lo else None, TOL, src)
    rows.num("overall length, pin fully out", part.overall, hi[0] - lo[0] if lo and hi else None, TOL, src)
    cylinders, planes, flats = surfaces(faces)
    want_cylinders, want_planes, want_flats = expected(part)
    for name, diameter, start, stop in want_cylinders:
        same = [x for d, x in cylinders if diameter is None or abs(d - diameter) <= TOL]
        if diameter is not None:
            rows.num(name + " diameter", diameter, diameter if same else nearest([d for d, _ in cylinders], diameter), TOL, src)
        if part.family == "pjtp" and name.startswith("d pin"):
            want = pin_wall_area(part, start, stop)
            rows.num("area of the round wall of: " + name, want, nearest(walls(faces, diameter), want), TOL, src)
        else:
            rows.num("x of the middle of: " + name, (start + stop) / 2, nearest(same, (start + stop) / 2), TOL, src)
    for name, x, side in want_planes:
        rows.num("x of the " + name, x, nearest([p for p, s in planes if s == side], x), TOL, src, "faces %+d X" % side)
    for name, distance, outward, count, middle in want_flats:
        same = [x for d, out, x in flats if out == outward and abs(d - distance) <= TOL]
        rows.eq(name + " faces", count, len(same), src)
        if middle is not None:
            rows.num("x of the middle of: " + name, middle, nearest(same, middle), TOL, src)
    if part.family == "pjr":
        rows.eq("flat faces across the pin nose (it is a ball end)", 0, sum(1 for x, s in planes if s == -1 and abs(x) <= TOL), src)
        want = v["r"] - math.sqrt(v["r"] ** 2 - (v["h"] / 2) ** 2)
        rows.num("R ball nose (where its arcs on the hexagon faces begin)", want, nose_radius(part, edges), .02, src, "R %g" % v["r"])
    thread_rows(rows, part, threads, src)
    scaled = [name + " diameter" for name, diameter, _, _ in want_cylinders if diameter is None]
    for name in scaled + (["depth of the B hex socket"] if part.family == "pjr" else []):
        rows.rows.append((GAP, name, "not printed", "-", "", src, "scaled from the drawing; never checked"))
    rows.rows.append((GAP, "spring, chamfers, undimensioned nose ends and sockets", "not printed", "-", "", src, "appearance or left out; never checked"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.faces", "params": {"body": part.code}},
                {"command": "model.edges", "params": {"body": part.code}}, {"command": "model.threads", "params": {}}]
    result = run_measure(design, commands, out, "spring-plunger")
    reply = lambda at, key: result[at][key] if isinstance(result[at], dict) else result[at][0][key]
    return evaluate(part, result[0], reply(1, "faces"), reply(2, "edges"), reply(3, "threads"))
