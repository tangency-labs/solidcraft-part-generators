"""Spec check of an inserted compact shaft support against MISUMI 2019 US pp.310-311, read from data/ (never the design's tables).

The shaft lies along X. The mounting face, datum A of the page, is z = 0; the back face is x = 0, and the front view of the page is seen from +X,
so its right side is +Y: the slit of the side slit type runs to +Y. Each printed letter is measured on the feature its lines end at on the page:

  D the shaft bore    H datum A to the bore axis    H1 datum A to the top face    L side face to side face    T back face to front face
  L1 mounting hole to mounting hole    d mounting hole    d1 and l the counterbore, from the top face    M the thread from the top face into the bore
  C the two faces of the slit, centered on the bore axis    P dowel hole to dowel hole    Q and l1 the dowel hole, from datum A
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import THREADS

TOL = .005
BODY = "Shaft support"
SIDE = {-1: "left", 1: "right"}


def bodies_of(shape):
    return ("Lower half", "Upper half") if shape == "split" else (BODY,)


def disk(diameter):
    return math.pi * diameter ** 2 / 4


def band(radius, half):
    """Area of the bore circle between the heights -half and +half on one side of the axis."""
    return half * math.sqrt(radius ** 2 - half ** 2) + radius ** 2 * math.asin(half / radius)


def cap(radius, height):
    """Area of the bore circle beyond the chord at `height` from the axis."""
    return radius ** 2 * math.acos(height / radius) - height * math.sqrt(radius ** 2 - height ** 2)


def above_bore(pilot, bore, top_h, steps=4000):
    """Volume of the tap drill hole from the top face down to the wall of the shaft bore, whose axis crosses it at right angles."""
    r, big = pilot / 2, bore / 2
    step = math.pi / steps
    saddle = sum(2 * (r * math.cos(a)) ** 2 * math.sqrt(big * big - (r * math.sin(a)) ** 2)
                 for a in (-math.pi / 2 + (i + .5) * step for i in range(steps))) * step
    return math.pi * r * r * top_h - saddle


def flats(faces, axis, sign, level=None, level_axis=None):
    """The flat faces whose outward normal is this direction, and, with `level`, whose centroid lies there."""
    out = [f for f in faces if f.get("plane_normal") and f.get("centroid") and f["plane_normal"][axis] * sign > .9999]
    if level is not None:
        out = [f for f in out if abs(f["centroid"][axis if level_axis is None else level_axis] - level) < .01]
    return out


def area(faces):
    return sum(f.get("area") or 0 for f in faces) if faces else None


def one(items):
    return items[0] if len(items) == 1 else None


def places(faces):
    """The vertical hole axes, each with its radii: [(x, y, [r, ...]), ...]."""
    out = []
    for c in hole_cylinders(faces):
        if abs(c["axis"][2]) < .999:
            continue
        x, y = c["origin"][:2]
        for known in out:
            if math.hypot(known[0] - x, known[1] - y) < .02:
                known[2].append(c["radius"])
                break
        else:
            out.append((x, y, [c["radius"]]))
    return out


def vertical(threads):
    """(designation, x, y, lower z, upper z). SolidCraft gives start and end along the thread's own axis, counted from its axis point."""
    out = []
    for t in threads:
        axis, at = t["axis"], t["axis_point"]
        if abs(axis[2]) > .999:
            low, high = sorted(at[2] + axis[2] * t[k] for k in ("start", "end"))
            out.append((t.get("designation"), at[0], at[1], low, high))
    return out


