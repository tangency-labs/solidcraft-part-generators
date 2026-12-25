"""Spec check of an inserted straight locating pin against MISUMI 2019 US p.1612 or p.1613, read from data/ (never the design's tables).

The pin lies along X as the pages draw it: the back end at x = 0 (left), the tip toward +X (right). Each printed letter is measured on the
feature its lines end at:

  L   back end face to the start of the tip, so the pin is L + E or L + D/2 long
  E   start of the tip to its end face (tapered)       A   angle between the tip and the axis (tapered)
  SR  D/2, the spherical tip, from the end of L to the end of the pin
  D   the diameter                                      C   chamfer on the back end
  M   thread in the back end, depth l (tapped types)    MH  thread in the tip end face, depth l2 (tapered tip)
"""
import math

from runtime.check import GAP, Rows, run_measure

from .catalogue import DRILLS

TOL = .005
BODY = "Main"            # the recipe's name, whatever spelling of the code was typed


def rings(edges):
    """(x, radius) of every circular edge around the X axis, once each, by x and then by radius. Seam lines run along X and drop out."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < 1e-6:
            continue                                      # a collapsed edge, not a circle
        radii, places = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) > 1e-5 or max(places) - min(places) > 1e-5:
            continue
        if not any(abs(x - places[0]) < .002 and abs(r - radii[0]) < .002 for x, r in out):
            out.append((places[0], radii[0]))
    return sorted(out, key=lambda ring: (round(ring[0], 3) + 0.0, ring[1]))


def turned(profile):
    """Volume of a turned body from its outline [(x, radius), ...], straight between the points."""
    return sum(math.pi * (b[0] - a[0]) * (a[1] ** 2 + a[1] * b[1] + b[1] ** 2) / 3 for a, b in zip(profile, profile[1:]))


def envelope(rows, measurement, limits, src):
    """One closed body and its six limits, each with its sign."""
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    box = body.get("bbox") or {"min": [None] * 3, "max": [None] * 3}
    for i, (axis, low, high) in enumerate(limits):
        rows.num(f"from {axis}", low, box["min"][i], TOL, src)
        rows.num(f"to {axis}", high, box["max"][i], TOL, src)
    return body


def outline_rows(rows, expected, found, src):
    """Every circular edge of the outline by its place, first end to last: an extra, a missing or a moved one fails. -> {name: (x, radius)}"""
    ordered = sorted(expected, key=lambda ring: (round(ring[1], 3) + 0.0, ring[2]))
    rows.eq("circular edges of the outline", len(ordered), len(found), src)
    got = dict(zip([ring[0] for ring in ordered], found)) if len(ordered) == len(found) else {}
    for name, x, radius in ordered:
        rows.num(f"{name}: x", x, got[name][0] if got else None, TOL, src)
        rows.num(f"{name}: radius", radius, got[name][1] if got else None, TOL, src)
    return got


def letter(rows, name, spec, got, src, note=""):
    rows.num(name, spec, got, TOL, src, note)


def gap(rows, name, src, why):
    rows.rows.append((GAP, name, "not checked", "-", "", src, why))


def split_bore(found, tap, ends):
    """(the outline's circles, those of a tapped bore, the bore's radius). The tap drill is not printed: circles near its radius at the two
    ends of the hole belong to the bore."""
    bore = [ring for ring in found if abs(ring[1] - tap / 2) < .1 and any(abs(ring[0] - x) < .02 for x in ends)]
    radius = bore[0][1] if len(bore) == 2 and abs(bore[0][1] - bore[1][1]) < .002 else None
    return [ring for ring in found if ring not in bore], radius


def placed(threads):
    """(designation, low x, high x) of every thread on the X axis, by x; None for one that is not on it."""
    out = []
    for t in threads:
        axis, point = t["axis"], t["axis_point"]
        if abs(abs(axis[0]) - 1) > 1e-9 or math.hypot(point[1], point[2]) > .002:
            return None
        ends = sorted(point[0] + axis[0] * t[k] for k in ("start", "end"))
        out.append((t.get("designation"), *ends))
    return sorted(out, key=lambda t: t[1])


def thread_rows(rows, expected, threads, src):
    """`expected`: (name, designation, low x, high x) by x."""
    found = placed(threads)
    rows.eq("threads", len(expected), None if found is None else len(found), src)
    same = found is not None and len(found) == len(expected)
    for i, (name, designation, low, high) in enumerate(expected):
        one = found[i] if same else (None, None, None)
        rows.eq(f"{name}: size", designation, one[0], src)
        rows.num(f"{name}: from x", low, one[1], .01, src)
        rows.num(f"{name}: to x", high, one[2], .01, src)


def evaluate(part, measurement, edges, faces=(), threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    L, D, c, total = part.length, part.pin_d, part.chamfer, part.length + part.tip_l
    body = envelope(rows, measurement, (("X", 0, total), ("Y", -D / 2, D / 2), ("Z", -D / 2, D / 2)), src)
    found, bored = rings(edges), 0
    expected = []
    for name, size, low, high in (("M thread in the back end", part.thread, 0, part.thread_l),
                                  ("MH thread in the tip", part.tip_thread, total - part.tip_thread_l, total)):
        if size:
            found, radius = split_bore(found, DRILLS[size]["drill"], (low, high))
            rows.true(f"{name}: its bore", radius is not None, src)
            bored += math.pi * (radius or 0) ** 2 * (high - low)
            expected.append((name, size, low, high))
    names = ["back end, inner circle of the chamfer", "back end, outer circle of the chamfer", "start of the tip"]
    places = [(0, D / 2 - c), (c, D / 2), (L, D / 2)]
    if part.tip == "taper":
        names.append("end of the tip")
        places.append((total, part.tip_d / 2))
    got = outline_rows(rows, [(name, *place) for name, place in zip(names, places)], found, src)
    end, wall, start, tip = [got.get(name, (None, None)) for name in (*names, "end of the tip")[:4]]
    span = lambda a, b: None if a[0] is None or b[0] is None else b[0] - a[0]
    letter(rows, "L back end to the start of the tip", L, span(end, start), src)
    letter(rows, "D diameter", D, None if start[1] is None else 2 * start[1], src, f"nominal; the printed {part.grade} limits lie beside it")
    letter(rows, "C chamfer on the back end", c, span(end, wall), src)
    volume = turned(places)
    if part.tip == "taper":
        letter(rows, "E start of the tip to its end face", part.tip_l, span(start, tip), src)
        angle = math.degrees(math.atan2(start[1] - tip[1], tip[0] - start[0])) if got else None
        rows.num("A angle of the tip to the axis", part.angle, angle, .02, src, "degrees")
    else:
        high = (body.get("bbox") or {"max": [None]})["max"][0]
        letter(rows, "SR D/2, end of L to the end of the pin", D / 2, None if high is None or start[0] is None else high - start[0], src)
        volume += 2 * math.pi * (D / 2) ** 3 / 3
    thread_rows(rows, expected, threads, src)
    volume -= bored
    rows.num("volume from the printed letters", volume, body.get("volume_mm3"), volume * 2e-5, src, "mm3; a bore with its measured radius")
    if expected:
        gap(rows, "tap drill diameter and the end of the pilot hole", src, "not printed; chosen drill with a flat end at the printed thread depth")
    gap(rows, "center holes" + (" and identification groove" if part.part_type.startswith("C") else ""), src, "drawn without a size, not modeled")
    gap(rows, "material, surface treatment, hardness and roughness", src, "stated on the page, not geometry")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.edges", "params": {"body": BODY}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.threads", "params": {}}], out, "lpsta")
    return evaluate(part, result[0], _reply(result[1], "edges"), _reply(result[2], "faces"), _reply(result[3], "threads"))
