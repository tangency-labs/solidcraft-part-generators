"""The sections of MISUMI's "other shapes" (2019 US p.2689): angled, L-shaped and arched profiles, built from a table of boundary elements.

Every section is a set of closed loops (the outline, the cavities) in the sketch's frame. A loop is a counter-clockwise chain of boundary
elements (data/shape.csv), the region on the left of the direction of travel:
  L  a straight line: its normal n (degrees, pointing out of the region, into the material for a cavity) and its distance d from the origin
  F  a line parallel to a slot's 45 degree flank, `web` away from it into the material (the web between a slot flank and a cavity flank)
  C  a circle arc: center (cx, cy), radius, and whether the region lies inside it (+1) or outside it (-1)
Consecutive elements meet at their intersection, rounded by the element's `r` when it is not zero. A line of the outline may carry slots
(the series' shared slot, profiles.SlotDim): `slots` gives each slot's id and its position along the line. Nothing here is a dimension: the
numbers are in the table, each with its source and how it was read.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from runtime.table import read_csv, num

TAU = 2 * math.pi

def _u(deg):
    a = math.radians(deg)
    return (math.cos(a), math.sin(a))

def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1]

def _cross(a, b):
    return a[0] * b[1] - a[1] * b[0]

@dataclass(frozen=True)
class Elem:
    kind: str                 # L, F, C
    a: float                  # L: normal angle; F: slot id (as a number is not possible: see `ref`); C: centre x
    b: float                  # L: distance; F: web; C: centre y
    c: float                  # C: radius
    sgn: int                  # C: +1 region inside the circle, -1 outside; F: +1 / -1 the flank on the +tangent / -tangent side of the slot
    r: float                  # round at the junction with the next element (0 = sharp)
    slots: tuple              # ((slot id, position along the line), ...)
    hint: tuple | None        # an approximate x, y of the junction with the next element (needed when a circle is involved)
    ref: str                  # F: the slot id
    note: str = ""

def read_shape(path, profile, web=0.0, corner_r=0.0):
    """{loop name: [Elem, ...]} of one profile, in table order. In the `r` column the word corner_r stands for the series' outer corner round
    (series-common.csv, RULING E), so a section's rounds are not typed again here."""
    out = {}
    for r in read_csv(path):
        if r["profile"] != profile:
            continue
        sl = tuple((s.split("@")[0], num(s.split("@")[1])) for s in r["slots"].split(";")) if r["slots"] else ()
        h = tuple(num(v) for v in r["hint"].split(":")) if r["hint"] else None
        kind = r["kind"]
        if r["r"].strip() == "corner_r" and not corner_r:
            raise ValueError(f"shape.csv: {profile} rounds with the series corner_r, but no corner round was given")
        rr = corner_r if r["r"].strip() == "corner_r" else (num(r["r"]) or 0.0)
        if kind == "F":
            # b = "web": the web every profile shares (series-common.csv, RULING E), not typed again here
            e = Elem("F", 0.0, web if r["b"].strip() == "web" else num(r["b"]), 0.0, int(num(r["sgn"])), rr, sl, h, r["a"], r["note"])
        elif kind == "C":
            e = Elem("C", num(r["a"]), num(r["b"]), num(r["c"]), int(num(r["sgn"])), rr, sl, h, "", r["note"])
        else:
            e = Elem("L", num(r["a"]), num(r["b"]), 0.0, 0, rr, sl, h, "", r["note"])
        out.setdefault(r["loop"], []).append(e)
    return out

# ---- slots ---------------------------------------------------------------------------------------------------
def slot_polyline(slot, centre, n, t, tip_r_tag=True):
    """The slot's outline points (x, y, round) from its first lip tip to its last, on the face with outward normal n (a unit vector)
    and travel direction t, centered at `center`: u along t, depth v against n (profiles.slot_local)."""
    from .profiles import slot_local
    pts = []
    for u, v, tag in slot_local(slot):
        pts.append((centre[0] + u * t[0] - v * n[0], centre[1] + u * t[1] - v * n[1], slot.tip_r if tag == "mouth" else 0.0))
    return pts

