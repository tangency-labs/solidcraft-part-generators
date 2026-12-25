"""Spec check of an inserted angular contact ball bearing against the SKF catalog values, read from data/ on their own (never the design's tables).

The bearing lies along X as the page draws it: the left face of the drawing at x = 0, with the thick side of the outer ring (corner r1,2), D1 (D2 on
the sealed bearings) and d2; the right face at x = B, with d1, the thin side of the outer ring (corner r3,4) and, on the sealed bearings, D5.
Every ring is compared as the set of its circles: each printed diameter must stand at the end of the ring where the page draws it, and a
circle the page does not draw fails. Letters that are swapped, a wrong corner and a bearing put in back to front therefore fail.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = .005
RINGS = ("Inner ring", "Outer ring")
BODIES = ("Inner ring", "Outer ring", "Balls and cage")


def circles(edges):
    """(x, diameter) of every circle or arc around the X axis, equal ones once."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        radii, places = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) > 1e-5 or max(places) - min(places) > 1e-5 or math.dist(points[0], points[1]) < 1e-5:
            continue
        found = (places[0], 2 * radii[0])
        if all(math.dist(found, other) > 1e-4 for other in out):
            out.append(found)
    return out


def expected(part):
    v = part.values
    width, corner, small = v["B"], v["r12"], v["r34"]
    front = "D1" if v["D1"] is not None else "D2"               # D2 on the sealed bearings
    inner = [("d bore, at x = 0", corner, v["d"], ""), ("d bore, at x = B", width - corner, v["d"], ""),
             ("r1,2 corner of the bore, at x = 0", 0, v["d"] + 2 * corner, ""), ("r1,2 corner of the bore, at x = B", width, v["d"] + 2 * corner, ""),
             ("d2 outside of the ring, at x = 0", 0, v["d2"], ""), ("d1 outside of the ring, at x = B", width, v["d1"], "")]
    outer = [("D outside, at x = 0", corner, v["D"], ""), ("D outside, at x = B", width - small, v["D"], ""),
             ("r1,2 outside corner, at x = 0", 0, v["D"] - 2 * corner, ""), ("r3,4 outside corner, at x = B", width, v["D"] - 2 * small, ""),
             (f"{front} bore of the ring, at x = 0", 0, v[front], "")]
    if v["D5"] is not None:
        outer.append(("D5 bore of the ring, at x = B", width, v["D5"], ""))
    else:
        outer.append(("bore of the ring, at x = B", width, v["D1"], "the page prints D1 at the other face only; the bore is drawn straight; never checked"))
    return {"Inner ring": inner, "Outer ring": outer}


def compare(rows, body, wanted, edges, src):
    """Every circle of one ring: (name, x, diameter, why it is only shown); an empty reason is a printed size and is checked."""
    got = circles(edges)
    for name, x, diameter, why in wanted:
        found = min((d for at, d in got if abs(at - x) <= TOL), key=lambda d: abs(d - diameter), default=None)
        if why:
            rows.gap(f"{body}: {name}", diameter, found, src, why)
        else:
            rows.num(f"{body}: {name}", diameter, found, TOL, src, f"circle at x = {x:g}")
    extra = [c for c in got if all(abs(c[0] - x) > TOL or abs(c[1] - diameter) > TOL for _, x, diameter, _ in wanted)]
    rows.eq(f"{body}: circles the page does not draw", 0, len(extra), src, "; ".join(f"diameter {d:g} at x = {x:g}" for x, d in extra))


def evaluate(part, measurement, edges):
    """edges: {ring name: its edges}."""
    rows, v = Rows(), part.values
    src = f"{part.source} SKF catalog pp.{part.page} and {part.dim_page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(sorted(BODIES)), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    boxes = [b["bbox"] for b in bodies.values() if b.get("bbox")]
    low = [min(b["min"][i] for b in boxes) for i in range(3)] if boxes else None
    high = [max(b["max"][i] for b in boxes) for i in range(3)] if boxes else None
    rows.num("first face at x = 0", 0, low[0] if low else None, TOL, src)
    rows.num("B width, face to face", v["B"], high[0] - low[0] if low else None, TOL, src)
    for axis, name in ((1, "Y"), (2, "Z")):
        rows.num(f"D outside diameter, along {name}", v["D"], high[axis] - low[axis] if low else None, TOL, src)
    for body, wanted in expected(part).items():
        compare(rows, body, wanted, edges.get(body, []), src)
    why = f"simplified to one plain ring{', which nearly fills the width' if part.capped else ''}; appearance, never checked"
    rows.rows.append((GAP, "balls, cage, raceways and seals", "not printed", "-", "", src, why))
    rows.rows.append((GAP, "corner shape", "rounded on the page", "-", "", src, "drawn as a 45 degree chamfer of the printed size; never checked"))
    rows.rows.append((GAP, "a, distance to the pressure center", f"{v['a']:g}", "-", "", src, "a point on the axis outside the solid; stored, never checked"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}]
    commands += [{"command": "model.edges", "params": {"body": name}} for name in RINGS]
    result = run_measure(design, commands, out, "acbb-ball-bearing")
    edges = {name: (reply[0] if isinstance(reply, list) else reply).get("edges", []) for name, reply in zip(RINGS, result[1:])}
    return evaluate(part, result[0], edges)
