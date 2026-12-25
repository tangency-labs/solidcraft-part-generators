"""Spec check of an inserted MISUMI countersunk washer against 2019 US p.2319, read from data/ on its own (never the design's tables).

The washer lies on z = 0 around the Z axis. Its countersink of 90 degrees opens on the upper face, z = T, and is E deep; the hole V goes on from
there to z = 0. With E = T the cone ends at z = 0 in a sharp edge of the diameter V.
Checked: one closed body; D and T; every circular edge with its height, so also V, E and the angle; the cylinder faces; no thread. The edge chamfers
are printed as a range (C0.2 to 0.5) and are not drawn.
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


def evaluate(part, bodies, faces, edges, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    rows.eq("one closed body", 1, len(bodies) if bodies and all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min") or [None] * 3, box.get("max") or [None] * 3
    rows.num("lower face at z = 0", 0, lo[2], TOL, src)
    rows.num("T, the upper face", part.t, hi[2], TOL, src, f"nominal; printed +-{part.t_tolerance:g}")
    half = part.d / 2
    for name, want, got in (("D/2 toward -X", -half, lo[0]), ("D/2 toward +X", half, hi[0]), ("D/2 toward -Y", -half, lo[1]), ("D/2 toward +Y", half, hi[1])):
        rows.num(name, want, got, TOL, src, "nominal; printed 0 / -0.2")
    found = rings(edges)
    sharp = part.e == part.t
    rows.eq("edges of D at z", spelled([0.0, part.t]), spelled(stations(found, half)), src)
    rows.eq("edges of the hole V at z", spelled([0.0] if sharp else [0.0, part.t - part.e]), spelled(stations(found, part.v / 2)), src,
            "E = T: a sharp edge at the lower face" if sharp else "the countersink ends E below the upper face")
    rows.eq("edge of the countersink, V + 2 x E wide, at z", spelled([part.t]), spelled(stations(found, part.mouth / 2)), src, "90 degrees over the depth E")
    known = [part.v / 2, part.mouth / 2, half]
    rows.eq("other round edges", 0, sum(all(abs(r - v) > TOL for v in known) for r, _ in found), src)
    rows.eq("radii of the cylinder faces", spelled([half] if sharp else [part.v / 2, half]), spelled(walls(faces)), src)
    rows.eq("threads", 0, len(threads), src)
    for name, value in (("chamfers of the outside edges", "C0.2 to 0.5, a range"), ("material and surface treatment", part.material)):
        rows.rows.append((GAP, name, value, "-", "", src, "never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "countersunk-washer")
    bodies = result[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    geometry = run_measure(design, commands, out, "countersunk-washer-geometry") if commands else []
    return evaluate(part, bodies, [f for reply in geometry for f in reply.get("faces", [])],
                    [e for reply in geometry for e in reply.get("edges", [])], result[1].get("threads", []))