def flank_line(slot, centre, n, t, side, web):
    """(normal angle in degrees, d) of the line parallel to the slot's flank on `side` (+1 the +t side), `web` away from it into the
    material; its normal points back toward the slot (out of the cavity that lies beyond the web)."""
    s = slot
    # flank points in (u, v): the floor edge (side * floor_half, depth) and the wall end (side * cavity / 2, d0)
    p1 = (side * s.floor_half, s.depth)
    nm = (side / math.sqrt(2), 1 / math.sqrt(2))          # (u, v) normal into the material, away from the slot
    q = (p1[0] + web * nm[0], p1[1] + web * nm[1])
    # to the sketch plane: x = centre + u t - v n
    px = centre[0] + q[0] * t[0] - q[1] * n[0]; py = centre[1] + q[0] * t[1] - q[1] * n[1]
    mx = side * t[0] - n[0]; my = side * t[1] - n[1]
    m = math.hypot(mx, my); mx, my = mx / m, my / m          # the material normal in the plane
    nv = (-mx, -my)
    return math.degrees(math.atan2(nv[1], nv[0])) % 360, nv[0] * px + nv[1] * py

# ---- the chain of one loop -----------------------------------------------------------------------------------
def _line(e, slots, frames):
    """(n unit, d) of a line-like element."""
    if e.kind == "L":
        return _u(e.a), e.b
    c, n, t, _ = frames[e.ref]
    ang, d = flank_line(slots, c, n, t, e.sgn, e.b)
    return _u(ang), d

def _inter(e1, e2, hint, S, frames):
    """Intersection of two elements' curves nearest the hint."""
    l1 = e1.kind != "C"; l2 = e2.kind != "C"
    if l1 and l2:
        (n1, d1), (n2, d2) = _line(e1, S, frames), _line(e2, S, frames)
        det = _cross(n1, n2)
        assert abs(det) > 1e-9, "parallel lines meet"
        return ((d1 * n2[1] - d2 * n1[1]) / det, (n1[0] * d2 - n2[0] * d1) / det)
    return _inter_curve(e1, e2, hint, S, frames)

def _circ_line(c0, R, n, d):
    """Points where the circle meets the line n . p = d."""
    h = d - _dot(n, c0)
    disc = R * R - h * h
    if disc < 0:
        assert disc > -1e-9, f"circle misses line by {math.sqrt(-disc):.4g}"
        disc = 0.0
    s = math.sqrt(disc); foot = (c0[0] + h * n[0], c0[1] + h * n[1]); tt = (-n[1], n[0])
    return [(foot[0] + s * tt[0], foot[1] + s * tt[1]), (foot[0] - s * tt[0], foot[1] - s * tt[1])]

def _circ_circ(c1, r1, c2, r2):
    dx, dy = c2[0] - c1[0], c2[1] - c1[1]; dd = math.hypot(dx, dy)
    a = (r1 * r1 - r2 * r2 + dd * dd) / (2 * dd); h2 = r1 * r1 - a * a
    h = math.sqrt(max(h2, 0.0)); ux, uy = dx / dd, dy / dd
    mx, my = c1[0] + a * ux, c1[1] + a * uy
    return [(mx - h * uy, my + h * ux), (mx + h * uy, my - h * ux)]

def _inter_curve(e1, e2, hint, S, frames, R1=None, R2=None):
    """Intersection with a circle involved (radii overridable for the offset curves used by the rounds)."""
    def kind(e, R):
        return ("C", (e.a, e.b), R if R is not None else e.c) if e.kind == "C" else ("L",) + _line(e, S, frames)
    k1, k2 = kind(e1, R1), kind(e2, R2)
    if k1[0] == "L" and k2[0] == "C":
        cand = _circ_line(k2[1], k2[2], k1[1], k1[2])
    elif k1[0] == "C" and k2[0] == "L":
        cand = _circ_line(k1[1], k1[2], k2[1], k2[2])
    else:
        cand = _circ_circ(k1[1], k1[2], k2[1], k2[2])
    if hint is None:
        assert abs(cand[0][0] - cand[1][0]) + abs(cand[0][1] - cand[1][1]) < 1e-7, "two intersections: a hint is needed"
        return cand[0]
    return min(cand, key=lambda q: math.dist(q, hint))

def _tangent(e, q, S, frames):
    """Unit direction of travel along the element at its point q (region on the left)."""
    if e.kind != "C":
        n, _ = _line(e, S, frames)
        return (-n[1], n[0])
    rx, ry = q[0] - e.a, q[1] - e.b; m = math.hypot(rx, ry)
    return ((-ry / m, rx / m) if e.sgn > 0 else (ry / m, -rx / m))

