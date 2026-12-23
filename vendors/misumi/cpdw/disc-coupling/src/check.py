"""Spec check of an inserted disc coupling against MISUMI 2019 US p.1096, read from data/ (never the design's tables).

The shaft axis is X: x = 0 is the outer end of the hub with d1 and x = L the outer end of the hub with d2. The first hub's slit lies in the
XY plane and its screw axes run along Z. Every letter is measured on the feature its extension lines end at.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import designation, screws

TOL = 2e-3
AXES = "XYZ"


def near(a, b, tol=TOL):
    return a is not None and abs(a - b) <= tol


def levels(edges, radius):
    """x positions of the circular edges and arcs of this radius about the shaft axis."""
    found = set()
    for edge in edges:
        p = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(q, (list, tuple)) and len(q) == 3 for q in p) or max(math.dist(p[0], q) for q in p) <= TOL:
            continue
        if all(near(q[0], p[0][0]) and near(math.hypot(q[1], q[2]), radius) for q in p):
            found.add(round(p[0][0], 3))
    return sorted(found)


def on_axis(faces):
    """Diameters of the cylinders about the shaft axis."""
    return sorted({round(2 * c["radius"], 3) for c in hole_cylinders(faces)
                   if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < TOL})


def evaluate(part, measurement, faces, edges, threads):
    """faces and edges: {body: model.faces / model.edges of it}; threads: model.threads."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(sorted(part.bodies)), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)

    def box(name, end, axis):
        return ((bodies.get(name, {}).get("bbox") or {}).get(end) or [None] * 3)[axis]

    def extent(name, axis):
        return None if box(name, "max", axis) is None else box(name, "max", axis) - box(name, "min", axis)

    rows.num("outer end of the d1 hub at x = 0", 0, box("Hub1", "min", 0), TOL, src)
    rows.num("L overall length", part.L, box("Hub2", "max", 0), TOL, src)
    w = part.family == "W"
    for name, bore, letter, outer in (("Hub1", part.d1, "d1", 0.0), ("Hub2", part.d2, "d2", part.L)):
        hub = edges.get(name, [])
        rows.num(f"{name}: " + ("l hub length" if w else "l1 length with the flange"), part.l1, extent(name, 0), TOL, src)
        rows.num(f"{name}: D outer diameter", part.D, extent(name, 1), TOL, src)
        found = on_axis(faces.get(name, []))
        rows.num(f"{name}: {letter} bore", bore, found[0] if found else None, TOL, src)
        if not w:
            neck = [round(abs(x - outer), 3) for x in levels(hub, part.D1 / 2)]
            flange = [round(abs(x - outer), 3) for x in levels(hub, part.D / 2)]
            rows.num(f"{name}: l neck length from the outer end", part.l, max(neck) if neck else None, TOL, src)
            rows.true(f"{name}: D1 neck at the outer end", near(min(neck, default=None), 0), src)
            rows.true(f"{name}: flange from l to l1",
                      bool(flange) and near(min(flange), part.l) and near(max(flange), part.l1), src)

    # Clamp screws.
    wanted = screws(part)
    for hub, x, axis, offset, head in wanted:
        i = AXES.index(axis)
        j = 3 - i                                   # the other of Y and Z
        name = f"{hub} screw {offset:+g} on {AXES[j]}, axis {axis}"
        own = [t for t in threads if near(t["axis_point"][0], x) and near(t["axis_point"][j], offset) and abs(t["axis"][i]) > .999999]
        found = [c for c in hole_cylinders(faces.get(hub, []))
                 if abs(c["axis"][i]) > .999999 and near(c["origin"][0], x) and near(c["origin"][j], offset)]
        rows.true(f"{name}: F from the end face, {'G' if w else 'A'} from the shaft axis",
                  bool(found) and bool(own), src, "a bore and its thread on this axis")
        rows.eq(f"{name}: M thread", designation(part.M), ", ".join(t.get("designation", "") for t in own), src)
        reach = [t["axis_point"][i] + t["axis"][i] * t[k] for t in own[:1] for k in ("start", "end")]
        rows.true(f"{name}: thread on the side of the slit away from the head", bool(reach) and all(-head * v > 0 for v in reach), src,
                  "which side the head is on follows the drawings")
    rows.eq("threads in the part", len(wanted), len(threads), src)

    if w and part.discs == 2:
        found = on_axis(faces.get("Spacer", []))
        rows.num("d3 spacer bore", part.d3, found[0] if found else None, TOL, src)

    for name, spec, why in (("tap drill bore of the clamp screws", "not printed", "appearance, approximate"),
                            ("slit, screw head bore and thread length", "not printed", "appearance, approximate"),
                            ("disc, spacer and pins", "not printed", "appearance, approximate; pins not drawn"),
                            ("material and surface", "aluminum alloy, clear anodize; stainless steel disc", "stated as printed")):
        rows.rows.append((GAP, name, spec, "-", "", src, why + "; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    names = part.bodies
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}]
    commands += [{"command": c, "params": {"body": n}} for n in names for c in ("model.faces", "model.edges")]
    result = run_measure(design, commands, out, "disc-coupling")
    faces = {n: _reply(result[2 + 2 * i], "faces") for i, n in enumerate(names)}
    edges = {n: _reply(result[3 + 2 * i], "edges") for i, n in enumerate(names)}
    return evaluate(part, result[0], faces, edges, _reply(result[1], "threads"))
