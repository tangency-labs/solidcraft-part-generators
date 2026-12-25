"""Spec check of an inserted MISUMI tapped washer against 2019 US p.2318, read from data/ on its own (never the design's tables).

The washer lies on z = 0 around the Z axis and is tapped from face to face. The flats of WSC are at x = -WSC/2 and x = +WSC/2.
Checked: one closed body; D and T; the round edges and the round faces; the flats, or that there are none; the thread, its size and that it runs
through. SolidCraft has no thread M2.6: that washer has its bore only. The tap drill and the edge chamfers (a range, C0.2 to 0.5) are not checked.
"""
import math

from runtime.check import GAP, Rows, run_measure, uniq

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


def flat_sides(faces):
    """x of every flat face that looks along X, those that look toward -X first; a face that looks inward gets its own mark."""
    out = []
    for face in faces:
        normal = face.get("plane_normal")
        if face.get("surface_type") == "plane" and normal and abs(normal[0]) > .999999:
            x = face["centroid"][0]
            out.append((x, "" if x * normal[0] > 0 else " inward"))
    return ", ".join(f"{x + 0.0:.3f}{mark}" for x, mark in sorted((round(x, 3), mark) for x, mark in out)) or "none"


def evaluate(part, bodies, faces, edges, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    rows.eq("one closed body", 1, len(bodies) if bodies and all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min") or [None] * 3, box.get("max") or [None] * 3
    rows.num("lower face at z = 0", 0, lo[2], TOL, src)
    rows.num("T, the upper face", part.t, hi[2], TOL, src, "nominal; printed +-0.1")
    half, side = part.d / 2, (part.wsc or part.d) / 2
    for name, want, got in (("toward -X", -side, lo[0]), ("toward +X", side, hi[0]), ("toward -Y", -half, lo[1]), ("toward +Y", half, hi[1])):
        flat = part.wsc and name.endswith("X")
        rows.num(("WSC/2 " if flat else "D/2 ") + name, want, got, TOL, src, "" if flat else "nominal; printed 0 / -0.2")
    rows.eq("flats at x", spelled([-side, side]) if part.wsc else "none", flat_sides(faces), src)
    found = rings(edges)
    rows.eq("edges of D at z", spelled([0.0, part.t]), spelled(stations(found, half)), src)
    inner, m = [(r, z) for r, z in found if abs(r - half) > TOL], float(part.m)
    rows.eq(f"edges of the bore for M{part.m} at z", spelled([0.0, part.t]), spelled(sorted({round(z, 3) + 0.0 for _, z in inner})), src, "tapped from face to face")
    rows.true(f"bore for M{part.m}, smaller than the thread", inner and all(.375 * m < r < .5 * m - TOL for r, _ in inner), src)
    rows.eq("radii of the cylinder faces", spelled(sorted([inner[0][0] if inner else 0.0, half])), spelled(walls(faces)), src)
    drawn = part.m != "2.6"
    rows.eq("threads", 1 if drawn else 0, len(threads), src, "" if drawn else "SolidCraft has no thread M2.6")
    if drawn:
        thread = threads[0] if len(threads) == 1 else None
        span = sorted(thread["axis_point"][2] + thread["axis"][2] * thread[key] for key in ("start", "end")) if thread else (None, None)
        rows.eq("thread size", f"M{part.m}", thread.get("designation") if thread else None, src, f"coarse, pitch {part.pitch:g}")
        rows.num("thread from z", 0, span[0], .01, src)
        rows.num("thread to z", part.t, span[1], .01, src)
    else:
        rows.rows.append((GAP, "M2.6 thread", f"pitch {part.pitch:g}", "-", "", src, "no thread feature of that size"))
    for name, value in (("tap drill diameter", "not printed"), ("chamfers of the outside edges", "C0.2 to 0.5, a range"), ("material and surface treatment", part.material)):
        rows.rows.append((GAP, name, value, "-", "", src, "never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "tapped-washer")
    bodies = result[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    geometry = run_measure(design, commands, out, "tapped-washer-geometry") if commands else []
    return evaluate(part, bodies, [f for reply in geometry for f in reply.get("faces", [])],
                    [e for reply in geometry for e in reply.get("edges", [])], result[1].get("threads", []))
