"""Spec check of an inserted roller against MISUMI 2019 US p.1155, read from data/ on its own (never the design's tables).

Frame: the axis is X, the end faces are at x = 0 and x = L. One body for the core; a lined roller has a second body, the lining. The
tapped holes open to +Z (up on the page) and to -Y (toward the viewer of the side view). Checked, each from the faces, edges, box and
threads of the inserted bodies: L; D; the core under the lining and with it the lining thickness of 3 mm; the bore d at both ends; the
crown of 0.3 at both ends or a straight outside; the relief d + 1 from 2 x d to L - 2 x d; the thread size, its two sides and the
clearance M + 1 through the lining. The page draws the tapped holes at mid-length without a dimension and prints no thread length: that
they are at L/2 and run through the whole wall is compared with our drawing, never shown as a catalog value.
"""
import math

from runtime.check import GAP, Rows, run_measure

from .catalogue import DRAWING, DRILLS

BAND = .002
NEAR = 1e-4


def rings(edges):
    """(radius, x) of every circular edge around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < NEAR:
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < NEAR and max(stations) - min(stations) < NEAR:
            out.append((radii[0], stations[0]))
    return out


def has_ring(circles, radius, x):
    return any(abs(r - radius) < BAND and abs(s - x) < BAND for r, s in circles)


def coaxial(faces):
    """The different radii of the cylinder walls around the X axis, smallest first."""
    found = []
    for face in faces:
        c = face.get("cylinder")
        if c and abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < NEAR:
            if not any(abs(c["radius"] - r) < NEAR for r in found):
                found.append(c["radius"])
    return sorted(found)


def radial_walls(faces, side, x):
    """The radii of the cylinder walls whose axis runs along Y or Z (`side`) and crosses the roller axis at x."""
    axis, other = (1, 2) if side == "Y" else (2, 1)
    found = []
    for face in faces:
        c = face.get("cylinder")
        if c and abs(c["axis"][axis]) > .999999 and abs(c["origin"][0] - x) < BAND and abs(c["origin"][other]) < BAND:
            if not any(abs(c["radius"] - r) < NEAR for r in found):
                found.append(c["radius"])
    return sorted(found)


def opened_sides(edges, side, x, radius):
    """On which sides (+1, -1) the edges of a hole of `radius` along Y or Z (`side`) at x lie."""
    axis, other = (1, 2) if side == "Y" else (2, 1)
    signs = set()
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if all(p and abs(math.hypot(p[0] - x, p[other]) - radius) < BAND for p in points):
            signs |= {1 if p[axis] > 0 else -1 for p in points}
    return signs


def opened(thread):
    """(x, y, z) of the middle of a thread: it lies in the wall the thread is cut in, so its sign says on which side."""
    a, p = thread["axis"], thread["axis_point"]
    middle = (thread["start"] + thread["end"]) / 2
    return [p[i] + a[i] * middle for i in range(3)]


def only(values):
    return values[0] if len(values) == 1 else None


def double(value):
    return None if value is None else 2 * value


def box_rows(rows, part, label, box, radius, src):
    lo, hi = box.get("min") or [None] * 3, box.get("max") or [None] * 3
    rows.num(f"{label}: first end face at x = 0", 0, lo[0], BAND, src)
    rows.num(f"{label}: L to the other end face", part.length, hi[0], BAND, src, f"printed {part.l_tolerance}; drawn at the nominal length")
    # The tapped holes open toward +Z and -Y, so the full circle is measured on the other two sides.
    rows.num(f"{label}: outside, +Y side", radius, hi[1], BAND, src)
    rows.num(f"{label}: outside, -Z side", radius, None if lo[2] is None else -lo[2], BAND, src)


def outside_rows(rows, part, faces, circles, src):
    """D and the shape of the outside, on the body that carries it."""
    half, ends = part.outer / 2, (0, part.length)
    walls = [r for r in coaxial(faces) if r > part.outer / 2 - 1]
    if part.crown:
        for x in ends:
            rows.true(f"crown: the end face at x = {x} is {part.crown} lower on the radius than D", has_ring(circles, half - part.crown, x), src)
        rows.eq("crowned: no straight wall on the outside", 0, len(walls), src)
        return
    rows.num("D outside diameter of the straight roller", part.outer, double(only(walls)), BAND, src, "printed D +-0.2")
    for x in ends:
        rows.true(f"D reaches the end face at x = {x} with a sharp edge", has_ring(circles, half, x), src, "as drawn")


def bore_rows(rows, part, faces, circles, src):
    """d at both ends, and the relief between them. Only walls inside the bore region count, so no other cylinder can stand for them."""
    inner = [r for r in coaxial(faces) if r < part.bore / 2 + .75]
    rows.num("d bore", part.bore, double(inner[0] if inner else None), BAND, src, "printed H7; drawn at the nominal diameter")
    for x in (0, part.length):
        rows.true(f"d opens in the end face at x = {x}", has_ring(circles, part.bore / 2, x), src)
    if not part.relief:
        rows.eq("one bore without relief", 1, len(inner), src, "the two lengths of 2 x d meet")
        return
    land = DRAWING["bore_land"] * part.bore
    wide = part.bore + DRAWING["relief_over"]
    rows.num("relief diameter d + 1", wide, double(inner[1] if len(inner) == 2 else None), BAND, src)
    for x in (land, part.length - land):
        rows.true(f"relief ends at x = {x:g}, 2 x d from the end face", has_ring(circles, wide / 2, x) and has_ring(circles, part.bore / 2, x), src)


def wall_reach_row(rows, name, hits, axis, sign, hole, inner, outer, src):
    """The thread runs through the whole wall. No length is printed, so this row compares with our drawing: a GAP row, never a catalog
    PASS, and a thread that stops short fails it. On a round wall SolidCraft may give an end anywhere between the wall at the hole's
    axis and the wall at its rim, so each end has that range; `inner` is (smallest, largest) radius of the wall inside."""
    rim = lambda radius: math.sqrt(radius ** 2 - (hole / 2) ** 2)
    got, right = "-", False
    if len(hits) == 1:
        thread = hits[0]
        low, high = sorted(sign * (thread["axis_point"][axis] + thread["axis"][axis] * thread[end]) for end in ("start", "end"))
        got = f"{low:.3f} to {high:.3f}"
        right = rim(inner[0]) - BAND <= low <= inner[1] + BAND and rim(outer) - BAND <= high <= outer + BAND
    rows.rows.append((GAP if right else False, name, f"{inner[1]:g} to {outer:g}", got, "", src,
                      "distance from the roller axis; no thread length is printed: compared with our drawing, not the catalog; a thread that "
                      "stops short fails"))


def tapped_rows(rows, part, lining_faces, lining_edges, threads, src):
    size = part.thread
    rows.eq("threads", f"{size} {size}" if size else "none", " ".join(str(t.get("designation")) for t in threads) or "none", src)
    if not size:
        return
    inner, outer = part.bore / 2, part.core / 2
    wide = inner + DRAWING["relief_over"] / 2 if part.relief else inner
    straddled = part.length / 2 - DRAWING["bore_land"] * part.bore < DRILLS[size] / 2       # a relief shorter than the hole is wide
    middle = (inner if straddled else wide, wide)
    for name, axis, sign in (("+Z, up", 2, 1), ("-Y, toward the viewer", 1, -1)):
        other = 3 - axis
        hits = [t for t in threads if inner - .5 < sign * opened(t)[axis] < outer + .5 and abs(opened(t)[other]) < BAND]
        x = opened(hits[0])[0] if len(hits) == 1 else None
        rows.rows.append((GAP if x is not None and abs(x - part.length / 2) < BAND else False, f"tapped hole at L/2, {name}", f"{part.length / 2:g}",
                          "-" if x is None else f"{x:.4f}", f"+-{BAND:g}", src,
                          "p.1155 draws the holes at mid-length without a dimension; compared with our drawing, not a printed value; "
                          "another place fails; the two holes are 90 degrees apart"))
        wall_reach_row(rows, f"thread through the wall of the core, {name}", hits, axis, sign, DRILLS[size], middle, outer, src)
    if part.lined:
        clear = int(size[1:]) + DRAWING["clearance_over"]
        for side, sign in (("Z", 1), ("Y", -1)):
            got = radial_walls(lining_faces, side, part.length / 2)
            rows.num(f"clearance M + 1 through the lining, along {side}", clear, double(only(got)), BAND, src)
            rows.eq(f"clearance hole opens on the {'+' if sign > 0 else '-'}{side} side only", {sign},
                    opened_sides(lining_edges, side, part.length / 2, clear / 2), src)
    rows.rows.append((GAP, f"tap drill of {size} (mm)", f"{DRILLS[size]:g}", "-", "", src, "not printed; appearance, approximate; never checked"))


def evaluate(part, solids, threads):
    """`solids`: (measured body, its faces, its edges) of every body of the part."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    want = 2 if part.lined else 1
    rows.eq("closed bodies (core, and the lining when there is one)", want, sum(1 for body, _, _ in solids if body.get("closed")), src)
    if len(solids) != want:
        rows.true("the bodies can be told apart", False, src)
        return rows
    ordered = sorted(solids, key=lambda s: (coaxial(s[1]) or [math.inf])[0])
    core, shell = ordered[0], ordered[-1]
    box_rows(rows, part, "core", core[0].get("bbox", {}), part.core / 2, src)
    core_rings, shell_rings = rings(core[2]), rings(shell[2])
    if part.lined:
        box_rows(rows, part, "lining", shell[0].get("bbox", {}), part.outer / 2, src)
        seat = coaxial(shell[1])[0] if coaxial(shell[1]) else None
        rows.num("lining thickness at the middle", part.lining, None if seat is None else shell[0]["bbox"]["max"][1] - seat, BAND, src)
        outer = [r for r in coaxial(core[1]) if r > part.bore / 2 + .75]
        rows.num("core diameter under the lining, D - 2 x 3", part.core, double(only(outer)), BAND, src)
        for x in (0, part.length):
            rows.true(f"the lining ends flush with the core at x = {x}",
                      has_ring(core_rings, part.core / 2, x) and has_ring(shell_rings, part.core / 2, x), src)
    outside_rows(rows, part, shell[1], shell_rings, src)
    bore_rows(rows, part, core[1], core_rings, src)
    tapped_rows(rows, part, shell[1], shell[2], threads, src)
    if part.crown:
        rows.rows.append((GAP, "shape of the crown", "a circular arc", "-", "", src, "drawn as an arc without a radius; never checked"))
    if part.relief:
        rows.rows.append((GAP, "whether this roller has the relief", "drawn", "-", "", src, "the page: there is no relief in some cases; never checked"))
    rows.rows.append((GAP, "surface roughness 6.3 and 1.6", "printed", "-", "", src, "not geometry; never checked"))
    return rows


def check(part, design, out):
    first = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "roller")
    bodies = first[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    found = run_measure(design, commands, out, "roller-geometry") if commands else []
    solids = [(body, found[2 * i].get("faces", []), found[2 * i + 1].get("edges", [])) for i, body in enumerate(bodies)]
    return evaluate(part, solids, first[1].get("threads", []))
