"""Spec check of an inserted bottom mount shaft support against MISUMI 2019 US pp.318-319, read from data/ (never the design's tables).

The shaft lies along X. The mounting face, datum A of the page, is z = 0; the back face is x = 0, and the front view of the page is seen from +X,
so its right side is +Y. Each printed letter is measured on the feature its lines end at on the page:

  D the shaft bore    H datum A to the bore axis    H1 datum A to the top face    L side face to side face    T back face to front face
  L1 mounting tap to mounting tap    T/2 the taps along T; on the wide D 30-40 the two rows, and the two screws, T/2 apart
  M1 x 1.5 the thread depth of the mounting taps from datum A    M the set screw thread from the top face into the bore
  C the two faces of the slit, centered on the bore axis    E bore axis to screw axis
  d, d1 and l the clearance and counterbore of the slit screw, in the RIGHT (+Y) leg; M and its depth, in the LEFT (-Y) leg

Tap drill diameters and the drill beyond a thread are not printed for this part: they are reported as gaps and never checked. Areas and volumes
are derived with the radius that the part itself has.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import accessories

TOL = .005
BODY = "Shaft support"  # the recipe's body; an inserted part keeps the model's own body name


def disk(diameter):
    return math.pi * diameter ** 2 / 4


def band(radius, half):
    """Area of the bore circle between the axis and the top of a strip of half-width `half`, both sides of the middle."""
    return half * math.sqrt(radius ** 2 - half ** 2) + radius ** 2 * math.asin(half / radius)


def above_bore(pilot, bore, top_h, steps=4000):
    """Volume of the hole from the top face down to the wall of the shaft bore, whose axis crosses it at right angles."""
    r, big = pilot / 2, bore / 2
    step = math.pi / steps
    saddle = sum(2 * (r * math.cos(a)) ** 2 * math.sqrt(big * big - (r * math.sin(a)) ** 2)
                 for a in (-math.pi / 2 + (i + .5) * step for i in range(steps))) * step
    return math.pi * r * r * top_h - saddle


def flats(faces, axis, sign, level):
    """The flat faces whose outward normal is this direction and whose centroid lies at `level` on that axis."""
    return [f for f in faces if f.get("surface_type") == "plane" and f.get("plane_normal") and f.get("centroid") and f["plane_normal"][axis] * sign > .9999
            and abs(f["centroid"][axis] - level) < .01]


def area(faces):
    return sum(f.get("area") or 0 for f in faces) if faces else None


def radii(faces, axis, **at):
    """The radii of the holes along this axis that run through the point given by the other two coordinates."""
    out = []
    for c in hole_cylinders(faces):
        if abs(c["axis"][axis]) < .999:
            continue
        if all(abs(c["origin"]["xyz".index(k)] - v) < .02 for k, v in at.items()):
            out.append(c["radius"])
    return sorted(out)


def threads_at(threads, axis, **at):
    """(designation, lower, upper) of the threads along this axis through that point. SolidCraft gives start and end along the thread's own axis."""
    out = []
    for t in threads:
        if abs(t["axis"][axis]) < .999:
            continue
        if not all(abs(t["axis_point"]["xyz".index(k)] - v) < .02 for k, v in at.items()):
            continue
        low, high = sorted(t["axis_point"][axis] + t["axis"][axis] * t[k] for k in ("start", "end"))
        out.append((t.get("designation"), low, high))
    return out


class Layout:
    """Where the printed letters put the features of one code."""

    def __init__(self, part):
        s = part.spec
        self.D, self.H, self.T, self.L = float(part.size), part.height, part.thickness, s["L"]
        self.top = self.H + s["H1_less_H"]
        self.M, self.M1 = int(s["M"]), int(s["M1"])
        along = [self.T / 4, 3 * self.T / 4] if part.two else [self.T / 2]
        self.screws = along
        self.taps = [(x, sign * s["L1"] / 2) for x in along for sign in (-1, 1)]
        self.tap_depth = 1.5 * self.M1
        self.slit = part.shape == "slit"
        if self.slit:
            self.C, self.E = s["C"], s["E"]
            self.leg = self.L / 2 - self.C / 2
            self.screw_length = min(s["M_depth"] or self.leg, self.leg)


def measured_radius(values):
    """The one radius all these holes share, or None."""
    found = [r for v in values for r in v]
    return found[0] if len(found) == len(values) and found and max(found) - min(found) < TOL else None


def pilots(part, at, faces):
    """(screw tap radius, mounting tap radius) as the part has them: tap drills are not checked against a table."""
    if at.slit:         # on each screw axis: the tap, the clearance and the counterbore, smallest first
        lines = [radii(faces, 1, x=x, z=at.H + at.E) for x in at.screws]
        screw = [line[:1] if len(line) == 3 else [] for line in lines]
    else:
        screw = [radii(faces, 2, x=x, y=0) for x in at.screws]
    return measured_radius(screw), measured_radius([radii(faces, 2, x=x, y=y) for x, y in at.taps])


