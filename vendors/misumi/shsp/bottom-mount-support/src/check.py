"""Spec check of an inserted bottom mount shaft support against MISUMI 2019 US pp.320 and 321, read from data/ (never the design's tables).

The shaft lies along X. The mounting face, datum A of the page, is z = 0; the front face is x = T and is seen from +X, so the right side of the
printed front view is +Y. Each printed letter is measured on the feature its lines end at on the page:

  D the shaft bore    H datum A to the bore axis, the middle of the gap    H1 datum A to the top face    L side to side    T back to front
  C the gap between the blocks, or lower to upper wall of the slit    L1 split: screw axis to screw axis; side slit: base thread to base thread
  E bore axis to the clamp screw axis, on the right    T1 base thread to base thread along the shaft
  d clearance hole, top to gap    d1 and l counterbore, from the top face down    M thread, from the gap down    M1 thread, from datum A up
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import RUNOUT, THREADS

TOL = .005
SIDE = {-1: "left", 1: "right"}


def body_names(part):
    return ("Lower block", "Upper block") if part.split else ("Shaft support",)


def disk(diameter):
    return math.pi * diameter ** 2 / 4


def cap(diameter, distance):
    """The part of a circle beyond a chord at this distance from its center."""
    r = diameter / 2
    return r * r * math.acos(distance / r) - distance * math.sqrt(r * r - distance * distance)


def slit_web(diameter, half):
    """The part of a slab, +-half high, from the bore wall outward: how much of its length at y the bore already took, as an area."""
    r = diameter / 2
    return half * math.sqrt(r * r - half * half) + r * r * math.asin(half / r)


def level(faces, up):
    """(centroid, area) of the flat faces that look up or down out of the solid."""
    return [(f["centroid"], f.get("area")) for f in faces
            if f.get("plane_normal") and f.get("centroid") and f["plane_normal"][2] * (1 if up else -1) > .9999]


def on_axis(faces, x, y):
    return sorted((f for f in faces if math.hypot(f[0][0] - x, f[0][1] - y) < .02), key=lambda f: f[0][2])


def one(items):
    return items[0] if len(items) == 1 else None


def less(a, b):
    return None if a is None or b is None else a - b


def axes(cylinders):
    """The vertical hole axes, each with its radii: {(x, y): [r, ...]}, from the back left to the front right."""
    out = []
    for c in cylinders:
        x, y = c["origin"][:2]
        for known in out:
            if math.hypot(known[0] - x, known[1] - y) < TOL:
                known[2].append(c["radius"])
                break
        else:
            out.append((x, y, [c["radius"]]))
    return sorted(out, key=lambda a: (round(a[0], 3), a[1]))


def placed_threads(threads):
    """(designation, x, y, lower z, upper z). SolidCraft gives start and end along the thread's own axis, counted from its axis point."""
    out = []
    for t in threads:
        axis, at = t["axis"], t["axis_point"]
        if abs(axis[2]) > .999:
            low, high = sorted(at[2] + axis[2] * t[k] for k in ("start", "end"))
            out.append((t.get("designation"), at[0], at[1], low, high))
    return out


def nearest(items, x, y):
    return min(items, key=lambda a: math.hypot(a[0] - x, a[1] - y), default=None)


def thread_row(rows, label, size, depth, seat, up, disc, threads, x, y, src):
    """A tapped hole: its thread from the open end, and the flat floor of its bore a little below it. Returns the bore volume."""
    pilot = THREADS[str(size)]["pilot"]
    bored = depth + RUNOUT * size
    end = seat + bored if up else seat - bored
    mine = [t for t in threads if math.hypot(t[1] - x, t[2] - y) < .02 and abs((t[3] if up else t[4]) - seat) < .01]
    rows.eq(f"{label}: threads from the {'mounting face up' if up else 'gap down'}", f"M{size}", ", ".join(str(t[0]) for t in mine), src)
    rows.num(f"{label}: thread depth", depth, mine[0][4] - mine[0][3] if len(mine) == 1 else None, .01, src)
    rows.num(f"{label}: floor of the bore", end, disc[0][2] if disc else None, TOL, src, "0.2 x M below the thread, drawn and not dimensioned (appearance, approximate); no drill point")
    rows.num(f"{label}: tap drill bore", pilot, math.sqrt(4 * disc[1] / math.pi) if disc and disc[1] else None, .002, "S2 2019 US p.2409",
             "derived: M less the coarse pitch, as a drill size")
    return disk(pilot) * bored


