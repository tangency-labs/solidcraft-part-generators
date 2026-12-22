"""The views a catalog page draws, made from the built part's measured faces and edges, with a dimension line for every printed letter.

A generator's src/proof.py may define `views(code, build)`. It returns View objects: Body reads the replies of model.faces and model.edges,
View.draw projects a body, and View.span and View.leader add one dimension line each. A dimension line runs between two measured points, and
the same two points give the row of the proof table (rows), so the picture and the table cannot disagree. No value comes from the design.

Points are (x, y, z) in mm. A view names the world axes that point right and up on the page, such as ("x", "-z").
"""
from __future__ import annotations
from dataclasses import dataclass, field
from html import escape
import math

AXIS = {"x": 0, "y": 1, "z": 2}
TOL = 1e-4                        # two measured positions this close are the same feature


def reply(value, key):
    """The list of a model.faces or model.edges reply, which is {key: [...]} or, on older releases, a list of those."""
    if isinstance(value, dict):
        return value[key]
    return value[0][key] if value and key in value[0] else list(value)


def distinct(values):
    out = []
    for v in sorted(values):
        if not out or v - out[-1] > TOL:
            out.append(v)
    return out


def only(found, count, what):
    """`found` when it has the number of features the page draws. Anything else is a part this view cannot dimension."""
    if len(found) != count:
        raise ValueError(f"proof view: {count} expected, {len(found)} measured: {what}")
    return found


@dataclass(frozen=True)
class Round:
    """A circle or arc (`at`: its place on the axis) or a cylinder wall (`at`: its middle). `center` is a point on the axis."""
    axis: str
    r: float
    at: float
    center: tuple

    def coaxial(self, other):
        k = AXIS[self.axis]
        return self.axis == other.axis and all(abs(a - b) < TOL for i, (a, b) in enumerate(zip(self.center, other.center)) if i != k)


@dataclass(frozen=True)
class Line:
    """A straight edge."""
    a: tuple
    b: tuple


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _minus(a, b):
    return tuple(p - q for p, q in zip(a, b))


class Body:
    def __init__(self, faces, edges):
        self.faces, self.edges = reply(faces, "faces"), reply(edges, "edges")
        self._walls = []
        for f in self.faces:
            c = f.get("cylinder")
            axis = c and next((n for n, k in AXIS.items() if abs(c["axis"][k]) > .999999), None)
            if axis:
                self._walls.append(Round(axis, c["radius"], f["centroid"][AXIS[axis]], tuple(c["origin"])))
        self._traced = [self._read(e) for e in self.edges]        # [(Line or Round or None, points)]

    def planes(self, axis):
        """Positions along `axis` of the flat faces across it, each position once, in order."""
        k = AXIS[axis]
        return distinct(f["centroid"][k] for f in self.faces if f.get("plane_normal") and abs(f["plane_normal"][k]) > .999999)

    def walls(self, axis):
        """The cylinder walls along `axis`; a wall split into several faces counts once."""
        out = []
        for w in self._walls:
            if w.axis == axis and not any(w.coaxial(o) and abs(w.r - o.r) < TOL and abs(w.at - o.at) < TOL for o in out):
                out.append(w)
        return out

    def circles(self, axis, at=None):
        """The circular edges about `axis`, or only those at one place along it."""
        return [s for s, _ in self._traced if isinstance(s, Round) and s.axis == axis and (at is None or abs(s.at - at) < TOL)]

    def lines(self):
        return [s for s, _ in self._traced if isinstance(s, Line)]

    def reach(self, wall):
        """(first, last) place of a wall along its axis, from the circular edges that bound it."""
        found = distinct(c.at for c in self.circles(wall.axis) if c.coaxial(wall) and abs(c.r - wall.r) < TOL)
        if len(found) < 2:
            raise ValueError(f"proof view: the {wall.axis} cylinder of radius {wall.r:g} has no two bounding edges")
        same = [w for w in self.walls(wall.axis) if w.coaxial(wall) and abs(w.r - wall.r) < TOL]
        if len(same) == 1:                                        # one wall; a cut may add edges between its ends
            return found[0], found[-1]
        return min(zip(found, found[1:]), key=lambda ab: abs(sum(ab) / 2 - wall.at))

    def _read(self, e):
        a, m, b = (tuple(e[k]) for k in ("start", "mid", "end"))
        full = math.dist(a, b) < 1e-7
        if not full and math.dist(a, m) + math.dist(m, b) - math.dist(a, b) < 1e-9 * max(1, math.dist(a, b)):
            return Line(a, b), [a, b]
        if full:
            center, r = tuple((p + q) / 2 for p, q in zip(a, m)), math.dist(a, m) / 2
            axis = self._axis_of_full(a, m, center)
        else:
            u, v = _minus(m, a), _minus(b, a)
            n = _cross(u, v)
            nn, uu, vv = (sum(x * x for x in w) for w in (n, u, v))
            to = _cross(tuple(uu * y - vv * x for x, y in zip(u, v)), n)
            center = tuple(p + t / (2 * nn) for p, t in zip(a, to))
            r = math.dist(center, a)
            axis = next((k for k, i in AXIS.items() if abs(n[i]) / math.sqrt(nn) > .999999), None)
        if axis is None:                                          # not a circle about a world axis: its three points only
            return None, [a, m, b]
        i, j = [k for k in range(3) if k != AXIS[axis]]
        angle = lambda p: math.atan2(p[j] - center[j], p[i] - center[i])
        start, sweep = angle(a), 2 * math.pi
        if not full:
            sweep = (angle(b) - start) % (2 * math.pi)
            if (angle(m) - start) % (2 * math.pi) > sweep:
                sweep -= 2 * math.pi
        turns = {start + sweep * n / 72 for n in range(73)}
        low, high = sorted((start, start + sweep))                # with the outermost points, so an edge-on circle has its full width
        turns |= {q * math.pi / 2 for q in range(math.ceil(low / (math.pi / 2)), math.floor(high / (math.pi / 2)) + 1)}
        points = []
        for t in sorted(turns):
            p = [0.0] * 3
            p[AXIS[axis]] = center[AXIS[axis]]
            p[i], p[j] = center[i] + r * math.cos(t), center[j] + r * math.sin(t)
            points.append(tuple(p))
        return Round(axis, r, center[AXIS[axis]], center), points

    def _axis_of_full(self, a, m, center):
        """Start and middle of a full circle leave its plane open: take the axis of the cylinder it bounds, else of the flat face it lies in."""
        flat = [n for n, k in AXIS.items() if abs(a[k] - m[k]) < 1e-7]
        for n in flat:
            here = Round(n, 0, 0, center)
            if any(w.coaxial(here) for w in self._walls):
                return n
        for n in flat:
            if any(abs(p - center[AXIS[n]]) < TOL for p in self.planes(n)):
                return n
        return flat[0] if len(flat) == 1 else None


