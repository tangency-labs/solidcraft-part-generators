"""Exact section properties of one planar face of a built part, from SolidCraft's model.edges.

Each edge is a line or a circular arc; an arc is fixed exactly by the start, middle and end points SolidCraft reports, and its
length is checked against SolidCraft's own arc length. The face's loops are integrated with Green's theorem (48-point Gauss on each
edge: exact for lines and circular arcs to rounding), giving area, centroid, second moments about the centroid and section moduli.
Plane: a coordinate axis and a value (default x = 0, the start face of a part extruded along +x); the section's own (u, v) axes are
the two other world axes in order (x -> (y, z), y -> (z, x), z -> (x, y)).
"""
from __future__ import annotations
import math

def _gauss_legendre(n):
    """Nodes and weights of n-point Gauss-Legendre quadrature on [-1, 1] (Newton on the Legendre polynomial)."""
    xs, ws = [], []
    for i in range(1, n + 1):
        x = math.cos(math.pi * (i - 0.25) / (n + 0.5))
        for _ in range(100):
            p0, p1 = 1.0, x
            for k in range(2, n + 1):
                p0, p1 = p1, ((2 * k - 1) * x * p1 - (k - 1) * p0) / k
            dp = n * (x * p1 - p0) / (x * x - 1)
            dx = p1 / dp; x -= dx
            if abs(dx) < 1e-16: break
        xs.append(x); ws.append(2 / ((1 - x * x) * dp * dp))
    return xs, ws

GX, GW = _gauss_legendre(48)
AXES = {"x": (0, 1, 2), "y": (1, 2, 0), "z": (2, 0, 1)}

def _circle(a, m, b):
    (ax, ay), (bx, by), (cx, cy) = a, m, b
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    ux = ((ax*ax + ay*ay) * (by - cy) + (bx*bx + by*by) * (cy - ay) + (cx*cx + cy*cy) * (ay - by)) / d
    uy = ((ax*ax + ay*ay) * (cx - bx) + (bx*bx + by*by) * (ax - cx) + (cx*cx + cy*cy) * (bx - ax)) / d
    return (ux, uy), math.hypot(ax - ux, ay - uy)

class Edge:
    """A line (a -> b) or a circular arc (a -> through m -> b; a full circle when a == b)."""
    def __init__(self, a, b, m=None):
        self.a, self.b, self.m = a, b, m
        self.arc = m is not None
        self.full = self.arc and math.dist(a, b) < 1e-9
        if self.full:
            self.c = ((a[0] + m[0]) / 2, (a[1] + m[1]) / 2); self.r = math.dist(a, m) / 2
            self.t0 = math.atan2(a[1] - self.c[1], a[0] - self.c[0]); self.sw = 2 * math.pi
        elif self.arc:
            self.c, self.r = _circle(a, m, b)
            t0 = math.atan2(a[1] - self.c[1], a[0] - self.c[0]); tm = math.atan2(m[1] - self.c[1], m[0] - self.c[0])
            t1 = math.atan2(b[1] - self.c[1], b[0] - self.c[0])
            ccw = (t1 - t0) % (2 * math.pi)
            self.t0, self.sw = t0, (ccw if (tm - t0) % (2 * math.pi) < ccw else ccw - 2 * math.pi)
    def point(self, u):
        if not self.arc: return (self.a[0] + (self.b[0] - self.a[0]) * u, self.a[1] + (self.b[1] - self.a[1]) * u)
        t = self.t0 + self.sw * u; return (self.c[0] + self.r * math.cos(t), self.c[1] + self.r * math.sin(t))
    def deriv(self, u):
        if not self.arc: return (self.b[0] - self.a[0], self.b[1] - self.a[1])
        t = self.t0 + self.sw * u; return (-self.r * self.sw * math.sin(t), self.r * self.sw * math.cos(t))
    def extremes(self):
        """The points that bound this edge: its ends and, for an arc, each axis extreme (0, 90, 180, 270 degrees) it sweeps."""
        if not self.arc: return [self.a, self.b]
        pts = [self.point(0.0), self.point(1.0)]
        lo, hi = sorted((self.t0, self.t0 + self.sw))
        k = math.ceil(lo / (math.pi / 2) - 1e-12)
        while k * math.pi / 2 <= hi + 1e-12:
            t = k * math.pi / 2; pts.append((self.c[0] + self.r * math.cos(t), self.c[1] + self.r * math.sin(t))); k += 1
        return pts
    def reversed(self):
        if self.full:
            e = Edge(self.a, self.b, self.m); e.sw = -self.sw; return e
        return Edge(self.b, self.a, self.m) if self.arc else Edge(self.b, self.a)
    def length(self):
        return abs(self.sw) * self.r if self.arc else math.dist(self.a, self.b)
    def integrals(self):
        """(A, Su = integral u dA, Sv, Iuu = integral u^2 dA, Ivv) contributions, Green's theorem along the edge."""
        A = Su = Sv = Iuu = Ivv = 0.0
        for g, w in zip(GX, GW):
            u = (g + 1) / 2; x, y = self.point(u); dx, dy = self.deriv(u); w /= 2
            A += w * 0.5 * (x * dy - y * dx)
            Su += w * (x * x / 2 * dy); Sv += w * (-(y * y) / 2 * dx)
            Iuu += w * (x ** 3 / 3 * dy); Ivv += w * (-(y ** 3) / 3 * dx)
        return [A, Su, Sv, Iuu, Ivv]

