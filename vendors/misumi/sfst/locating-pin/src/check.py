"""Spec check of an inserted small diameter locating pin against MISUMI 2019 US p.1617, read from data/ (never the design's tables).

The pin lies along X as the page draws it: the back end at x = 0 (left), the tip toward +X (right). Each printed letter is measured on the
feature its lines end at:

  L   back end face to the end of the tip, so it includes the tip           D   the diameter
  C   0.1 on the back end (0.3 with CC); the flat type has 0.1 on the tip end too, also with CC
  E   length of the tapered tip, from its start to the end face             30 degrees: the whole cone, 15 to the axis
  SR  D/2, the spherical tip                                                 R   the nose of taper R, tangent to its cone
"""
import math

from runtime.check import GAP, Rows, run_measure

from .catalogue import CHAMFERS, DRAWING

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


def evaluate(part, measurement, edges, faces=(), threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    L, D, c, R = part.length, part.pin_d, part.chamfer, part.nose
    half = math.radians(DRAWING["tip_angle"] / 2)
    body = envelope(rows, measurement, (("X", 0, L), ("Y", -D / 2, D / 2), ("Z", -D / 2, D / 2)), src)
    names = ["back end, inner circle of the chamfer", "back end, outer circle of the chamfer", "start of the tip"]
    places = [(0, D / 2 - c), (c, D / 2)]
    if part.tip in ("flat", "tapered"):
        names.append("end face of the tip")
        places += [(L - part.tip_l, D / 2), (L, part.tip_d / 2)]
    elif part.tip == "sphere":
        places.append((L - R, D / 2))
    else:                                                 # the nose touches the cone where the cone's normal meets the axis
        names.append("cone meets the nose")
        touch = (L - R + R * math.sin(half), R * math.cos(half))
        places += [(touch[0] - (D / 2 - touch[1]) / math.tan(half), D / 2), touch]
    got = outline_rows(rows, [(name, *place) for name, place in zip(names, places)], rings(edges), src)
    end, wall, start, last = [got.get(name, (None, None)) for name in [*names, "none"][:4]]
    span = lambda a, b: None if a[0] is None or b[0] is None else b[0] - a[0]
    high = ((body.get("bbox") or {"max": [None]})["max"][0], 0)
    letter(rows, "L back end to the end of the tip", L, span(end, high), src)
    letter(rows, "D diameter", D, None if start[1] is None else 2 * start[1], src, "nominal; the printed limits lie beside it")
    letter(rows, "C chamfer on the back end", c, span(end, wall), src)
    volume = turned(places)
    if part.tip == "flat":
        letter(rows, "C0.1 on the tip end", CHAMFERS["C0.1"], span(start, last), src)
    if part.tip == "tapered":
        letter(rows, "E start of the tip to its end face", part.tip_l, span(start, last), src)
    if part.tip in ("tapered", "taper-r"):
        angle = 2 * math.degrees(math.atan2(start[1] - last[1], last[0] - start[0])) if got else None
        rows.num("30 degrees, included angle of the tip", DRAWING["tip_angle"], angle, .2, src, "degrees")
    if part.tip == "sphere":
        letter(rows, "SR D/2, start of the tip to its end", R, span(start, high), src)
        volume += 2 * math.pi * R ** 3 / 3
    if part.tip == "taper-r":
        letter(rows, "R nose, from the circle where it meets the cone", R, last[1] and last[1] / math.cos(half), src)
        letter(rows, "R nose, from that circle to the end", R, last[0] and span(last, high) / (1 - math.sin(half)), src)
        height = R - R * math.sin(half)
        volume += math.pi * height ** 2 * (3 * R - height) / 3
    rows.num("volume from the printed letters", volume, body.get("volume_mm3"), volume * 2e-5, src, "mm3; no other material or cut")
    gap(rows, "material, hardness and roughness, and the ground or polished tip", src, "stated on the page, not geometry")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.edges", "params": {"body": BODY}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.threads", "params": {}}], out, "sfst")
    return evaluate(part, result[0], _reply(result[1], "edges"), _reply(result[2], "faces"), _reply(result[3], "threads"))
