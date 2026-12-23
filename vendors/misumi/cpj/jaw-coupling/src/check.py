"""Spec check of an inserted jaw coupling against MISUMI 2019 US pp.1116 and 1117, read from data/ (never the design's tables).

The shaft axis is X: x = 0 is the outer end of the d1 hub and x = L that of the d2 hub. In the side view Z is up and -Y points at the
viewer. Every letter is measured on the faces or threads its extension lines end at: F from a hub's outer end to its screw axis, l from
the outer end to the hub face behind the jaws, C from that face to the spider, B the spider.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = 2e-3
AXES = "XYZ"
# The D 40 views put the letter C on the gap between a hub face and the spider. The D 14, 20 and 30 views draw it from the screw
# axis to the hub face, which no printed row fits, so their C is modeled as the gap and not verified.
C_ON_THE_GAP = (40,)


def near(a, b, tol=TOL):
    return a is not None and abs(a - b) <= tol


def planes(faces):
    """(axis letter, coordinate) of every flat face that is normal to a coordinate axis."""
    found = set()
    for f in faces:
        normal, centroid = f.get("plane_normal"), f.get("centroid")
        if f.get("surface_type") != "plane" or not normal or not centroid:
            continue
        for i, letter in enumerate(AXES):
            if abs(normal[i]) > .999999:
                found.add((letter, round(centroid[i], 3) + 0.0))
    return sorted(found)


def on_axis(faces):
    """Diameters of the cylinder faces about the shaft axis."""
    found = set()
    for f in faces:
        c = f.get("cylinder")
        if c and abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < TOL:
            found.add(round(2 * c["radius"], 3))
    return sorted(found)


def side_levels(faces):
    """The flats of a hub that lie along the shaft: a keyway's floor and walls."""
    return [p for p in planes(faces) if p[0] != "X"]


def keyway_levels(keyway, bore):
    """The floor, t beyond the bore on the side drawn, and the two walls b apart."""
    direction, b, t = keyway
    sense, axis = (1 if direction[0] == "+" else -1), direction[1]
    across = "Y" if axis == "Z" else "Z"
    return sorted([(axis, round(sense * (bore / 2 + t), 3) + 0.0), (across, round(-b / 2, 3) + 0.0), (across, round(b / 2, 3) + 0.0)])


def screw_side(thread):
    """The signed direction ("-Y", "+Z", ...) from the shaft axis to a radial thread, or None."""
    axis, point = thread.get("axis"), thread.get("axis_point")
    for i in (1, 2):
        if abs(axis[i]) <= .999999 or not near(point[3 - i], 0):
            continue
        ends = [point[i] + thread[k] * axis[i] for k in ("start", "end")]
        if min(ends) > -TOL and max(ends) > TOL:
            return "+" + AXES[i]
        if max(ends) < TOL and min(ends) < -TOL:
            return "-" + AXES[i]
    return None


def screw_words(sides, part):
    """The screw directions as far as the page fixes them. With one screw per hub, which of the two positions is kept is chosen.
    On CPJ D 14 to 30 the side view and the end view disagree on whether the second screw is at the bottom or the top."""
    if len(part.screws[0]) == 1:
        return ["radial" if s != "None" else s for s in sides]
    if part.part_type == "CPJ" and part.D not in C_ON_THE_GAP:
        return ["+Z or -Z" if s in ("+Z", "-Z") else s for s in sides]
    return sides


def said(levels):
    return ", ".join(f"{a} {v:g}" for a, v in levels) or "none"


