"""Spec check of an inserted roller with bearings against MISUMI 2019 US pp.1148-1149, read from data/ on its own (never the design's tables).

Frame: the axis is X, the end faces are at x = 0 and x = L. Bodies: the core, a bearing in each end, and the lining of a lined roller.
Checked from the faces, edges and boxes of each body: L; D; the core under the lining; the hole dh; the seats D1 of depth B in the core;
both bearings d x D1 x B (drawn as plain rings) and their places; a straight outside, or the crown of 0.3 at both ends.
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


def outside_rows(rows, part, name, solid, src):
    """D and the shape of the outside, on the body that carries it."""
    body, faces, edges = solid
    walls, circles = [r for r in coaxial(faces) if r > part.outer / 2 - 1], rings(edges)
    rows.num(f"{name}: D across, +Y side", part.outer / 2, body["bbox"]["max"][1], BAND, src, "at the middle of a crowned roller")
    rows.num(f"{name}: D across, -Z side", part.outer / 2, -body["bbox"]["min"][2], BAND, src)
    if part.crown:
        for x in (0, part.length):
            rows.true(f"crown: the end face at x = {x} is {part.crown} lower on the radius than D", has_ring(circles, part.outer / 2 - part.crown, x), src)
        rows.eq("crowned: no straight wall on the outside", 0, len(walls), src)
        return
    rows.num("D outside diameter of the straight roller", part.outer, 2 * walls[0] if len(walls) == 1 else None, BAND, src, "printed D +-0.2")
    for x in (0, part.length):
        rows.true(f"D reaches the end face at x = {x} with a sharp edge", has_ring(circles, part.outer / 2, x), src, "as drawn")


def core_rows(rows, part, solid, src):
    body, faces, edges = solid
    inside, circles = [r for r in coaxial(faces) if r < part.seat / 2 + .75], rings(edges)
    rows.num("core: first end face at x = 0", 0, body["bbox"]["min"][0], BAND, src)
    rows.num("core: L to the other end face", part.length, body["bbox"]["max"][0], BAND, src, f"printed {part.l_tolerance}")
    rows.eq("core: walls inside (dh and D1)", 2, len(inside), src)
    small, large = inside if len(inside) == 2 else (None, None)
    rows.num("core: dh between the bearings", part.inner, None if small is None else 2 * small, BAND, src)
    rows.num("core: D1 seats of the bearings", part.seat, None if large is None else 2 * large, BAND, src, "printed H7")
    for x, floor in ((0, part.width), (part.length, part.length - part.width)):
        rows.true(f"core: D1 opens in the end face at x = {x}", has_ring(circles, part.seat / 2, x), src)
        rows.true(f"core: seat B deep, to x = {floor}", has_ring(circles, part.seat / 2, floor) and has_ring(circles, part.inner / 2, floor), src)


def lining_rows(rows, part, core, lining, src):
    outer = [r for r in coaxial(core[1]) if r > part.seat / 2 + .75]
    seat = coaxial(lining[1])[0] if coaxial(lining[1]) else None
    rows.num("core diameter under the lining, D - 2 x 3", part.core, 2 * outer[0] if len(outer) == 1 else None, BAND, src)
    rows.num("lining thickness at the middle", part.lining, None if seat is None else lining[0]["bbox"]["max"][1] - seat, BAND, src)
    rows.num("lining: first end face at x = 0", 0, lining[0]["bbox"]["min"][0], BAND, src)
    rows.num("lining: L to the other end face", part.length, lining[0]["bbox"]["max"][0], BAND, src)
    for x in (0, part.length):
        rows.true(f"the lining ends flush with the core at x = {x}", has_ring(rings(core[2]), part.core / 2, x) and has_ring(rings(lining[2]), part.core / 2, x), src)


def evaluate(part, solids, threads):
    """`solids`: (measured body, its faces, its edges) of every body of the part."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    want = 4 if part.lining else 3
    rows.eq("closed bodies (core, two bearings, and the lining when there is one)", want, sum(1 for body, _, _ in solids if body.get("closed")), src)
    reach = lambda solid: solid[0]["bbox"]["max"][0] - solid[0]["bbox"]["min"][0]
    short = sorted((s for s in solids if reach(s) < part.length / 2), key=lambda s: s[0]["bbox"]["min"][0])
    full = sorted((s for s in solids if reach(s) >= part.length / 2), key=lambda s: (coaxial(s[1]) or [math.inf])[0])
    if len(short) != 2 or len(full) != want - 2:
        rows.true("two bearings and the long bodies can be told apart", False, src)
        return rows
    core_rows(rows, part, full[0], src)
    for name, solid, x0 in (("bearing at x = 0", short[0], 0), ("bearing at the far end", short[1], part.length - part.width)):
        tube_rows(rows, name, solid, part.bore, part.seat, x0, x0 + part.width, src, ("d bore", "D1 in the core"))
    if part.lining:
        lining_rows(rows, part, full[0], full[1], src)
    outside_rows(rows, part, "lining" if part.lining else "core", full[-1], src)
    rows.eq("threads", 0, len(threads), src)
    if part.crown:
        rows.rows.append((GAP, "shape of the crown", "a circular arc", "-", "", src, "drawn as an arc without a radius; never checked"))
    for name, why in (("rings, balls and shields of the bearings", "drawn as one plain ring; never checked"), ("surface roughness", "not geometry; never checked")):
        rows.rows.append((GAP, name, "-", "-", "", src, why))
    return rows


def check(part, design, out):
    first = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "roller")
    bodies = first[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    found = run_measure(design, commands, out, "roller-geometry") if commands else []
    solids = [(body, found[2 * i].get("faces", []), found[2 * i + 1].get("edges", [])) for i, body in enumerate(bodies)]
    return evaluate(part, solids, first[1].get("threads", []))
