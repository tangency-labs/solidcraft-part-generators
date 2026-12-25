"""Spec check of an inserted ARL rough locator against MISUMI 2019 US pp.1932, 1935 and 1936, read from data/ on its own (never the designs' tables).

The locator stands as the front view shows it: Z up, the foot toward positive X, the face of the upright on the foot side at x = 0, Y across the bar
from its middle. The straight locator has no foot; its inner bend face is at x = 0 and its lower end at z = 0. Measured: one closed body; every flat
face by the side it looks to and its position, so swapped letters and a locator bent to the other side fail; the bent end with its angle and length;
the radii and centers of both bends; the slot; the volume.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING

TOL = .002
NEAR = 3.0
AXES = "XYZ"
SIDES = ("-X", "+X", "-Y", "+Y", "-Z", "+Z")


def middle(limits):
    return (limits[0] + limits[1]) / 2


def flat_faces(faces):
    """({side: positions along its axis}, [(normal, distance from the origin) of the slanted flat faces])."""
    found, slanted = {side: set() for side in SIDES}, []
    for face in faces:
        normal, center = face.get("plane_normal"), face.get("centroid")
        if face.get("surface_type") != "plane" or not normal or not center:
            continue
        k = max(range(3), key=lambda i: abs(normal[i]))
        if abs(normal[k]) > .999999:
            found[("-" if normal[k] < 0 else "+") + AXES[k]].add(round(center[k], 3) + 0.0)
        else:
            slanted.append((normal, sum(n * c for n, c in zip(normal, center))))
    return {side: sorted(places) for side, places in found.items()}, slanted


def shown(places):
    return ", ".join(f"{v + 0.0:.3f}" for v in sorted(places)) or "none"


def nearest(places, want):
    return min(places, key=lambda v: abs(v - want)) if places else None


def apart(a, b):
    return None if a is None or b is None else abs(b - a)


class Expected:
    """The solid the page describes, from the printed values alone."""

    def __init__(self, part):
        t, s, half = middle(part.thickness), middle(part.slot), part.width / 2
        inner, corner, foot = DRAWING["bend_r"], DRAWING["foot_r"], DRAWING["foot"]
        self.t, self.s, self.has_foot = t, s, part.shape != "straight"
        self.toward = -1 if part.shape == "outside" else 1            # the bent end leans to positive or to negative X
        self.base = t if part.shape == "inside" else 0.0              # A starts at the top face of the foot, at its bottom or at the lower end
        self.level = self.base + part.a
        self.flats = {"-X": [-t], "+X": [0.0, foot] if self.has_foot else [0.0], "-Y": [-half, s / 2], "+Y": [-s / 2, half],
                      "-Z": [0.0], "+Z": [t] if self.has_foot else []}
        lean, rise = self.toward * math.cos(math.radians(DRAWING["angle"])), math.sin(math.radians(DRAWING["angle"]))
        self.along = (lean, 0.0, rise)
        self.start = 0.0 if self.toward > 0 else -t                   # x of the inner face where the bend starts
        center = (self.start + self.toward * inner, self.level)
        face = (self.toward * rise, 0.0, -abs(lean))                  # the inner face of the bent end looks to the center of the bend
        reach = face[0] * center[0] + face[2] * center[1]
        self.slants = (("bent end, inner face", face, reach - inner), ("bent end, outer face", tuple(-v for v in face), inner + t - reach),
                       ("bent end, end face", self.along, lean * self.start + rise * self.level + DRAWING["arm"]))
        self.bends = [("bend", "Y", center, (inner, inner + t))]
        if self.has_foot:
            self.bends.append(("corner to the foot", "Y", (corner, t + corner), (corner, corner + t)))
        reach = DRAWING["slot"] / 2
        self.slot_middle = foot - DRAWING["slot_middle"] if self.has_foot else DRAWING["slot_middle"]
        self.slot = [("Z", (self.slot_middle + d, 0.0)) if self.has_foot else ("X", (0.0, self.slot_middle + d)) for d in (-reach, reach)]
        turn = math.radians(90 - DRAWING["angle"])
        area = turn / 2 * ((inner + t) ** 2 - inner ** 2) + t * (DRAWING["arm"] - inner * math.sin(turn))
        if self.has_foot:
            area += math.pi / 4 * ((corner + t) ** 2 - corner ** 2) + t * (foot - corner) + t * (self.level - t - corner)
        else:
            area += t * self.level
        self.volume = area * part.width - t * (DRAWING["slot"] * s + math.pi / 4 * s ** 2)


def around(cylinders, axis, center):
    """The cylinders with their axis at this place, by radius."""
    k = AXES.index(axis)
    u, v = [i for i in range(3) if i != k]
    near = [c for c in cylinders if abs(c["axis"][k]) > .999999 and math.hypot(c["origin"][u] - center[0], c["origin"][v] - center[1]) < NEAR]
    return [(c["radius"], (c["origin"][u], c["origin"][v])) for c in sorted(near, key=lambda c: c["radius"])]


def evaluate(part, bodies, faces):
    rows, want = Rows(), Expected(part)
    src = f"{part.source} 2019 US p.{part.page}"
    rows.eq("closed bodies", "Main", ", ".join(str(b.get("name")) for b in bodies if b.get("closed")), src)
    found, slanted = flat_faces(faces)
    for side in SIDES:
        rows.eq(f"flat faces that look to {side}, {side[1]}", shown(want.flats[side]), shown(found[side]), src)
    front = nearest(found["+X"], 0.0)
    _limits(rows, "T, thickness of the bar", part.thickness, apart(nearest(found["-X"], -want.t), front), src)
    rows.num("W, width of the bar", part.width, apart(nearest(found["-Y"], -part.width / 2), nearest(found["+Y"], part.width / 2)), TOL, src)
    _limits(rows, "S, width of the slot", part.slot, apart(nearest(found["+Y"], -want.s / 2), nearest(found["-Y"], want.s / 2)), src)
    if want.has_foot:
        rows.num("100, inner face of the upright to the end of the foot", DRAWING["foot"], apart(front, nearest(found["+X"], DRAWING["foot"])), TOL, src)
    cylinders = hole_cylinders(faces)
    rows.eq("round faces", 2 * len(want.bends) + len(want.slot), len(cylinders), src, "both bends inside and outside, both slot ends")
    level = None
    for name, axis, center, radii in want.bends:
        got = around(cylinders, axis, center)
        for i, radius in enumerate(radii):
            one = got[i] if len(got) == len(radii) else (None, (None, None))
            label = f"{name}, {'outer' if i else 'inner'} radius"
            rows.num(label, radius, one[0], TOL, src, "the printed radius" + (" and T" if i else ""))
            rows.num(f"{label}: X of its center", center[0], one[1][0], TOL, src)
            rows.num(f"{label}: Z of its center", center[1], one[1][1], TOL, src)
            if name == "bend" and not i:
                level = one[1][1]
    _length_a(part, rows, src, want, found, level)
    _bent_end(rows, src, want, slanted, found, level)
    _slot(rows, src, want, cylinders, found)
    whole = bodies[0].get("volume_mm3") if len(bodies) == 1 else None
    rows.num("volume", want.volume, whole, 1e-4 * want.volume, src, "the printed outline less the slot")
    for name, why in part.left_out:
        rows.rows.append((GAP, name, "not drawn", "-", "", src, why + "; never checked"))
    return rows


def _limits(rows, name, limits, got, src):
    low, high = limits
    rows.num(name, middle(limits), got, (high - low) / 2, src, f"printed limits {low:g} to {high:g} mm")


def _length_a(part, rows, src, want, found, level):
    base = nearest(found["+Z"], want.t) if part.shape == "inside" else nearest(found["-Z"], 0.0)
    start = {"inside": "top face of the foot", "outside": "bottom face of the foot", "straight": "lower end"}[part.shape]
    rows.num(f"A, {start} to the center of the bend", part.a, apart(base, level), TOL, src)


def _bent_end(rows, src, want, slanted, found, level):
    rows.eq("slanted flat faces", 3, len(slanted), src)
    for name, normal, distance in want.slants:
        got = [d for n, d in slanted if math.dist(n, normal) < 1e-4]
        rows.num(name, distance, got[0] if len(got) == 1 else None, TOL, src, "distance of the slanted face from the origin")
    ends = [(n, d) for n, d in slanted if n[2] > .7]
    normal, distance = ends[0] if len(ends) == 1 else ((0.0, 0.0, 0.0), None)
    angle = math.degrees(math.atan2(normal[2], abs(normal[0]))) if distance is not None else None
    rows.num("60.0 degrees, bent end to the horizontal", DRAWING["angle"], angle, .01, src)
    side = "toward the foot side" if want.toward > 0 else "away from the foot"
    rows.true(f"the end is bent {side}", distance is not None and normal[0] * want.toward > 0, src)
    start = nearest(found["+X"], 0.0) if want.toward > 0 else nearest(found["-X"], -want.t)
    known = None not in (distance, start, level)
    rows.num("35.0, start of the bend to the end face", DRAWING["arm"], distance - normal[0] * start - normal[2] * level if known else None, TOL, src,
             "along the bent end, from the inner face")


def _slot(rows, src, want, cylinders, found):
    places = []
    for i, (axis, center) in enumerate(want.slot, 1):
        got = around(cylinders, axis, center)
        radius, seen = got[0] if len(got) == 1 else (None, (None, None))
        rows.num(f"slot, end {i}: radius", want.s / 2, radius, TOL, src, "half of S")
        k = AXES.index(axis)
        for j, name in enumerate(AXES[i_] for i_ in range(3) if i_ != k):
            rows.num(f"slot, end {i}: {name} of its center", center[j], seen[j], TOL, src)
        places.append(seen[0 if axis == "Z" else 1])
    known = None not in places
    rows.num("S x 60.0, between the centers of the slot ends", DRAWING["slot"], apart(*places), TOL, src, "read between the centers, as drawn")
    edge = nearest(found["+X"], DRAWING["foot"]) if want.has_foot else nearest(found["-Z"], 0.0)
    rows.num("45.0, middle of the slot to the end of the bar", DRAWING["slot_middle"], apart(edge, sum(places) / 2) if known else None, TOL, src)


def check(part, design, out):
    bodies = run_measure(design, [{"command": "inspect.measure", "params": {}}], out, "arl-rough-locator")
    bodies = (bodies[0] if isinstance(bodies, list) else bodies).get("bodies", [])
    commands = [{"command": "model.faces", "params": {"body": body["name"]}} for body in bodies]
    geometry = run_measure(design, commands, out, "arl-rough-locator-geometry") if commands else []
    geometry = geometry if isinstance(geometry, list) else [geometry]
    return evaluate(part, bodies, [face for reply in geometry for face in reply.get("faces", [])])
