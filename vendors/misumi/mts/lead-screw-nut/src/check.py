"""Spec check of an inserted lead screw nut against MISUMI 2019 US pp.836 and 837, read from data/ on its own (never the design's tables).

The nut lies along X: the flange end face at x = 0, the pilot boss toward +X. Angles are measured in the YZ plane from +Y toward +Z; the
front view's "top" is +Z. Every letter is measured on the feature its extension lines end at: D1 on the flange outside, T between the two
flange faces, D on the boss outside, L1 between the two end faces, K on the flange holes or across a slot, P.C.D. through the hole centers
or the slot center line. The threaded hole is a plain bore whose diameter is not printed: it is only looked for, never measured against a
value. The volume ties the features together.
"""
import math
import re

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

from .catalogue import DRAWING

TOL = 1e-6


def points(edge):
    found = [edge.get(k) for k in ("start", "mid", "end")]
    return found if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in found) else []


def rings(edges):
    """(radius, x) of every circular edge or arc around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        found = points(edge)
        if not found or max(math.dist(p, q) for p in found for q in found) < TOL:
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in found], [p[0] for p in found]
        if max(radii) - min(radii) < 1e-4 and max(stations) - min(stations) < 1e-4:
            out.append((radii[0], stations[0]))
    return out


def along_x(faces):
    """(radius, angle or None for the nut's own axis, distance from the axis) of every distinct cylinder along X."""
    out = []
    for c in hole_cylinders(faces):
        if abs(c["axis"][0]) < .999999:
            continue
        y, z = c["origin"][1], c["origin"][2]
        away = math.hypot(y, z)
        out.append((c["radius"], None if away < 1e-4 else math.degrees(math.atan2(z, y)) % 360, away))
    return out


def turned(a, b):
    return min((a - b) % 360, (b - a) % 360)


def removed_by_flats(part):
    """Volume of the flange outside the two flats: the arc of each radius beyond |y| = D/2, times the thickness left by the two chamfers."""
    a, outer, c, n = part.pilot_d / 2, part.flange_d / 2, part.chamfer, 4000
    total = 0.0
    for lo, hi in ((a, outer - c), (outer - c, outer)):
        for i in range(n):
            t = (i + .5) / n                                   # midpoints of equal steps in sqrt(r - lo): acos starts with a root
            r = lo + (hi - lo) * t * t
            thick = part.flange_t - 2 * max(0.0, r - (outer - c))
            total += thick * 4 * math.acos(min(1.0, a / r)) * r * 2 * (hi - lo) * t / n
    return total


def fillet_beyond_flats(part):
    """The part of the R fillet at the boss that lies beyond the flats and is cut off with them."""
    a, r, n = part.pilot_d / 2, part.fillet, 2000
    total = 0.0
    for i in range(n):
        t = (i + .5) / n
        rho = a + r * t * t
        height = r - math.sqrt(max(0.0, r * r - (a + r - rho) ** 2))
        total += height * 4 * math.acos(min(1.0, a / rho)) * rho * 2 * r * t / n
    return total


def volume(part):
    """The nominal volume in mm3."""
    c, r = part.chamfer, part.fillet
    outer, boss, bore = part.flange_d / 2, part.pilot_d / 2, part.bore_d / 2
    v = math.pi * ((outer**2 - bore**2) * part.flange_t + (boss**2 - bore**2) * (part.length - part.flange_t))
    for radius in (outer, outer, boss):                        # Pappus: a right isosceles triangle with legs c at the rim
        v -= math.pi * c * c * (radius - c / 3)
    v += 2 * math.pi * r * r * (1 - math.pi / 4) * (boss + r * (10 - 3 * math.pi) / (12 - 3 * math.pi))
    v -= len(part.hole_angles) * math.pi * (part.k / 2)**2 * part.flange_t
    if part.shape == "two_hole":
        v -= removed_by_flats(part) + fillet_beyond_flats(part)
    if part.shape == "slotted":
        span = math.radians(2 * DRAWING["slot_half_angle"])
        v -= len(part.slot_angles) * (part.pcd / 2 * span * part.k + math.pi * (part.k / 2)**2) * part.flange_t
    return v


def stated_thread(description):
    """The thread as the part's description states it ("Thread: ... ."), else None."""
    found = re.search(r"Thread: (.*?)\.(?= |$)", description or "")
    return found.group(1) if found else None


def evaluate(part, measurement, faces, edges, metadata):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed nut body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    lo, hi = body.get("bbox", {}).get("min"), body.get("bbox", {}).get("max")
    outer, boss, c, t, length = part.flange_d / 2, part.pilot_d / 2, part.chamfer, part.flange_t, part.length
    rows.num("flange end face at x = 0", 0, lo[0] if lo else None, .002, src, "the boss points toward +X")
    rows.num("L1 length, flange included", length, hi[0] - lo[0] if lo and hi else None, .002, src, "end face to end face")
    rows.num("D1 flange diameter (Z)", part.flange_d, hi[2] - lo[2] if lo and hi else None, .002, src)
    across = part.pilot_d if part.shape == "two_hole" else part.flange_d
    rows.num("width across the flange (Y)", across, hi[1] - lo[1] if lo and hi else None, .002, src,
             "two_hole: the flats, D apart" if part.shape == "two_hole" else "no flats: D1")

    cylinders = along_x(faces)
    own = sorted(r for r, angle, _ in cylinders if angle is None)
    off = [(r, angle, away) for r, angle, away in cylinders if angle is not None]
    has = lambda radius: any(abs(r - radius) < .001 for r in own)
    rows.true("D1 flange rim (cylinder)", has(outer), src, f"radius {outer:g} on the axis")
    rows.true("D boss (cylinder)", has(boss), src, f"radius {boss:g} on the axis; fit h8, the nominal is drawn")
    slot_walls = [part.pcd / 2 - part.k / 2, part.pcd / 2 + part.k / 2] if part.shape == "slotted" else []
    for name, radius in zip(("inner", "outer"), slot_walls):
        rows.true(f"slot {name} wall: K about the P.C.D.", has(radius), src, f"radius {radius:g} on the axis")
    bores = [r for r in own if not any(abs(r - known) < .001 for known in [outer, boss, *slot_walls])]
    circles = rings(edges)
    at = lambda radius, x: any(abs(r - radius) < .001 and abs(s - x) < .001 for r, s in circles)
    rows.true("one threaded hole, smaller than d, through both end faces",
              len(bores) == 1 and bores[0] < part.d / 2 and at(bores[0], 0) and at(bores[0], length), src, "diameter not printed, not checked")

    flat = [f for f in faces if f.get("plane_normal") and f.get("centroid")]
    ends = uniq([f["centroid"][0] for f in flat if abs(f["plane_normal"][0]) > 1 - TOL], tol=.001)
    rows.true("T: faces across the axis at x = 0, T and L1 only", len(ends) == 3 and all(abs(a - b) < .002 for a, b in zip(ends, (0, t, length))),
              src, f"x = 0, {t:g} and {length:g}")
    sides = sorted(f["centroid"][1] for f in flat if abs(f["plane_normal"][1]) > 1 - TOL)
    if part.shape == "two_hole":
        rows.true("two flats D apart, normal to Y", bool(sides) and abs(sides[0] + boss) < .002 and abs(sides[-1] - boss) < .002, src,
                  f"planes at y = -{boss:g} and +{boss:g}")
    else:
        rows.true("no flats", not sides, src)

    rows.true("C0.5 at the flange end face", at(outer, c) and at(outer - c, 0), src, "flange rim at x = 0")
    rows.true("C0.5 at the boss side of the flange", at(outer, t - c) and at(outer - c, t), src, "flange rim at x = T")
    rows.true("C0.5 at the boss end", at(boss, length - c) and at(boss - c, length), src, "boss rim at x = L1")
    rows.true("R0.4 where the boss meets the flange", at(boss + part.fillet, t) and at(boss, t + part.fillet), src)

    if part.shape == "slotted":
        half = DRAWING["slot_half_angle"]
        want = [(a + s * half) % 360 for a in part.slot_angles for s in (-1, 1)]
        label = f"3 slots, ends {half:g} degrees each side of 90, 210 and 330"
    else:
        want = part.hole_angles
        label = f"{len(want)} holes at " + ", ".join(f"{a:g}" for a in want) + " degrees"
    good = [angle for r, angle, away in off if abs(r - part.k / 2) < .001 and abs(away - part.pcd / 2) < .001]
    rows.true(f"K and P.C.D.: {label}", len(good) == len(off) == len(want) and all(sum(turned(a, b) < .01 for b in good) == 1 for a in want),
              src, f"K {part.k:g} on P.C.D. {part.pcd:g}")

    nominal = volume(part)
    rows.num("volume of the nominal shape", nominal, body.get("volume_mm3"), nominal * 1e-4, src, "derived from the printed values; mm3")
    meta = metadata.get("metadata") or metadata
    rows.eq("part number", part.code, meta.get("part_number"), "-")
    rows.eq("screw size, pitch and hand of the thread", part.thread_size, stated_thread(meta.get("description")), src, "the solid is the same for either hand")

    unprinted = "appearance, approximate; never checked"
    rows.rows.append((GAP, "threaded hole diameter and thread form", f"d - pitch = {part.bore_d:g}", "-", "", src, "a plain bore; " + unprinted))
    rows.rows.append((GAP, "printed mass", f"{part.mass:g} g", "-", "", src, "no density is printed and the thread is a plain bore; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}},
                                  {"command": "component.metadata", "params": {"component": part.code}}], out, "lead-screw-nut")
    metadata = result[3][0] if isinstance(result[3], list) else result[3]
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"), metadata)