@dataclass
class Dim:
    """One dimension line (side set) or leader (tip set), or a row of the table alone."""
    letter: str
    item: str
    value: float
    printed: float | str | None
    note: str
    tol: float = .005
    tier: int = 1
    drawing: float | None = None
    p: tuple = ()
    q: tuple = ()
    side: str = ""                # below, above, left or right of the view
    row: int = 0                  # 0 is the line next to the part
    tip: tuple = ()
    to: tuple = ()                # where a leader's text stands, in px from its tip

    @property
    def label(self):
        if isinstance(self.printed, str):                         # only a limit is printed: "C 1 or less"
            return f"{self.letter} {self.printed}"
        value = f"{round(self.value, 4):g}"
        return value if self.letter[0].isdigit() else f"{self.letter} = {value}"      # the page may print a number in place of a letter


@dataclass
class View:
    name: str                     # part of a file name
    caption: str
    right: str
    up: str
    clip: tuple = ()              # the same view on the source page, in page points, for the picture beside ours
    strokes: list = field(default_factory=list)      # (style, [(u, v), ...])
    dims: list = field(default_factory=list)
    source: str = ""              # file name of the source picture, set by tools/proof

    def flat(self, p):
        """(right, up) of a point."""
        return tuple((-1 if a[0] == "-" else 1) * p[AXIS[a[-1]]] for a in (self.right, self.up))

    def stroke(self, style, *points):
        line = [self.flat(p) for p in points]
        for k in (0, 1):                                          # a circle seen from its edge is one line, not two on top of each other
            if len(line) > 2 and max(q[k] for q in line) - min(q[k] for q in line) < 1e-9:
                line = [min(line), max(line)]
        if max(math.dist(line[0], q) for q in line) > 1e-6 and (style, line) not in self.strokes:
            self.strokes.append((style, line))

    def draw(self, body, style=lambda feature: "solid"):
        """Project a body: its edges, the outlines of its cylinders and cones, and its axes. style(Line or Round) is "solid", "hidden" or ""
        (left out)."""
        for feature, points in body._traced:
            how = style(feature) if feature else "solid"
            if how:
                self.stroke(how, *points)
        across = {self.right[-1]: self.up[-1], self.up[-1]: self.right[-1]}
        for axis, other in across.items():
            k, o = AXIS[axis], AXIS[other]

            def outline(how, center, x0, r0, x1, r1):
                for sign in (-1, 1):
                    ends = []
                    for x, r in ((x0, r0), (x1, r1)):
                        p = list(center)
                        p[k], p[o] = x, center[o] + sign * r
                        ends.append(tuple(p))
                    self.stroke(how, *ends)
            for wall in body.walls(axis):
                how = style(wall)
                if how:
                    x0, x1 = body.reach(wall)
                    outline(how, wall.center, x0, wall.r, x1, wall.r)
                    self._axis_line(wall.center, k, x0, x1)
            for f in body.faces:
                if f.get("surface_type") != "cone":
                    continue
                here = Round(axis, 0, f["centroid"][k], tuple(f["centroid"]))
                rings = sorted((c for c in body.circles(axis) if c.coaxial(here)), key=lambda c: c.at)
                before, after = [c for c in rings if c.at < here.at - 1e-9], [c for c in rings if c.at > here.at + 1e-9]
                if before and after:
                    a = max((c for c in before if before[-1].at - c.at < TOL), key=lambda c: c.r)
                    b = max((c for c in after if c.at - after[0].at < TOL), key=lambda c: c.r)
                    outline("solid", a.center, a.at, a.r, b.at, b.r)
        facing = next(n for n in AXIS if n not in across)
        for wall in body.walls(facing):
            if style(wall):
                for axis in across:
                    k = AXIS[axis]
                    self._axis_line(wall.center, k, wall.center[k] - wall.r, wall.center[k] + wall.r)

    def _axis_line(self, center, k, x0, x1):
        over = .08 * (x1 - x0)
        a, b = list(center), list(center)
        a[k], b[k] = x0 - over, x1 + over
        self.stroke("axis", a, b)

    def span(self, letter, item, p, q, side, printed, note, row=0, **more):
        """A dimension line from p to q, measured across the page for side above or below and up the page for left or right."""
        k = 0 if side in ("above", "below") else 1
        value = abs(self.flat(q)[k] - self.flat(p)[k])
        self.dims.append(Dim(letter, item, value, printed, note, p=p, q=q, side=side, row=row, **more))

    def leader(self, letter, item, tip, to, value, printed, note, **more):
        self.dims.append(Dim(letter, item, value, printed, note, tip=tip, to=to, **more))

    def value(self, letter, item, value, printed, note, **more):
        """A row of the table without a line of its own, such as the second of two equal holes."""
        self.dims.append(Dim(letter, item, value, printed, note, **more))

    def svg(self, width=560):
        """(SVG text, width, height) of the view with its dimension lines, in px."""
        step, edge = 26, 14
        count = {s: max((d.row + 1 for d in self.dims if d.side == s), default=0) for s in ("left", "right", "above", "below")}
        margin = {s: edge + step * n + (10 if n else 0) for s, n in count.items()}
        points = [q for _, line in self.strokes for q in line]
        u0, u1 = min(p[0] for p in points), max(p[0] for p in points)
        v0, v1 = min(p[1] for p in points), max(p[1] for p in points)
        leaders = [d for d in self.dims if d.tip]
        for d in leaders:                                         # room for the text of a leader outside the part
            margin["above" if d.to[1] < 0 else "below"] = max(margin["above" if d.to[1] < 0 else "below"], abs(d.to[1]) + 22)
        scale = lambda: min((width - margin["left"] - margin["right"]) / (u1 - u0), 420 / (v1 - v0))
        room = lambda d: 6.6 * len(d.label)
        s = scale()
        beside = [d for d in self.dims if d.side in ("left", "right") and d.value * s < room(d) + 18]     # too short for turned text
        for side in {d.side for d in beside}:
            margin[side] += max(room(d) for d in beside if d.side == side)
        s = scale()
        x0 = margin["left"] + (width - margin["left"] - margin["right"] - s * (u1 - u0)) / 2
        height = margin["above"] + s * (v1 - v0) + margin["below"]
        X = lambda u: x0 + (u - u0) * s
        Y = lambda v: margin["above"] + (v1 - v) * s
        pen = {"solid": 'stroke="#111" stroke-width="1.5"', "hidden": 'stroke="#111" stroke-width="1" stroke-dasharray="6 3"',
               "axis": 'stroke="#888" stroke-width="0.7" stroke-dasharray="12 3 2 3"', "thread": 'stroke="#666" stroke-width="1" stroke-dasharray="3 2"'}
        out = [f'<path d="M{"L".join(f"{X(u):.2f},{Y(v):.2f}" for u, v in line)}" fill="none" {pen[style]}/>' for style, line in self.strokes]
        blue = 'stroke="#1f5fa8" stroke-width="0.9" fill="none"'

        def arrow(x, y, dx, dy):
            """An arrowhead with its point at (x, y), pointing along (dx, dy)."""
            size = math.hypot(dx, dy)
            dx, dy = dx / size, dy / size
            out.append(f'<path d="M{x:.2f},{y:.2f}L{x - 8 * dx - 2.4 * dy:.2f},{y - 8 * dy + 2.4 * dx:.2f}'
                       f'L{x - 8 * dx + 2.4 * dy:.2f},{y - 8 * dy - 2.4 * dx:.2f}Z" fill="#1f5fa8"/>')

        def text(x, y, words, turn=False, anchor="middle"):
            if not turn:                                          # keep the text on the picture
                wide = 6.6 * len(words)
                first = min(max(x - {"start": 0, "middle": wide / 2, "end": wide}[anchor], 2), width - wide - 2)
                x, anchor = first, "start"
            out.append(f'<text x="{x:.2f}" y="{y:.2f}" font-family="sans-serif" font-size="12" fill="#1f5fa8" text-anchor="{anchor}" '
                       f'stroke="#fff" stroke-width="3" paint-order="stroke"' + (f' transform="rotate(-90 {x:.2f} {y:.2f})"' if turn else "")
                       + f'>{escape(words)}</text>')
        for d in self.dims:
            if d.tip:
                u, v = self.flat(d.tip)
                x, y = X(u), Y(v)
                tx, ty = x + d.to[0], y + d.to[1]
                out.append(f'<path d="M{x:.2f},{y:.2f}L{tx:.2f},{ty:.2f}" {blue}/>')
                arrow(x, y, x - tx, y - ty)
                text(tx, ty - 3 if d.to[1] < 0 else ty + 12, d.label, anchor="start" if d.to[0] >= 0 else "end")
            elif d.side:
                away = 18 + step * d.row
                flat = d.side in ("above", "below")
                (a, b), (c, e) = self.flat(d.p), self.flat(d.q)
                ends = sorted([(X(a), Y(b)), (X(c), Y(e))], key=lambda p: p[0 if flat else 1])
                sign = -1 if d.side in ("above", "left") else 1
                level = {"below": Y(v0), "above": Y(v1), "left": X(u0), "right": X(u1)}[d.side] + sign * away
                for x, y in ends:
                    to = (x, level + sign * 4) if flat else (level + sign * 4, y)
                    out.append(f'<path d="M{x:.2f},{y:.2f}L{to[0]:.2f},{to[1]:.2f}" {blue}/>')
                lo, hi = (ends[0][0], ends[1][0]) if flat else (ends[0][1], ends[1][1])
                at = lambda t: (t, level) if flat else (level, t)
                inside = hi - lo > 22
                reach = (lo, hi) if inside else (lo - 16, hi + 16)
                (xa, ya), (xb, yb) = at(reach[0]), at(reach[1])
                out.append(f'<path d="M{xa:.2f},{ya:.2f}L{xb:.2f},{yb:.2f}" {blue}/>')
                for t, way in ((lo, -1), (hi, 1)):
                    way = way if inside else -way
                    arrow(*at(t), *((way, 0) if flat else (0, way)))
                if hi - lo > room(d) + 18 and d not in beside:
                    x, y = at((lo + hi) / 2)
                    text(x, y - 3, d.label) if flat else text(x - 3, y, d.label, turn=True)
                elif flat:                                        # no room between the arrows: before the first one, else after the last
                    before = lo - 20 - room(d) > 2
                    text(lo - 20 if before else hi + 20, level + 4, d.label, anchor="end" if before else "start")
                else:
                    text(level + sign * 6, (lo + hi) / 2 + 4, d.label, anchor="end" if sign < 0 else "start")
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height:.0f}" width="{width}" height="{height:.0f}" '
                f'style="display:block;background:#fff">{"".join(out)}</svg>'), width, int(round(height))


def rows(views):
    """The rows of the proof table, one per dimension line and one per value without a line."""
    return [dict(item=f"{d.letter}: {d.item}", tier=d.tier, printed=d.printed, drawing=d.drawing, ours=d.value, tol=d.tol, note=d.note)
            for view in views for d in view.dims]