def expected_volume(part, at, screw_r, tap_r):
    s = part.spec
    volume = at.T * at.L * at.top - disk(at.D) * at.T - len(at.taps) * math.pi * tap_r ** 2 * at.tap_depth
    if not at.slit:
        return volume - len(at.screws) * above_bore(2 * screw_r, at.D, at.top - at.H)
    volume -= at.T * (at.C * (at.top - at.H) - band(at.D / 2, at.C / 2))
    holes = math.pi * screw_r ** 2 * at.screw_length + disk(s["d"]) * (at.leg - s["l"]) + disk(s["d1"]) * s["l"]
    return volume - len(at.screws) * holes


def evaluate(part, measurement, faces, threads=()):
    """`faces`: the model.faces reply list of the body; `threads`: the model.threads reply list."""
    rows, s, at = Rows(), part.spec, Layout(part)
    src = f"{s['source']} 2019 US p.{s['page']}"
    bodies = measurement.get("bodies", [])
    body = next((b for b in bodies if b.get("closed") and b.get("name") == BODY), {})
    rows.eq("closed bodies", BODY, ", ".join(str(b.get("name")) for b in bodies if b.get("closed")), src)
    box = body.get("bbox") or {"min": [None] * 3, "max": [None] * 3}
    rows.num("T back face at x = 0", 0, box["min"][0], TOL, src)
    rows.num("T front face", at.T, box["max"][0], TOL, src)
    rows.num("L left side face", -at.L / 2, box["min"][1], TOL, src)
    rows.num("L right side face", at.L / 2, box["max"][1], TOL, src)
    rows.num("mounting face A at z = 0", 0, box["min"][2], TOL, src)
    rows.num("H1 datum A to the top face", at.top, box["max"][2], TOL, src, f"H + {s['H1_less_H']:g}")

    bores = [c for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999]
    bore = bores[0] if len(bores) == 1 else None
    rows.num("D shaft bore", at.D, 2 * bore["radius"] if bore else None, TOL, src)
    rows.num("H datum A to the bore axis", at.H, bore["origin"][2] if bore else None, TOL, src)
    rows.num("bore axis on the middle of L", 0, bore["origin"][1] if bore else None, TOL, src)

    screw_r, tap_r = pilots(part, at, faces)
    mounting_taps(rows, at, faces, threads, tap_r, src)
    if at.slit:
        slit(rows, part, at, faces, threads, screw_r, src)
    else:
        set_screws(rows, at, faces, threads, screw_r, src)
    rows.eq("threads in all", len(at.taps) + len(at.screws), len(threads), src)
    if screw_r and tap_r:
        volume = expected_volume(part, at, screw_r, tap_r)
        rows.num("volume", volume, body.get("volume_mm3"), volume * 1e-5, src, "derived from the printed letters: no other material or cut")
    else:
        rows.true("volume", False, src, "a tap bore is missing, so no volume can be derived")

    for name, pilot, thread in (("screw tap drill", screw_r, at.M), ("mounting tap drill", tap_r, at.M1)):
        got = "-" if pilot is None else f"{2 * pilot:.3f}"
        rows.rows.append((GAP, f"{name} of M{thread}", "not printed", got, "", src, "DECLARED GAP: thread size less the coarse pitch; never checked"))
    for name, value in (("drill beyond the thread depth", "drawn, no number: left out"), ("D tolerance", "H7" + (" (may be H8)" if at.slit else "")),
                        ("H tolerance", "+-0.02 mm"), ("bore parallel to A", "0.02 mm"), ("face perpendicular to A", "0.05/100 mm"),
                        ("surface roughness", "1.6 / 6.3 / 25"), ("material", part.kind["material"]), ("surface treatment", part.kind["surface"]),
                        ("accessories", accessories(part))):
        rows.rows.append((GAP, name, value, "-", "", src, "DECLARED GAP: printed or stated, not modeled; never checked"))
    return rows


def mounting_taps(rows, at, faces, threads, tap_r, src):
    for x, y in at.taps:
        tag = f"mounting tap {'left' if y < 0 else 'right'} at x = {x:g}"
        rows.true(f"{tag}: T and L1 place", radii(faces, 2, x=x, y=y), src, "L1 / 2 from the bore axis, on the printed place along T")
        mine = threads_at(threads, 2, x=x, y=y)
        rows.eq(f"{tag}: M1", f"M{at.M1}", ", ".join(str(t[0]) for t in mine), src)
        rows.num(f"{tag}: thread starts at datum A", 0, mine[0][1] if len(mine) == 1 else None, .01, src)
        rows.num(f"{tag}: M1 x 1.5 thread depth", at.tap_depth, mine[0][2] if len(mine) == 1 else None, .01, src)
    under = flats(faces, 2, -1, 0)
    rows.num("mounting face area", at.T * at.L - len(at.taps) * math.pi * (tap_r or 0) ** 2, area(under), .02, src, "derived from T, L and the taps")


