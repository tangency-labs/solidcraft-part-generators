"""Spec check of an inserted clamp plate, shim or grub screw set against MISUMI 2019 US pp.1720 and 1721, read from data/ on its own (never
the design's tables). It follows the list of letters and features taken from the page, not the recipe.

Plates and shims lie on XY with a corner at the origin: L along X, A along Y, T along Z. The printed Y of a plate and e of a shim start at
the +Y long side; the counterbores and the rounds are on the +Z face (the work face), the slots of a shim open at the -Y side.
Sets lie along X: the pad's (or cap's) work face at x = 0, the tool end of the screw at the far end. A printed diameter is looked for at its
own station, so a swapped letter or a mirrored part puts a circle in the wrong place. Values the page does not print are GAP rows.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

from .catalogue import DRAWING

BAND = 0.002        # printed values without a tolerance: the model sits on them
NOISE = 1e-6        # measuring noise at a printed limit
ROOT3 = math.sqrt(3)
COARSE = {4: 0.7, 6: 1, 8: 1.25, 10: 1.5, 12: 1.75, 16: 2, 20: 2.5}


def num(rows, name, spec, got, src, note=""):
    rows.num(name, float(spec), got, BAND, src, note)


def limits(rows, name, nominal, letter, got, src):
    low, high = nominal + DRAWING[letter + "_lower"], nominal + DRAWING[letter + "_upper"]
    rows.num(name, (low + high) / 2, got, (high - low) / 2 + NOISE, src, f"printed limits {low:.6g} to {high:.6g} mm")


def never(rows, name, src, why):
    rows.rows.append((GAP, name, "no size", "-", "", src, "DECLARED GAP: " + why + "; never checked"))


def planes(faces, axis):
    """(sign of the normal, centroid) of every flat face whose normal lies along the axis."""
    out = []
    for face in faces:
        n, c = face.get("plane_normal"), face.get("centroid")
        if face.get("surface_type", "plane") == "plane" and n and c and not face.get("cylinder") and abs(n[axis]) > .999999:
            out.append((1 if n[axis] > 0 else -1, c))
    return out


def circle_at(edges, center, radius, axis, station):
    """Whether an edge runs on this circle: every measured point at `station` along the axis and at `radius` from the center."""
    u, v = [i for i in range(3) if i != axis]
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if all(points) and math.dist(points[0], points[1]) > NOISE and all(
                abs(p[axis] - station) < BAND and abs(math.hypot(p[u] - center[u], p[v] - center[v]) - radius) < BAND for p in points):
            return True
    return False


def rings(edges):
    """(radius, x) of every circular edge around the X axis, once each. A closed edge is measured at two opposite points only, so its
    center is their middle: a hole beside the axis is left out even when both points are equally far from the axis."""
    out = []
    for edge in edges:
        a, m, b = (edge.get(k) for k in ("start", "mid", "end"))
        if not (a and m and b) or math.dist(a, m) < NOISE or max(abs(p[0] - a[0]) for p in (m, b)) > 1e-5:
            continue
        if math.dist(a, b) < NOISE and math.hypot(a[1] + m[1], a[2] + m[2]) > 1e-4:
            continue
        radii = [math.hypot(p[1], p[2]) for p in (a, m, b)]
        if max(radii) - min(radii) < 1e-5 and not any(abs(radii[0] - r) < 1e-4 and abs(a[0] - x) < 1e-4 for r, x in out):
            out.append((radii[0], a[0]))
    return sorted(out, key=lambda ring: (ring[1], ring[0]))


def ring_rows(rows, body, circles, printed, unprinted, src):
    """`printed`: (letter, x, diameter), each looked for at its own station. Every other circle of the body must be one of `unprinted`:
    (feature, x, diameter, printed letter of the diameter or ""); its station is a declared gap. Returns the unprinted circles found, in the order of the list."""
    left = list(circles)
    for letter, x, diameter in printed:
        here = [c for c in circles if abs(c[1] - x) < BAND]
        near = min(here, key=lambda c: abs(2 * c[0] - diameter), default=None)
        num(rows, f"{body}: {letter} at x = {x + 0.0:.6g}", diameter, 2 * near[0] if near else None, src)
        if near and near in left and abs(2 * near[0] - diameter) <= BAND:
            left.remove(near)
    rows.eq(f"{body}: circles with no printed size", len(unprinted), len(left), src)
    if len(left) != len(unprinted):
        return [None] * len(unprinted)
    # circles at one station differ in measured x by noise only: among those, the smaller diameter comes first
    stations = []
    for circle in sorted(left, key=lambda c: c[1]):
        if stations and circle[1] - stations[-1][0][1] < BAND:
            stations[-1].append(circle)
        else:
            stations.append([circle])
    left = [circle for station in stations for circle in sorted(station)]
    order = sorted(range(len(unprinted)), key=lambda i: unprinted[i][1:3])
    found = [None] * len(unprinted)
    for i, circle in zip(order, left):
        found[i] = circle
        feature, x, diameter, letter = unprinted[i]
        below = max((v for _, v, _ in printed if v <= x + BAND), default=-math.inf)
        above = min((v for _, v, _ in printed if v >= x - BAND), default=math.inf)
        rows.true(f"{body}: {feature}, between the same printed stations as drawn", below - BAND <= circle[1] <= above + BAND, src)
        rows.gap(f"{body}: {feature}, station x", x, circle[1], src, "not printed for this size, see sources.toml; never checked")
        if letter:
            num(rows, f"{body}: {feature}, diameter {letter}", diameter, 2 * circle[0], src)
        else:
            rows.gap(f"{body}: {feature}, diameter", diameter, 2 * circle[0], src, "not printed for this size, see sources.toml; never checked")
    return found


# ---- plates and shims

def flat_part(rows, part, box, faces, edges, src):
    lo, hi = box
    r, plate = part.row, part.design == "pcwn-clamp-plate"
    for axis, name in ((0, "left end at x = 0"), (1, "-Y long side at y = 0"), (2, "mounting face at z = 0")):
        num(rows, name, 0, lo[axis], src)
    if plate:
        for letter, nominal, axis in (("L", part.length, 0), ("A", r["A"], 1), ("T", part.T, 2)):
            limits(rows, f"{letter} {('length', 'width', 'thickness')[axis]}", nominal, letter, hi[axis] - lo[axis], src)
    else:
        for letter, nominal, axis in (("L", part.length, 0), ("A", r["A"], 1), ("T", part.T, 2)):
            num(rows, f"{letter} {('length', 'width', 'thickness')[axis]}", nominal, hi[axis] - lo[axis], src)
    upright = sorted((c for c in hole_cylinders(faces) if abs(c["axis"][2]) > .999999), key=lambda c: c["origin"][0])
    (plate_rows if plate else shim_rows)(rows, part, lo, hi, faces, edges, upright, src)


def pair(rows, name, cylinders, diameter, src):
    """The two bores of this diameter, left and right."""
    found = [c for c in cylinders if abs(2 * c["radius"] - diameter) < BAND]
    rows.eq(f"{name} {diameter:g}: two of them", 2, len(found), src)
    return found if len(found) == 2 else [None, None]


def plate_rows(rows, part, lo, hi, faces, edges, upright, src):
    r = part.row
    rows.eq("upright bores: two holes and two counterbores", 4, len(upright), src)
    holes, sinks = pair(rows, "d through hole", upright, r["d"], src), pair(rows, "d1 counterbore", upright, r["d1"], src)
    for kind, found in (("hole", holes), ("counterbore", sinks)):
        for side, bore in zip(("left", "right"), found):
            at = bore["origin"] if bore else None
            num(rows, f"X {side} end to the {kind} center", r["X"], (at[0] - lo[0] if side == "left" else hi[0] - at[0]) if at else None, src)
            num(rows, f"Y +Y long side to the {side} {kind} center", r["Y"], hi[1] - at[1] if at else None, src)
    floors = [c[2] for sign, c in planes(faces, 2) if sign > 0 and lo[2] + BAND < c[2] < hi[2] - BAND]
    rows.eq("two counterbore floors that face the work face", 2, len(floors), src)
    num(rows, "h work face to counterbore floor", r["h"], hi[2] - floors[0] if len(uniq(floors, 1e-4)) == 1 else None, src)
    rows.true("counterbores open on the work face (+Z)", all(s and circle_at(edges, s["origin"], r["d1"] / 2, 2, hi[2]) for s in sinks), src)
    rows.true("through holes open on the mounting face (-Z)", all(h and circle_at(edges, h["origin"], r["d"] / 2, 2, lo[2]) for h in holes), src)
    lying = [c for c in hole_cylinders(faces) if abs(c["axis"][2]) < 1e-6]
    if part.part_type == "PCWJ":
        rows.eq("no rounds (PCWJ)", 0, len(lying), src)
        return
    rows.eq("four rounds", 4, len(lying), src)
    largest = DRAWING["round_max"]
    for name, along, across, end in (("-Y edge", 0, 1, lo), ("+Y edge", 0, 1, hi), ("left edge", 1, 0, lo), ("right edge", 1, 0, hi)):
        inward = 1 if end is lo else -1
        got = [c["radius"] for c in lying if abs(c["axis"][along]) > .999999 and abs(c["origin"][2] + c["radius"] - hi[2]) < 1e-4
               and abs(c["origin"][across] - inward * c["radius"] - end[across]) < 1e-4]
        rows.num(f"R1 or less on the {name} of the work face", largest / 2, got[0] if len(got) == 1 and got[0] > NOISE else None,
                 largest / 2 + NOISE, src, "any round up to R1; R1 is drawn")


def shim_rows(rows, part, lo, hi, faces, edges, upright, src):
    r = part.row
    rows.eq("round slot ends", 2, len(upright), src)
    ends = pair(rows, "R round slot end, diameter", upright, r["D"], src)
    walls = [c for _, c in planes(faces, 0) if lo[0] + BAND < c[0] < hi[0] - BAND]
    rows.eq("slot walls", 4, len(walls), src)
    walls = sorted(walls, key=lambda c: c[0])
    for i, (side, end) in enumerate(zip(("left", "right"), ends)):
        at = end["origin"] if end else None
        mine = walls[2 * i:2 * i + 2] if len(walls) == 4 else None
        num(rows, f"D {side} slot width", r["D"], mine[1][0] - mine[0][0] if mine else None, src)
        num(rows, f"b {side} end to the slot center line", r["b"], ((mine[0][0] + mine[1][0]) / 2 - lo[0] if i == 0 else hi[0] - (mine[0][0] + mine[1][0]) / 2) if mine else None, src)
        num(rows, f"b {side} end to the center of the round end", r["b"], (at[0] - lo[0] if i == 0 else hi[0] - at[0]) if at else None, src)
        num(rows, f"e closed +Y long side to the center of the {side} round end", r["e"], hi[1] - at[1] if at else None, src)
        rows.true(f"{side} slot opens at the -Y long side", at and mine and all(abs(2 * w[1] - lo[1] - at[1]) < BAND for w in mine), src,
                  "its walls run from the center of the round end to that side")


# ---- grub screw sets

def thread_rows(rows, part, threads, start, end, src):
    mm = part.row["M"]
    rows.eq("one thread", 1, len(threads), src)
    thread = threads[0] if len(threads) == 1 else {}
    name = str(thread.get("designation", "")).replace(" ", "")
    rows.true(f"M{mm} coarse thread", name in (f"M{mm}", f"M{mm}x{COARSE[mm]:g}"), src, f"the thread reads {name or '-'}")
    got = None
    if thread and start is not None and end is not None:
        got = sorted(thread["axis_point"][0] + thread["axis"][0] * thread[key] for key in ("start", "end"))
    rows.true("the thread runs from the tool end to the cylinder's other end", got and abs(got[0] - start) < .01 and abs(got[1] - end) < .01, src)


def tool_end(rows, part, end, faces, src):
    """The hexagon socket, or the slot of SGBS; returns the station of the slot floor."""
    walls = [(f["plane_normal"], f["centroid"]) for f in faces if f.get("surface_type", "plane") == "plane" and f.get("plane_normal") and f.get("centroid")
             and not f.get("cylinder") and abs(f["plane_normal"][0]) < 1e-6]
    apart = [abs(n[1] * c[1] + n[2] * c[2]) for n, c in walls]
    depth = 2 * (end - walls[0][1][0]) if walls and end is not None else None
    floor = end - depth if depth else None
    level = floor is not None and any(sign > 0 and abs(c[0] - floor) < BAND for sign, c in planes(faces, 0))
    slot = part.part_type == "SGBS"
    rows.eq("slot walls" if slot else "hexagon socket flats", 2 if slot else 6, len(walls), src)
    rows.true(("slot" if slot else "socket") + " opens at the tool end, with a flat floor", level and all(abs(c[0] - walls[0][1][0]) < BAND for _, c in walls), src)
    if slot:
        rows.gap("slot width", part.scaled["slot_w"], 2 * apart[0] if apart else None, src, "scaled from the drawing; never checked")
        rows.gap("slot depth", part.scaled["slot_h"], depth, src, "scaled from the drawing; never checked")
        return floor
    letter = "B1" if "B1" in part.row else "B"
    across = uniq([2 * a for a in apart], 1e-4)
    num(rows, f"{letter} socket across flats", part.row[letter], across[0] if len(across) == 1 else None, src)
    rows.gap("socket depth", part.scaled["socket_h"], depth, src, "scaled from the drawing; never checked")
    return None


def expected(part):
    """The circles of each body: {body: (printed, unprinted)}, the start of the screw, where its lowest point must be, and the overall end."""
    r, s = part.row, part.scaled
    design, m = part.design, part.row["M"]
    if design == "pcwn-ball-screw":
        e, ball, neck = r["e"], r["B"], s["neck_d"]
        end = e + part.length
        center = e + ball / 2
        return {"screw": ([("M at the tool end", end, m)],
                          [("start of the neck on the ball", center + math.sqrt(ball ** 2 - neck ** 2) / 2, neck, ""), ("end of the neck", e + s["neck_x"], neck, ""),
                           ("start of the thread", e + s["thread_x"], m, "M")]),
                "pad": ([("D, work face", 0, r["D"]), ("D, top of the wall h", r["h"], r["D"]), ("d, top of the collar H", r["H"], r["d"]),
                         ("B, bore at the top of the collar H", r["H"], ball)],
                        [("foot of the collar", s["collar_x"], r["d"], "d"), ("end of the bore", r["H"] - s["bore_h"], ball, "B")])}, e, end
    if design in ("pcwn-thrust-screw", "pcwn-wide-thrust-screw"):
        wide = design == "pcwn-wide-thrust-screw"
        base = DRAWING["cap_floor"] if part.part_type == "SGTPP" else 0
        seat = base + r["e2" if wide else "e1"]
        end = seat + part.length
        bodies = {"screw": ([("B, end flange Z2", seat + r["Z2"], r["B"]), ("b, neck at Z2", seat + r["Z2"], r["b"]), ("b, end of the neck Z1", seat + r["Z1"], r["b"]),
                             ("M at the tool end", end, m)],
                            [("rim of the dome", seat + s["dome_h"], r["b"], "b"), ("end flange, lower edge", seat + s["dome_h"], r["B"], "B"),
                             ("start of the thread", seat + r["Z1"] + s["cone_l"], m, "M")])}
        if not wide:
            bodies["pad"] = ([("D, work face", 0, r["D"]), ("D, top of the foot h1", r["h1"], r["D"]), ("d, collar at h1", r["h1"], r["d"]),
                              ("d, top of the collar H1", r["H1"], r["d"]), ("C, bore at the top H1", r["H1"], r["C"]),
                              ("C, end of the bore wall t below the top", r["H1"] - r["t"], r["C"])], [])
            return bodies, seat, end
        bodies["pad"] = ([("D, lower face", base, r["D"]), ("D, top of the wall h2", base + r["h2"], r["D"]), ("d (in parentheses), top face H2", base + r["H2"], r["d_wide"]),
                          ("C (in parentheses), bore at the top H2", base + r["H2"], r["C_wide"])], [("end of the bore", base + r["H2"] - s["bore_h"], r["C_wide"], "C")])
        if base:
            bodies["cap"] = ([("D1, lower face", 0, r["D1"]), ("1.5 floor, under the pad", base, r["D"])],
                             [("top edge, inside", s["cap_h"], r["D"], "D"), ("top edge, outside", s["cap_h"], r["D1"], "D1")])
        return bodies, seat, end
    joint = "cone end of the pad"
    if design == "pcwn-stainless-screw":
        top, stop, neck, gap = DRAWING["flange_t"], r["L1"], r["d"], r["l"]
        bodies = {"pad": ([("D, work face", 0, r["D"]), ("D, top of the flange 3", top, r["D"]), ("D1, boss on the flange 3", top, r["D1"]),
                           ("D1, start of the cone L2", top + r["L2"], r["D1"])], [(joint, stop, s["cone_d"], "")])}
        letter = "d"
    elif design == "pcwn-rubber-screw":
        base, top, gap, neck, letter = r["t"], r["t"] + r["L1"], DRAWING["neck_l"], s["neck_d"], ""
        stop = top + r["L2"]
        bodies = {"rubber face": ([("D, work face", 0, r["D"]), ("D, thickness t", base, r["D"])], []),
                  "pad": ([("D, on the rubber t", base, r["D"]), ("D, top of the flange L1", top, r["D"])],
                          [("boss on the flange", top, s["boss_d"], ""), ("start of the cone", top + s["boss_l"], s["boss_d"], ""), (joint, stop, s["cone_d"], "")])}
    else:
        top, gap, neck, letter = r["L1"], DRAWING["neck_l"], r["D2"], "D2"
        stop = top + r["L2"]
        bodies = {"pad": ([("D, work face", 0, r["D"]), ("D, top of the flange L1", top, r["D"]), ("D1, boss on the flange L1", top, r["D1"]),
                           ("D1, start of the cone L3", top + r["L3"], r["D1"])], [(joint, stop, s["cone_d"], "")])}
    printed = [("M, start of the thread, neck 2 mm long", stop + gap, m), ("M at the tool end", part.length, m)]
    necks = [(f"{letter or 'neck'}, start of the neck", stop, neck), (f"{letter or 'neck'}, end of the neck", stop + gap, neck)]
    bodies["screw"] = (printed + (necks if letter else []), [] if letter else [(*n, "") for n in necks])
    return bodies, stop, part.length


def hole_rows(rows, part, faces, edges, src):
    """SGKA: four through holes d1 on P, two on each axis of the end view."""
    r = part.row
    found = [c for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) > .01]
    rows.eq("flange holes", 4, len(found), src)
    for name, y, z in (("+Z", 0, 1), ("-Z", 0, -1), ("+Y", 1, 0), ("-Y", -1, 0)):
        mine = [c for c in found if c["origin"][1] * y + c["origin"][2] * z > .9 * math.hypot(*c["origin"][1:])]
        one = mine[0] if len(mine) == 1 else None
        num(rows, f"d1 of the {name} hole", r["d1"], 2 * one["radius"] if one else None, src)
        num(rows, f"P, twice the axis to the {name} hole center", r["P"], 2 * (one["origin"][1] * y + one["origin"][2] * z) if one else None, src)
        num(rows, f"{name} hole, offset from its axis", 0, one["origin"][1] * z - one["origin"][2] * y if one else None, src)
        rows.true(f"{name} hole goes through the flange L1", one and all(circle_at(edges, one["origin"], r["d1"] / 2, 0, x) for x in (0, r["L1"])), src)


def screw_set(rows, part, boxes, faces, edges, threads, src):
    """`boxes`, `faces` and `edges` are per body, in the order of body_names."""
    bodies, low, end = expected(part)
    names = body_names(part)
    found = {}
    screw_box = boxes[names.index("screw")]
    for name, box, f, e in zip(names, boxes, faces, edges):
        circles = rings(e)
        if name == "screw":
            floor = tool_end(rows, part, box[1][0] if box else None, f, src)
            if floor is not None:      # the slot floor meets the thread cylinder in two arcs
                circles = [c for c in circles if not (abs(c[1] - floor) < BAND and abs(2 * c[0] - part.row["M"]) < BAND)]
            starts = [x for radius, x in circles if abs(2 * radius - part.row["M"]) < BAND]
            thread_rows(rows, part, threads, min(starts, default=None), box[1][0] if box else None, src)
        found[name] = ring_rows(rows, name, circles, *bodies[name], src)
    bottom, top = (screw_box[0][0], screw_box[1][0]) if screw_box else (None, None)
    lowest = min((b[0][0] for b in boxes if b), default=None)
    num(rows, "work face at x = 0", 0, lowest, src)
    joined = part.design in ("pcwn-stainless-screw", "pcwn-rubber-screw", "pcwn-flanged-screw")
    if joined:
        num(rows, "L work face to tool end face, pad included", part.length, top - lowest if screw_box else None, src)
        num(rows, "end of the pad, where the neck starts", low, bottom, src)
        if part.design == "pcwn-flanged-screw":
            hole_rows(rows, part, faces[names.index("pad")], edges[names.index("pad")], src)
        never(rows, "joint of screw and pad inside the pad", src, "not shown on the page; the screw ends at the pad's end face")
        return
    num(rows, "L lowest point to tool end face, pad not included", part.length, top - bottom if screw_box else None, src)
    pad_box = boxes[names.index("pad")]
    letter = {"pcwn-ball-screw": "e", "pcwn-thrust-screw": "e1"}.get(part.design, "e2")
    num(rows, f"{letter} pad work face to the lowest point of the screw", part.row[letter], bottom - pad_box[0][0] if screw_box and pad_box else None, src)
    first = found["screw"][0]
    height = first[1] - bottom if first and bottom is not None else None
    sphere = (height ** 2 + first[0] ** 2) / height if height and height > NOISE else None
    if part.design == "pcwn-ball-screw":
        num(rows, "B ball diameter", part.row["B"], sphere, src, "from the lowest point and the circle where the neck starts")
    never(rows, "cone at the bottom of the pad bore", src, "drawn as about 120 degrees, without a size")
    never(rows, "retaining ring and its groove, recesses, pad edge rounds and chamfers", src, "drawn without a size, left out")


def body_names(part):
    return {"SGTPP": ["screw", "cap", "pad"], "SGKG": ["screw", "rubber face", "pad"]}.get(part.part_type, ["screw", "pad"])


def order(bodies):
    """The screw reaches farthest along X; the others from the work face up."""
    ranked = sorted(bodies, key=lambda b: -b["bbox"]["max"][0])
    return ranked[:1] + sorted(ranked[1:], key=lambda b: b["bbox"]["min"][0])


def evaluate(part, measurement, faces, edges, threads):
    """`faces` and `edges` are lists per body, in the order of `order`."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = order(measurement.get("bodies", []))
    flat = part.T > 0
    want = 1 if flat else len(body_names(part))
    rows.eq("closed bodies", want, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    if len(bodies) != want:
        return rows
    boxes = [(b["bbox"]["min"], b["bbox"]["max"]) for b in bodies]
    if flat:
        flat_part(rows, part, boxes[0], faces[0], edges[0], src)
        never(rows, "hardness, surface roughness and material", src, "not geometry")
        return rows
    screw_set(rows, part, boxes, faces, edges, threads, src)
    never(rows, "thread end chamfers, socket drill cone", src, "drawn without a size, left out")
    if part.mass_g != "":
        rows.rows.append((GAP, "mass", f"{part.mass_g} g", "-", "", src, "DECLARED GAP: printed; no density is printed; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    measured = run_measure(design, [{"command": "inspect.measure", "params": {}}], out, "clamp-plate")[0]
    names = [b["name"] for b in order(measured.get("bodies", []))]
    commands = [{"command": command, "params": {"body": name}} for name in names for command in ("model.faces", "model.edges")]
    replies = run_measure(design, commands + [{"command": "model.threads", "params": {}}], out, "clamp-plate-faces")
    faces = [_reply(replies[2 * i], "faces") for i in range(len(names))]
    edges = [_reply(replies[2 * i + 1], "edges") for i in range(len(names))]
    return evaluate(part, measured, faces, edges, _reply(replies[-1], "threads"))