def _round(e1, e2, q, r, S, frames):
    """The round of radius r at the junction q of e1 and e2: (center, T1 on e1, T2 on e2, left turn?)."""
    t1, t2 = _tangent(e1, q, S, frames), _tangent(e2, q, S, frames)
    left = _cross(t1, t2) > 0
    # offset curves: the round's centre lies r inside the region at a left turn, r outside at a right turn
    sg = -1.0 if left else 1.0                  # line: n . c = d + sg * r  (n points out of the region)
    def off(e):
        if e.kind != "C":
            n, d = _line(e, S, frames)
            return ("L", n, d + sg * r)
        # circle with the region inside (+1): centre at R - r (left) / R + r (right); outside (-1): R + r (left) / R - r (right)
        return ("C", (e.a, e.b), e.c + (-r if (e.sgn > 0) == left else r))
    o1, o2 = off(e1), off(e2)
    if o1[0] == "L" and o2[0] == "L":
        det = _cross(o1[1], o2[1])
        c = ((o1[2] * o2[1][1] - o2[2] * o1[1][1]) / det, (o1[1][0] * o2[2] - o2[1][0] * o1[2]) / det)
    else:
        if o1[0] == "L":
            cand = _circ_line(o2[1], o2[2], o1[1], o1[2])
        elif o2[0] == "L":
            cand = _circ_line(o1[1], o1[2], o2[1], o2[2])
        else:
            cand = _circ_circ(o1[1], o1[2], o2[1], o2[2])
        c = min(cand, key=lambda p: math.dist(p, q))
    def foot(e, o):
        if e.kind != "C":
            n, _ = _line(e, S, frames)
            return (c[0] - sg * r * n[0], c[1] - sg * r * n[1])
        dx, dy = c[0] - e.a, c[1] - e.b; m = math.hypot(dx, dy)
        return (e.a + e.c * dx / m, e.b + e.c * dy / m)
    return c, foot(e1, o1), foot(e2, o2), left

def _arc_seg(c, r, p, q, ccw):
    a0 = math.atan2(p[1] - c[1], p[0] - c[0]); a1 = math.atan2(q[1] - c[1], q[0] - c[0])
    d = (a1 - a0) % TAU
    return ("A", c, r, a0, d if ccw else d - TAU)

def build_loop(elems, S, frames):
    """The loop's segments, counter-clockwise: [("L", p, q) | ("A", center, r, a0, sweep)], and the slot frames met on its lines."""
    from .profiles import _fillet_chain
    n = len(elems)
    # junction k joins elems[k] and elems[k + 1]: the sharp vertex, and the round when r > 0
    J = []
    for k in range(n):
        e1, e2 = elems[k], elems[(k + 1) % n]
        q = _inter(e1, e2, e1.hint, S, frames)
        if e1.r > 0:
            c, p1, p2, left = _round(e1, e2, q, e1.r, S, frames)
            J.append((q, p1, p2, c, left))
        else:
            J.append((q, q, q, None, True))
    segs = []
    for k, e in enumerate(elems):
        pin = J[k - 1][2]; pout = J[k][1]
        if e.kind == "C":
            if math.dist(pin, pout) > 1e-9:
                segs.append(_arc_seg((e.a, e.b), e.c, pin, pout, e.sgn > 0))
        else:
            if e.slots:
                n_, d_ = _line(e, S, frames); t_ = (-n_[1], n_[0])
                pts = [(pin[0], pin[1], 0.0)]
                for sid, pos in sorted(e.slots, key=lambda s: s[1]):
                    c = (d_ * n_[0] + pos * t_[0], d_ * n_[1] + pos * t_[1])
                    pts += slot_polyline(S, c, n_, t_)
                pts.append((pout[0], pout[1], 0.0))
                segs += _fillet_chain([(x, y) for x, y, _ in pts], [r for *_, r in pts])
            elif math.dist(pin, pout) > 1e-9:
                segs.append(("L", pin, pout))
        if e.r > 0:
            c, p1, p2, left = J[k][3], J[k][1], J[k][2], J[k][4]
            segs.append(_arc_seg(c, e.r, p1, p2, J[k][4]))
    return segs

def slot_frames(elems, S):
    """{slot id: (centre, outward normal, travel direction, element index)} of the slots on the lines of a loop."""
    out = {}
    for k, e in enumerate(elems):
        if e.kind == "L" and e.slots:
            n_, d_ = _u(e.a), e.b; t_ = (-n_[1], n_[0])
            for sid, pos in e.slots:
                out[sid] = ((d_ * n_[0] + pos * t_[0], d_ * n_[1] + pos * t_[1]), n_, t_, k)
    return out

# ---- the section -------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Free:
    loops: dict                 # name -> segments (CCW)
    frames: dict                # slot id -> (centre, n, t, element index) on the outline
    bbox: tuple                 # (xmin, ymin, xmax, ymax) of the outline

