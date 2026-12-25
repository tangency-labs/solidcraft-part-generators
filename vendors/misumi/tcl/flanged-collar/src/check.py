"""Spec check of an inserted MISUMI flanged collar against 2019 US pp.2330-2331, read from data/ on its own (never the design's tables).

The collar stands on its flange at z = 0, along the Z axis: H wide from z = 0 to T, then D wide to z = L. The bore V goes through. The chamfer of CC is on
the end away from the flange.
Checked: one closed body; H, T, D, L and V by every circular edge with its height; the chamfer; the cylinder faces; no thread. The edges carry a C0.5 or
less on the page and are drawn sharp.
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
    rows.num("flange face at z = 0", 0, lo[2], TOL, src)
    rows.num("L, the other end", part.length, hi[2], TOL, src, "nominal; the flange is part of L")
    half = part.h / 2
    for name, want, got in (("H/2 toward -X", -half, lo[0]), ("H/2 toward +X", half, hi[0]), ("H/2 toward -Y", -half, lo[1]), ("H/2 toward +Y", half, hi[1])):
        rows.num(name, want, got, TOL, src, "nominal; printed 0 / -0.2")
    found = rings(edges)
    rows.eq("edges of the flange H at z", spelled([0.0, part.t]), spelled(stations(found, half)), src, "T thick")
    rows.eq("edges of D at z", spelled([part.t, part.length - part.chamfer]), spelled(stations(found, part.d / 2)), src)
    rows.eq("edges of the bore V at z", spelled([0.0, part.length]), spelled(stations(found, part.v / 2)), src, "through")
    known = [part.v / 2, part.d / 2, half]
    if part.chamfer:
        known.append(part.d / 2 - part.chamfer)
        rows.eq("edge of the chamfer CC at z", spelled([part.length]), spelled(stations(found, known[-1])), src, "45 degrees, as a C dimension means")
    rows.eq("other round edges", 0, sum(all(abs(r - v) > TOL for v in known) for r, _ in found), src)
    rows.eq("radii of the cylinder faces", spelled(sorted(known[:3])), spelled(walls(faces)), src)
    rows.eq("threads", 0, len(threads), src)
    for name, value in (("chamfers of the outside edges", "C0.5 or less, an upper limit"), ("material, surface treatment and hardness", part.material)):
        rows.rows.append((GAP, name, value, "-", "", src, "never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "flanged-collar")
    bodies = result[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    geometry = run_measure(design, commands, out, "flanged-collar-geometry") if commands else []
    return evaluate(part, bodies, [f for reply in geometry for f in reply.get("faces", [])],
                    [e for reply in geometry for e in reply.get("edges", [])], result[1].get("threads", []))
