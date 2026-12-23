"""Spec check of an inserted corner blind or angled bracket against MISUMI 2019 US p.2702, p.2703 and p.2750, read from data/ (never the
design's tables).

Corner blind bracket: the plate lies on z = 0 with a corner in the origin. A leg X runs along +X from the plate edge at x = plate, its upright
stands at the edge x = 0; the three-way type has the same pair along Y. The narrow part of every leg is on the outside of the corner: at
z = 0 on a horizontal leg, at the plate edge on an upright. Angled bracket: the foot runs along +Y with its mounting face at z = 0, the second
arm rises from the same corner, the width lies along X. The 45 degree arms are measured from the extreme of the round corner, the 135 degree
arms from the sharp corner of the two mounting faces, as printed.

A size that is not printed (scaled from the drawing, a tap drill, a place only drawn on the middle) is a declared gap, never a pass.
"""
import math

from runtime.check import GAP, Rows, run_measure

from .catalogue import ANGLE, BLIND

TOL = .005
LEGS = {"leg X": (0, 1, 2), "upright X": (2, 1, 0), "leg Y": (1, 0, 2), "upright Y": (2, 0, 1)}     # along, across, through the thickness
HALF = math.sqrt(.5)


def dot(a, b):
    return sum(p * q for p, q in zip(a, b))


def circle(edge):
    """(center, radius, normal, closed) of a circular edge; None for a straight one."""
    points = [edge.get(k) for k in ("start", "mid", "end")]
    if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
        return None
    a, b, c = points
    if math.dist(a, c) < TOL:                     # one full circle: the middle point lies opposite the start
        if math.dist(a, b) < TOL:
            return None
        return [(p + q) / 2 for p, q in zip(a, b)], math.dist(a, b) / 2, None, True
    u, v = [q - p for p, q in zip(a, b)], [q - p for p, q in zip(a, c)]
    n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
    size = dot(n, n)
    if size < 1e-8:
        return None
    nu = [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]]
    vn = [v[1] * n[2] - v[2] * n[1], v[2] * n[0] - v[0] * n[2], v[0] * n[1] - v[1] * n[0]]
    offset = [(dot(v, v) * nu[i] + dot(u, u) * vn[i]) / (2 * size) for i in range(3)]
    return [a[i] + offset[i] for i in range(3)], math.hypot(*offset), [x / math.sqrt(size) for x in n], False


def vertices(edges):
    return [p for e in edges for p in (e.get("start"), e.get("end")) if p]


def text(values):
    out = []
    for v in sorted(values):
        if not out or v - out[-1] > TOL:
            out.append(v)
    return ", ".join(f"{round(v, 3) + 0.0:g}" for v in out) or "none"


def gap(rows, name, source, note):
    rows.rows.append((GAP, name, "not printed", "-", "", source, note))


def planes(faces, normal, where=lambda c: True):
    """Distances dot(normal, face) of the flat faces with this normal line."""
    out = []
    for f in faces:
        n, c = f.get("plane_normal"), f.get("centroid")
        if f.get("surface_type", "plane") == "plane" and n and c and abs(abs(dot(n, normal)) - 1) < 1e-6 and where(c):
            out.append(dot(c, normal))
    return out


def flat_at(rows, name, want, found, source):
    """The nearest of the found planes lies at the wanted distance."""
    rows.num(name, want, min(found, key=lambda d: abs(d - want), default=None), TOL, source)


def bores(faces, axis, radius):
    """Origins of the round walls of this radius along this line, one per line."""
    out = []
    for f in faces:
        c = f.get("cylinder")
        if not c or abs(abs(dot(c["axis"], axis)) - 1) > 1e-6 or abs(c["radius"] - radius) > TOL:
            continue
        at = [o - dot(c["origin"], axis) * a for o, a in zip(c["origin"], axis)]
        if all(math.dist(at, other) > TOL for other in out):
            out.append(at)
    return out


def thread_on(threads, axis, at):
    """The threads whose axis is this line."""
    found = []
    for t in threads:
        off = [p - q for p, q in zip(t["axis_point"], at)]
        along = dot(off, axis)
        if abs(abs(dot(t["axis"], axis)) - 1) < 1e-6 and math.dist(off, [along * a for a in axis]) < TOL:
            found.append(t)
    return found


def reach(thread, i):
    return sorted(thread["axis_point"][i] + thread["axis"][i] * thread[k] for k in ("start", "end"))


# ---------------------------------------------------------------- corner blind bracket

