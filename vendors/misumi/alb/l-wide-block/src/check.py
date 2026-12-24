"""Spec check of an inserted ALB L wide block against MISUMI 2019 US pp.1892-1894, read from data/ on its own (never the design's tables).

The section lies in X and Z as the side view shows it: the upright leg on the left, the free end of the base at positive X, the hole line of the base
at x = 0 and that of the upright leg at z = 0. Y runs from left to right in the front view, from the first dowel hole; up in the top view.
Measured: one closed body; every flat face by the side it looks to and its position, so swapped letters and a mirrored part fail; the
printed lengths between those faces; at every printed hole place one bore, its axis, diameter and both ends; the size, start and end of
every thread; the volume. A tap drill is not printed: its diameter is shown and never counted as a pass.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .002
NEAR = 3.0              # a bore is looked for within this distance of its printed place; neighboring holes are 15 mm apart
AXES = "XYZ"
SIDES = ("-X", "+X", "-Y", "+Y", "-Z", "+Z")


def flat_faces(faces):
    """({side: positions along its axis}, [(normal, distance from the origin) of the slanted flat faces])."""
    found, slanted = {side: set() for side in SIDES}, []
    for face in faces:
        normal, center = face.get("plane_normal"), face.get("centroid")
        if face.get("surface_type") != "plane" or not normal or not center:
            continue
        k = max(range(3), key=lambda i: abs(normal[i]))
        if abs(normal[k]) > .999999:
            found[("-" if normal[k] < 0 else "+") + AXES[k]].add(round(center[k], 3) + 0.0)
        else:
            slanted.append((normal, sum(n * c for n, c in zip(normal, center))))
    return {side: sorted(places) for side, places in found.items()}, slanted


def across(k):
    """The two axes across axis k."""
    return [i for i in range(3) if i != k]


def rims(edges, k, center, radius):
    """Positions along axis k of the circles that end a bore."""
    u, v = across(k)
    out = set()
    for edge in edges:
        points = [edge.get(name) for name in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < 1e-6:
            continue                                      # a collapsed edge, not a circle
        if any(abs(math.hypot(p[u] - center[0], p[v] - center[1]) - radius) > TOL for p in points):
            continue
        if max(p[k] for p in points) - min(p[k] for p in points) < TOL:
            out.add(round(points[0][k], 3) + 0.0)
    return sorted(out)


def shown(places):
    return ", ".join(f"{v + 0.0:.3f}" for v in sorted(places)) or "none"


def nearest(places, want):
    return min(places, key=lambda v: abs(v - want)) if places else None


def evaluate(part, bodies, faces, edges, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    rows.eq("closed bodies", "Main", ", ".join(str(b.get("name")) for b in bodies if b.get("closed")), src)
    found, slanted = flat_faces(faces)
    for name, (side_a, a), (side_b, b) in part.lengths:
        here, there = nearest(found[side_a], a), nearest(found[side_b], b)
        rows.num(name, abs(b - a), None if here is None or there is None else abs(there - here), TOL, src)
    for side in SIDES:
        rows.eq(f"flat faces that look to {side}, {side[1]}", shown(part.flats[side]), shown(found[side]), src)
    rows.eq("slanted flat faces", len(part.slants), len(slanted), src)
    for name, normal, distance in part.slants:
        got = [d for n, d in slanted if math.dist(n, normal) < 1e-4]
        rows.num(name, distance, got[0] if len(got) == 1 else None, TOL, src, "distance of the slanted face from the origin")
    cylinders = hole_cylinders(faces)
    rows.eq("bores", len(part.holes), len(cylinders), src, "one at every printed place, no other round wall")
    removed = [_bore(rows, src, hole, cylinders, edges) for hole in part.holes]
    _threads(rows, src, part, threads)
    whole = bodies[0].get("volume_mm3") if len(bodies) == 1 else None
    wanted = part.volume - sum(removed) if None not in removed else None
    if wanted is None:
        rows.true("volume", False, src, "a printed bore was not found")
    else:
        rows.num("volume", wanted, whole, 1e-4 * wanted, src, "the printed outline less the bores as measured")
    for name, why in part.left_out:
        rows.rows.append((GAP, name, "not drawn", "-", "", src, why + "; never checked"))
    return rows


def _bore(rows, src, hole, cylinders, edges):
    """Adds the rows of one hole; returns the volume of the bore as measured."""
    k = AXES.index(hole.axis)
    u, v = across(k)
    near = [c for c in cylinders if abs(c["axis"][k]) > .999999
            and math.hypot(c["origin"][u] - hole.at[0], c["origin"][v] - hole.at[1]) < NEAR]
    one = near[0] if len(near) == 1 else None
    for i, at in zip((u, v), hole.at):
        rows.num(f"{hole.name}: {AXES[i]} of its axis", at, one["origin"][i] if one else None, TOL, src)
    wide = 2 * one["radius"] if one else None
    if hole.limits:
        low, high = hole.limits
        note = f"printed limits {low:.6g} to {high:.6g} mm" if high > low else "printed diameter"
        rows.num(f"{hole.name}: diameter", (low + high) / 2, wide, max(TOL, (high - low) / 2), src, note)
    else:
        rows.gap(f"{hole.name}: tap drill", hole.drill, wide, src, "the page prints no tap drill diameter")
    ends = rims(edges, k, (one["origin"][u], one["origin"][v]), one["radius"]) if one else []
    note = "opens at one end, stops at the printed depth" if hole.blind else "open at both ends"
    rows.eq(f"{hole.name}: ends of the bore, {hole.axis}", shown((hole.low, hole.high)), shown(ends), src, note)
    return math.pi * one["radius"] ** 2 * (hole.high - hole.low) if one else None


def _threads(rows, src, part, threads):
    wanted = [hole for hole in part.holes if hole.thread]
    rows.eq("threads", len(wanted), len(threads), src)
    for hole in wanted:
        k = AXES.index(hole.axis)
        u, v = across(k)
        seen = [t for t in threads if abs(t["axis"][k]) > .999999
                and math.hypot(t["axis_point"][u] - hole.at[0], t["axis_point"][v] - hole.at[1]) < NEAR]
        one = seen[0] if len(seen) == 1 else None
        low, high = sorted(one["axis_point"][k] + one["axis"][k] * one[end] for end in ("start", "end")) if one else (None, None)
        rows.eq(f"{hole.name}: thread", hole.thread, one.get("designation") if one else None, src)
        rows.num(f"{hole.name}: thread starts, {hole.axis}", hole.low, low, .01, src)
        rows.num(f"{hole.name}: thread ends, {hole.axis}", hole.high, high, .01, src)


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "alb-l-wide-block")
    bodies = result[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    geometry = run_measure(design, commands, out, "alb-l-wide-block-geometry") if commands else []
    return evaluate(part, bodies, [f for reply in geometry for f in reply.get("faces", [])],
                    [e for reply in geometry for e in reply.get("edges", [])], result[1].get("threads", []))
