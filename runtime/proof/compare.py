"""Distance between the drawing's outline and the built section, both ways, with the worst places named (no packages: a segment
bounding-box tree keeps it fast)."""
from __future__ import annotations
import math
from . import drawing as dr, section as sec

class _Segs:
    """Balanced segment bounding-box tree for exact nearest-distance queries."""
    def __init__(self, polys, cell=0.5):
        # Keep the former grid's cell argument for callers; tree queries need no scale.
        segments = [(a, b) for poly in polys for a, b in zip(poly[:-1], poly[1:])]

        def build(items):
            if not items:
                return None
            box = (min(min(a[0], b[0]) for a, b in items),
                   min(min(a[1], b[1]) for a, b in items),
                   max(max(a[0], b[0]) for a, b in items),
                   max(max(a[1], b[1]) for a, b in items))
            if len(items) <= 4:
                return box, items, None, None
            axis = 0 if box[2] - box[0] >= box[3] - box[1] else 1
            items.sort(key=lambda ab: ab[0][axis] + ab[1][axis])
            mid = len(items) // 2
            return box, None, build(items[:mid]), build(items[mid:])

        self.root = build(segments)

    def dist(self, q):
        def bound(node):
            x0, y0, x1, y1 = node[0]
            return math.hypot(max(x0 - q[0], 0.0, q[0] - x1),
                              max(y0 - q[1], 0.0, q[1] - y1))

        found = math.inf
        stack = [] if self.root is None else [(0.0, self.root)]
        while stack:
            lower, node = stack.pop()
            # Leave room for roundoff in the box bound and projected endpoint.
            if lower > found + 1e-12 * max(1.0, found):
                continue
            _, items, left, right = node
            if items is not None:
                for a, b in items:
                    abx, aby = b[0] - a[0], b[1] - a[1]
                    L2 = abx * abx + aby * aby
                    t = 0.0 if L2 < 1e-18 else max(0.0, min(1.0, ((q[0] - a[0]) * abx + (q[1] - a[1]) * aby) / L2))
                    found = min(found, math.hypot(a[0] + abx * t - q[0], a[1] + aby * t - q[1]))
            else:
                dl, dright = bound(left), bound(right)
                if dl < dright:
                    stack.extend(((dright, right), (dl, left)))
                else:
                    stack.extend(((dl, left), (dright, right)))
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
