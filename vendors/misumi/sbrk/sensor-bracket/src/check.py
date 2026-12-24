"""Spec check of an inserted sensor bracket or flag against MISUMI 2019 US p.2166 and p.2167, read from data/ on its own (never the design's
tables). The sides are named from the page:

SBRK  X across the front view, Y the depth, Z up from the underside; the thread runs along Y above the foot.
DSB   X from the free end of the foot (0) to the back of the upright, Y the width, Z up; the foot lies on the -X side of the upright.
rods  X along the rod; the thread of DGSF is at the +X end, S of DGMS is measured from x = 0.
discs Z is the axis, z = 0 to 14; set screws up and down (+Y, -Y), the flange of DMGFS at z = 0. The slit opens to -Y, the clamp screw lies
      on that side of the axis with its head on +X and its thread on -X.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING, THREADS

TOL = 1e-4
CURVED = 1.0               # a thread that ends on a curved face
AXES = "XYZ"


def planes(faces, axis):
    """(direction the face looks to, place) of every flat face across this axis, once each. A curved face can report a normal, so the type
    decides."""
    out = []
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        if f.get("surface_type") != "plane" or not n or not c or abs(abs(n[axis]) - 1) > 1e-9:
            continue
        found = (1 if n[axis] > 0 else -1, c[axis])
        if not any(found[0] == s and abs(found[1] - p) < TOL for s, p in out):
            out.append(found)
    return sorted(out, key=lambda p: (p[1], p[0]))


def cylinders(faces, axis):
    """(place on the two other axes in their order, radius) of every cylinder along this axis."""
    return [([v for i, v in enumerate(c["origin"]) if i != axis], c["radius"]) for c in hole_cylinders(faces) if abs(c["axis"][axis]) > .999999]


def at(found, place):
    return sorted(r for p, r in found if math.dist(p, place) < TOL)


def rounded(found):
    """The planes with their place rounded to 0.0001, to look a printed place up."""
    return [(k, round(p, 4)) for k, p in found]


def one_hole(found, place, radius):
    """Exactly one cylinder on this axis line, with this radius."""
    got = at(found, place)
    return len(got) == 1 and abs(got[0] - radius) < TOL


def nearest(values, wanted):
    return min(values, key=lambda v: abs(v - wanted)) if values else None


def rings(edges):
    """(radius about Z, z) of every circular edge or arc around the disc axis."""
    out = []
    for edge in edges:
        found = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in found) or max(math.dist(p, found[1]) for p in found) < TOL:
            continue
        radii, stations = [math.hypot(p[0], p[1]) for p in found], [p[2] for p in found]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def has(circles, radius, z):
    return any(abs(r - radius) < TOL and abs(s - z) < TOL for r, s in circles)


def read(thread):
    """(axis number, place on the two other axes, low end, high end) of a thread, or None when it is not along X, Y or Z."""
    along = [i for i, v in enumerate(thread["axis"]) if abs(abs(v) - 1) < 1e-9]
    if len(along) != 1:
        return None
    i = along[0]
    ends = sorted(thread["axis_point"][i] + thread["axis"][i] * thread[k] for k in ("start", "end"))
    return i, [v for k, v in enumerate(thread["axis_point"]) if k != i], ends[0], ends[1]


class Sheet:
    """The rows of one part with its measured faces, edges and threads."""

    def __init__(self, part, measurement, faces, edges, threads):
        self.part, self.faces, self.edges, self.threads = part, faces, edges, threads
        self.rows, self.src = Rows(), f"{part.source} 2019 US p.{part.page}"
        bodies = measurement.get("bodies", [])
        self.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0)
        box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
        self.low, self.high = box.get("min") or [None] * 3, box.get("max") or [None] * 3

    def eq(self, name, spec, got, note=""):
        self.rows.eq(name, spec, got, self.src, note)

    def num(self, name, spec, got, tol=TOL, note=""):
        self.rows.num(name, float(spec), got, tol, self.src, note)

    def true(self, name, found, note=""):
        self.rows.true(name, found, self.src, note)

    def gap(self, name, spec, got, why):
        self.rows.gap(name, float(spec), got, self.src, why + "; never checked")

    def box(self, name, axis, low, high):
        self.num(f"{name}, low {AXES[axis]} side", low, self.low[axis])
        self.num(f"{name}, high {AXES[axis]} side", high, self.high[axis])

    def thread(self, name, size, axis, place, low, high, tol=TOL):
        """One thread of this size on this axis line, from low to high. A low or high of None is not compared."""
        found = [t for t in self.threads if (r := read(t)) and r[0] == axis and math.dist(r[1], place) < TOL
                 and (low is None or abs(r[2] - low) < tol) and (high is None or abs(r[3] - high) < tol)
                 and str(t.get("designation", "")).replace(" ", "") == size]
        self.true(f"{name} {size}", len(found) == 1)

    def drill(self, name, spec, radii):
        got = nearest(radii, spec / 2)
        self.gap(name, spec, None if got is None else 2 * got, "tap drill, not printed (nominal minus pitch)")


def bracket(s):
    d = DRAWING
    row, half = s.part.size, d["sbrk_width"] / 2
    s.box("foot 48 wide", 0, -half, half)
    s.box("depth 8", 1, 0, d["sbrk_depth"])
    s.box("height 25", 2, 0, d["sbrk_height"])
    s.true("block 32 wide, in the middle of the foot", all((k, k * d["sbrk_block"] / 2) in rounded(planes(s.faces, 0)) for k in (-1, 1)))
    s.true("foot 5 high, its top looks up", (1, d["sbrk_foot"]) in rounded(planes(s.faces, 2)))
    holes = cylinders(s.faces, 2)
    s.eq("two foot holes", 2, len(holes))
    for side, k in (("left", -1), ("right", 1)):
        s.true(f"foot hole 4.5 on the {side}, pitch 40", one_hole(holes, [k * d["sbrk_pitch"] / 2, d["sbrk_depth"] / 2], d["sbrk_hole"] / 2))
    s.gap("foot holes in the middle of the depth", d["sbrk_depth"] / 2, holes[0][0][1] if holes else None, "drawn in the middle, not printed")
    s.eq("threads", 1, len(s.threads))
    s.thread("sensor thread through the block, axis 14 above the underside,", row["thread"], 1, [0, d["sbrk_axis"]], 0, d["sbrk_depth"])
    s.drill("bore under the sensor thread", row["M"] - row["pitch"], at(cylinders(s.faces, 1), [0, d["sbrk_axis"]]))


def corners(edges):
    return [p for e in edges for p in (e.get("start"), e.get("end")) if isinstance(p, (list, tuple)) and len(p) == 3]


def flag_bracket(s):
    d = DRAWING
    half, deep, inner = d["dsb_width"] / 2, d["dsb_depth"], d["dsb_depth"] - d["dsb_plate"]
    s.box("depth 35", 0, 0, deep)
    s.box("width 50", 1, -half, half)
    s.box("height 75", 2, 0, d["dsb_height"])
    across, level = rounded(planes(s.faces, 0)), rounded(planes(s.faces, 2))
    s.true("free end of the foot at x = 0, the upright at the other end", across == [(-1, 0), (-1, inner), (1, deep)],
           "the upright is 6 thick")
    tops = [p for k, p in level if k == 1]
    s.gap("thickness of the foot", d["dsb_plate"], tops[0] if tops else None, "drawn as thick as the upright")
    points = corners(s.edges)
    s.true("sides straight up to 10, then tapering",
           all(any(math.dist(p, (deep, k * half, d["dsb_side"])) < TOL for p in points) for k in (-1, 1)))
    holes = cylinders(s.faces, 2)
    s.eq("two foot holes", 2, len(holes))
    for k in (-1, 1):
        s.true(f"foot hole 9, 10 from the free end, pitch 30, {'+' if k > 0 else '-'}Y",
               one_hole(holes, [d["dsb_hole_from_end"], k * d["dsb_pitch"] / 2], d["dsb_hole"] / 2))
    bend = at(cylinders(s.faces, 1), [inner - d["dsb_bend"], d["dsb_plate"] + d["dsb_bend"]])
    s.num("R3 inside of the bend", d["dsb_bend"], bend[0] if bend else None)
    s.gap("outside radius of the bend", d["dsb_bend_out"], bend[-1] if len(bend) > 1 else None, "R3 plus the plate of 6, not printed")
    row, round_ = s.part.size, at(cylinders(s.faces, 0), [0, d["dsb_axis"]])
    s.gap("round top about the thread axis", d["dsb_top"], round_[-1] if len(round_) > 1 else None, "75 - 60, drawn as an arc about the thread axis")
    s.eq("threads", 1, len(s.threads))
    s.thread("thread through the upright, 60 above the underside,", row["thread"], 0, [0, d["dsb_axis"]], inner, deep)
    s.drill("bore under the thread", THREADS[str(row["M"])]["pilot"], round_[:1])


def flag_rod(s):
    row, length = s.part.size, s.part.length
    end = length + row["tail"]
    s.box("L" + (" + 45 of thread" if row["tail"] else ""), 0, 0, end)
    s.box("D" if row["tail"] else "M outside diameter", 2, -row["M"] / 2, row["M"] / 2)
    across, sides = rounded(planes(s.faces, 0)), rounded(planes(s.faces, 1))
    if row["W"] is None:
        s.eq("no wrench flats", 2, len(across) + len(sides), "the two end faces")
    else:
        flat = s.part.flat_x
        what = "10 long, ending 5 before the thread" if row["tail"] else "10 long, S from the end x = 0"
        steps = ([(1, flat)] if flat > 0 else []) + ([(-1, flat + DRAWING["rod_flat"])] if flat + DRAWING["rod_flat"] < end else [])
        ends = [(-1, 0), (1, end)]
        s.true(f"wrench flats {what}", sorted(across) == sorted(ends + steps), f"x = {flat} to {flat + DRAWING['rod_flat']}")
        s.true("two parallel wrench flats", [k for k, _ in sides] == [-1, 1])
        s.num("W across the wrench flats", row["W"], sides[-1][1] - sides[0][1] if len(sides) == 2 else None)
    s.eq("threads", 1, len(s.threads))
    s.thread("45 of thread beyond L" if row["tail"] else "thread over the whole length", f"M{row['M']}", 0, [0, 0], length if row["tail"] else 0, end)


def disc(s, plain):
    """Width, outside, bore and corners that all discs share; `plain` when the bore is not tapped."""
    d, row = DRAWING, s.part.size
    s.box("width 14", 2, 0, d["disc_width"])
    s.box("D outside diameter", 0, -row["D"] / 2, row["D"] / 2)
    radii = at(cylinders(s.faces, 2), [0, 0])
    bore = radii[0] if len(radii) > 1 else None
    if plain:
        low, high = row["size"] + d["bore_low"], row["size"] + d["bore_high"]
        s.num("d bore", (low + high) / 2, None if bore is None else 2 * bore, (high - low) / 2, f"printed limits {low:g} to {high:g}")
        s.eq("no thread in the bore", 0, sum(1 for t in s.threads if (read(t) or [None])[0] == 2))
    else:
        s.thread("bore thread through the whole width", f"M{row['size']}", 2, [0, 0], 0, d["disc_width"])
        s.drill("bore under the thread M", THREADS[str(row["size"])]["pilot"], radii[:1])
    return radii, bore, rings(s.edges)


def chamfers(s, circles, radius, inward, what):
    c, wide = DRAWING["disc_c"], DRAWING["disc_width"]
    for z, inside in ((0, c), (wide, wide - c)):
        s.true(f"C1 {what}, face z = {z}", radius is not None and has(circles, radius + inward * c, z) and has(circles, radius, inside))


def set_disc(s):
    d, row, kind = DRAWING, s.part.size, s.part.part_type
    radii, bore, circles = disc(s, kind == "DSS")
    body = row["D"] / 2 - row["step"]
    if row["step"]:
        s.eq("bore, body and flange cylinders", 3, len(radii))
        s.num("body diameter, 3 below the flange on each side", 2 * body, 2 * radii[1] if len(radii) == 3 else None)
        s.true("flange 1.5 thick at z = 0", (1, d["dmgfs_flange"]) in rounded(planes(s.faces, 2)))
        s.true("no C on the outside", has(circles, row["D"] / 2, 0) and has(circles, body, d["disc_width"]), "none printed for DMGFS")
    else:
        s.eq("bore and outside cylinders", 2, len(radii))
        chamfers(s, circles, row["D"] / 2, -1, "outside")
    if kind == "DSS":
        chamfers(s, circles, bore, 1, "on the bore")
    middle = d["disc_width"] / 2
    if row["step"]:
        middle = d["disc_width"] - d["dmgfs_screw"]
    s.eq("threads", 2 if kind == "DSS" else 3, len(s.threads))
    size = f"M{d['set_screw']}"
    s.thread("set screw hole up (+Y)", size, 1, [0, middle], None, body, CURVED)
    s.thread("set screw hole down (-Y)", size, 1, [0, middle], -body, None, CURVED)
    holes = cylinders(s.faces, 1)
    place = holes[0][0][1] if holes else None
    if row["step"]:
        s.num("set screw axis 7 from the end of the body", d["dmgfs_screw"], None if place is None else d["disc_width"] - place)
    else:
        s.gap("set screws in the middle of the width", middle, place, "drawn in the middle, not printed")
    s.drill("bore under the set screw threads", THREADS[str(d["set_screw"])]["pilot"], [r for _, r in holes])


def slit_disc(s):
    d, row, kind = DRAWING, s.part.size, s.part.part_type
    radii, bore, circles = disc(s, kind == "DSG")
    s.eq("bore and outside cylinders", 2, len(radii))
    chamfers(s, circles, row["D"] / 2, -1, "outside")
    if kind == "DSG":
        chamfers(s, circles, bore, 1, "on the bore")
    across, half = rounded(planes(s.faces, 0)), d["slit"] / 2
    s.true("slit 1.5 wide on the axis", (1, -half) in across and (-1, half) in across)
    ends = planes(s.faces, 1)
    s.true("slit opens to -Y and ends beyond the bore", [k for k, _ in ends] == [-1] and ends[0][1] > 0)
    s.num("X from the bore wall to the closed end of the slit", row["X"], ends[0][1] - bore if len(ends) == 1 and bore else None)
    holes = cylinders(s.faces, 0)
    s.num("A from the axis to the clamp screw, toward the opening", row["A"], -holes[0][0][0] if holes else None)
    s.true("clamp screw holes on one axis", holes and all(math.dist(p, holes[0][0]) < TOL for p, _ in holes))
    s.num("Y from the axis to the floor of the counterbore, head on +X", row["Y"], nearest([p for k, p in across if k == 1 and p > half], row["Y"]))
    s.gap("clamp screw in the middle of the width", d["disc_width"] / 2, holes[0][0][1] if holes else None, "drawn in the middle, not printed")
    s.eq("threads", 1 if kind == "DSG" else 2, len(s.threads))
    s.thread("clamp screw thread on -X, up to the slit,", f"M{row['M1']}", 0, [-row["A"], d["disc_width"] / 2], None, -half, CURVED)
    sizes = [2 * r for _, r in holes]
    why = "scaled from the drawing, no diameter printed"
    s.gap("counterbore of the clamp screw", s.part.scaled["seat_d"], nearest(sizes, s.part.scaled["seat_d"]), why)
    s.gap("passage of the clamp screw", s.part.scaled["pass_d"], nearest(sizes, s.part.scaled["pass_d"]), why)
    s.drill("bore under the thread M1", THREADS[str(row["M1"])]["pilot"], [r for _, r in holes])


FIGURES = {"bracket": bracket, "flag-bracket": flag_bracket, "flag-rod": flag_rod, "set-disc": set_disc, "slit-disc": slit_disc}


def evaluate(part, measurement, faces, edges, threads=()):
    sheet = Sheet(part, measurement, faces, edges, list(threads))
    FIGURES[part.figure](sheet)
    if part.accessory != "none":
        sheet.rows.rows.append((GAP, "accessory", part.accessory, "-", "", sheet.src, "not modeled; never checked"))
    return sheet.rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": "Main"}},
                                  {"command": "model.edges", "params": {"body": "Main"}},
                                  {"command": "model.threads", "params": {}}], out, f"sbrk-{part.figure}")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"), _reply(result[3], "threads"))