def set_screws(rows, at, faces, threads, screw_r, src):
    top_holes = len(at.screws) * math.pi * (screw_r or 0) ** 2
    for x in at.screws:
        tag = f"set screw at x = {x:g}"
        rows.true(f"{tag}: on the middle of L, printed place along T", radii(faces, 2, x=x, y=0), src)
        mine = threads_at(threads, 2, x=x, y=0)
        rows.eq(f"{tag}: M", f"M{at.M}", ", ".join(str(t[0]) for t in mine), src)
        rows.num(f"{tag}: thread starts at the top face", at.top, mine[0][2] if len(mine) == 1 else None, .01, src)
        reach = len(mine) == 1 and screw_r and at.H + math.sqrt((at.D / 2) ** 2 - screw_r ** 2) - .01 <= mine[0][1] <= at.H + at.D / 2 + .01
        rows.true(f"{tag}: thread runs down into the shaft bore", reach, src)
    rows.num("top face area", at.T * at.L - top_holes, area(flats(faces, 2, 1, at.top)), .02, src, "derived from T, L and the set screws")
    for sign, side in ((-1, "left"), (1, "right")):
        rows.num(f"{side} side face area: plain", at.T * at.top, area(flats(faces, 1, sign, sign * at.L / 2)), .02, src, "derived from T and H1")


def slit(rows, part, at, faces, threads, screw_r, src):
    s, n = part.spec, len(at.screws)
    half, r = at.C / 2, screw_r or 0
    face = at.T * (at.top - at.H - math.sqrt((at.D / 2) ** 2 - half ** 2))
    rows.num("C left slit face, C / 2 left of the bore axis", face - n * math.pi * r * r, area(flats(faces, 1, 1, -half)), .02, src,
             "derived from T, H1, D, C and the tap")
    rows.num("C right slit face, C / 2 right of the bore axis", face - n * disk(s["d"]), area(flats(faces, 1, -1, half)), .02, src,
             "derived from T, H1, D, C and d")
    z = at.H + at.E
    floors = flats(faces, 1, 1, at.L / 2 - s["l"])
    for x in at.screws:
        tag = f"slit screw at x = {x:g}"
        line = radii(faces, 1, x=x, z=z)
        rows.num(f"{tag}: E and d, clearance", s["d"], 2 * line[1] if len(line) == 3 else None, TOL, src)
        rows.num(f"{tag}: d1 counterbore", s["d1"], 2 * line[2] if len(line) == 3 else None, TOL, src)
        floor = [f for f in floors if abs(f["centroid"][0] - x) < .02 and abs(f["centroid"][2] - z) < .02]
        rows.num(f"{tag}: l counterbore depth from the right side face", disk(s["d1"]) - disk(s["d"]), area(floor), .02, src, "floor at L / 2 - l")
        mine = threads_at(threads, 1, x=x, z=z)
        rows.eq(f"{tag}: M in the left leg", f"M{at.M}", ", ".join(str(t[0]) for t in mine), src)
        rows.num(f"{tag}: thread starts at the left slit face", -half, mine[0][2] if len(mine) == 1 else None, .01, src)
        rows.num(f"{tag}: thread depth from the slit face, to the side face at most", -half - at.screw_length,
                 mine[0][1] if len(mine) == 1 else None, .01, src)
    for sign in (-1, 1):
        rows.num(f"top face area, {'left' if sign < 0 else 'right'} leg", at.T * at.leg,
                 area([f for f in flats(faces, 2, 1, at.top) if f["centroid"][1] * sign > 0]), .02, src, "derived from T, L and C")
    through = s["M_depth"] is None or s["M_depth"] >= at.leg
    rows.num("left side face area", at.T * at.top - (n * math.pi * r * r if through else 0), area(flats(faces, 1, -1, -at.L / 2)), .02, src,
             "derived from T, H1 and a tap that runs out")
    rows.num("right side face area", at.T * at.top - n * disk(s["d1"]), area(flats(faces, 1, 1, at.L / 2)), .02, src, "derived from T, H1 and d1")


def check(part, design, out):
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.faces", "params": {"body": BODY}},
                {"command": "model.threads", "params": {}}]
    result = run_measure(design, commands, out, "shaft-support")
    faces = result[1]["faces"] if isinstance(result[1], dict) else result[1][0]["faces"]
    return evaluate(part, result[0], faces, result[-1]["threads"])
