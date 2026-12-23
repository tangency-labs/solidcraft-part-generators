"""Spec check of an inserted T-shaped set screw shaft support against MISUMI 2019 US p.306, read from data/ (never the design's tables).

The shaft lies along X. The mounting face, datum A of the page, is z = 0; the back face is x = 0, and the front view of the page is seen from +X,
so its right side is +Y. The part is the same left and right and front and back; top and bottom differ. Each printed letter is measured on the
feature its lines end at on the page:

  D the shaft bore    H datum A to the bore axis    H1 datum A to the top face    S datum A to the top of the flange
  W side face to side face of the upright part    L end to end of the flange    T back face to front face    L1 mounting hole to mounting hole
  d mounting hole through the flange    M the thread from the top face into the bore    Q and l1 the dowel hole, from datum A
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import THREADS

TOL = .005
BODY = "Shaft support"
SIDE = {-1: "left", 1: "right"}


def disk(diameter):
    return math.pi * diameter ** 2 / 4


def above_bore(pilot, bore, top_h, steps=4000):
    """Volume of the tap drill hole from the top face down to the wall of the shaft bore, whose axis crosses it at right angles."""
    r, big = pilot / 2, bore / 2
    step = math.pi / steps
    saddle = sum(2 * (r * math.cos(a)) ** 2 * math.sqrt(big * big - (r * math.sin(a)) ** 2)
                 for a in (-math.pi / 2 + (i + .5) * step for i in range(steps))) * step
    return math.pi * r * r * top_h - saddle


def flats(faces, axis, sign):
    """The flat faces whose outward normal is this direction."""
    return [f for f in faces if f.get("plane_normal") and f.get("centroid") and f["plane_normal"][axis] * sign > .9999]


def at_level(faces, axis, value):
    return [f for f in faces if abs(f["centroid"][axis] - value) < .01]


def area(faces):
    return sum(f.get("area") or 0 for f in faces) if faces else None


def one(items):
    return items[0] if len(items) == 1 else None


def places(cylinders):
    """The vertical hole axes, each with its radii: [(x, y, [r, ...]), ...]."""
    out = []
    for c in cylinders:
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


def evaluate(part, measurement, faces, threads=()):
    """`faces`: the model.faces reply list of the one body; `threads`: the model.threads reply list."""
    rows, s = Rows(), part.spec
    src = f"{s['source']} 2019 US p.{s['page']}"
    found = measurement.get("bodies", [])
    body = found[0] if len(found) == 1 else {}
    rows.eq("closed bodies", BODY, ", ".join(sorted(str(b.get("name")) for b in found if b.get("closed"))), src)
    box = body.get("bbox") or {"min": [None] * 3, "max": [None] * 3}
    D, H, T, L, W, S = float(part.size), part.height, s["T"], s["L"], s["W"], s["S"]
    top = H + s["H1_less_H"]
    stations = [T / 2] if part.screws == 1 else [T / 4, 3 * T / 4]
    pilot = THREADS[str(s["M"])]["pilot"]

    rows.num("T back face at x = 0", 0, box["min"][0], TOL, src)
    rows.num("T front face", T, box["max"][0], TOL, src)
    rows.num("L left end of the flange", -L / 2, box["min"][1], TOL, src)
    rows.num("L right end of the flange", L / 2, box["max"][1], TOL, src)
    rows.num("mounting face A at z = 0", 0, box["min"][2], TOL, src)
    rows.num("H1 mounting face to the top face", top, box["max"][2], TOL, src, f"H + {s['H1_less_H']:g}")

    bore = one([c for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999])
    rows.num("D shaft bore", D, 2 * bore["radius"] if bore else None, TOL, src)
    rows.num("H mounting face to the bore axis", H, bore["origin"][2] if bore else None, TOL, src)
    rows.num("bore axis on the middle of L", 0, bore["origin"][1] if bore else None, TOL, src)

    for sign in (-1, 1):
        side = one([f for f in flats(faces, 1, sign) if abs(f["centroid"][1]) < L / 2 - .01])
        rows.num(f"W {SIDE[sign]} side face of the upright part", sign * W / 2, side["centroid"][1] if side else None, TOL, src)

    holes = places([c for c in hole_cylinders(faces) if abs(c["axis"][2]) > .999])
    mounting = [p for p in holes if abs(p[1]) > .5]
    rows.eq("mounting holes in the flange", part.holes, len(mounting), src)
    shoulders = [f for f in flats(faces, 2, 1) if f["centroid"][2] < top - .01 and abs(f["centroid"][1]) > W / 2]
    for sign in (-1, 1):
        flange = [f for f in shoulders if f["centroid"][1] * sign > 0]
        rows.num(f"S {SIDE[sign]} flange: its top face", S, flange[0]["centroid"][2] if len(flange) == 1 else None, TOL, src)
        rows.num(f"{SIDE[sign]} flange: top face area", T * (L - W) / 2 - len(stations) * disk(s["d"]), area(flange), .05, src,
                 "derived from L, W, T and the holes d")
        for x in stations:
            tag = f"{SIDE[sign]} mounting hole" + ("" if len(stations) == 1 else " back" if x < T / 2 else " front")
            hole = min(mounting, key=lambda p: math.hypot(p[0] - x, p[1] - sign * s["L1"] / 2), default=(None, None, []))
            rows.num(f"{tag}: L1 / 2 from the bore axis", sign * s["L1"] / 2, hole[1], TOL, src)
            rows.num(f"{tag}: {'T / 2' if len(stations) == 1 else 'T / 4 from an end face'}", x, hole[0], TOL, src,
                     "" if len(stations) == 1 else "two places T / 2 apart, drawn symmetric")
            rows.num(f"{tag}: d", s["d"], 2 * hole[2][0] if len(hole[2]) == 1 else None, TOL, src)

    # The set screws: a tap drill hole from the top face into the shaft bore, threaded over its whole wall.
    top_face = at_level(flats(faces, 2, 1), 2, top)
    rows.num("top face area (W x T less the set screw holes)", T * W - len(stations) * disk(pilot), area(top_face), .02, src,
             f"S2 2019 US p.2409: tap drill {pilot:g}, M less the coarse pitch")
    placed = vertical(threads)
    lowest = H + math.sqrt((D / 2) ** 2 - (pilot / 2) ** 2)
    for x in stations:
        tag = "set screw" if len(stations) == 1 else ("back" if x < T / 2 else "front") + " set screw"
        here = [p for p in holes if math.hypot(p[0] - x, p[1]) < .02]
        rows.true(f"{tag}: tap drill hole on the middle of W, {'T / 2' if len(stations) == 1 else 'T / 4 from an end face'}",
                  here and any(abs(2 * r - pilot) < TOL for r in here[0][2]), src)
        mine = [t for t in placed if math.hypot(t[1] - x, t[2]) < .02]
        rows.eq(f"{tag}: M", f"M{s['M']}", ", ".join(str(t[0]) for t in mine), src)
        rows.num(f"{tag}: thread starts at the top face", top, mine[0][4] if len(mine) == 1 else None, .01, src)
        rows.true(f"{tag}: thread runs down into the shaft bore", len(mine) == 1 and lowest - .01 <= mine[0][3] <= H + D / 2 + .01, src)
    rows.eq("threads in all", len(stations), len(threads), src)

    # Datum A: flat apart from the mounting holes and, in the K types, the dowel hole.
    under = at_level(flats(faces, 2, -1), 2, 0)
    dowel = disk(s["Q"]) if part.dowel else 0
    rows.num("mounting face area", T * L - part.holes * disk(s["d"]) - dowel, area(under), .02, src, "derived from T, L, d and Q")
    floors = [f for f in flats(faces, 2, -1) if f["centroid"][2] > .01 and abs(f["centroid"][1]) < .5 and f["centroid"][2] < H]
    if part.dowel:
        floor = one(floors)
        rows.num("dowel hole: l1 depth from the mounting face", s["l1"], floor["centroid"][2] if floor else None, TOL, src)
        rows.num("dowel hole: Q", s["Q"], math.sqrt(4 * floor["area"] / math.pi) if floor else None, .002, src)
        rows.num("dowel hole: on the middle of L", 0, floor["centroid"][1] if floor else None, TOL, src)
        at = floor["centroid"][0] if floor else None
        rows.rows.append((GAP, "dowel hole: place along T", f"{T / 2:g}", "-" if at is None else f"{at:.4f}", "", src,
                          "DECLARED GAP: the page draws the dowel hole in the front view only; never checked"))
    else:
        rows.eq("dowel holes", 0, len(floors), src)

    removed = (disk(D) * T + part.holes * disk(s["d"]) * S + len(stations) * above_bore(pilot, D, s["H1_less_H"])
               + dowel * (s["l1"] if part.dowel else 0))
    volume = T * L * S + T * W * (top - S) - removed
    rows.num("volume", volume, body.get("volume_mm3"), volume * 1e-5, src, "derived from the printed letters: no other material or cut")

    for name, value in (("D tolerance", "H7"), ("H tolerance", "+-0.02 mm"), ("bore parallel to A", "0.02 mm"), ("face perpendicular to A", "0.05/100 mm"),
                        ("surface roughness", "1.6 / 6.3 / 25"), ("material", part.kind["material"]), ("surface treatment", part.kind["surface"]),
                        ("accessories", part.kind["accessories"])):
        rows.rows.append((GAP, name, value, "-", "", src, "DECLARED GAP: printed or stated, not modeled"))
    return rows


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.faces", "params": {"body": BODY}}, {"command": "model.threads", "params": {}}]
    result = run_measure(design, commands, out, "set-screw-support")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces, result[2]["threads"])
