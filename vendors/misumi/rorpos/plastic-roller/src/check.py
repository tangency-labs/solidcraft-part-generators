"""Spec check of an inserted plastic roller with bearings against MISUMI 2019 US pp.1152-1153, read from data/ on its own (never the design's tables).

Frame: the axis is X. The end face with the flange E is at x = 0, the end face with the flange G at x = E + L + G; a straight roller runs
from 0 to L. Bodies: the plastic roller and a bearing in each end. Checked from the faces, edges and boxes of each body: the length, D, F,
which flange is E and which is G, the hole dh, the seats D1 of depth B, both bearings d x D1 x B (drawn as plain rings) and their places.
"""
import math

from runtime.check import GAP, Rows, run_measure

BAND = .002
NEAR = 1e-4


def rings(edges):
    """(radius, x) of every circular edge around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < NEAR:
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < NEAR and max(stations) - min(stations) < NEAR:
            out.append((radii[0], stations[0]))
    return out


def has_ring(circles, radius, x):
    return any(abs(r - radius) < BAND and abs(s - x) < BAND for r, s in circles)


def coaxial(faces):
    """The different radii of the cylinder walls around the X axis, smallest first."""
    found = []
    for face in faces:
        c = face.get("cylinder")
        if c and abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < NEAR:
            if not any(abs(c["radius"] - r) < NEAR for r in found):
                found.append(c["radius"])
    return sorted(found)


def tube_rows(rows, name, solid, inner, outer, x0, x1, src, labels):
    """A plain ring: its inside and outside diameter, its place along X and its four sharp edges."""
    body, faces, edges = solid
    walls, circles = coaxial(faces), rings(edges)
    rows.eq(f"{name}: one wall inside, one outside", 2, len(walls), src)
    first, last = walls if len(walls) == 2 else (None, None)
    rows.num(f"{name}: {labels[0]}", inner, None if first is None else 2 * first, BAND, src)
    rows.num(f"{name}: {labels[1]}", outer, None if last is None else 2 * last, BAND, src)
    rows.num(f"{name}: starts at", x0, body["bbox"]["min"][0], BAND, src)
    rows.num(f"{name}: ends at", x1, body["bbox"]["max"][0], BAND, src)
    for x in (x0, x1):
        rows.true(f"{name}: sharp edges at x = {x}", has_ring(circles, inner / 2, x) and has_ring(circles, outer / 2, x), src, "as drawn")


def body_rows(rows, part, solid, src):
    body, faces, edges = solid
    inside, circles = [r for r in coaxial(faces) if r < part.seat / 2 + .75], rings(edges)
    rows.num("roller: first end face at x = 0", 0, body["bbox"]["min"][0], BAND, src)
    rows.num("roller: whole length to the other end face", part.length, body["bbox"]["max"][0], BAND, src, "L, or E + L + G")
    rows.eq("roller: walls inside (dh and D1)", 2, len(inside), src)
    small, large = inside if len(inside) == 2 else (None, None)
    rows.num("roller: dh between the bearings", part.inner, None if small is None else 2 * small, BAND, src)
    rows.num("roller: D1 seats of the bearings", part.seat, None if large is None else 2 * large, BAND, src)
    for x, floor in ((0, part.width), (part.length, part.length - part.width)):
        rows.true(f"roller: D1 opens in the end face at x = {x}", has_ring(circles, part.seat / 2, x), src)
        rows.true(f"roller: seat B deep, to x = {floor}", has_ring(circles, part.seat / 2, floor) and has_ring(circles, part.inner / 2, floor), src)


def outside_rows(rows, part, solid, src):
    body, faces, edges = solid
    walls, circles = [r for r in coaxial(faces) if r > part.seat / 2 + .75], rings(edges)
    if not part.flanged:
        rows.num("D outside diameter", part.barrel, 2 * walls[0] if len(walls) == 1 else None, BAND, src)
        for x in (0, part.length):
            rows.true(f"D reaches the end face at x = {x} with a sharp edge", has_ring(circles, part.barrel / 2, x), src, "as drawn")
        return
    rows.eq("walls outside (D and F)", 2, len(walls), src)
    barrel, flange = walls if len(walls) == 2 else (None, None)
    rows.num("D between the flanges", part.barrel, None if barrel is None else 2 * barrel, BAND, src)
    rows.num("F across the flanges", part.outer, None if flange is None else 2 * flange, BAND, src)
    for name, face, inside in (("E, the flange at x = 0", 0, part.near), ("G, the flange at the far end", part.length, part.length - part.far)):
        rows.true(f"{name}: F at the end face", has_ring(circles, part.outer / 2, face), src)
        rows.true(f"{name}: down to D at x = {inside}", has_ring(circles, part.outer / 2, inside) and has_ring(circles, part.barrel / 2, inside), src)
    between = sorted(s for r, s in circles if abs(r - part.barrel / 2) < BAND)
    rows.num("L between the flanges", part.barrel_length, between[-1] - between[0] if len(between) > 1 else None, BAND, src)


def evaluate(part, solids, threads):
    """`solids`: (measured body, its faces, its edges) of every body of the part."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    rows.eq("closed bodies (roller and two bearings)", 3, sum(1 for body, _, _ in solids if body.get("closed")), src)
    reach = lambda solid: solid[0]["bbox"]["max"][0] - solid[0]["bbox"]["min"][0]
    short = sorted((s for s in solids if reach(s) < part.length / 2), key=lambda s: s[0]["bbox"]["min"][0])
    full = [s for s in solids if reach(s) >= part.length / 2]
    if len(short) != 2 or len(full) != 1:
        rows.true("two bearings and the roller can be told apart", False, src)
        return rows
    body_rows(rows, part, full[0], src)
    outside_rows(rows, part, full[0], src)
    for name, solid, x0 in (("bearing at x = 0", short[0], 0), ("bearing at the far end", short[1], part.length - part.width)):
        tube_rows(rows, name, solid, part.bore, part.seat, x0, x0 + part.width, src, ("d bore", "D1 in the roller"))
    rows.eq("threads", 0, len(threads), src)
    for name, why in (("rings, balls and shields of the bearings", "drawn as one plain ring; never checked"), ("tolerances", "none printed; never checked")):
        rows.rows.append((GAP, name, "-", "-", "", src, why))
    return rows


def check(part, design, out):
    first = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "roller")
    bodies = first[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    found = run_measure(design, commands, out, "roller-geometry") if commands else []
    solids = [(body, found[2 * i].get("faces", []), found[2 * i + 1].get("edges", [])) for i, body in enumerate(bodies)]
    return evaluate(part, solids, first[1].get("threads", []))
