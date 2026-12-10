"""Distance between the drawing's outline and the built section, both ways, with the worst places named (no packages: a grid of
segments keeps it fast)."""
from __future__ import annotations
import math
from . import drawing as dr, section as sec

class _Segs:
    """Segments in a uniform grid, for nearest-distance queries."""
    def __init__(self, polys, cell=0.5):
        self.c = cell; self.g = {}
        for poly in polys:
            for a, b in zip(poly[:-1], poly[1:]):
                i0, i1 = sorted((int(math.floor(a[0] / cell)), int(math.floor(b[0] / cell))))
                j0, j1 = sorted((int(math.floor(a[1] / cell)), int(math.floor(b[1] / cell))))
                for i in range(i0, i1 + 1):
                    for j in range(j0, j1 + 1):
                        self.g.setdefault((i, j), []).append((a, b))
    def dist(self, q):
        i, j = int(math.floor(q[0] / self.c)), int(math.floor(q[1] / self.c))
        found = math.inf
        for ring in range(0, 400):
            best = math.inf
            for di in range(-ring, ring + 1):
                for dj in range(-ring, ring + 1):
                    if max(abs(di), abs(dj)) != ring: continue
                    for a, b in self.g.get((i + di, j + dj), ()):
                        abx, aby = b[0] - a[0], b[1] - a[1]; L2 = abx * abx + aby * aby
                        t = 0.0 if L2 < 1e-18 else max(0.0, min(1.0, ((q[0] - a[0]) * abx + (q[1] - a[1]) * aby) / L2))
                        best = min(best, math.hypot(a[0] + abx * t - q[0], a[1] + aby * t - q[1]))
            found = min(found, best)
            if found <= ring * self.c: return found
        return found

def outline_distance(drawing: dict, props: dict, exclude=()) -> dict:
    """exclude: (u, v, radius) circles in mm left out of the summary (a known, listed difference)."""
    cat = dr.sample(drawing["segments"])
    ours = [sec.polyline(lp, 0.01) for lp in props["loops"]]
    S = _Segs(ours); d1 = [S.dist(q) for q in cat]
    C = _Segs([dr.sample([s], 60) for s in drawing["segments"]])
    our_pts = [p for lp in props["loops"] for p in sec.polyline(lp, 0.02, lines_too=True)]
    d2 = [C.dist(q) for q in our_pts]
    keep = [all(math.hypot(q[0] - u, q[1] - v) > r for u, v, r in exclude) for q in cat]
    k = sorted(d for d, ok in zip(d1, keep) if ok) or sorted(d1)
    worst = []
    for d, q in sorted(zip(d1, cat), reverse=True):
        if len(worst) >= 5 or d < 0.02: break
        if all(math.hypot(q[0] - w["at"][0], q[1] - w["at"][1]) > 1.0 for w in worst):
            worst.append({"at": [q[0], q[1]], "mm": d})
    return {"samples": len(cat), "max": max(d1), "max_kept": k[-1], "p95_kept": k[int(0.95 * (len(k) - 1))],
            "mean_kept": sum(k) / len(k), "excluded": [list(e) for e in exclude], "reverse_max": max(d2),
            "worst": worst, "stroke_mm": drawing["stroke_mm"], "fill": bool(drawing.get("fill"))}

BAND_ALLOW_MM = 0.1      # a filled band is the drawing's ink: ours may sit this far past the band's half width

def outline_ok(cmpd: dict) -> bool:
    """A stroked outline is a centre line: every drawing point within half its line width of ours. A filled band (the drawing's ink,
    no stroke) has two edges: ours must lie within half the band width + BAND_ALLOW_MM of its nearest band edge all the way round."""
    if cmpd.get("fill"):
        return cmpd["reverse_max"] <= cmpd["stroke_mm"] / 2 + BAND_ALLOW_MM
    return cmpd["max_kept"] <= cmpd["stroke_mm"] / 2

def outline_rule(cmpd: dict) -> str:
    if cmpd.get("fill"):
        return (f"The drawing is a filled band {cmpd['stroke_mm']:.2f} mm wide (its ink, no stroked outline), so ours is held to its nearest band "
                f"edge: within half the band width + {BAND_ALLOW_MM:g} mm ({cmpd['stroke_mm'] / 2 + BAND_ALLOW_MM:.3f} mm).")
    return f"The drawing's line is {cmpd['stroke_mm']:.2f} mm wide; every point of it is held to half that from ours."
