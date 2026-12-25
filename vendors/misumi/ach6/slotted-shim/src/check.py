"""Spec check of an inserted ACH6 slotted shim against MISUMI 2019 US p.1899, read from data/ on its own (never the design's tables).

The shim lies flat: the front view of the page is seen from +Z, X from the left edge, Y from the lower edge, the slots open toward +Y, Z is the
thickness from 0. Measured: one closed body; every flat face by the side it looks to and its position; the round end of each slot; the volume.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING

TOL = .002
NEAR = 3.0
AXES = "XYZ"
SIDES = ("-X", "+X", "-Y", "+Y", "-Z", "+Z")


def flat_faces(faces):
    """({side: positions along its axis}, number of slanted flat faces)."""
    found, slanted = {side: set() for side in SIDES}, 0
    for face in faces:
        normal, center = face.get("plane_normal"), face.get("centroid")
        if face.get("surface_type") != "plane" or not normal or not center:
            continue
        k = max(range(3), key=lambda i: abs(normal[i]))
        if abs(normal[k]) > .999999:
            found[("-" if normal[k] < 0 else "+") + AXES[k]].add(round(center[k], 3) + 0.0)
        else:
            slanted += 1
    return {side: sorted(places) for side, places in found.items()}, slanted


def shown(places):
    return ", ".join(f"{v + 0.0:.3f}" for v in sorted(places)) or "none"


def nearest(places, want):
    return min(places, key=lambda v: abs(v - want)) if places else None


def apart(a, b):
    return None if a is None or b is None else abs(b - a)


def expected(part):
    """The flat faces the page describes, by side, from the printed values alone."""
    d, half = DRAWING, DRAWING["slot_w"] / 2
    middles = (d["slot_x"], d["slot_x"] + d["pitch"])
    return {"-X": [0.0] + [x + half for x in middles], "+X": [x - half for x in middles] + [d["width"]],
            "-Y": [0.0], "+Y": [d["height"]], "-Z": [0.0], "+Z": [part.thickness]}


def slot_end(cylinders, x, y):
    """(radius, X, Y) of the one round face near this place that runs through the thickness, or three times None."""
    near = [c for c in cylinders if abs(c["axis"][2]) > .999999 and math.hypot(c["origin"][0] - x, c["origin"][1] - y) < NEAR]
    return (near[0]["radius"], near[0]["origin"][0], near[0]["origin"][1]) if len(near) == 1 else (None, None, None)


def evaluate(part, bodies, faces):
    rows, want, d = Rows(), expected(part), DRAWING
    src = f"{part.source} 2019 US p.{part.page}"
    rows.eq("closed bodies", "Main", ", ".join(str(b.get("name")) for b in bodies if b.get("closed")), src)
    found, slanted = flat_faces(faces)
    for side in SIDES:
        rows.eq(f"flat faces that look to {side}, {side[1]}", shown(want[side]), shown(found[side]), src)
    rows.eq("slanted flat faces", 0, slanted, src)
    rows.num("A, thickness", part.thickness, apart(nearest(found["-Z"], 0.0), nearest(found["+Z"], part.thickness)), TOL, src, "printed tolerance 0.03 mm either way")
    left, low = nearest(found["-X"], 0.0), nearest(found["-Y"], 0.0)
    rows.num("110.0, left edge to right edge", d["width"], apart(left, nearest(found["+X"], d["width"])), TOL, src)
    rows.num("110.0, lower edge to the open edge", d["height"], apart(low, nearest(found["+Y"], d["height"])), TOL, src)
    cylinders = hole_cylinders(faces)
    rows.eq("round faces", 2, len(cylinders), src, "the end of each slot")
    middles = []
    for name, x in (("left slot", d["slot_x"]), ("right slot", d["slot_x"] + d["pitch"])):
        half = d["slot_w"] / 2
        rows.num(f"{name}: 10.6, width", d["slot_w"], apart(nearest(found["+X"], x - half), nearest(found["-X"], x + half)), TOL, src)
        radius, at_x, at_y = slot_end(cylinders, x, d["slot_y"])
        rows.num(f"{name}: radius of the round end", half, radius, TOL, src, "half the width")
        rows.num(f"{name}: 20.0, lower edge to the center of the round end", d["slot_y"], apart(low, at_y), TOL, src)
        middles.append(at_x)
    rows.num("20.0, left edge to the left slot", d["slot_x"], apart(left, middles[0]), TOL, src)
    rows.num("70.0, left slot to right slot", d["pitch"], apart(*middles), TOL, src)
    area = d["width"] * d["height"] - 2 * (d["slot_w"] * (d["height"] - d["slot_y"]) + math.pi / 8 * d["slot_w"] ** 2)
    volume = area * part.thickness
    rows.num("volume", volume, bodies[0].get("volume_mm3") if len(bodies) == 1 else None, 1e-4 * volume, src, "the printed outline times A")
    rows.rows.append((GAP, "edge breaks and coating thickness", "not drawn", "-", "", src, "not on the page; never checked"))
    return rows


def check(part, design, out):
    bodies = run_measure(design, [{"command": "inspect.measure", "params": {}}], out, "ach6-slotted-shim")
    bodies = (bodies[0] if isinstance(bodies, list) else bodies).get("bodies", [])
    commands = [{"command": "model.faces", "params": {"body": body["name"]}} for body in bodies]
    geometry = run_measure(design, commands, out, "ach6-slotted-shim-geometry") if commands else []
    geometry = geometry if isinstance(geometry, list) else [geometry]
    return evaluate(part, bodies, [face for reply in geometry for face in reply.get("faces", [])])