def evaluate(part, measurement, faces, threads=()):
    """`faces`: body name -> model.faces reply list; `threads`: the model.threads reply list."""
    rows, s = Rows(), part.spec
    src = f"{s['source']} 2019 US p.{s['page']}"
    names = body_names(part)
    found = measurement.get("bodies", [])
    bodies = {b.get("name"): b for b in found}
    rows.eq("closed bodies", ", ".join(names), ", ".join(sorted(str(b.get("name")) for b in found if b.get("closed"))), src)
    boxes = {n: bodies.get(n, {}).get("bbox") or {"min": [None] * 3, "max": [None] * 3} for n in names}
    lower, upper = boxes[names[0]], boxes[names[-1]]
    H, C, T, L = part.height, s["C"], part.thickness, s["L"]
    top = H + s["H1_less_H"]

    for n in names:
        box, tag = boxes[n], f"{n}: " if part.split else ""
        rows.num(f"{tag}T back face at x = 0", 0, box["min"][0], TOL, src)
        rows.num(f"{tag}T front face", T, box["max"][0], TOL, src)
        rows.num(f"{tag}L left side", -L / 2, box["min"][1], TOL, src)
        rows.num(f"{tag}L right side", L / 2, box["max"][1], TOL, src)
        bore = one([c for c in hole_cylinders(faces.get(n, [])) if abs(c["axis"][0]) > .999])
        rows.num(f"{tag}D shaft bore", s["D"], 2 * bore["radius"] if bore else None, TOL, src)
        rows.num(f"{tag}H mounting face to the bore axis", H, less(bore["origin"][2] if bore else None, lower["min"][2]), TOL, src)
        rows.num(f"{tag}bore axis on the middle of L", 0, bore["origin"][1] if bore else None, TOL, src)
    rows.num("mounting face A at z = 0", 0, lower["min"][2], TOL, src)
    rows.num("H1 mounting face to the top face", top, less(upper["max"][2], lower["min"][2]), TOL, src, f"H + {s['H1_less_H']:g}")

    high, low = faces.get(names[-1], []), faces.get(names[0], [])
    holes = axes([c for c in hole_cylinders(high) if abs(c["axis"][2]) > .999])
    if part.split:
        floor, ceiling = lower["max"][2], upper["min"][2]
        screws = [(-1, -s["L1"] / 2), (1, s["L1"] / 2)]
    else:
        # The two walls of the slit: the level faces that are neither the mounting face, the top face nor the floor of a hole.
        def walls(up):
            return [f for f in level(high, up) if min(abs(f[0][2]), abs(f[0][2] - top)) > .01
                    and all(math.hypot(f[0][0] - x, f[0][1] - y) > .02 for x, y, _ in holes)]
        under, over = one(walls(True)), one(walls(False))
        floor, ceiling = under[0][2] if under else None, over[0][2] if over else None
        for name, wall in (("lower", under), ("upper", over)):
            rows.eq(f"slit on the right side only, {name} wall", "right", None if wall is None else SIDE[1 if wall[0][1] > 0 else -1], src,
                    "right as printed: +Y, seen from the front face")
        screws = [(1, s["E"])]
    rows.num("C height of the gap" if part.split else "C height of the slit", C, less(ceiling, floor), TOL, src)
    rows.num("C centered on the bore axis", H, None if None in (floor, ceiling) else (floor + ceiling) / 2, TOL, src)

    # The clamp screws: from the top face down to the gap, and the thread below it.
    clamp = [a for a in holes if len(a[2]) > 1]
    rows.eq("clamp screw holes", len(screws), len(clamp), src)
    placed = placed_threads(threads)
    removed_top = removed_low = 0
    for sign, y in screws:
        tag = f"{SIDE[sign]} clamp screw"
        hole = nearest(clamp, T / 2, y) or (None, None, [])
        letter = "L1 / 2" if part.split else "E"
        rows.num(f"{tag}: {letter} from the bore axis", y, hole[1], TOL, src, "+ is the right side of the printed front view")
        rows.num(f"{tag}: T / 2", T / 2, hole[0], TOL, src)
        radii = sorted(hole[2])
        if not part.split and len(radii) == 3:      # the tap drill bores below the slit lie on the same line
            radii = radii[1:]
        d, d1 = radii if len(radii) == 2 else (None, None)
        rows.num(f"{tag}: d clearance hole", s["d"], 2 * d if d else None, TOL, src)
        rows.num(f"{tag}: d1 counterbore", s["d1"], 2 * d1 if d1 else None, TOL, src)
        ups = on_axis(level(high, True), T / 2, y)
        want = 1 if part.split else 2               # the side slit block also has the floor of the tapped hole
        shoulder = ups[-1] if len(ups) == want else None
        rows.num(f"{tag}: l counterbore depth from the top face", s["l"], less(upper["max"][2], shoulder[0][2] if shoulder else None), TOL, src)
        disc = one(on_axis(level(low, True), T / 2, y)) if part.split else (ups[0] if len(ups) == want else None)
        removed_low += thread_row(rows, f"{tag}: M", s["M"], s["M_depth"], H - C / 2, False, disc, placed, T / 2, y, src)
        removed_top += disk(s["d"]) * (s["H1_less_H"] - C / 2) + (disk(s["d1"]) - disk(s["d"])) * s["l"]

    # The base threads, open at the mounting face.
    stations = [T / 2] if "T1" not in s else [T / 2 - s["T1"] / 2, T / 2 + s["T1"] / 2]
    floors = [f for f in level(low, False) if abs(f[0][2]) > .01 and f[0][2] < H - C]
    rows.eq("base threads M1", 2 * len(stations), len(floors), src)
    for x in stations:
        for sign in (-1, 1):
            y = sign * s["L1"] / 2
            place = ("" if len(stations) == 1 else "back " if x < T / 2 else "front ") + SIDE[sign]
            tag = f"{place} base thread"
            disc = min(floors, key=lambda f: math.hypot(f[0][0] - x, f[0][1] - y), default=None)
            rows.num(f"{tag}: L1 / 2 from the bore axis", y, disc[0][1] if disc else None, TOL, src)
            rows.num(f"{tag}: {'T / 2' if len(stations) == 1 else 'T1 / 2 from the middle of T'}", x, disc[0][0] if disc else None, TOL, src)
            removed_low += thread_row(rows, f"{tag}: M1", s["M1"], part.base_depth, 0, True, disc, placed, x, y, src)
    rows.eq("threads in all", len(screws) + 2 * len(stations), len(threads), src)

    if part.split:
        half = cap(s["D"], C / 2) * T
        volumes = [L * T * (H - C / 2) - half - removed_low, L * T * (s["H1_less_H"] - C / 2) - half - removed_top]
    else:
        slit = (C * L / 2 - slit_web(s["D"], C / 2)) * T
        volumes = [L * T * top - disk(s["D"]) * T - slit - removed_low - removed_top]
    for n, volume in zip(names, volumes):
        rows.num(f"{n}: volume", volume, bodies.get(n, {}).get("volume_mm3"), volume * 1e-5, src, "derived from the printed letters: no other material or cut")

    fit = "+0.1/0" if part.split else "H7; may become H8 depending on the machining condition"
    for name, value in (("D tolerance", fit), ("H tolerance", "+-0.02 mm"), ("bore parallel to A", "0.02 mm"), ("face perpendicular to A", "0.05/100 mm"),
                        ("surface roughness", "1.6 / 6.3 / 25"), ("material", part.kind["material"]), ("surface treatment", part.kind["surface"]),
                        ("accessories", part.kind["accessories"])):
        rows.rows.append((GAP, name, value, "-", "", src, "DECLARED GAP: printed, stated or left out, not modeled"))
    return rows


def check(part, design, out):
    names = body_names(part)
    commands = [{"command": "inspect.measure", "params": {}}] + [{"command": "model.faces", "params": {"body": n}} for n in names]
    result = run_measure(design, commands + [{"command": "model.threads", "params": {}}], out, "bottom-mount-support")
    faces = {n: (r["faces"] if isinstance(r, dict) else r[0]["faces"]) for n, r in zip(names, result[1:])}
    return evaluate(part, result[0], faces, result[-1]["threads"])
