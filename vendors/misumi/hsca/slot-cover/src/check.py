"""Spec check of an inserted slot cover against MISUMI 2019 US pp.2902 to 2904, read from data/ on its own (never the design's tables).

The cover lies along Z from z = 0 to z = L; x runs across it, the outside face is at y = 0 and the slot side points to -y. The section is
rebuilt from the edges of the end face, and every printed letter is measured where its extension lines end (LETTERS in the README):
widths from the center line to each side on its own, heights down from the outside face on each side on its own. Sizes scaled from the
drawing are declared gaps, never checked.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = 1e-6
FIT = .005
STEP = .3              # a probe line runs this far from the corner it must miss


def arc_points(a, m, b, parts=47):
    """Points along the arc a-m-b, or just the ends of a straight edge."""
    ux, uy, vx, vy = m[0] - a[0], m[1] - a[1], b[0] - a[0], b[1] - a[1]
    cross = ux * vy - uy * vx
    if abs(cross) < 1e-7:
        return [a, b]
    u, v = ux * ux + uy * uy, vx * vx + vy * vy
    cx, cy = a[0] + (vy * u - uy * v) / (2 * cross), a[1] + (ux * v - vx * u) / (2 * cross)
    r, start = math.hypot(a[0] - cx, a[1] - cy), math.atan2(a[1] - cy, a[0] - cx)
    turn = lambda p: (math.atan2(p[1] - cy, p[0] - cx) - start) % (2 * math.pi)
    sweep = turn(b) if turn(m) < turn(b) else turn(b) - 2 * math.pi
    inner = [(cx + r * math.cos(start + sweep * i / parts), cy + r * math.sin(start + sweep * i / parts)) for i in range(1, parts)]
    return [a, *inner, b]


class Section:
    """The outline in one end face: straight pieces between 2D points."""

    def __init__(self, edges, z):
        self.lines, self.ends, self.arcs = [], [], []
        for edge in edges:
            points = [edge.get(k) for k in ("start", "mid", "end")]
            if not all(isinstance(p, (list, tuple)) and len(p) == 3 and abs(p[2] - z) < TOL for p in points):
                continue
            a, m, b = [(p[0], p[1]) for p in points]
            chain = arc_points(a, m, b)
            if len(chain) > 2:
                self.arcs.append((a, m, b))
            self.lines += list(zip(chain, chain[1:]))
            self.ends += [chain[0], chain[-1]]

    def across(self, y):
        """The x of every wall that a line at height y crosses, left to right."""
        return sorted(a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) for a, b in self.lines if (a[1] - y) * (b[1] - y) < 0)

    def down(self, x):
        """The y of every wall that a line at x crosses, from the outside face down."""
        return sorted((a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) for a, b in self.lines if (a[0] - x) * (b[0] - x) < 0), reverse=True)

    def corners(self, low, high):
        """The corners between two heights."""
        return [p for p in self.ends if low - TOL < p[1] < high + TOL]


def at(values, index):
    return values[index] if len(values) > abs(index + (index < 0)) else None


class Letters:
    """Adds one row per printed number and side."""

    def __init__(self, rows, section, part, src):
        self.rows, self.s, self.p, self.g, self.src = rows, section, part.printed, part.scaled, src

    def wide(self, name, letter, pair, where):
        """A printed width: half of it on each side of the center line."""
        for side, sign, got in (("left", -1, pair[0]), ("right", 1, pair[1])):
            self.rows.num(f"{name}, {side} half", self.p[letter] / 2, None if got is None else sign * got, FIT, self.src, where)

    def deep(self, name, letter, x, index, where):
        """A printed height from the outside face, on a line at x and at its mirror place."""
        for side, sign in (("left", -1), ("right", 1)):
            y = at(self.s.down(sign * x), index)
            self.rows.num(f"{name}, {side}", self.p[letter], None if y is None else -y, FIT, self.src, where)

    def outer(self, y):
        xs = self.s.across(y)
        return (xs[0], xs[-1]) if len(xs) > 1 else (None, None)

    def inner(self, y):
        xs = self.s.across(y)
        return at([x for x in xs if x < 0], -1), at([x for x in xs if x > 0], 0)

    def reach(self, low, high):
        """The outermost corners between two heights."""
        xs = [p[0] for p in self.s.corners(low, high)]
        return (min(xs), max(xs)) if xs else (None, None)

    def tapered(self, y1, y2, y, pick):
        """Straight walls crossed at y1 and y2, extended to y."""
        one, two = pick(y1), pick(y2)
        return tuple(None if a is None or b is None else a + (b - a) * (y - y1) / (y2 - y1) for a, b in zip(one, two))


def low_profile(t):
    p = t.p
    t.wide("width of the legs at the top", "width", t.outer(-p["ledge_d"] / 2), "outside faces")
    t.wide("width across the barbs", "barb_w", t.reach(-p["leg_d"], -p["ledge_d"] / 2), "outermost corners")
    t.deep("ledge above the barbs", "ledge_d", (p["width"] + p["barb_w"]) / 4, 0, "from the outside face")
    legs = [q for q in t.s.corners(-p["height"], -p["ledge_d"] - STEP) if abs(q[0]) > p["foot_w"] / 2 + FIT]
    for side, sign in (("left", -1), ("right", 1)):
        ys = [q[1] for q in legs if sign * q[0] > 0]
        tip = min(ys) if ys else None
        t.rows.num(f"depth of the clip tip, {side}", p["leg_d"], None if tip is None else -tip, FIT, t.src, "lowest point of the tip")
        xs = [sign * q[0] for q in legs if sign * q[0] > 0 and abs(q[1] - tip) < TOL]
        t.rows.num(f"width across the clip tips, {side} half", p["tip_w"] / 2, max(xs) if xs else None, FIT, t.src, "outer side of the tip")
    beside = p["web_t"] / 2 + STEP
    t.deep("top wall", "head_t", beside, 1, "underside, beside the web")
    t.wide("center web", "web_t", t.inner(-(p["leg_d"] + p["height"] - p["foot_t"]) / 2), "faces of the web below the clip tips")
    for side, sign in (("left", -1), ("right", 1)):
        ys = t.s.down(sign * beside)
        t.rows.num(f"center foot height, {side}", p["foot_t"], ys[2] - ys[3] if len(ys) == 4 else None, FIT, t.src, "upper to lower face")
    t.wide("center foot width", "foot_w", t.outer(-p["height"] + p["foot_t"] / 2), "ends of the foot")


def head_and_neck(t):
    p = t.p
    t.wide("width of the head", "width", t.reach(-p["head_t"], 0), "side faces")
    t.deep("head height", "head_t", (p["width"] + p["neck_w"]) / 4, 1, "underside of the head beside the neck")


def aluminum(t):
    p = t.p
    head_and_neck(t)
    t.wide("width of the neck", "neck_w", t.outer(-p["head_t"] - STEP), "side faces below the head")
    t.wide("width of the foot", "foot_w", t.outer(-p["height"] + STEP), "side faces at the slot side")
    t.rows.eq("the channel opens to the slot side only", (2, 4), (len(t.s.down(0)), len(t.s.across(-p["height"] + STEP))), t.src,
              "walls crossed on the center line and just above the feet")


def elastomer(t):
    p = t.p
    head_and_neck(t)
    t.wide("width of the neck", "neck_w", t.outer(-p["head_t"] - STEP), "side faces below the head")
    t.wide("width of the barb", "foot_w", t.reach(-p["height"], -p["head_t"] - STEP), "outermost corners below the neck")


def resin_5(t):
    p, g = t.p, t.g
    t.wide("width of the legs at the outer ledge", "width", t.outer(-p["ledge_d"] + STEP), "outside faces")
    t.wide("width across the barbs", "barb_w", t.reach(-p["height"], -p["ledge_d"] + STEP), "outermost corners")
    t.deep("outer ledge", "ledge_d", (p["width"] + p["barb_w"]) / 4, 0, "from the outside face")
    t.deep("inner ledge", "inner_ledge_d", (p["inner_w"] + g["shoulder_w"]) / 4, 1, "from the outside face")
    t.wide("width between the legs", "inner_w", t.inner(-p["inner_ledge_d"] + STEP), "inside faces above the inner ledge")
    t.wide("width across the leg tips", "tip_w", t.reach(-p["height"], -p["height"] + TOL), "outer sides")
    for side, sign in (("left", -1), ("right", 1)):
        xs = [sign * q[0] for q in t.s.corners(-p["height"], -p["height"] + TOL) if sign * q[0] > 0]
        t.rows.num(f"thickness of the leg tip, {side}", p["tip_t"], max(xs) - min(xs) if xs else None, FIT, t.src, "outer to inner side")
    top_wall(t)


def resin_6(t):
    p, g = t.p, t.g
    t.wide("width of the legs at the top", "width", t.tapered(-p["head_t"], -g["ledge_d"] + STEP, 0, t.outer), "outside faces, extended to the outside face of the cover")
    t.wide("width across the leg tips", "tip_w", t.reach(-p["height"], -p["height"] + TOL), "outer sides")
    t.wide("width between the inner bumps", "bump_w", t.inner(-(g["bump_d"] + g["bump_side_d"]) / 2), "faces of the bumps")
    top_wall(t)


def top_wall(t):
    ys = t.s.down(0)
    t.rows.num("top wall", t.p["head_t"], ys[0] - ys[1] if len(ys) == 2 else None, FIT, t.src, "on the center line; open to the slot side below")


def soft_pvc(t):
    p, g = t.p, t.g
    head_and_neck(t)
    foot = at(t.s.down((p["neck_w"] + p["foot_w"]) / 4), 2)
    neck = t.tapered(-p["head_t"] - STEP, foot + STEP, foot, t.outer) if foot is not None else (None, None)
    t.wide("width of the neck at the foot", "neck_w", neck, "side faces, extended to the top of the foot")
    t.wide("width of the foot", "foot_w", t.outer(-p["height"] + STEP), "side faces")
    t.rows.eq("the channel opens to the slot side only", (2, 4), (len(t.s.down(0)), len(t.s.across(-p["height"] + STEP))), t.src,
              "walls crossed on the center line and just above the bottom")
    arch(t)


def arch(t):
    """The channel of HSCV is drawn open: its arch rises at most half its chord above its ends, so it closes no round bore."""
    found = [(a, m, b) for a, m, b in t.s.arcs if abs(m[0]) < FIT and m[1] < -t.p["head_t"] and abs(a[0] + b[0]) < FIT]
    a, m, b = found[0] if len(found) == 1 else ((0, 0), (0, 1), (0, 0))
    t.rows.true("channel arch at most half a circle", m[1] - a[1] <= abs(a[0] - b[0]) / 2 + TOL, t.src)


def sponge(t):
    p = t.p
    t.wide("width", "width", t.outer(-p["height"] / 2), "side faces")
    t.rows.eq("a solid rectangle", 4, len(t.s.lines), t.src, "edges of the end face")


FIGURES = {"Z": low_profile, "M": aluminum, "B": elastomer, "A5": resin_5, "A6": resin_6, "V": soft_pvc, "J": sponge}


def corner_set(section):
    return sorted({(round(x, 5) + 0.0, round(y, 5) + 0.0) for x, y in section.ends})


def evaluate(part, measurement, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed cover", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min") or [None] * 3, box.get("max") or [None] * 3
    rows.num("length", part.length, None if lo[2] is None else hi[2] - lo[2], FIT, src, "end face to end face; no tolerance is printed")
    rows.num("outside face at y = 0", 0, hi[1], FIT, src, "the slot side points to -y")
    rows.num("total height", part.printed["height"], None if lo[1] is None else -lo[1], FIT, src, "outside face to the lowest point")
    start, far = (Section(edges, z) for z in (lo[2] or 0, hi[2] or 0))
    rows.true("the same section at both ends", start.ends and corner_set(start) == corner_set(far), src)
    figure = FIGURES.get(part.figure) or FIGURES[part.figure[0]]
    figure(Letters(rows, start, part, src))
    for name, value in part.scaled.items():
        rows.rows.append((GAP, name, f"{value:.4g}", "-", "", src, "scaled from the drawing, not printed; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "slot-cover")
    return evaluate(part, result[0], _reply(result[1], "edges"))
