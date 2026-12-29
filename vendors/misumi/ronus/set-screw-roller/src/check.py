"""Spec check of an inserted roller with set screw holes against MISUMI 2019 US p.1154, read from data/ on its own (never the design's tables).

Frame: the axis is X. The core runs from x = 0 to its total length L + B or L + 2B; the bare end with the set screw holes is at x = 0,
and a second one at the far end of the types with holes at both ends. The lining is a body of its own from x = B to x = B + L. The holes
open to +Z (up on the page) and to -Y (toward the viewer of the side view). Checked from the faces, edges, boxes and threads: both bodies'
places, D, T, the core D - 2T, the bore d with its relief, and every thread: size, place at B/2 and side. That a thread runs
through the whole wall is not printed: compared with our drawing.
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


def opened(thread):
    """(x, y, z) of the middle of a thread: it lies in the wall the thread is cut in, so its sign says on which side."""
    a, p = thread["axis"], thread["axis_point"]
    middle = (thread["start"] + thread["end"]) / 2
    return [p[i] + a[i] * middle for i in range(3)]


def only(values):
    return values[0] if len(values) == 1 else None


def double(value):
    return None if value is None else 2 * value


def bore_rows(rows, part, faces, circles, src):
    """d at both ends, and the relief between them. Only walls inside the bore region count, so no other cylinder can stand for them."""
    inner = [r for r in coaxial(faces) if r < part.bore / 2 + .75]
    rows.num("d bore", part.bore, double(inner[0] if inner else None), BAND, src, "printed H7; drawn at the nominal diameter")
    for x in (0, part.total):
        rows.true(f"d opens in the end face at x = {x}", has_ring(circles, part.bore / 2, x), src)
    if not part.relief:
        rows.eq("one bore without relief", 1, len(inner), src, "the two lengths of 2 x d meet")
        return
    land = DRAWING["bore_land"] * part.bore
    wide = part.bore + DRAWING["relief_over"]
    rows.num("relief diameter d + 1", wide, double(inner[1] if len(inner) == 2 else None), BAND, src)
    for x in (land, part.total - land):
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


def thread_rows(rows, part, threads, src):
    size, count = part.thread, 2 * part.ends
    rows.eq("threads", " ".join([size] * count), " ".join(str(t.get("designation")) for t in threads), src, f"{count}-M")
    for station in part.stations:
        for name, axis, sign in (("+Z, up", 2, 1), ("-Y, toward the viewer", 1, -1)):
            hits = [t for t in threads if part.bore / 2 - .5 < sign * opened(t)[axis] < part.core / 2 + .5 and abs(opened(t)[3 - axis]) < BAND
                    and abs(opened(t)[0] - station) < part.collar / 2]
            rows.num(f"set screw hole at x = {station:g}, B/2 from its end, {name}", station, opened(hits[0])[0] if len(hits) == 1 else None, BAND, src)
            wall_reach_row(rows, f"thread at x = {station:g} through the wall of the core, {name}", hits, axis, sign, DRILLS[size],
                           (part.bore / 2, part.bore / 2), part.core / 2, src)
    rows.rows.append((GAP, f"tap drill of {size} (mm)", f"{DRILLS[size]:g}", "-", "", src, "not printed; appearance, approximate; never checked"))


def evaluate(part, solids, threads):
    """`solids`: (measured body, its faces, its edges) of every body of the part."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    rows.eq("two closed bodies, core and lining", 2, sum(1 for body, _, _ in solids if body.get("closed")), src)
    if len(solids) != 2:
        rows.true("the bodies can be told apart", False, src)
        return rows
    core, shell = sorted(solids, key=lambda s: (coaxial(s[1]) or [math.inf])[0])
    low, high = core[0]["bbox"]["min"], core[0]["bbox"]["max"]
    rows.num("core: first end face at x = 0", 0, low[0], BAND, src)
    rows.num("core: total length " + ("L + 2B" if part.ends == 2 else "L + B"), part.total, high[0], BAND, src, "printed 0/-0.2")
    outer = [r for r in coaxial(core[1]) if r > part.bore / 2 + .75]
    rows.num("core diameter D - 2T", part.core, double(only(outer)), BAND, src)
    # The set screw holes open toward +Z and -Y, so the full circle is measured on the other two sides.
    rows.num("core: outside, +Y side", part.core / 2, high[1], BAND, src)
    rows.num("core: outside, -Z side", part.core / 2, -low[2], BAND, src)
    core_rings, shell_rings = rings(core[2]), rings(shell[2])
    for x in (0, part.total):
        rows.true(f"core: sharp outer edge at x = {x}", has_ring(core_rings, part.core / 2, x), src, "as drawn")
    low, high = shell[0]["bbox"]["min"], shell[0]["bbox"]["max"]
    rows.num("lining starts at B", part.collar, low[0], BAND, src, "the bare end with the set screw holes")
    rows.num("L length of the lining", part.length, high[0] - low[0], BAND, src, "printed +2/0; drawn at the nominal length")
    rows.num("far end of the lining", part.collar + part.length, high[0], BAND, src, "B from the far end" if part.ends == 2 else "flush with the core")
    walls = coaxial(shell[1])
    rows.eq("lining: one wall inside, one outside", 2, len(walls), src)
    rows.num("D over the lining", part.outer, double(walls[-1] if len(walls) == 2 else None), BAND, src, "printed D +-0.2")
    rows.num("T thickness of the lining", part.lining, walls[1] - walls[0] if len(walls) == 2 else None, BAND, src)
    for x in (part.collar, part.collar + part.length):
        rows.true(f"lining: sharp edges at x = {x}", has_ring(shell_rings, part.core / 2, x) and has_ring(shell_rings, part.outer / 2, x), src, "as drawn")
    bore_rows(rows, part, core[1], core_rings, src)
    thread_rows(rows, part, threads, src)
    if part.relief:
        rows.rows.append((GAP, "whether this roller has the relief", "drawn", "-", "", src, "the page: there may be no relief in some cases; never checked"))
    rows.rows.append((GAP, "surface roughness 6.3 and 1.6", "printed", "-", "", src, "not geometry; never checked"))
    return rows


def check(part, design, out):
    first = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "roller")
    bodies = first[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    found = run_measure(design, commands, out, "roller-geometry") if commands else []
    solids = [(body, found[2 * i].get("faces", []), found[2 * i + 1].get("edges", [])) for i, body in enumerate(bodies)]
    return evaluate(part, solids, first[1].get("threads", []))
