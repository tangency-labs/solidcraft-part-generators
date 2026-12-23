"""Spec check of an inserted lead screw against MISUMI 2019 US p.826, read from data/ on its own (never the design's tables).

The screw lies along X as the page draws it: left end face at x = 0, right end face at x = L. Each letter is measured on the feature its
extension lines end at: the flat faces across the axis, taken in order from the left, give L and the length of every step and thread;
the circular edges at a step's own face give its diameter. The features are picked by their place, never by their value. The two ends
have different steps, so a mirrored screw fails, and so does an A type built as a B type. The thread is a plain cylinder: its hand, pitch and
extent are part properties, compared with the data. The volume ties the features together.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

TOL = .002


def rings(edges):
    """(radius, x) of every circular edge around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < 1e-6:
            continue                                               # a collapsed edge, not a circle
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < 1e-4 and max(stations) - min(stations) < 1e-4:
            out.append((radii[0], stations[0]))
    return out


def sections(part):
    """(diameter letter, length letter, diameter, length, side) of every section between two flat faces, from the left end."""
    out = []
    before = "left"
    for letter, name, across, length in part.steps:
        if letter != "D":
            out.append((letter, name, across, length, before))
            continue
        before = "right"
        if part.necked:
            (_, a, b), (_, c, e) = part.threads
            out += [("D", "X", part.d, b - a, "left"), ("", "(80)", part.neck_d, c - b, "center"), ("D", "(Y)", part.d, e - c, "right")]
        else:
            out.append(("D", "thread", part.d, length, "middle"))
    return out


def volume(part):
    """The nominal volume in mm3, with the ring that R0.3 leaves in the corner of each step (Pappus)."""
    r = part.corner_r
    total = sum(math.pi / 4 * across**2 * length for _, _, across, length, _ in sections(part))
    for letter, _, across, _ in part.steps:
        if letter != "D":
            total += 2 * math.pi * r * r * (1 - math.pi / 4) * (across / 2 + r * (10 - 3 * math.pi) / (12 - 3 * math.pi))
    return total


def evaluate(part, measurement, faces, edges, metadata):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed screw body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    lo, hi = body.get("bbox", {}).get("min"), body.get("bbox", {}).get("max")
    rows.num("left end face at x = 0", 0, lo[0] if lo else None, TOL, src)
    rows.num("L, end face to end face, all steps included", part.length, hi[0] - lo[0] if lo and hi else None, TOL, src)
    for axis, name in ((1, "Y"), (2, "Z")):
        rows.num(f"D across the threads ({name})", part.d, hi[axis] - lo[axis] if lo and hi else None, TOL, src)

    want = sections(part)
    flat = [f for f in faces if f.get("plane_normal") and f.get("centroid")]
    across = [f for f in flat if abs(f["plane_normal"][0]) > 1 - 1e-6]
    places = uniq([f["centroid"][0] for f in across], tol=.001)
    rows.eq("flat faces across the axis", len(want) + 1, len(places), src, "the two end faces and every shoulder")
    rows.eq("other flat faces", 0, len(flat) - len(across), src, "no flat, slot or keyway")
    walls = hole_cylinders(faces)
    rows.true("every cylinder is on the axis", bool(walls) and all(abs(c["axis"][0]) > .999999 and math.hypot(*c["origin"][1:]) < 1e-4 for c in walls),
              src, "no cross hole or keyway")
    circles = rings(edges)
    ring = lambda x: [r for r, s in circles if x is not None and abs(s - x) < .001]
    rows.true("no center hole or tapped hole", len(places) > 1 and all(len(uniq(ring(x))) == 1 for x in (places[0], places[-1])), src,
              "one circle on each end face")

    ok = len(places) == len(want) + 1
    diameters = []
    for i, (letter, name, nominal, length, side) in enumerate(want):
        a, b = (places[i], places[i + 1]) if ok else (None, None)
        label = f"{name}, {side}" if name in ("thread", "(80)") else f"{name}, {side}: length of {letter}"
        rows.num(label, length, b - a if ok else None, TOL, src, "flat face to flat face, from the left end")
        # R0.3 widens the foot of a step, so its diameter is read at its free end; a thread and the center are read at both.
        ends = [] if not ok else [a] if side == "left" and letter != "D" else [b] if side == "right" and letter != "D" else [a, b]
        found = [(min if name == "(80)" else max)(ring(x), default=0) * 2 for x in ends]
        got = found[0] if found and max(found) - min(found) < 1e-4 else None
        diameters.append(got)
        if name == "(80)":
            rows.true("center narrower than D, as drawn", got is not None and got < part.d - TOL, src, "its diameter is not printed")
            rows.gap("center diameter", nominal, got, src, "not printed; D less the pitch is drawn (appearance, approximate)")
        else:
            rows.num(f"{letter} diameter, {side} ({name})", nominal, got, TOL, src, "h7 is not modeled" if letter != "D" else "crest of the thread")

    r = part.corner_r
    for i, (letter, name, nominal, _, side) in enumerate(want):
        if letter in ("D", ""):
            continue
        at, sign = (places[i + 1], -1) if ok and side == "left" else (places[i], 1) if ok else (None, 0)
        rad = nominal / 2
        good = at is not None and any(abs(q - rad - r) < .001 for q in ring(at)) and any(abs(q - rad) < .001 for q in ring(at + sign * r))
        rows.true(f"R0.3 at the foot of {letter}, {side}", good, src, "the corner with the next larger section")

    nominal = volume(part)
    rows.num("volume of the nominal shape", nominal, body.get("volume_mm3"), nominal * 1e-5, src, "derived from the printed values; mm3")
    meta = metadata.get("metadata") or metadata
    rows.eq("part number", part.code, meta.get("part_number"), "-")
    rows.eq("hand, pitch and extent of the thread", part.thread_text, meta.get("screw_thread"), src, "a property: the thread is a plain cylinder")
    gap = lambda name, spec, why: rows.rows.append((GAP, name, spec, "-", "", src, why))
    gap("thread form", "drawn", "a plain cylinder of diameter D; the page prints no root diameter or flank angle")
    gap("end chamfers", "drawn", "no size is printed; left out")
    if part.center == 30:
        gap("30 mm between the threads", "D h7", "same diameter as the threads, so it cannot be told apart on the solid; in the thread property")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}},
                                  {"command": "component.metadata", "params": {"component": part.code}}], out, "lead-screw")
    metadata = result[3][0] if isinstance(result[3], list) else result[3]
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"), metadata)
