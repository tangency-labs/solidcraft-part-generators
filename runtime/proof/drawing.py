"""The source drawing: fetch the vendor's public PDF into the local proof folder, read one drawing's outline from its vector paths
and put it in millimeters at the drawing's own scale.

A generator's src/proof.py says where the drawing is (`drawing(code)`): the source PDF URL, the page index, a clip rectangle in
page points (top-left origin, as `tools/proof strokes` prints them), the line width of the part outline (vendor drawings draw the
outline thicker than dimension lines) and the printed overall size the scale is taken from. The outline's bounding box center is
the origin, y up; `origin_mm` moves it where the part's own origin is.
"""
from __future__ import annotations
import collections, math, shutil, subprocess, urllib.request
from pathlib import Path
from .pdfvec import page_paths, in_clip

UA = "solidcraft-part-generators proof tool"

def fetch(url: str, folder: Path) -> Path:
    """Download `url` once into `folder` (never into the repository)."""
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / url.rstrip("/").rsplit("/", 1)[-1]
    if not dest.exists():
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
            shutil.copyfileobj(r, f)
    return dest

def strokes(pdf: Path, page: int, clip) -> list[dict]:
    """Stroke groups inside the clip: width, count of paths and segments, bounding box. The part outline is usually the group
    whose box is the part's size; dimension and center lines are thinner."""
    g = collections.defaultdict(list)
    for p in page_paths(str(pdf), page):
        if p["op"] in ("stroke", "fillstroke") and in_clip(p, clip):
            g[round(p["width"], 3)].append(p)
    out = []
    for w, ps in sorted(g.items()):
        pts = [q for p in ps for it in p["items"] for q in it[1:]]
        out.append({"width_pt": w, "paths": len(ps), "segments": sum(len(p["items"]) for p in ps),
                    "bbox_pt": [min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts)]})
    return out

def outline(pdf: Path, page: int, clip, stroke_pt: float, size_mm, origin_mm=(0.0, 0.0), tol=0.01, fill=False, paths=None) -> dict:
    """The outline segments in mm (lines and cubic Beziers) and the scale. size_mm = (width, height) printed on the drawing.
    fill=True: the section is drawn as a filled shape with no outline stroke; its edges are the fill paths that span the part (the
    small fills, such as arrowheads, are left out), and stroke_pt is then the line width the page draws its other outlines with,
    which sets the comparison band as for a stroked drawing. paths, when supplied by
    a generator, selects like-for-like source paths without changing their width."""
    paths = page_paths(str(pdf), page) if paths is None else paths
    if fill:
        fs = [p for p in paths if p["op"] in ("fill", "fillstroke") and in_clip(p, clip)]
        span = lambda p: max(q[0] for it in p["items"] for q in it[1:]) - min(q[0] for it in p["items"] for q in it[1:])
        big = max((span(p) for p in fs), default=0.0)
        ps = [p for p in fs if big and span(p) >= 0.9 * big]
        if not ps: raise ValueError("no filled section in the clip: run `tools/proof strokes` and check the clip")
    else:
        ps = [p for p in paths if p["op"] in ("stroke", "fillstroke") and in_clip(p, clip)
              and abs(p["width"] - stroke_pt) <= tol]
        if not ps: raise ValueError(f"no stroke of width {stroke_pt} pt in the clip: run `tools/proof strokes` to see the widths")
    pts = [q for p in ps for it in p["items"] for q in it[1:]]
    x0, x1 = min(q[0] for q in pts), max(q[0] for q in pts); y0, y1 = min(q[1] for q in pts), max(q[1] for q in pts)
    sx, sy = (x1 - x0) / size_mm[0], (y1 - y0) / size_mm[1]
    s = (sx + sy) / 2
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    tr = lambda q: ((q[0] - cx) / s + origin_mm[0], -(q[1] - cy) / s + origin_mm[1])
    segs = [[it[0], [tr(q) for q in it[1:]]] for p in ps for it in p["items"]]
    return {"fill": fill, "pt_per_mm": s, "scale_x_vs_y": sx / sy, "stroke_mm": stroke_pt / s, "centre_pt": [cx, cy], "origin_mm": list(origin_mm),
            "segments": segs, "all_paths_mm": [[p["op"], p["width"] / s, [[it[0], [tr(q) for q in it[1:]]] for it in p["items"]]]
                                               for p in paths if in_clip(p, clip)],
            "clip_mm": [tr((clip[0], clip[3])), tr((clip[2], clip[1]))]}

def mirrored(result):
    """An outline mirrored left to right about u = 0: for a view drawn from the other end than the section looks, so that
    what the page has on its left lies on that side of the part."""
    def point(q): return (-q[0], q[1])
    def segments(items): return [[kind, [point(q) for q in points]] for kind, points in items]
    result = dict(result)
    result["segments"] = segments(result["segments"])
    result["all_paths_mm"] = [[op, width, segments(items)] for op, width, items in result["all_paths_mm"]]
    if "raster_transform" in result:            # SVG matrix(a b c d e f): negate the x row
        a, b, c, d, e, f = result["raster_transform"]
        result["raster_transform"] = [-a, b, -c, d, -e, f]
    else:
        result["raster_clip_mm"], result["raster_transform"] = result["clip_mm"], [-1, 0, 0, 1, 0, 0]
    (u0, v0), (u1, v1) = result["clip_mm"]
    result["clip_mm"] = [(-u1, v0), (-u0, v1)]
    return result

def raster(pdf: Path, page: int, clip, out_png: Path, dpi=864) -> bool:
    """A picture of the clip as the page prints, lettering included (render.clip_png: pypdfium2). False when
    it is not installed: the page then redraws the drawing's vector paths (lines only, no lettering) and says so."""
    from .render import clip_png
    return clip_png(pdf, page, clip, out_png, dpi)

def bezier(p, u):
    a = 1 - u
    return (a**3 * p[0][0] + 3*a*a*u * p[1][0] + 3*a*u*u * p[2][0] + u**3 * p[3][0],
            a**3 * p[0][1] + 3*a*a*u * p[1][1] + 3*a*u*u * p[2][1] + u**3 * p[3][1])

def sample(segments, n=200):
    out = []
    for k, p in segments:
        for i in range(n + 1):
            u = i / n
            out.append((p[0][0] + (p[1][0] - p[0][0]) * u, p[0][1] + (p[1][1] - p[0][1]) * u) if k == "l" else bezier(p, u))
    return out