def section(s):
    """The printed section of a leg as (half width, distance from the outside) corners, and its outline as (half width, from, to)."""
    core, wing = s["core_w"] / 2, s["wing_w"] / 2
    low, high = s["wing_z"], s["wing_z"] + s["wing_h"]
    corners = {(core, 0), (core, low), (wing, low), (wing, high)}
    if high < s["thick"]:
        corners |= {(core, high), (core, s["thick"])}
    return sorted(corners)


def on_outline(s, across, depth):
    core, wing = s["core_w"] / 2, s["wing_w"] / 2
    low, high, thick = s["wing_z"], s["wing_z"] + s["wing_h"], s["thick"]
    near = lambda a, b: abs(a - b) < TOL
    half = abs(across)
    return (near(half, core) and -TOL < depth < thick + TOL or near(half, wing) and low - TOL < depth < high + TOL
            or half < core + TOL and (near(depth, 0) or near(depth, thick)) or half < wing + TOL and (near(depth, low) or near(depth, high)))


def plate_rows(rows, s, faces, edges, box, source):
    size = s["plate"]
    lo, hi = box.get("min", [None] * 3), box.get("max", [None] * 3)
    rows.num("plate edge at x = 0", 0, lo[0], TOL, source)
    rows.num("plate edge at y = 0", 0, lo[1], TOL, source)
    rows.num("outer face of the plate at z = 0", 0, lo[2], TOL, source)
    flat_at(rows, "plate: length along X", size, planes(faces, (1, 0, 0), lambda c: c[2] < s["thick"]), source)
    flat_at(rows, "plate: length along Y", size, planes(faces, (0, 1, 0), lambda c: c[2] < s["thick"]), source)
    flat_at(rows, "plate: thickness", s["thick"], planes(faces, (0, 0, 1), lambda c: max(c[0], c[1]) < size), source)
    r = s["corner_r"]
    arcs = [c for c in map(circle, edges) if c and not c[3] and abs(abs(c[2][2]) - 1) < 1e-6 and abs(c[1] - r) < TOL]
    found = {(x, y) for x in (r, size - r) for y in (r, size - r) if any(math.dist(c[0][:2], (x, y)) < TOL for c in arcs)}
    rows.eq(f"4-R{r:g}: round corners of the plate", 4, len(found), source)
    return hi


def leg_rows(rows, name, s, edges, threads, source):
    along, across, through = LEGS[name]
    base = s["thick"] if along == 2 else s["plate"]
    tip, start = base + s["gap"] + s["wing_len"], base + s["gap"]
    points = [p for p in vertices(edges) if p[along] > base + TOL and -TOL < p[through] < s["thick"] + TOL]
    ends = [p for p in points if abs(p[along] - tip) < TOL]
    rows.true(f"{name}: tip {tip:g} from the origin", bool(ends), source)
    if not ends:
        return
    middle = (min(p[across] for p in ends) + max(p[across] for p in ends)) / 2
    have = [(p[across] - middle, p[through]) for p in ends]
    want = [(side * half, depth) for half, depth in section(s) for side in (-1, 1)]
    missing = [w for w in want if all(math.dist(w, h) > TOL for h in have)]
    rows.true(f"{name}: section, narrow part {s['core_w']:g} on the outside, wide part {s['wing_w']:g} x {s['wing_h']:g} from {s['wing_z']:g}",
              not missing and all(on_outline(s, *h) for h in have), source, f"missing corners {missing}" if missing else "")
    wide = [p[along] for p in points if abs(abs(p[across] - middle) - s["wing_w"] / 2) < TOL]
    rows.num(f"{name}: wide part starts", start, min(wide, default=None), TOL, source, "gap from the plate")
    rows.num(f"{name}: wide part ends", tip, max(wide, default=None), TOL, source)
    rounds = [c for c in map(circle, edges) if c and c[1] < s["core_w"] / 2 and c[0][along] > base + TOL
              and abs(c[0][across] - middle) < s["wing_w"] / 2 and -TOL < c[0][through] < s["thick"] + TOL
              and (c[2] is None or abs(abs(c[2][through]) - 1) < 1e-6)]
    # a closed edge has no normal here: its three points lie in the plane of an outer face
    rounds = [c for c in rounds if min(abs(c[0][through]), abs(c[0][through] - s["thick"])) < TOL]
    hole = tip - s["hole_end"]
    rows.eq(f"{name}: tapped hole, {s['hole_end']:g} from the tip, at", text([hole]), text(c[0][along] for c in rounds), source)
    rows.eq(f"{name}: tapped hole through, its ends at", text([0, s["thick"]]), text(c[0][through] for c in rounds), source)
    rows.true(f"{name}: tapped hole on the middle of the leg", bool(rounds) and all(abs(c[0][across] - middle) < TOL for c in rounds), source,
              "drawn on the middle line")
    axis = [int(i == through) for i in range(3)]
    at = [0.0] * 3
    at[along], at[across] = hole, middle
    here = thread_on(threads, axis, at)
    rows.eq(f"{name}: thread", s["thread"], ", ".join(str(t.get("designation")) for t in here) or "none", source)
    span = reach(here[0], through) if here else [None, None]
    rows.num(f"{name}: thread from the outside", 0, span[0], .01, source)
    rows.num(f"{name}: thread through the leg", s["thick"], span[1], .01, source)
    rows.gap(f"{name}: middle of the leg along the plate edge", s["plate"] / 2, middle, source, "drawn on the middle of the edge, no number printed")


