"""Spec check of an inserted MISUMI washer with screw holes against 2019 US p.2319, read from data/ on its own (never the design's tables).

The washer lies on z = 0 around the Z axis. Four screw holes d go through on the pitch circle Q, between the X and the Y axis as the page draws them.
The center hole V goes through; with FC it is blind and opens on the upper face, z = T.
Checked: one closed body; D and T; the place, the diameter and both ends of every hole; every round face; no thread. Not drawn: the edge chamfers (a
range, C0.2 to 0.5) and the R0.5 in the corner of a blind hole.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = .002


def rings(edges, at=(0.0, 0.0)):
    """(radius, z) of every circular edge or arc around the line parallel to Z through this point."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < 1e-6:
            continue
        radii, stations = [math.hypot(p[0] - at[0], p[1] - at[1]) for p in points], [p[2] for p in points]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def stations(found, radius):
    return sorted({round(z, 3) + 0.0 for r, z in found if abs(r - radius) < TOL})


def spelled(values):
    return ", ".join(f"{v + 0.0:.3f}" for v in values) or "none"


def cylinders(faces):
    """Every cylinder along Z as `x, y: radius`, each once."""
    out = {(round(c["origin"][0], 3) + 0.0, round(c["origin"][1], 3) + 0.0, round(c["radius"], 3)) for c in (f.get("cylinder") for f in faces)
           if c and abs(c["axis"][2]) > .999999}
    return near(sorted(out))


def near(places):
    """The places as text; two that differ by less than TOL count once."""
    kept = []
    for place in places:
        if not any(math.dist(place, other) < TOL for other in kept):
            kept.append(place)
    return "; ".join(f"{x:.2f}, {y:.2f}: {r:.2f}" for x, y, r in kept)


def evaluate(part, bodies, faces, edges, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    rows.eq("one closed body", 1, len(bodies) if bodies and all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min") or [None] * 3, box.get("max") or [None] * 3
    rows.num("lower face at z = 0", 0, lo[2], TOL, src)
    rows.num("T, the upper face", part.t, hi[2], TOL, src, "nominal; printed +-0.1")
    half = part.d / 2
    for name, want, got in (("D/2 toward -X", -half, lo[0]), ("D/2 toward +X", half, hi[0]), ("D/2 toward -Y", -half, lo[1]), ("D/2 toward +Y", half, hi[1])):
        rows.num(name, want, got, TOL, src, "nominal; printed 0 / -0.2")
    found = rings(edges)
    rows.eq("edges of D at z", spelled([0.0, part.t]), spelled(stations(found, half)), src)
    rows.eq("edges of the center hole V at z", spelled([part.t - part.fc if part.fc else 0.0, part.t]), spelled(stations(found, part.v / 2)), src,
            "FC deep from the upper face" if part.fc else "through")
    rows.eq("other round edges about the axis", 0, sum(abs(r - half) > TOL and abs(r - part.v / 2) > TOL for r, _ in found), src)
    for number, (x, y) in enumerate(part.centers, 1):
        hole = rings(edges, (x, y))
        rows.eq(f"screw hole {number} at x {x:.3f}, y {y:.3f}: edges of d at z", spelled([0.0, part.t]), spelled(stations(hole, part.hole / 2)), src, "through, on the pitch circle Q")
    places = [(0.0, 0.0, half), (0.0, 0.0, part.v / 2), *((x, y, part.hole / 2) for x, y in part.centers)]
    rows.eq("cylinder faces (x, y: radius)", near(sorted((round(x, 3) + 0.0, round(y, 3) + 0.0, round(r, 3)) for x, y, r in places)), cylinders(faces), src)
    rows.eq("threads", 0, len(threads), src)
    gaps = [("chamfers of the outside edges", "C0.2 to 0.5, a range"), ("material and surface treatment", part.material)]
    if part.fc:
        gaps.append(("R0.5 in the corner of the blind hole", "not drawn"))
    for name, value in gaps:
        rows.rows.append((GAP, name, value, "-", "", src, "never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "screw-hole-washer")
    bodies = result[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    geometry = run_measure(design, commands, out, "screw-hole-washer-geometry") if commands else []
    return evaluate(part, bodies, [f for reply in geometry for f in reply.get("faces", [])],
                    [e for reply in geometry for e in reply.get("edges", [])], result[1].get("threads", []))
