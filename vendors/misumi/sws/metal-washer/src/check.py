"""Spec check of an inserted MISUMI metal washer with a tolerance selection against 2019 US pp.2312-2313, read from data/ on its own (never the design's tables).

The washer stands on z = 0 along the Z axis and its bore V goes through. A chamfer on the outside (CC) or on the bore (CV) is at the upper end, z = T; WCC
and WCV are at both ends. Checked: one closed body; D, T and V by every circular edge with its height; each chamfer by its size across the face and along
the axis; the cylinder faces; no thread. The sizes are the nominal ones: the tolerance letters change no geometry. The small edge chamfers (C0.2 or less, or C0.5 or
less) are not drawn.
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


def chamfer_size(found, radius, z, inside):
    """(across the face, along the axis) of the chamfer between the end face at z and the wall of this radius; None for what is not there."""
    face, wall = [r for r, at in found if abs(at - z) < TOL], stations(found, radius)
    across = None if not face else min(face) - radius if inside else radius - max(face)
    return across, min((abs(at - z) for at in wall), default=None)


def spelled(values):
    return ", ".join(f"{v + 0.0:.3f}" for v in values) or "none"


def evaluate(part, bodies, faces, edges, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    rows.eq("one closed body", 1, len(bodies) if bodies and all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min") or [None] * 3, box.get("max") or [None] * 3
    rows.num("lower face at z = 0", 0, lo[2], TOL, src)
    rows.num("T, the upper face", part.t, hi[2], TOL, src, "nominal")
    half = part.d / 2
    for name, want, got in (("D/2 toward -X", -half, lo[0]), ("D/2 toward +X", half, hi[0]), ("D/2 toward -Y", -half, lo[1]), ("D/2 toward +Y", half, hi[1])):
        rows.num(name, want, got, TOL, src, "nominal")
    found, whole = rings(edges), [0.0, part.t]
    shorter = [part.cut if part.both else 0.0, part.t - part.cut]
    rows.eq("edges of D at z", spelled(whole if part.inside else shorter), spelled(stations(found, half)), src)
    rows.eq("edges of the bore V at z", spelled(shorter if part.inside else whole), spelled(stations(found, part.v / 2)), src, "through")
    known = [part.v / 2, half]
    if part.cut:
        wall = part.v / 2 if part.inside else half
        known.append(wall + part.cut if part.inside else wall - part.cut)
        rows.eq("edges of the chamfer at z", spelled(whole if part.both else [part.t]), spelled(stations(found, known[-1])), src, part.alteration)
        for end, z in (("upper", part.t), ("lower", 0.0))[:2 if part.both else 1]:
            across, along = chamfer_size(found, wall, z, part.inside)
            rows.num(f"chamfer at the {end} end, across the face", part.cut, across, TOL, src, part.alteration)
            rows.num(f"chamfer at the {end} end, along the axis", part.cut, along, TOL, src, "45 degrees, as a C dimension means")
    rows.eq("other round edges", 0, sum(all(abs(r - v) > TOL for v in known) for r, _ in found), src)
    rows.eq("radii of the cylinder faces", spelled([part.v / 2, half]), spelled(walls(faces)), src)
    rows.eq("threads", 0, len(threads), src)
    left_out = [("small edge chamfers", "C0.2 or less up to D 16, C0.5 or less above"), ("tolerances of D and V", part.selection), ("material and surface treatment", part.material)]
    for name, value in left_out:
        rows.rows.append((GAP, name, value, "-", "", src, "never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "metal-washer")
    bodies = result[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    geometry = run_measure(design, commands, out, "metal-washer-geometry") if commands else []
    return evaluate(part, bodies, [f for reply in geometry for f in reply.get("faces", [])],
                    [e for reply in geometry for e in reply.get("edges", [])], result[1].get("threads", []))