def blind_rows(rows, part, faces, edges, threads, box, source):
    s = BLIND[part.size]
    hi = plate_rows(rows, s, faces, edges, box, source)
    names = [n for n in LEGS if part.legs == 3 or n.endswith("X")]
    far = s["plate"] + s["gap"] + s["wing_len"]
    rows.num("reach along +X", far, hi[0], TOL, source, "a horizontal leg")
    rows.num("reach along +Y", far if part.legs == 3 else s["plate"], hi[1], TOL, source,
             "a horizontal leg" if part.legs == 3 else "no leg on this side of the two-way type")
    rows.num("reach along +Z", s["thick"] + s["gap"] + s["wing_len"], hi[2], TOL, source, "the uprights")
    for name in names:
        leg_rows(rows, name, s, edges, threads, source)
    rows.eq("threads in the part", len(names), len(threads), source)
    gap(rows, "tap drill of the threaded holes", source, "from the coarse pitch; never checked")
    gap(rows, "recess in the outer face of the plate", source, "drawn without a size, left out")


# ---------------------------------------------------------------- angled brackets

def corner_round(edges):
    """(y, z), radius of the round outer corner: the open arc across the width that lies nearest to the corner."""
    arcs = [c for c in map(circle, edges) if c and not c[3] and abs(abs(c[2][0]) - 1) < 1e-6]
    return min(((c[0], c[1]) for c in arcs), key=lambda c: math.hypot(c[0][1], c[0][2]) - c[1] if c[0][2] > 0 else math.inf, default=None)