def _sum(rows):
    out = [0.0] * 5
    for r in rows:
        out = [a + b for a, b in zip(out, r)]
    return out

def face_edges(edges_reply, plane="x", at=0.0, tol=1e-6):
    """The edges of model.edges that lie in the plane (start, middle and end point all on it), as 2D Edges."""
    k, i, j = AXES[plane]
    out = []
    for e in edges_reply["edges"]:
        st, en, mid = e["start"], e["end"], e["mid"]
        if max(abs(p[k] - at) for p in (st, en, mid)) > tol: continue
        a, b, m = (st[i], st[j]), (en[i], en[j]), (mid[i], mid[j])
        full = math.dist(a, b) < 1e-9
        straight = not full and abs(math.dist(a, b) - e["length"]) < 1e-9 * max(1.0, e["length"])
        name = e.get('name') or e['index']
        try:
            ed = Edge(a, b) if straight else Edge(a, b, m)
        except ZeroDivisionError:                      # collinear start, middle and end: no circle, so not an arc either
            raise ValueError(f"edge {name}: not a line or a circular arc (length {e['length']} vs straight {math.dist(a, b)})") from None
        if abs(ed.length() - e["length"]) > 1e-7 * max(1.0, e["length"]):
            raise ValueError(f"edge {name}: not a line or a circular arc (length {e['length']} vs {ed.length()})")
        out.append(ed)
    if not out: raise ValueError(f"no edges in the plane {plane} = {at}")
    return out

def loops(edges, tol=1e-7):
    pool = list(edges); out = []
    while pool:
        cur = [pool.pop(0)]
        while not cur[0].full and math.dist(cur[-1].b, cur[0].a) > tol:
            for n, e in enumerate(pool):
                if math.dist(e.a, cur[-1].b) < tol: cur.append(pool.pop(n)); break
                if math.dist(e.b, cur[-1].b) < tol: cur.append(pool.pop(n).reversed()); break
            else:
                raise ValueError("the face's edges do not close into loops")
        out.append(cur)
    return out

def properties(edges_reply, plane="x", at=0.0) -> dict:
    """Area, centroid, Iu / Iv about the centroid (Iu = integral (v - vc)^2 dA: bending about the u axis), product Iuv omitted,
    section moduli Zu = Iu / (largest distance to an outer fibre in v), Zv likewise, bounding box, arc radii with counts, and the
    loops (outer first, counter-clockwise; holes after) for drawing."""
    L = loops(face_edges(edges_reply, plane, at))
    vals = []
    for lp in L:
        v = _sum(e.integrals() for e in lp)
        if v[0] < 0:
            lp[:] = [e.reversed() for e in reversed(lp)]; v = _sum(e.integrals() for e in lp)
        vals.append((v, lp))
    vals.sort(key=lambda t: -t[0][0])
    A, Su, Sv, Iuu, Ivv = [o - sum(v[k] for v, _ in vals[1:]) for k, o in enumerate(vals[0][0])]
    uc, vc = Su / A, Sv / A
    Iu = Ivv - A * vc * vc; Iv = Iuu - A * uc * uc
    # Each edge's exact extremes: sampling a long arc at a few points falls short of its true extent.
    pts = [p for _, lp in vals for e in lp for p in e.extremes()]
    umin = min(p[0] for p in pts); umax = max(p[0] for p in pts); vmin = min(p[1] for p in pts); vmax = max(p[1] for p in pts)
    radii = {}
    for _, lp in vals:
        for e in lp:
            if e.arc: radii[round(e.r, 6)] = radii.get(round(e.r, 6), 0) + 1
    return {"plane": f"{plane} = {at:g}", "area": A, "centroid": [uc, vc], "Iu": Iu, "Iv": Iv,
            "Zu": Iu / max(vmax - vc, vc - vmin), "Zv": Iv / max(umax - uc, uc - umin), "bbox": [umin, umax, vmin, vmax],
            "radii": {f"{r:g}": n for r, n in sorted(radii.items())}, "lines": sum(not e.arc for _, lp in vals for e in lp),
            "arcs": sum(e.arc for _, lp in vals for e in lp), "loops": [lp for _, lp in vals]}

def polyline(loop, step=0.002, lines_too=False):
    """Points along a loop, at most `step` mm apart on arcs (and on lines with lines_too; else a line gives its end points)."""
    out = [loop[0].a]
    for e in loop:
        n = max(1, int(math.ceil(e.length() / step))) if (e.arc or lines_too) else 1
        out += [e.point(k / n) for k in range(1, n + 1)]
    return out