def _sample(seg, n=12):
    if seg[0] == "L":
        return [seg[1], seg[2]]
    c, r, a0, sw = seg[1], seg[2], seg[3], seg[4]
    return [(c[0] + r * math.cos(a0 + sw * i / n), c[1] + r * math.sin(a0 + sw * i / n)) for i in range(n + 1)]

def bbox_of(segs):
    """Exact extremes of the segments (an arc also through its axis-aligned extreme points)."""
    xs, ys = [], []
    for s in segs:
        pts = [s[1], s[2]] if s[0] == "L" else [_arc_pt(s, 0.0), _arc_pt(s, 1.0)]
        xs += [p[0] for p in pts]; ys += [p[1] for p in pts]
        if s[0] == "A":
            c, r, a0, sw = s[1], s[2], s[3], s[4]
            for k in range(4):
                th = k * math.pi / 2
                inside = ((th - a0) % TAU <= sw) if sw > 0 else ((a0 - th) % TAU <= -sw)
                if inside:
                    xs.append(c[0] + r * math.cos(th)); ys.append(c[1] + r * math.sin(th))
    return min(xs), min(ys), max(xs), max(ys)

def _arc_pt(s, u):
    c, r, a0, sw = s[1], s[2], s[3], s[4]
    return (c[0] + r * math.cos(a0 + u * sw), c[1] + r * math.sin(a0 + u * sw))

def build(path, profile, slot, web=0.0, corner_r=0.0):
    shape = read_shape(path, profile, web, corner_r)
    outer = shape["outer"]
    frames = slot_frames(outer, slot)
    loops = {name: build_loop(el, slot, frames) for name, el in shape.items()}
    return Free(loops, frames, bbox_of(loops["outer"]))

# ---- section properties (Green's theorem along the boundary) ---------------------------------------------------
_GL = None
def _gauss(n=16):
    from .profiles import _gauss as g
    return g(n)

def props(segs):
    """(A, Sx, Sy, Ixx0, Iyy0, Ixy0): area, first moments and second moments (integral of y^2, x^2, xy dA) of the region a CCW loop
    encloses, about the origin."""
    A = Sx = Sy = Ixx = Iyy = Ixy = 0.0
    for s in segs:
        for t, w in _gauss():
            if s[0] == "L":
                (x0, y0), (x1, y1) = s[1], s[2]
                x, y, dx, dy = x0 + t * (x1 - x0), y0 + t * (y1 - y0), x1 - x0, y1 - y0
            else:
                (cx, cy), r, a0, sw = s[1], s[2], s[3], s[4]
                th = a0 + t * sw
                x, y, dx, dy = cx + r * math.cos(th), cy + r * math.sin(th), -r * math.sin(th) * sw, r * math.cos(th) * sw
            A += w * (x * dy - y * dx) / 2
            Sx += w * x * x * dy / 2
            Sy += -w * y * y * dx / 2
            Ixx += -w * y ** 3 * dx / 3
            Iyy += w * x ** 3 * dy / 3
            Ixy += w * x * x * y * dy / 2
    return A, Sx, Sy, Ixx, Iyy, Ixy

def circle_props(cx, cy, r):
    A = math.pi * r * r
    return A, A * cx, A * cy, A * (cy * cy + r * r / 4), A * (cx * cx + r * r / 4), A * (cx * cy)

def section(free: Free, bores=()):
    """(area, (xc, yc), Ix, Iy, Ixy) about the centroid: outline minus the cavities minus the separate bores (x, y, d)."""
    tot = [0.0] * 6
    for name, segs in free.loops.items():
        sg = 1.0 if name == "outer" else -1.0
        for i, v in enumerate(props(segs)):
            tot[i] += sg * v
    for bx, by, d in bores:
        for i, v in enumerate(circle_props(bx, by, d / 2)):
            tot[i] -= v
    A, Sx, Sy, Ixx, Iyy, Ixy = tot
    xc, yc = Sx / A, Sy / A
    return A, (xc, yc), Ixx - A * yc * yc, Iyy - A * xc * xc, Ixy - A * xc * yc