def expected_volumes(part, pilot=None):
    """`pilot`: the bore under the set screw thread as found in the part; its size is not printed and is not verified."""
    s = part.spec
    D, H, T, L, C = float(part.size), part.height, s["T"], s["L"], s.get("C") or 0
    top = H + s["H1_less_H"]
    counterbore = disk(s["d1"]) * s["l"]
    if part.shape == "split":
        lower = T * L * (H - C / 2) - T * cap(D / 2, C / 2) - 2 * disk(s["d"]) * (H - C / 2)
        if part.dowel:
            lower -= 2 * disk(s["Q"]) * s["l1"]
        upper = T * L * (top - H - C / 2) - T * cap(D / 2, C / 2) - 2 * (disk(s["d"]) * (top - H - C / 2 - s["l"]) + counterbore)
        return [lower, upper]
    volume = T * L * top - disk(D) * T - 2 * (disk(s["d"]) * (top - s["l"]) + counterbore)
    if part.shape == "slit":
        volume -= T * (L / 2 * C - band(D / 2, C / 2)) - disk(s["d"]) * C
    else:
        volume -= above_bore(pilot, D, s["H1_less_H"]) if pilot else 0
    return [volume]


def evaluate(part, measurement, faces, threads=()):
    """`faces`: {body name: the model.faces reply list}; `threads`: the model.threads reply list."""
    rows, s = Rows(), part.spec
    src = f"{s['source']} 2019 US p.{s['page']}"
    names = bodies_of(part.shape)
    found = {str(b.get("name")): b for b in measurement.get("bodies", []) if b.get("closed")}
    rows.eq("closed bodies", ", ".join(sorted(names)), ", ".join(sorted(str(b.get("name")) for b in measurement.get("bodies", []) if b.get("closed"))), src)
    D, H, T, L = float(part.size), part.height, s["T"], s["L"]
    top = H + s["H1_less_H"]
    half = (s.get("C") or 0) / 2
    every = [f for name in names for f in faces.get(name, [])]
    low, high = faces.get(names[0], []), faces.get(names[-1], [])

    pilot = found_pilot(part, faces.get(BODY, [])) if part.shape == "set-screw" else None

    for name, volume in zip(names, expected_volumes(part, pilot)):
        body = found.get(name, {})
        box = body.get("bbox") or {"min": [None] * 3, "max": [None] * 3}
        rows.num(f"{name}: T back face at x = 0", 0, box["min"][0], TOL, src)
        rows.num(f"{name}: T front face", T, box["max"][0], TOL, src)
        rows.num(f"{name}: L left side face", -L / 2, box["min"][1], TOL, src)
        rows.num(f"{name}: L right side face", L / 2, box["max"][1], TOL, src)
        rows.num(f"{name}: volume", volume, body.get("volume_mm3"), volume * 1e-5, src, "derived from the printed letters: no other material or cut")
    rows.num("mounting face A at z = 0", 0, (found.get(names[0], {}).get("bbox") or {"min": [None] * 3})["min"][2], TOL, src)
    rows.num("H1 datum A to the top face", top, (found.get(names[-1], {}).get("bbox") or {"max": [None] * 3})["max"][2], TOL, src,
             f"H + {s['H1_less_H']:g}")

    for name in names:
        bores = [c for c in hole_cylinders(faces.get(name, [])) if abs(c["axis"][0]) > .999]
        bore = one(bores)
        tag = "" if len(names) == 1 else f"{name}: "
        rows.num(f"{tag}D shaft bore", D, 2 * bore["radius"] if bore else None, TOL, src)
        rows.num(f"{tag}H datum A to the bore axis", H, bore["origin"][2] if bore else None, TOL, src)
        rows.num(f"{tag}bore axis on the middle of L", 0, bore["origin"][1] if bore else None, TOL, src)

    # Mounting holes: d all the way, d1 from the top face down to l.
    upper_holes, lower_holes = places(high), places(low)
    floors = flats(high, 2, 1, top - s["l"])
    for sign in (-1, 1):
        y = sign * s["L1"] / 2
        tag = f"{SIDE[sign]} mounting hole"
        hole = min(upper_holes, key=lambda p: math.hypot(p[0] - T / 2, p[1] - y), default=(None, None, []))
        radii = sorted(hole[2])
        rows.num(f"{tag}: T / 2", T / 2, hole[0], TOL, src)
        rows.num(f"{tag}: L1 / 2 from the bore axis", y, hole[1], TOL, src)
        rows.num(f"{tag}: d", s["d"], 2 * radii[0] if len(radii) == 2 else None, TOL, src)
        rows.num(f"{tag}: d1 counterbore", s["d1"], 2 * radii[1] if len(radii) == 2 else None, TOL, src)
        floor = one([f for f in floors if f["centroid"][1] * sign > 0])
        rows.num(f"{tag}: l counterbore depth from the top face", s["l"], top - floor["centroid"][2] if floor else None, TOL, src)
        rows.num(f"{tag}: counterbore floor area", disk(s["d1"]) - disk(s["d"]), floor["area"] if floor else None, .02, src, "derived from d and d1")
        if part.shape == "split":
            through = min(lower_holes, key=lambda p: math.hypot(p[0] - T / 2, p[1] - y), default=(None, None, []))
            rows.num(f"{tag}, lower half: L1 / 2", y, through[1], TOL, src)
            rows.num(f"{tag}, lower half: d, no counterbore", s["d"], 2 * through[2][0] if len(through[2]) == 1 else None, TOL, src)

    under = flats(low, 2, -1, 0)
    dowels = 2 * disk(s["Q"]) if part.dowel else 0
    rows.num("mounting face area", T * L - 2 * disk(s["d"]) - dowels, area(under), .02, src, "derived from T, L, d and Q")
    tapped = disk(pilot) if pilot else 0
    rows.num("top face area", T * L - 2 * disk(s["d1"]) - tapped, area(flats(high, 2, 1, top)), .02, src, "derived from T, L, d1 and M")

    if part.shape == "set-screw":
        set_screw(rows, part, pilot, threads, src)
    else:
        rows.eq("threads in all", 0, len(threads), src)
        slit(rows, part, low, high, src)
    if part.shape == "split":
        dowel_holes(rows, part, low, src)

    for name, value in (("D tolerance", "H7" if part.shape == "set-screw" else "+0.1 / 0"), ("H tolerance", "+-0.02 mm"), ("bore parallel to A", "0.02 mm"),
                        ("face perpendicular to A", "0.05/100 mm"), ("surface roughness", "1.6 / 6.3 / 25"), ("material", part.kind["material"]),
                        ("surface treatment", part.kind["surface"]), ("accessories", part.kind["accessories"])):
        rows.rows.append((GAP, name, value, "-", "", src, "DECLARED GAP: printed or stated, not modeled; never checked"))
    return rows


