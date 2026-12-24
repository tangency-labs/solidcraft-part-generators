"""Spec check of an inserted pipe roller with bearings against MISUMI 2019 US pp.1158-1159, read from data/ on its own (never the design's tables).

Frame: the axis is X, the end faces are at x = 0 and x = L. Bodies: the pipe, a bearing in each end, and the lining of the urethane types.
Checked from the faces, edges and boxes of each body: D, d1, the seats D1 of depth B in the pipe, both bearings D1 x d x B (drawn as plain rings) and their
places, the lining from D to D + 2T, and L on every body that has it.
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


def pipe_rows(rows, part, solid, src):
    body, faces, edges = solid
    walls, circles = coaxial(faces), rings(edges)
    rows.num("pipe: first end face at x = 0", 0, body["bbox"]["min"][0], BAND, src)
    rows.num("pipe: L to the other end face", part.length, body["bbox"]["max"][0], BAND, src, f"printed {part.l_tolerance}")
    rows.eq("pipe: walls (d1, D1 and D)", 3, len(walls), src)
    found = walls if len(walls) == 3 else (None, None, None)
    for name, spec, got in (("d1 inside of the pipe", part.inner, found[0]), ("D1 seats of the bearings", part.seat, found[1]), ("D outside of the pipe", part.pipe, found[2])):
        rows.num(f"pipe: {name}", spec, None if got is None else 2 * got, BAND, src)
    for x, floor in ((0, part.width), (part.length, part.length - part.width)):
        rows.true(f"pipe: D1 opens in the end face at x = {x}", has_ring(circles, part.seat / 2, x) and has_ring(circles, part.pipe / 2, x), src)
        rows.true(f"pipe: seat B deep, to x = {floor}", has_ring(circles, part.seat / 2, floor) and has_ring(circles, part.inner / 2, floor), src)


def evaluate(part, solids, threads):
    """`solids`: (measured body, its faces, its edges) of every body of the part."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    want = 4 if part.lining else 3
    rows.eq("closed bodies (pipe, two bearings, and the lining when there is one)", want, sum(1 for body, _, _ in solids if body.get("closed")), src)
    reach = lambda solid: solid[0]["bbox"]["max"][0] - solid[0]["bbox"]["min"][0]
    short = sorted((s for s in solids if reach(s) < part.length / 2), key=lambda s: s[0]["bbox"]["min"][0])
    full = sorted((s for s in solids if reach(s) >= part.length / 2), key=lambda s: (coaxial(s[1]) or [math.inf])[0])
    if len(short) != 2 or len(full) != want - 2:
        rows.true("two bearings and the long bodies can be told apart", False, src)
        return rows
    pipe_rows(rows, part, full[0], src)
    for name, solid, x0 in (("bearing at x = 0", short[0], 0), ("bearing at the far end", short[1], part.length - part.width)):
        tube_rows(rows, name, solid, part.bore, part.seat, x0, x0 + part.width, src, ("d bore", "D1 in the pipe"))
    if part.lining:
        tube_rows(rows, "lining", full[1], part.pipe, part.outer, 0, part.length, src, ("inside on D", "outside D + 2T"))
    rows.eq("threads", 0, len(threads), src)
    for name, why in (("roundness of d1", "the page: the inside of the pipe is distorted to some extent; never checked"),
                      ("tolerance of D", "not printed; never checked"), ("rings, balls and shields of the bearings", "drawn as one plain ring; never checked"), ("relief at the end faces", "no size printed, not drawn; never checked"),
                      ("surface roughness 6.3", "not geometry; never checked")):
        rows.rows.append((GAP, name, "-", "-", "", src, why))
    return rows


def check(part, design, out):
    first = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "roller")
    bodies = first[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    found = run_measure(design, commands, out, "roller-geometry") if commands else []
    solids = [(body, found[2 * i].get("faces", []), found[2 * i + 1].get("edges", [])) for i, body in enumerate(bodies)]
    return evaluate(part, solids, first[1].get("threads", []))