def evaluate(part, measurement, faces, threads):
    """faces: {body: model.faces of it}; threads: model.threads."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(part.bodies), ", ".join(sorted(str(n) for n, b in bodies.items() if b.get("closed"))), src)
    rows.true("every body has volume", bool(bodies) and all((b.get("volume_mm3") or 0) > 0 for b in bodies.values()), src)

    def box(name, end, axis):
        return ((bodies.get(name, {}).get("bbox") or {}).get(end) or [None] * 3)[axis]

    def extent(name, axis):
        return None if box(name, "max", axis) is None else box(name, "max", axis) - box(name, "min", axis)

    rows.num("outer end of the d1 hub at x = 0", 0, box("Hub1", "min", 0), TOL, src)
    rows.num("L overall length", part.L, box("Hub2", "max", 0), TOL, src)
    rows.num("B spider", part.B, extent("Spider", 0), TOL, src)
    inner = (part.l, part.L - part.l)
    low, high = box("Spider", "min", 0), box("Spider", "max", 0)
    if part.D in C_ON_THE_GAP:
        rows.num("C from the d1 hub face to the spider", part.C, None if low is None else low - inner[0], TOL, src)
        rows.num("C from the spider to the d2 hub face", part.C, None if high is None else inner[1] - high, TOL, src)
    else:
        rows.rows.append((GAP, "C gap between hub and spider", f"{part.C:g} mm", "-", "", src,
                          "the view draws the letter C from the screw axis to the hub face; never checked"))
    for n, (name, bore, letter) in enumerate((("Hub1", part.d1, "d1"), ("Hub2", part.d2, "d2"))):
        own = faces.get(name, [])
        rows.num(f"{name}: D outer diameter (Y)", part.D, extent(name, 1), TOL, src)
        rows.num(f"{name}: D outer diameter (Z)", part.D, extent(name, 2), TOL, src)
        rows.true(f"{name}: l from the outer end to the hub face", ("X", round(inner[n], 3) + 0.0) in planes(own), src,
                  f"a face at x = {inner[n]:g}")
        found = on_axis(own)
        rows.num(f"{name}: {letter} bore", bore, found[0] if found else None, TOL, src)
        keyway = part.keyways[n]
        want = keyway_levels(keyway, bore) if keyway else []
        title = f"{name}: keyway b and t toward {keyway[0]}" if keyway else f"{name}: no keyway"
        rows.eq(title, said(want), said(side_levels(own)), src + (" and p.1117" if keyway else ""))

    wanted = 0
    for n, name in enumerate(("Hub1", "Hub2")):
        x = part.F if n == 0 else part.L - part.F
        here = [t for t in threads if near(t["axis_point"][0], x)]
        found = sorted(screw_words([str(screw_side(t)) for t in here], part))
        wanted += len(part.screws[n])
        rows.eq(f"{name}: F from the outer end, set screws toward", ", ".join(sorted(screw_words(part.screws[n], part))), ", ".join(found), src)
        rows.eq(f"{name}: M thread", ", ".join([part.M] * len(part.screws[n])),
                ", ".join(str(t.get("designation", "")) for t in here), src)
    rows.eq("threads in the part", wanted, len(threads), src)
    if len(part.screws[0]) == 1:
        rows.rows.append((GAP, "which way the one screw of each hub points", "not printed", "-", "", src, "chosen; never checked"))
    elif part.part_type == "CPJ" and part.D not in C_ON_THE_GAP:
        rows.rows.append((GAP, "second screw of each hub, bottom or top", "the views disagree", "-", "", src,
                          "the side view is followed; never checked"))

    for name, spec, why in (("jaws and spider shape", "not printed", "appearance, approximate"),
                            ("tap drill of the set screws", "not printed", "appearance, approximate"),
                            ("turning of the two hubs to each other", "not printed", "as the views show them"),
                            ("material and surface", "aluminum alloy, clear anodize; polyurethane", "stated as printed")):
        rows.rows.append((GAP, name, spec, "-", "", src, why + "; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}]
    commands += [{"command": "model.faces", "params": {"body": n}} for n in part.bodies]
    result = run_measure(design, commands, out, "jaw-coupling")
    faces = {n: _reply(result[2 + i], "faces") for i, n in enumerate(part.bodies)}
    return evaluate(part, result[0], faces, _reply(result[1], "threads"))