def found_pilot(part, faces):
    """Diameter of the one vertical hole on the middle of L at T / 2, if the set screw thread M can be cut in it; else None."""
    here = [p for p in places(faces) if math.hypot(p[0] - part.spec["T"] / 2, p[1]) < .02]
    sizes = {round(2 * r, 6) for p in here for r in p[2]}
    size = sizes.pop() if len(sizes) == 1 else None
    return size if size and size < part.spec["M"] else None


def set_screw(rows, part, pilot, threads, src):
    """A bore from the top face into the shaft bore, threaded over its whole wall."""
    s = part.spec
    D, H, T = float(part.size), part.height, s["T"]
    top = H + s["H1_less_H"]
    placed = vertical(threads)
    rows.true("set screw: threaded bore on the middle of L, T / 2, smaller than M", pilot, src)
    rows.rows.append((GAP, "set screw: bore under the thread (tap drill)", f"{THREADS[str(s['M'])]['pilot']:g}", "-" if not pilot else f"{pilot:g}", "",
                      "S2 2019 US p.2409", "DECLARED GAP: M less the coarse pitch; the page prints no tap drill; never checked"))
    mine = [t for t in placed if math.hypot(t[1] - T / 2, t[2]) < .02]
    rows.eq("set screw: M", f"M{s['M']}", ", ".join(str(t[0]) for t in mine), src)
    rows.num("set screw: thread starts at the top face", top, mine[0][4] if len(mine) == 1 else None, .01, src)
    lowest = H + math.sqrt((D / 2) ** 2 - ((pilot or 0) / 2) ** 2)
    rows.true("set screw: thread runs down into the shaft bore", len(mine) == 1 and lowest - .01 <= mine[0][3] <= H + D / 2 + .01, src)
    rows.eq("threads in all", 1, len(threads), src)


