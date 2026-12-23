"""Spec check of an inserted bearing fixing collar against MISUMI 2019 US p.344, read from data/ on its own (never the design's tables).

Frame: axis Z, the flat face at z = 0, the D1 body to z = b, the shoulder Ds from there to z = B (short) or B1 (long). Checked: one body
named Collar; D1, b and the whole width; the shoulder on the +Z side with its diameter; the bore; the three flat faces; the C chamfers on
both edges of the D1 body and both ends of the bore; two threads M, radial at b/2, one toward +X and one toward +Y.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = .002


def rings(edges):
    """(radius about Z, z) of every circular edge or arc centered on the collar axis."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < 1e-6:
            continue
        radii, stations = [math.hypot(p[0], p[1]) for p in points], [p[2] for p in points]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def on_axis(faces, radius):
    """Whether a cylinder of this radius runs along the collar axis."""
    for face in faces:
        c = face.get("cylinder")
        if c and abs(c["axis"][2]) > .999999 and abs(c["radius"] - radius) < TOL and math.hypot(c["origin"][0], c["origin"][1]) < TOL:
            return True
    return False


def flats(faces):
    """The z of every flat face square to the axis."""
    out = []
    for face in faces:
        normal, at = face.get("plane_normal"), face.get("centroid")
        if face.get("surface_type", "plane") == "plane" and normal and at and abs(normal[2]) > .999999:
            out.append(round(at[2], 3))
    return " ".join(f"{z:g}" for z in sorted(set(out)))


def run_of(thread):
    """(direction, low end, high end) of a radial thread: the direction is the collar axis it runs along, "" when it runs along none."""
    ends = [[p + a * thread[k] for p, a in zip(thread["axis_point"], thread["axis"])] for k in ("start", "end")]
    for i, name in ((0, "X"), (1, "Y")):
        if abs(thread["axis"][i]) > .999999:
            low, high = sorted(e[i] for e in ends)
            return ("+" if low + high > 0 else "-") + name, low, high
    return "", 0.0, 0.0


def evaluate(part, bodies, faces, edges, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    outer, bore, shoulder, c = part.d1 / 2, part.bore / 2, part.ds / 2, part.chamfer
    closed = [b for b in bodies if b.get("closed")]
    rows.eq("closed bodies", "Collar", " ".join(b.get("name", "") for b in closed), src)
    boxes = [b["bbox"] for b in closed if b.get("bbox")]
    low = [min(b["min"][i] for b in boxes) for i in range(3)] if boxes else [None] * 3
    high = [max(b["max"][i] for b in boxes) for i in range(3)] if boxes else [None] * 3
    for i, name in ((0, "X"), (1, "Y")):
        rows.num(f"D1 across {name}, low", -outer, low[i], .001, src)
        rows.num(f"D1 across {name}, high", outer, high[i], .001, src)
    width = "B" if part.shoulder == "short" else "B1"
    rows.num("flat face at z = 0", 0, low[2], .001, src)
    rows.num(f"{width}, the whole width", part.width, high[2], .001, src)
    rows.true("D1 on the axis", on_axis(faces, outer), src)
    rows.true("shoulder Ds on the axis", on_axis(faces, shoulder), src, "drawn at the nominal, printed 0 / -0.2")
    rows.true("bore on the axis, D + 0.03", on_axis(faces, bore), src, "middle of +0.01 to +0.05")
    rows.eq("flat faces at 0, b and the whole width", f"0 {part.body:g} {part.width:g}", flats(faces), src)
    circles = rings(edges)
    ring = lambda r, z: any(abs(r - found) < TOL and abs(z - at) < TOL for found, at in circles)
    rows.true("shoulder Ds runs from b on the +Z side", ring(shoulder, part.body), src)
    for label, face, behind, on_face, around in (
            ("D1 edge, flat face", 0, c, outer - c, outer), ("D1 edge, shoulder side", part.body, part.body - c, outer - c, outer),
            ("bore, flat face", 0, c, bore + c, bore), ("bore, shoulder end", part.width, part.width - c, bore + c, bore)):
        rows.true(f"C {c:g} chamfer, {label}", ring(on_face, face) and ring(around, behind), src)
    runs = sorted((run_of(t), t) for t in threads)
    rows.eq("set screw threads and where they point", f"{part.m}@+X {part.m}@+Y",
            " ".join(f"{t.get('designation')}@{run[0]}" for run, t in runs), src, "90 degrees apart as the front view draws them")
    for (direction, start, end), thread in runs:
        name = f"thread toward {direction}"
        rows.num(f"{name}: at b/2", part.body / 2, thread["axis_point"][2], TOL, src)
        side = thread["axis_point"][1 if direction.endswith("X") else 0]
        rows.num(f"{name}: on the collar axis", 0, side, TOL, src)
        rows.true(f"{name}: through the wall from the bore to D1", -TOL < start < bore + TOL and end > outer - .5, src)
    rows.rows.append((GAP, f"tap drill bore for {part.m}", "not printed", "-", "", src, "appearance, approximate; never checked"))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out,
                         "bearing-collar")
    bodies = result[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    geometry = run_measure(design, commands, out, "bearing-collar-geometry") if commands else []
    return evaluate(part, bodies, [f for reply in geometry for f in reply.get("faces", [])],
                    [e for reply in geometry for e in reply.get("edges", [])], result[1].get("threads", []))
