"""Spec check of an inserted hexagonal rod against MISUMI 2019 US p.2496, read from data/ (never the design's tables).

The rod lies along X as the page draws it, its left end at x = 0. In the end view B lies horizontal (Y here) between two flats and (C) vertical
(Z) between two corners. L ends at the two end faces. MC is drawn in the left end, WMC in both ends, each M x 2 deep from its end face.
"""
import math

from runtime.check import GAP, Rows, run_measure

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


def letter(rows, name, spec, got, src, note=""):
    rows.num(name, spec, got, TOL, src, note)


def gap(rows, name, src, why):
    rows.rows.append((GAP, name, "not checked", "-", "", src, why))


def split_bore(found, tap, ends):
    """(the outline's circles, the radius of the tapped bores). The tap drill is not printed: circles near its radius at the ends of the
    tapped holes belong to the bores, one at each end."""
    bore = [ring for ring in found if abs(ring[1] - tap / 2) < .1 and any(abs(ring[0] - x) < .02 for x in ends)]
    same = len(bore) == len(ends) and max(r for _, r in bore) - min(r for _, r in bore) < .002
    return [ring for ring in found if ring not in bore], bore[0][1] if same else None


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


def flats(faces):
    """[(normal, distance from the origin)] of the flat faces, once each: a face cut in two by a seam counts once."""
    out = []
    for face in faces:
        normal, center = face.get("plane_normal"), face.get("centroid")
        if face.get("surface_type") != "plane" or not normal or not center:
            continue
        distance = sum(n * c for n, c in zip(normal, center))
        if not any(math.dist(normal, n) < 1e-4 and abs(distance - d) < TOL for n, d in out):
            out.append((normal, distance))
    return out


def evaluate(part, measurement, edges, faces=(), threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    L, B, tip = part.length, part.B, part.B / math.sqrt(3)
    body = envelope(rows, measurement, (("X", 0, L), ("Y", -B / 2, B / 2), ("Z", -tip, tip)), src)
    found = flats(faces)
    # a tapped hole that does not go through ends in a flat floor, which looks the same way as the end face it starts from
    floors = [(-1, -high) if low < TOL else (1, low) for _, low, high in part.bores if not (low < TOL and high > L - TOL)]
    rows.eq("flat faces: two ends, six sides and the floors of the blind holes", 8 + len(floors), len(found), src)
    wanted = [("left end face", (-1, 0, 0), 0), ("right end face", (1, 0, 0), L)]
    wanted += [(f"side at {60 * k} degrees from Y", (0, math.cos(k * math.pi / 3), math.sin(k * math.pi / 3)), B / 2) for k in range(6)]
    place = {}
    for name, normal, distance in wanted:
        same = [d for n, d in found if math.dist(n, normal) < 1e-4]
        inner = [d for side, d in floors if normal[0] == side]
        place[name] = max(same) if len(same) == 1 + len(inner) else None
        rows.num(name, distance, place[name], TOL, src, "distance from the origin")
    for side, distance in floors:
        name = f"floor of the {'left' if side < 0 else 'right'} hole at x = {abs(distance):g}"
        rows.true(name, any(math.dist(n, (side, 0, 0)) < 1e-4 and abs(d - distance) < .02 for n, d in found), src)
    left, right = place["left end face"], place["right end face"]
    letter(rows, "L end face to end face", L, None if None in (left, right) else left + right, src)
    for k in range(3):
        a, b = place[f"side at {60 * k} degrees from Y"], place[f"side at {60 * k + 180} degrees from Y"]
        letter(rows, f"B across flats, at {60 * k} degrees", B, None if None in (a, b) else a + b, src)
    box = body.get("bbox")
    rows.num("(C) across corners", part.corners, box["max"][2] - box["min"][2] if box else None, .051, src, "a reference, printed with one decimal")
    circles, radius = rings(edges), 0
    if part.bores:
        circles, radius = split_bore(circles, part.drill, [x for _, low, high in part.bores for x in (low, high)])
        rows.true("tapped bores where the code puts them", radius is not None, src)
    rows.eq("other circular edges", 0, len(circles), src)
    thread_rows(rows, [(name, part.thread, low, high) for name, low, high in part.bores], threads, src)
    volume = math.sqrt(3) / 2 * B * B * L - sum(math.pi * (radius or 0) ** 2 * (high - low) for _, low, high in part.bores)
    rows.num("volume from the printed letters", volume, body.get("volume_mm3"), volume * 2e-5, src, "mm3; a tapped bore with its measured radius")
    gap(rows, "beveled corners at both ends", src, "drawn without a size, left out")
    if part.bores:
        gap(rows, "tap drill and the end of the pilot hole", src, "not printed; a usual drill with a flat end at the printed thread depth")
    gap(rows, "material and roughness", src, "stated on the page, not geometry")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.edges", "params": {"body": BODY}},
                                  {"command": "model.faces", "params": {"body": BODY}},
                                  {"command": "model.threads", "params": {}}], out, "hexagonal-rod")
    return evaluate(part, result[0], _reply(result[1], "edges"), _reply(result[2], "faces"), _reply(result[3], "threads"))
