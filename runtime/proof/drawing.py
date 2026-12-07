"""The source drawing: fetch the vendor's public PDF into the local proof folder, read one drawing's outline from its vector paths
and put it in millimetres at the drawing's own scale.

A generator's src/proof.py says where the drawing is (`drawing(code)`): the source PDF URL, the page index, a clip rectangle in
page points (top-left origin, as `tools/proof strokes` prints them), the line width of the part outline (vendor drawings draw the
outline thicker than dimension lines) and the printed overall size the scale is taken from. The outline's bounding box centre is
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
    whose box is the part's size; dimension and centre lines are thinner."""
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

def outline(pdf: Path, page: int, clip, stroke_pt: float, size_mm, origin_mm=(0.0, 0.0), tol=0.01) -> dict:
    """The outline segments in mm (lines and cubic Beziers) and the scale. size_mm = (width, height) printed on the drawing."""
    ps = [p for p in page_paths(str(pdf), page) if p["op"] in ("stroke", "fillstroke") and in_clip(p, clip)
          and abs(p["width"] - stroke_pt) <= tol]
    if not ps: raise ValueError(f"no stroke of width {stroke_pt} pt in the clip: run `tools/proof strokes` to see the widths")
    pts = [q for p in ps for it in p["items"] for q in it[1:]]
    x0, x1 = min(q[0] for q in pts), max(q[0] for q in pts); y0, y1 = min(q[1] for q in pts), max(q[1] for q in pts)
    sx, sy = (x1 - x0) / size_mm[0], (y1 - y0) / size_mm[1]
    s = (sx + sy) / 2
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    tr = lambda q: ((q[0] - cx) / s + origin_mm[0], -(q[1] - cy) / s + origin_mm[1])
    segs = [[it[0], [tr(q) for q in it[1:]]] for p in ps for it in p["items"]]
    return {"pt_per_mm": s, "scale_x_vs_y": sx / sy, "stroke_mm": stroke_pt / s, "centre_pt": [cx, cy], "origin_mm": list(origin_mm),
            "segments": segs, "all_paths_mm": [[p["op"], p["width"] / s, [[it[0], [tr(q) for q in it[1:]]] for it in p["items"]]]
                                               for p in page_paths(str(pdf), page) if in_clip(p, clip)],
            "clip_mm": [tr((clip[0], clip[3])), tr((clip[2], clip[1]))]}

def raster(pdf: Path, page: int, clip, out_png: Path, dpi=864) -> bool:
    """A picture of the clip (pdftoppm, if it is installed) for the side-by-side view. False when there is no renderer: the page
    then redraws the drawing's vector paths instead (lines only, no lettering)."""
    exe = shutil.which("pdftoppm")
    if not exe: return False
    k = dpi / 72
    x, y, w, h = int(clip[0] * k), int(clip[1] * k), int((clip[2] - clip[0]) * k), int((clip[3] - clip[1]) * k)
    r = subprocess.run([exe, "-png", "-singlefile", "-r", str(dpi), "-f", str(page + 1), "-l", str(page + 1), "-x", str(x), "-y", str(y),
                        "-W", str(w), "-H", str(h), str(pdf), str(out_png.with_suffix(""))], capture_output=True)
    return r.returncode == 0 and out_png.exists()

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
