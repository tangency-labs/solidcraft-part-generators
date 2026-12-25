"""Spec check of an inserted MISUMI metal collar against 2019 US pp.2326-2327, read from data/ on its own (never the design's tables).

The collar stands on z = 0 along the Z axis and its bore V goes through. A chamfer (CC) or a taper (AC) at one end is at the upper end, z = L; WCC and WAC
are at both ends. A taper reaches AC along the axis and takes AC x tan Q off the radius, as the printed limit (D - V)/2 >= tan Q x AC + 0.5 says.
Checked: one closed body; D, L and V by every circular edge with its height; the end faces of chamfers and tapers; the cylinder faces; no thread. The
small edge chamfers (C0.1 to 0.2, or C0.5 or less) are not drawn. The relief that VKC adds to a long bore may lie anywhere in its printed limits.
"""
import math

from runtime.check import GAP, Rows, run_measure, uniq

from .catalogue import LIMITS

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


def walls(faces, at=(0.0, 0.0)):
    """Radii of the cylinder faces around that line."""
    return uniq([c["radius"] for c in (f.get("cylinder") for f in faces)
                 if c and abs(c["axis"][2]) > .999999 and math.hypot(c["origin"][0] - at[0], c["origin"][1] - at[1]) < TOL], tol=TOL)


def stations(found, radius):
    return sorted({round(z, 3) + 0.0 for r, z in found if abs(r - radius) < TOL})


def spelled(values):
    return ", ".join(f"{v + 0.0:.3f}" for v in values) or "none"


def evaluate(part, bodies, faces, edges, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    rows.eq("one closed body", 1, len(bodies) if bodies and all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min") or [None] * 3, box.get("max") or [None] * 3
    rows.num("lower end at z = 0", 0, lo[2], TOL, src)
    rows.num("L, the upper end", part.length, hi[2], TOL, src, "nominal")
    half = part.d / 2
    for name, want, got in (("D/2 toward -X", -half, lo[0]), ("D/2 toward +X", half, hi[0]), ("D/2 toward -Y", -half, lo[1]), ("D/2 toward +Y", half, hi[1])):
        rows.num(name, want, got, TOL, src, "nominal; printed 0 / -0.2")
    found = rings(edges)
    rows.eq("edges of D at z", spelled([part.cut if part.both else 0.0, part.length - part.cut]), spelled(stations(found, half)), src)
    known = [part.v / 2, half]
    ends = [0.0, part.length]
    if part.relief:
        land, low, high = LIMITS["relief_ends"] * part.v, LIMITS["relief_lower"], LIMITS["relief_upper"]
        inside = [r for r in walls(faces) if part.v / 2 + TOL < r < half - TOL]
        middle = inside[0] if len(inside) == 1 else None
        rows.num("diameter of the relief", part.v + (low + high) / 2, 2 * middle if middle else None, (high - low) / 2, src, "printed V +0.1 to +0.5; drawn at the middle")
        rows.eq("edges of the relief at z", spelled([land, part.length - land]), spelled(stations(found, middle)) if middle else "none", src, "a bore V of V x 2 is left at each end")
        known.append(middle or 0.0)
        ends = [0.0, land, part.length - land, part.length]
    rows.eq("edges of the bore V at z", spelled(ends), spelled(stations(found, part.v / 2)), src, "through")
    round_walls = list(known)
    if part.cut:
        known.append(half - part.drop)
        rows.eq("edges of the narrowed end faces at z", spelled([0.0, part.length] if part.both else [part.length]), spelled(stations(found, known[-1])), src, part.alteration)
    rows.eq("other round edges", 0, sum(all(abs(r - v) > TOL for v in known) for r, _ in found), src)
    rows.eq("radii of the cylinder faces", spelled(sorted(round_walls)), spelled(walls(faces)), src)
    rows.eq("threads", 0, len(threads), src)
    left_out = [("small edge chamfers", "C0.1 to 0.2 up to D 16, C0.5 or less above"), ("material and surface treatment", part.material)]
    for name, value in left_out:
        rows.rows.append((GAP, name, value, "-", "", src, "never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "metal-collar")
    bodies = result[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    geometry = run_measure(design, commands, out, "metal-collar-geometry") if commands else []
    return evaluate(part, bodies, [f for reply in geometry for f in reply.get("faces", [])],
                    [e for reply in geometry for e in reply.get("edges", [])], result[1].get("threads", []))
