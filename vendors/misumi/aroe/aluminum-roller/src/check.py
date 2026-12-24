"""Spec check of an inserted aluminum roller against MISUMI 2019 US p.1156, read from data/ on its own (never the design's tables).

Frame: the axis is X, the end faces are at x = 0 and x = L. One body. Checked from its faces, edges and box: D, L, the seat d and its
depth B at both ends, and the bore P between the seats.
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


def evaluate(part, solids, threads):
    """`solids`: (measured body, its faces, its edges) of every body of the part."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    rows.eq("one closed body", 1, sum(1 for body, _, _ in solids if body.get("closed")), src)
    if len(solids) != 1:
        rows.true("the body can be told apart", False, src)
        return rows
    body, faces, edges = solids[0]
    lo, hi = body["bbox"]["min"], body["bbox"]["max"]
    rows.num("first end face at x = 0", 0, lo[0], BAND, src)
    rows.num("L to the other end face", part.length, hi[0], BAND, src)
    for side, got in (("+Y", hi[1]), ("-Y", -lo[1]), ("+Z", hi[2]), ("-Z", -lo[2])):
        rows.num(f"D/2 on the {side} side", part.outer / 2, got, BAND, src)
    walls, circles = coaxial(faces), rings(edges)
    rows.eq("coaxial walls (P, d and D)", 3, len(walls), src)
    through, seat, outer = walls if len(walls) == 3 else (None, None, None)
    for name, spec, got, note in (("D outside diameter", part.outer, outer, "the drawing labels it d, the table D"),
                                  ("d seat", part.seat, seat, "printed H7; drawn at the nominal diameter"),
                                  ("P bore between the seats", part.through, through, "")):
        rows.num(name, spec, None if got is None else 2 * got, BAND, src, note)
    for x, floor in ((0, part.depth), (part.length, part.length - part.depth)):
        rows.true(f"D and d reach the end face at x = {x} with sharp edges", has_ring(circles, part.outer / 2, x) and has_ring(circles, part.seat / 2, x), src, "as drawn")
        rows.true(f"B: the seat at x = {x} ends at x = {floor}, on P", has_ring(circles, part.seat / 2, floor) and has_ring(circles, part.through / 2, floor), src)
    rows.eq("threads", 0, len(threads), src)
    rows.rows.append((GAP, "tolerances of D, L, B and P", "not printed", "-", "", src, "the page prints H7 for d only; never checked"))
    return rows


def check(part, design, out):
    first = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "roller")
    bodies = first[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    found = run_measure(design, commands, out, "roller-geometry") if commands else []
    solids = [(body, found[2 * i].get("faces", []), found[2 * i + 1].get("edges", [])) for i, body in enumerate(bodies)]
    return evaluate(part, solids, first[1].get("threads", []))