def inner8(fr, profile, path):
    """Construct symmetric tangent chambers independently of the design tables.

    Corner hollows share the printed 6 square, 2 mm skin and drawn R1.
    The separate bore circles use the printed diameter; the middle 80160
    bores belong to the measured central chamber.
    """
    values = {r["name"]: float(r["value"]) for r in read_csv(path.parent / "series-common.csv")
              if not r["fills"]}
    def value(text):
        sign = -1 if text.startswith("-") else 1
        name = text.lstrip("-")
        if name in ("narrow_skin8", "wide_skin8", "central_skin8"):
            return sign * (profile.w / 2 - values[name])
        if name == "central_end8":
            return sign * (profile.h / 2 - values["central_skin8"])
        return sign * values[name]
    groups = {}
    for row in read_csv(path.parent / "chamber-design8.csv"):
        if row["profile"] != profile.key:
            continue
        circle = row["kind"] == "C"
        e = Elem(row["kind"], value(row["a"]) if circle else float(row["a"]),
                 value(row["b"]), value(row["c"]) if circle else 0., int(row["sgn"]),
                 value(row["r"]) if row["r"] else 0., (),
                 tuple(map(float, row["hint"].split(":"))), "")
        if circle:
            from dataclasses import replace
            bx, by, diameter = min(profile.loop_bores, key=lambda b: math.dist((e.a,e.b),b[:2]))
            if math.dist((e.a,e.b),(bx,by)) < .2:
                e = replace(e, a=bx, b=by)
        groups.setdefault(row["loop"], []).append(e)
    for name, elements in groups.items():
        fr.loops[name] = build_loop(elements, profile.slot, {})
    # Repeated chambers use translated or rotated copies of one construction.
    from . import profiles as pr
    if profile.key == "840160":
        base = pr.free_of(pr.P["84080"]).loops["c0"]
        for i, y in enumerate((40., 0., -40.)):
            fr.loops[f"c{i}"] = [pr._shift_seg(seg, 0., y) for seg in base]
    if profile.key == "880160":
        fr.loops["c2"] = [pr._rot_seg(seg, 2) for seg in fr.loops["c1"]]
    if profile.key == "8808040":
        def reflect(seg):
            point = lambda p: (-p[1], -p[0])
            if seg[0] == "L":
                return ("L", point(seg[1]), point(seg[2]))
            return ("A", point(seg[1]), seg[2], -math.pi/2-seg[3], -seg[4])
        fr.loops["c1"] = pr._rev([reflect(seg) for seg in fr.loops["c0"]])
    if profile.key in ("84040", "84080", "840160", "8808040"):
        # Each bore and four relief lobes are joined by equal tangent rounds.
        for i, (x, y, diameter) in enumerate(profile.loop_bores):
            offset = values["lobe_offset8"]
            radius, relief, lobe = diameter / 2, values["relief8"], values["lobe8"]
            lobes = []
            for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
                c = (x + sx * offset, y + sy * offset)
                centres = _circ_circ((x, y), radius + relief, c, lobe + relief)
                centres.sort(key=lambda q: _cross((sx, sy), (q[0]-x, q[1]-y)))
                feet = []
                for q in centres:
                    b = (x + radius * (q[0]-x)/(radius+relief), y + radius * (q[1]-y)/(radius+relief))
                    t = (c[0] + lobe * (q[0]-c[0])/(lobe+relief), c[1] + lobe * (q[1]-c[1])/(lobe+relief))
                    feet.append((q, b, t))
                lobes.append((c, feet))
            segments = []
            for j, (c, feet) in enumerate(lobes):
                low, high = feet
                previous = lobes[j-1][1][1]
                segments += [_arc_seg((x, y), radius, previous[1], low[1], True),
                             _arc_seg(low[0], relief, low[1], low[2], False),
                             _arc_seg(c, lobe, low[2], high[2], True),
                             _arc_seg(high[0], relief, high[2], high[1], False)]
            fr.loops[f"lobed{i}"] = segments
    # Hollows at the four outer corners, five on the L section.
    w, h = profile.w / 2, profile.h / 2
    half = profile.hollow_side8 / 2
    inset = profile.hollow_skin8 + half
    centres = [(sx * (w - inset), sy * (h - inset)) for sx in (-1, 1) for sy in (-1, 1)]
    if profile.key == "8808040":
        centres.remove((-w + inset, h - inset))
        centres += [(-w + inset, -inset), (inset, h - inset)]
    for i, (x, y) in enumerate(centres):
        el = [Elem("L", a, d, 0, 0, profile.hollow_r8, (), None, "")
              for a, d in ((270, half-y), (0, half+x), (90, half+y), (180, half-x))]
        fr.loops[f"corner{i}"] = build_loop(el, profile.slot, {})
    for i, (x, y, diameter) in enumerate(profile.loop_bores):
        if profile.key != "880160" or abs(y) == 20:
            continue
        fr.loops[f"bore{i}"] = [("A", (x, y), diameter / 2, 0., TAU)]