def angle_rows(rows, part, faces, edges, threads, box, source):
    s = ANGLE[part.size]
    fold = part.shape == "45"
    along = (0, HALF, HALF) if fold else (0, -HALF, HALF)           # the second arm, away from the corner
    inward = (0, HALF, -HALF) if fold else (0, HALF, HALF)          # through its thickness, from the mounting face
    lo, hi = box.get("min", [None] * 3), box.get("max", [None] * 3)
    half = s["width"] / 2
    rows.num("-X side face", -half, lo[0], TOL, source)
    rows.num("+X side face", half, hi[0], TOL, source)
    rows.num("mounting face of the foot at z = 0", 0, lo[2], TOL, source)
    round_ = corner_round(edges)
    rows.true("round outer corner", round_ is not None, source, "its radius is a gap")
    if round_ is None:
        return
    (_, y, z), r = round_
    rows.num("round outer corner touches the mounting face of the foot", 0, z - r, TOL, source)
    outer = planes(faces, inward)
    # the mounting face of the second arm touches the round, at the printed angle to the foot
    skin = y * inward[1] + z * inward[2] - r
    flat_at(rows, f"mounting face of the second arm, {part.shape} degrees to the foot", skin, outer, source)
    if fold:                                      # 80 and 70 start at the extreme of the round corner
        foot0, arm0 = y - r, y * along[1] + z * along[2] - r
    else:                                         # 70 and 60 start where the two mounting faces would meet
        foot0 = skin / inward[1]
        arm0 = foot0 * along[1]
    rows.num("corner of the bracket at y = 0", 0, foot0, TOL, source, "extreme of the round" if fold else "sharp corner of the mounting faces")
    points = vertices(edges)
    foot = [p[1] for p in points if p[2] < TOL]
    arm = [dot(p, along) for p in points if abs(dot(p, inward) - skin) < TOL]
    rows.num("foot: length", s["arm"], max(foot) - foot0 if foot else None, TOL, source)
    rows.num("second arm: length", s["arm"], max(arm) - arm0 if arm else None, TOL, source)
    outside = s["arm"] - 15                       # flat faces near the end of an arm
    flat_at(rows, "foot: end face square to it", s["arm"] + foot0, planes(faces, (0, 1, 0)), source)
    flat_at(rows, "second arm: end face square to it", s["arm"] + arm0, planes(faces, along), source)
    flat_at(rows, "foot: thickness", s["arm_t"], planes(faces, (0, 0, 1), lambda c: c[1] - foot0 > outside), source)
    flat_at(rows, "second arm: thickness", s["arm_t"],
            [d - skin for d in planes(faces, inward, lambda c: dot(c, along) - arm0 > outside)], source)
    if not fold:
        for name, axis, start, up, level in (("foot", (0, 1, 0), foot0, (0, 0, 1), 0), ("second arm", along, arm0, inward, skin)):
            inner = [dot(p, axis) - start for p in points if abs(dot(p, up) - level - s["arm_t"]) < TOL]
            rows.num(f"{name}: end to the diagonal", s["flat"], s["arm"] - min(inner) if inner else None, TOL, source)
        normal = (0, math.cos(math.radians(67.5)), math.sin(math.radians(67.5)))
        flat_at(rows, "straight diagonal between the arms", (foot0 + s["arm"] - s["flat"]) * normal[1] + s["arm_t"] * normal[2],
                planes(faces, normal), source)
    want = 1 if s["pitch"] is None else 2
    for name, through, axis, start in (("foot", (0, 0, 1), (0, 1, 0), foot0), ("second arm", inward, along, arm0)):
        found = bores(faces, through, s["hole_d"] / 2)
        rows.eq(f"{name}: holes of diameter {s['hole_d']:g} square to it", want, len(found), source)
        rows.eq(f"{name}: holes from the corner", f"{s['hole_at']:g}", text(dot(p, axis) - start for p in found), source)
        across = sorted(p[0] for p in found)
        if want == 2:
            rows.eq(f"{name}: holes across the width", text([s["edge"] - half, s["edge"] + s["pitch"] - half]), text(across), source,
                    "7, 20 and 7 from side face to side face")
        else:
            rows.gap(f"{name}: hole across the width", 0, across[0] if len(across) == 1 else None, source,
                     "drawn on the middle, no number printed")
    # the hole of the screw boss: a round wall of the printed diameter along the width, on the inner side of both arms
    found = bores(faces, (1, 0, 0), s["core_d"] / 2)
    rows.eq(f"holes of diameter {s['core_d']:g} along the width", 1, len(found), source)
    at = found[0] if len(found) == 1 else None
    rows.num("4.2 hole from the mounting face of the foot", s["boss_at"], at and at[2], TOL, source)
    rows.num("4.2 hole from the mounting face of the second arm", s["boss_at"], at and dot(at, inward) - skin, TOL, source)
    ends = [c[0][0] for c in map(circle, edges) if c and at and abs(c[1] - s["core_d"] / 2) < TOL and math.dist(c[0][1:], at[1:]) < TOL]
    rows.eq("4.2 hole through, its ends at x", text([-half, half]), text(ends), source)
    if part.alteration == "C":
        here = thread_on(threads, (1, 0, 0), at) if at else []
        rows.eq("C: thread in the 4.2 hole", "M5", ", ".join(str(t.get("designation")) for t in here) or "none", source)
        span = reach(here[0], 0) if here else [None, None]
        rows.num("C: thread from the -X side face", -half, span[0], .01, source, "15 deep from both sides of a 14 wide bracket: all the way")
        rows.num("C: thread to the +X side face", half, span[1], .01, source)
    rows.eq("threads in the part", int(part.alteration == "C"), len(threads), source)
    for name in ("radius of the round outer corner", "wall of the arms beside the pocket", "strut" if fold else "diagonal: thickness",
                 "screw boss: outside diameter", "webs between the arms, the screw boss and the diagonal", "small rounds in the pocket"):
        gap(rows, name, source, "scaled from the drawing, or left sharp; never checked")


def evaluate(part, measurement, faces, edges, threads):
    rows = Rows()
    source = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, source)
    body = bodies[0] if len(bodies) == 1 else {}
    (blind_rows if part.shape == "blind" else angle_rows)(rows, part, faces, edges, threads, body.get("bbox") or {}, source)
    volume = body.get("volume_mm3")
    density = 7.85 if part.shape == "blind" else 2.70
    rows.gap(f"mass at {density:g} g/cm3", part.mass_g, None if volume is None else volume * density / 1000, source,
             "the density is not printed, and parts of the shape are scaled or left out")
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": "Main"}},
                                  {"command": "model.edges", "params": {"body": "Main"}},
                                  {"command": "model.threads", "params": {}}], out, "hblcs-bracket")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"), _reply(result[3], "threads"))