def slit(rows, part, low, high, src):
    """The side slit type has one slit, from the bore to the right (+Y) side; the split type has one on each side."""
    s = part.spec
    D, H, T, L, C = float(part.size), part.height, s["T"], s["L"], s["C"]
    face = T * (L / 2 - math.sqrt((D / 2) ** 2 - (C / 2) ** 2)) - disk(s["d"])
    lower = flats(low, 2, 1, H - C / 2)
    upper = flats(high, 2, -1, H + C / 2)
    for sign in (-1, 1):
        below = [f for f in lower if f["centroid"][1] * sign > 0]
        above = [f for f in upper if f["centroid"][1] * sign > 0]
        if part.shape == "slit" and sign < 0:
            rows.eq("left side: no slit", 0, len(below) + len(above), src)
            continue
        tag = f"{SIDE[sign]} slit"
        rows.num(f"{tag}: lower face, C / 2 below the bore axis", H - C / 2, below[0]["centroid"][2] if len(below) == 1 else None, TOL, src)
        rows.num(f"{tag}: upper face, C / 2 above the bore axis", H + C / 2, above[0]["centroid"][2] if len(above) == 1 else None, TOL, src)
        rows.num(f"{tag}: lower face area, bore to side face", face, area(below), .02, src, "derived from T, L, D, C and d")
        rows.num(f"{tag}: upper face area, bore to side face", face, area(above), .02, src, "derived from T, L, D, C and d")


def dowel_holes(rows, part, low, src):
    s = part.spec
    T = s["T"]
    floors = [f for f in flats(low, 2, -1) if .01 < f["centroid"][2] < part.height - s["C"] / 2 - .01]
    if not part.dowel:
        rows.eq("dowel holes", 0, len(floors), src)
        return
    rows.eq("dowel holes", 2, len(floors), src)
    found = {}
    for sign in (-1, 1):
        floor = one([f for f in floors if f["centroid"][1] * sign > 0])
        found[sign] = floor
        tag = f"{SIDE[sign]} dowel hole"
        rows.num(f"{tag}: l1 depth from datum A", s["l1"], floor["centroid"][2] if floor else None, TOL, src)
        rows.num(f"{tag}: Q", s["Q"], math.sqrt(4 * floor["area"] / math.pi) if floor else None, .002, src)
        rows.num(f"{tag}: P / 2 from the bore axis", sign * s["P"] / 2, floor["centroid"][1] if floor else None, TOL, src)
        at = floor["centroid"][0] if floor else None
        rows.rows.append((GAP, f"{tag}: place along T", f"{T / 2:g}", "-" if at is None else f"{at:.4f}", "", src,
                          "DECLARED GAP: appearance, approximate; the page draws the dowel hole in the front view only; never checked"))
    gap = found[1]["centroid"][1] - found[-1]["centroid"][1] if all(found.values()) else None
    rows.num("P dowel hole to dowel hole", s["P"], gap, TOL, src)


def check(part, design, out):
    names = bodies_of(part.shape)
    commands = [{"command": "inspect.measure", "params": {}}, *({"command": "model.faces", "params": {"body": n}} for n in names),
                {"command": "model.threads", "params": {}}]
    result = run_measure(design, commands, out, "compact-shaft-support")
    faces = {name: result[1 + i]["faces"] if isinstance(result[1 + i], dict) else result[1 + i][0]["faces"] for i, name in enumerate(names)}
    return evaluate(part, result[0], faces, result[-1]["threads"])
