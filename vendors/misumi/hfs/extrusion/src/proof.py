"""tools/proof hooks for the MISUMI extrusions (5 series 2020 to 2550 and the other shapes, 6 series 3030): where each profile's catalog drawing is, the slot dimensions read off the drawing
and off the built section, and the catalog table's section values (area, mass, Ix, Iy) as independent checks."""
from __future__ import annotations
import math
from runtime.proof import drawing as dr
from . import ext, profiles as pr

S1 = "https://in.misumi-ec.com/pdf/fa/2014/p2_529.pdf"
S31 = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_2688.pdf"
_S31_HTML = 'MISUMI FA catalog 2019 (US), page 2688 (<a href="https://us.misumi-ec.com/pdf/fa/2019/2019_US_2688.pdf">PDF</a>, the two-page spread 2688 / 2689)'
# Per profile: the drawing on the catalogue page (clip in page points, top-left origin; `tools/proof strokes` lists the line widths)
DRAWINGS = {
    "2020": {"url": S1, "page": 0, "clip": [40, 195, 125, 300], "stroke_pt": 0.567, "zoom": [-7.5, 3.2, 7.5, 10.6],
             "source_html": 'MISUMI FA catalog 2014, page 2-529 (<a href="https://in.misumi-ec.com/pdf/fa/2014/p2_529.pdf">PDF</a>)'},
    # the same PDF holds both pages of the spread (2-529 left, 2-530 right): the 2040 drawing is the one on the right half
    "4040": {"url": S1, "page": 0, "clip": [570, 305, 665, 395], "stroke_pt": 0.567, "zoom": [4.0, 4.0, 14.0, 14.0],
             "source_html": 'MISUMI FA catalog 2014, page 2-530 (<a href="https://in.misumi-ec.com/pdf/fa/2014/p2_529.pdf">PDF</a>, the two-page spread 2-529 / 2-530)'},
    "2040": {"url": S1, "page": 0, "clip": [630, 160, 760, 275], "stroke_pt": 0.567, "zoom": [-10.5, 0.5, 4.5, 7.9],
             "source_html": 'MISUMI FA catalog 2014, page 2-530 (<a href="https://in.misumi-ec.com/pdf/fa/2014/p2_529.pdf">PDF</a>, the two-page spread 2-529 / 2-530)'},
}
DRAWINGS["2060"] = {"url": S31, "page": 0, "clip": [62, 290, 118, 408], "stroke_pt": 0.589, "zoom": [-10.5, 11.0, 4.5, 30.5], "source_html": _S31_HTML}
DRAWINGS["2080"] = {"url": S31, "page": 0, "clip": [215, 285, 290, 408], "stroke_pt": 0.568, "pad": 0.3, "zoom": [-10.5, 11.0, 4.5, 40.5], "source_html": _S31_HTML}
DRAWINGS["4060"] = {"url": S31, "page": 0, "clip": [145, 296, 203, 382], "stroke_pt": 0.567, "pad": 0.3, "zoom": [-10.5, 21.0, 4.5, 30.5], "source_html": _S31_HTML}
DRAWINGS["4080"] = {"url": S31, "page": 0, "clip": [309, 296, 369, 410], "stroke_pt": 0.567, "pad": 0.3, "zoom": [-10.5, 31.0, 4.5, 40.5], "source_html": _S31_HTML}
DRAWINGS["2525"] = {"url": S31, "page": 0, "clip": [409, 326, 446, 362], "stroke_pt": 0.566, "pad": 0.3, "zoom": [-6.5, -6.5, 6.5, 6.5], "source_html": _S31_HTML}
DRAWINGS["2550"] = {"url": S31, "page": 0, "clip": [477, 326, 514, 395], "stroke_pt": 0.567, "pad": 0.3, "zoom": [-6.5, 6.0, 6.5, 19.0], "source_html": _S31_HTML}
S34 = "https://in.misumi-ec.com/pdf/fa/2014/p2_571.pdf"
_S34_HTML = 'MISUMI FA catalog 2014, page 2-571 (<a href="https://in.misumi-ec.com/pdf/fa/2014/p2_571.pdf">PDF</a>)'
# S34 p.2-571, the 6 series 30 mm square: the HFS6-3030 drawing is the upper one of the left column (outline 0.567 pt, 1.1882 pt/mm from the printed 30 square)
DRAWINGS["3030"] = {"url": S34, "page": 0, "clip": [400, 264, 443, 306], "stroke_pt": 0.567, "pad": 0.3, "zoom": [-9.5, 5.0, 9.5, 15.5], "source_html": _S34_HTML}
def _s36(page, clip, size, stroke=0.567):
    """S36: the 2014 6 series pages 2-573, 2-575 and 2-577 (one PDF each, page index 0, no crop offset on p.575 and p.577, 45.35 pt on p.573: the clips are the drawing's own)."""
    url = f"https://in.misumi-ec.com/pdf/fa/2014/p2_{page}.pdf"
    return {"url": url, "page": 0, "clip": clip, "stroke_pt": stroke, "pad": 0.3, "zoom": [-9.5, size / 2 - 10.0, 9.5, size / 2 + 0.5],
            "source_html": f'MISUMI FA catalog 2014, page 2-{page} (<a href="{url}">PDF</a>)'}
DRAWINGS["3060"] = _s36(573, [388, 266, 419, 324], 60.0)
DRAWINGS["3090"] = _s36(575, [655, 277, 690, 354], 90.0)
DRAWINGS["30120"] = _s36(575, [655, 447, 690, 547], 120.0)
DRAWINGS["6060"] = _s36(575, [60, 280, 145, 355], 60.0)
DRAWINGS["6090"] = _s36(577, [85, 222, 160, 327], 90.0)
DRAWINGS["60120"] = _s36(577, [320, 218, 396, 354], 120.0)
def _s36z(page, clip, zoom, stroke=0.567):
    """S36 drawings whose top face carries no slot at x = 0 (the 50 and 100 sections, the L): the same page and padding, with the window set on a top slot
    (p.579 draws its outlines 0.51 pt wide, `tools/proof strokes`)."""
    d = _s36(page, clip, 0.0, stroke); d["zoom"] = zoom
    return d
# p.579 (5050, 50100 and 100100 side by side; 0.856 to 0.8613 pt/mm from the drawn outline (paths the page clips away are not read) against the printed 50 / 100) and the right-hand page p.578 (606030: 0.8333 pt/mm)
DRAWINGS["5050"] = _s36z(579, [72.6, 265.8, 117.5, 310.6], [0.5, 15.0, 19.5, 25.5], 0.51)
DRAWINGS["50100"] = _s36z(579, [264.2, 265.9, 309.4, 354.0], [0.5, 40.0, 19.5, 50.5], 0.51)
DRAWINGS["100100"] = _s36z(579, [359.3, 265.8, 447.4, 354.0], [5.5, 40.0, 24.5, 50.5], 0.51)
DRAWINGS["606030"] = _s36z(577, [709.9, 299.4, 761.9, 351.4], [5.5, 20.0, 24.5, 30.5])
_S33_HTML = 'MISUMI FA catalog 2019 (US), page 2689 (<a href="https://us.misumi-ec.com/pdf/fa/2019/2019_US_2688.pdf">PDF</a>, the right-hand page of the two-page spread 2688 / 2689)'
# S33 p.2689: the six other shapes (clips and outline widths from `tools/proof strokes`; each drawing has its own scale, set from the printed 20 base and the
# O4.2 bore: 1.42295 pt/mm on the three angled ones, 1.4024 on the 404020, 1.4022 on the R404020, 1.3725 on the R2020). size_mm is the drawn outline's own size (the
# angled shapes print none: it is the drawn extent over that scale); origin_mm is where the drawing's centre lies in our frame.
def _s33(clip, stroke, size, origin, zoom):
    return {"url": S31, "page": 0, "clip": clip, "stroke_pt": stroke, "size_mm": size, "origin_mm": origin, "pad": 0.3, "zoom": zoom, "source_html": _S33_HTML}
DRAWINGS["30A20"] = _s33([636, 262, 690, 356], 0.468, (23.2, 23.46), (1.6015, 1.2693), [-7.5, -10.8, 7.5, -3.4])
DRAWINGS["45A20"] = _s33([714, 262, 760, 356], 0.469, (24.22, 24.78), (2.11, 1.8), [-7.5, -10.8, 7.5, -3.4])
DRAWINGS["60A20"] = _s33([794, 262, 840, 356], 0.469, (23.43, 23.44), (1.715, 1.72), [-7.5, -10.8, 7.5, -3.4])
DRAWINGS["404020"] = _s33([864, 262, 934, 356], 0.469, (40.0, 40.0), (0.0, 0.0), [-17.5, -20.8, -2.5, -13.4])
DRAWINGS["R404020"] = _s33([956, 262, 1026, 356], 0.469, (40.0, 40.0), (0.0, 0.0), [2.5, -20.8, 17.5, -13.4])
DRAWINGS["R2020"] = _s33([1050, 262, 1092, 356], 0.469, (20.0, 20.0), (0.0, 0.0), [-7.5, -10.8, 7.5, -3.4])
# S35 p.2690, the milled HFSP5: the page draws four section drawings (square type = 2020, 2525 and 4040; rectangle horizontal = 4020 ...; rectangle vertical = 2040 ...;
# L-shaped = 404020), each with T on the vertical and A on the horizontal and the two milled faces drawn as thick blue lines. They are schematic: no scale is printed, and
# the square one is a one-slot-per-face 2020-like section drawn for every square size. Clips and outline widths
# from `tools/proof strokes`, outline 0.565 pt, the milled faces 1.413 pt; size_mm = A x T as the page lists them, the drawing's scale is the mean of its two axes);
# they are kept as the fallback for a size whose HFS5 section has no drawing here: every size is overlaid on its HFS5 section's own drawing, which is to scale,
# with the two milled faces listed as excluded places (see `milled_drawing`).
S35 = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_2690.pdf"
_S35_HTML = 'MISUMI FA catalog 2019 (US), page 2690 (<a href="https://us.misumi-ec.com/pdf/fa/2019/2019_US_2690.pdf">PDF</a>, the left-hand page of the two-page spread 2690 / 2691)'
def _s35(clip, stroke, size, zoom):
    return {"url": S35, "page": 0, "clip": clip, "stroke_pt": stroke, "size_mm": size, "origin_mm": (0.0, 0.0), "pad": 0.3, "zoom": zoom, "source_html": _S35_HTML, "schematic": True}
DRAWINGS["P2020"] = _s35([84, 265, 127, 304.5], 0.565, (20.0, 19.2), [-7.5, 3.0, 7.5, 10.0])
DRAWINGS["P2525"] = _s35([84, 265, 127, 304.5], 0.565, (25.0, 24.2), [-9.0, 4.5, 9.0, 12.5])
DRAWINGS["P2040"] = _s35([377, 264, 416, 339.5], 0.565, (20.0, 39.2), [-7.5, 12.5, 7.5, 19.8])
DRAWINGS["P404020"] = _s35([455, 264, 532, 340], 0.566, (40.0, 39.2), [-17.5, -20.0, -2.5, -12.6])
DRAWINGS['84040'] = {'url': 'https://in.misumi-ec.com/pdf/fa/2014/p2_631.pdf', 'page': 0, 'clip': [444.6, 256.7, 477.9, 290.1], 'stroke_pt': 0.567, 'size_mm': (40, 40), 'pad': 0.3, 'zoom': [-10, 0, 10, 20], 'source_html': 'MISUMI FA catalog 2014 p.2-631 (https://in.misumi-ec.com/pdf/fa/2014/p2_631.pdf)'}
DRAWINGS['84080'] = {'url': 'https://in.misumi-ec.com/pdf/fa/2014/p2_633.pdf', 'page': 0, 'clip': [443, 245, 480, 315], 'stroke_pt': 0.567, 'size_mm': (40, 80), 'pad': 0.3, 'zoom': [-10, 0, 10, 20], 'source_html': 'MISUMI FA catalog 2014 p.2-633 (https://in.misumi-ec.com/pdf/fa/2014/p2_633.pdf)'}
DRAWINGS['88080'] = {'url': 'https://in.misumi-ec.com/pdf/fa/2014/p2_635.pdf', 'page': 0, 'clip': [318.8, 261.4, 365, 307.4], 'stroke_pt': 0.567, 'size_mm': (80, 80), 'pad': 0.3, 'zoom': [-10, 0, 10, 20], 'source_html': 'MISUMI FA catalog 2014 p.2-635 (https://in.misumi-ec.com/pdf/fa/2014/p2_635.pdf)'}
DRAWINGS['840160'] = {'url': 'https://in.misumi-ec.com/pdf/fa/2014/p2_635.pdf', 'page': 0, 'clip': [982, 226, 1007, 319], 'stroke_pt': 0.567, 'size_mm': (40, 160), 'pad': 0.3, 'zoom': [-10, 0, 10, 20], 'source_html': 'MISUMI FA catalog 2014 p.2-636 (https://in.misumi-ec.com/pdf/fa/2014/p2_635.pdf)'}
DRAWINGS['880160'] = {'url': 'https://in.misumi-ec.com/pdf/fa/2014/p2_635.pdf', 'page': 0, 'clip': [835, 350, 882, 444], 'stroke_pt': 0.567, 'size_mm': (80, 160), 'pad': 0.3, 'zoom': [-10, 0, 10, 20], 'source_html': 'MISUMI FA catalog 2014 p.2-636 (https://in.misumi-ec.com/pdf/fa/2014/p2_635.pdf)'}
DRAWINGS['8808040'] = {'url': 'https://in.misumi-ec.com/pdf/fa/2014/p2_637.pdf', 'page': 0, 'clip': [223, 358, 297, 431], 'stroke_pt': 0.567, 'size_mm': (80, 80), 'pad': 0.3, 'zoom': [-10, 0, 10, 20], 'source_html': 'MISUMI FA catalog 2014 p.2-637 (https://in.misumi-ec.com/pdf/fa/2014/p2_637.pdf)'}
from .profiles import P, density, density_text, mass_conflict, CONFLICTS, groove_src, BACKSOLVED, MOMENT_UNIT, moment_conflict   # per stated material (data/materials.csv); declared source conflicts (data/conflicts.csv)

# the sources.toml row of each profile's slot-floor groove
GROOVE_ROW = {"2020": 1906, "2040": 2007, "4040": 3007, "2060": 4005, "2080": 4005, "4060": 5002, "4080": 5002, "2525": 5002, "2550": 5002,
              "30A20": 6107, "45A20": 6107, "60A20": 6107, "404020": 6107, "R404020": 6107, "R2020": 6107, "3030": 7010, "3060": 7010, "3090": 7010, "30120": 7010, "6060": 7010, "6090": 7010, "60120": 7010, "5050": 7010, "50100": 7010, "100100": 7010, "606030": 7010}

GROOVE_ROW.update({k: 9002 for k in ['84040', '84080', '88080', '840160', '880160', '8808040']})
GROOVE_ROW.update({k: 7010 for k in ['E30300']})      # the EFS6 share the HFS6 slot (sources.toml row 7010)

def milled_drawing(e):
    """The drawing of an HFSP5 code: its HFS5 section's own drawing, which is to scale (a drawing of the unmilled section: the two milled faces are listed as
    excluded places, so the outline distance shows the rest and, in brackets, the whole). p.2690's own drawings are schematic (no scale, proportions off the printed
    A : T), so one is used only for a size whose HFS5 section has no drawing here."""
    sp = e.spec
    if sp.skey not in DRAWINGS:
        if sp.key in DRAWINGS:
            d = dict(DRAWINGS[sp.key]); d.update(plane="x", at=0.0)
            return d
        raise SystemExit(f"no drawing location for {sp.key} yet: its base section {sp.skey} has none in DRAWINGS (src/proof.py)")
    d = dict(DRAWINGS[sp.skey]); d.setdefault("size_mm", (sp.w, sp.h)); d.setdefault("origin_mm", (0.0, 0.0)); d.update(plane="x", at=0.0)
    along, across = (sp.w, sp.h) if sp.mill_axis == "Z" else (sp.h, sp.w)
    n = math.ceil(along / 3.0)                      # circles of 3.2 at most 3 apart, end to end, so both corners (cut by the milling too) are left out
    steps = [-along / 2 + i * along / n for i in range(n + 1)]
    d["exclude"] = tuple(((u, s * across / 2, 3.2) if sp.mill_axis == "Z" else (s * across / 2, u, 3.2)) for s in (1, -1) for u in steps)
    d["base_drawing"] = True
    d["source_html"] = f'{_S35_HTML} for the HFSP5 (T, A, the milled lip); the overlay is the drawing of the HFS5 {sp.skey} on {d["source_html"]}'
    return d

def part(code):
    """The checker's own reading of the code (nothing is built from it)."""
    return ext.parse(code.strip().upper())

def drawing(code):
    e = ext.parse(code); sp = e.spec
    if sp.mill_axis:
        return milled_drawing(e)
    if e.profile not in DRAWINGS:
        raise SystemExit(f"no drawing location for profile {e.profile} yet: add it to DRAWINGS in src/proof.py "
                         "(find the clip and line width with `tools/proof strokes <pdf> <page> <x0,y0,x1,y1>`)")
    d = dict(DRAWINGS[e.profile]); d.setdefault("size_mm", (sp.w, sp.h)); d.setdefault("origin_mm", (0.0, 0.0)); d.update(plane="x", at=0.0)
    return d

def _slot(lines, top, reach=7.5, half=7.0):
    """Slot dimensions of the slot opening upward at the section's top edge (v = top), from straight segments ((u, v), (u, v)); `half` is the
    window either side of the slot's center line (the 6 series cavity is 16.5 wide)."""
    L = [(a, b) for a, b in lines if all(abs(x) < half and top - reach < y < top + 0.001 for x, y in (a, b))]
    hor = [(a, b) for a, b in L if abs(a[1] - b[1]) < 1e-3]; ver = [(a, b) for a, b in L if abs(a[0] - b[0]) < 1e-3]
    long_h = [(a, b) for a, b in hor if abs(a[0] - b[0]) > 1]
    floor = min(a[1] for a, b in long_h); roof = max(a[1] for a, b in long_h)
    cav = max(abs(a[0]) for a, b in ver)
    wall = [y for a, b in ver if abs(abs(a[0]) - cav) < 1e-3 for y in (a[1], b[1])]
    fh = max(max(abs(a[0]), abs(b[0])) for a, b in long_h if abs(a[1] - floor) < 1e-3)
    side = [(abs(x), y) for a, b in L for x, y in (a, b) if y < floor - 0.1 and abs(x) > 1.0]          # the bottoms of the EFS form's two side grooves
    gw = 2 * min(min(abs(a[0]), abs(b[0])) for a, b in (hor if side else long_h) if abs(a[1] - floor) < 1e-3)
    low = min(y for a, b in L for x, y in (a, b) if y > floor - 0.5)
    return {"mouth": 2 * min(abs(a[0]) for a, b in ver), "lip": top - roof, "cavity": 2 * cav, "d0": top - min(wall),
            "floor_half": fh, "depth": top - floor,
            "groove_d": floor - low, "groove_w": gw if floor - low > 1e-3 else 0.0,
            "side_at": 2 * sum(x for x, _ in side) / len(side) if side else None, "side_d": floor - min(y for _, y in side) if side else None}

def _arc_radii_drawing(drw):
    """Radii of the quarter-circle Beziers of the outline: |dx| and |dy| of a quarter arc are both its radius."""
    out = []
    for k, p in drw["segments"]:
        if k == "c":
            dx, dy = abs(p[3][0] - p[0][0]), abs(p[3][1] - p[0][1])
            if abs(dx - dy) < 0.02: out.append((round((dx + dy) / 2, 3), p[0], p[3]))
    return out

def _bores_drawing(drw):
    """The round paths of the drawing that are bores: [(center u, center v, diameter)], one per bore (a bore is drawn twice: its outline
    and the thick ring round it)."""
    found = {}
    for op, w, segs in drw["all_paths_mm"]:
        pts = [q for k, p in segs for q in p]
        if not pts: continue
        u0, u1 = min(q[0] for q in pts), max(q[0] for q in pts); v0, v1 = min(q[1] for q in pts), max(q[1] for q in pts)
        if abs((u1 - u0) - (v1 - v0)) < 0.02 and 2 < u1 - u0 < 8 and all(k == "c" for k, _ in segs):
            found[(round((u0 + u1) / 2, 1), round((v0 + v1) / 2, 1))] = ((u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0 + v1 - v0) / 2)   # the line is drawn centred on the circle
    return sorted(found.values())

def _bore_drawing(drw):
    b = _bores_drawing(drw)
    return b[0][2] if b else None

def _void(lines, top, depth, f, wmax, r):
    """The central cavity (profiles with bore cores around closed cavities) from straight segments ((u, v), (u, v)) shifted so the cavity
    is centered at v = 0, with `top` shifted the same way: {hw, sh, hh} or {} when there is none. Roof: the horizontal line over the slot
    floor's width between the bore cores; walls: the vertical lines at the greatest distance from the center line (inside `wmax`, so not
    the outer face) that cross the cavity's center height; shoulder: the end of such a wall plus the round r at that corner."""
    hor = [(a, b) for a, b in lines if abs(a[1] - b[1]) < 1e-3 and abs(a[1]) < top - depth - 0.5]
    roof = [a[1] for a, b in hor if max(abs(a[0]), abs(b[0])) <= f + 0.01 and a[1] > 0.5]
    if not roof: return {}
    hh = max(roof)
    walls = [(a, b) for a, b in lines if abs(a[0] - b[0]) < 1e-3 and f + 1 < abs(a[0]) < wmax and min(a[1], b[1]) < 0 < max(a[1], b[1])]
    if not walls: return {}
    hw = max(abs(a[0]) for a, b in walls)
    sh = max(max(a[1], b[1]) for a, b in walls if abs(abs(a[0]) - hw) < 1e-3) + r
    return {"hh": hh, "sh": sh, "hw": hw}

def _straight_c(segments, tol=0.04):
    """The drawing's cubic segments that are straight lines in all but name (both control points within `tol` mm of the chord), as line
    segments: the 4040 drawing draws the cavity's walls and roof that way."""
    out = []
    for k, p in segments:
        if k != "c": continue
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = p
        n = math.hypot(x3 - x0, y3 - y0)
        if n < 1e-6: continue
        if all(abs((x3 - x0) * (y - y0) - (y3 - y0) * (x - x0)) / n < tol for x, y in ((x1, y1), (x2, y2))):
            out.append(((x0, y0), (x3, y3)))
    return out

def _cross(lines, cr, sp, top):
    """Printed and measured values of the four-bore profile's cavity from straight segments ((u, v), (u, v)) of the section: the core
    (slot floor to cavity wall, left side), the width between the walls, the lip over the arm tip, the web between a slot flank and the
    cavity flank, the arm's width at its tip. Missing values are left out."""
    mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    ver = [(a[0], mid(a, b)[1], abs(a[1] - b[1])) for a, b in lines if abs(a[0] - b[0]) < 0.03 and abs(a[1] - b[1]) > 1.0]
    hor = [(a[1], mid(a, b)[0], abs(a[0] - b[0])) for a, b in lines if abs(a[1] - b[1]) < 0.03 and abs(a[0] - b[0]) > 1.0]
    d45 = [(a[0] + a[1], mid(a, b)) for a, b in lines if abs((a[0] - b[0]) + (a[1] - b[1])) < 0.03 and abs(a[0] - b[0]) > 1.0]    # x + y = const
    out = {}
    floor = [x for x, m, _ in ver if x < 0 and 8 < m < 13 and abs(x + (top - sp.slot.depth)) < 0.3]
    wall_l = [x for x, m, _ in ver if x < 0 and 8 < m < 13 and abs(x + cr.wall) < 0.3]
    wall_r = [x for x, m, _ in ver if x > 0 and 8 < m < 13 and abs(x - cr.wall) < 0.3]
    if floor and wall_l: out["core"] = sum(wall_l) / len(wall_l) - sum(floor) / len(floor)
    if wall_l and wall_r: out["width"] = sum(wall_r) / len(wall_r) - sum(wall_l) / len(wall_l)
    roof = [y for y, m, _ in hor if abs(y - cr.end) < 0.3 and abs(m) < 3]
    if roof: out["lip"] = top - sum(roof) / len(roof)
    flk = sorted({round(c, 2) for c, m in d45 if 1.5 < m[0] < 8 and 12.5 < m[1] < 17.5})
    if len(flk) >= 2: out["web"] = (flk[-1] - flk[0]) / math.sqrt(2)
    arm = [a[0] for a, b in lines if abs(a[0] - b[0]) < 0.03 and abs(a[1] - b[1]) > 0.25 and abs(a[0]) < 3 and cr.end - 1.6 < mid(a, b)[1] < cr.end]
    if arm: out["arm"] = max(arm) - min(arm)
    return out

def _hollow_measure(lines, sp):
    """The 4060 / 4080 cavity values from straight segments ((u, v), (u, v)) of the section (outer face at +-w/2, +-h/2): core (slot floor to the
    cavity wall beside the bore row), the web between the cavities, the lip or leg over the roof, and the web between a slot flank and the cavity
    flank (the distance of the two parallel 45 degree lines beside the right slot's upper flank). Missing values are left out."""
    hl = sp.hollow; s = sp.slot; W, H = sp.w / 2, sp.h / 2; p = sp.pitch
    ver = [(a[0], (a[1] + b[1]) / 2, abs(a[1] - b[1])) for a, b in lines if abs(a[0] - b[0]) < 0.03 and abs(a[1] - b[1]) > 1.0]
    hor = [(a[1], (a[0] + b[0]) / 2, abs(a[0] - b[0])) for a, b in lines if abs(a[1] - b[1]) < 0.03 and abs(a[0] - b[0]) > 1.0]
    d45 = [(a[1] - a[0], ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)) for a, b in lines if abs((a[1] - b[1]) - (a[0] - b[0])) < 0.03 and abs(a[0] - b[0]) > 1.0]   # y - x = const
    mean = lambda v: sum(v) / len(v) if v else None
    out = {}
    y0 = p if hl.kind == "two" else p / 2
    floor = mean([x for x, m, _ in ver if abs(x - (W - s.depth)) < 0.3 and abs(m - y0) < 3.5])
    wall = mean([x for x, m, _ in ver if 4 < x < 8 and abs(m - y0) < 3.0])
    if floor is not None and wall is not None: out["core"] = floor - wall
    if hl.kind == "two":
        web = [abs(y) for y, m, _ in hor if 0.3 < abs(y) < 1.2 and abs(m) < 2 and _ > 10]
        if len(web) >= 2: out["mweb"] = 2 * mean(web)
        roof = mean([y for y, m, _ in hor if abs(y - (H - s.lip)) < 0.3 and abs(m) < 2.5])
        if roof is not None: out["lip"] = H - roof
        fl = sorted({round(c, 2) for c, m in d45 if 13 < m[0] < 17.8 and 2.5 < m[1] < 8.6})
    else:
        roof = mean([y for y, m, _ in hor if abs(y - (H - hl.leg)) < 0.3 and abs(m) < 8])
        if roof is not None: out["leg"] = H - roof
        lo = mean([y for y, m, _ in hor if abs(m) < 2 and abs(y - (p / 2 + sp.core / 2)) < 0.3])
        hi = mean([y for y, m, _ in hor if abs(m) < 2 and abs(y - (p / 2 + sp.core / 2 + hl.mweb)) < 0.3])
        if lo is not None and hi is not None: out["mweb"] = hi - lo
        fl = sorted({round(c, 2) for c, m in d45 if 13 < m[0] < 17.8 and 12.5 < m[1] < 18.5})
    if len(fl) >= 2: out["fweb"] = (fl[-1] - fl[0]) / math.sqrt(2)
    return out

def _pocket_measure(lines, sp):
    """The 25 series corner hollow's wing line (x + y), arm half width and skin from straight segments ((u, v), (u, v)) of the section, read in
    the top-right hollow's own frame (origin at the middle of the p.w square against that end). Missing values are left out."""
    pk = sp.pocket; dy = sp.h / 2 - sp.w / 2; out = {}
    L = [((a[0], a[1] - dy), (b[0], b[1] - dy)) for a, b in lines]
    L = [(a, b) for a, b in L if min(a[0], b[0]) > -0.01 and min(a[1], b[1]) > -0.01]
    wing = [(a[0] + a[1] + b[0] + b[1]) / 2 for a, b in L if abs((a[0] + a[1]) - (b[0] + b[1])) < 0.03 and abs(a[0] - b[0]) > 0.5 and 15 < (a[0] + a[1]) < 19]
    arm = [abs((a[1] - a[0]) + (b[1] - b[0])) / 2 / math.sqrt(2) for a, b in L if abs((a[1] - a[0]) - (b[1] - b[0])) < 0.03 and abs(a[0] - b[0]) > 0.3 and abs(a[1] - a[0]) > 0.5 and (a[0] + a[1] + b[0] + b[1]) / 2 > 12]   # the arm's own sides, not the lobe necks or the slot flanks
    skin = [sp.w / 2 - a[0] for a, b in L if abs(a[0] - b[0]) < 0.01 and abs(a[1] - b[1]) > 1.5 and a[0] > 10]
    mean = lambda v: sum(v) / len(v) if v else None
    out["wing"] = mean(wing); out["arm"] = mean(arm); out["skin"] = mean(skin)
    return out

def _arm_drawing(drw, cr):
    """The arm's width at its tip from the drawing: the x of the two nearly vertical cubic segments (the walls, drawn with a slight bend)
    under the roof, at their lower ends."""
    xs = [p[0][0] for k, p in drw["segments"] if k == "c" and abs(p[0][0]) < cr.arm_hw + 0.4 and abs(p[3][0]) < cr.arm_hw + 0.4
          and 0.4 < abs(p[3][1] - p[0][1]) < 1.5 and cr.end - 1.6 < min(p[0][1], p[3][1]) < cr.end and abs(p[3][0] - p[0][0]) < 0.15]
    return (max(xs) - min(xs)) if len(xs) >= 2 else None

def _opening_ours(props, cr):
    """The opening of each bore in degrees: 360 less the sweep of its arc."""
    return [360 - abs(ed.sw) * 180 / math.pi for lp in props["loops"] for ed in lp if ed.arc and not ed.full and abs(ed.r - cr.bore_r) < 1e-3]

def _opening_drawing(drw, sp):
    """The same from the drawing: the angle, about the bore center, between the two ends of the ring's arcs."""
    out = []
    for op, w, segs in drw["all_paths_mm"]:
        kinds = [k for k, _ in segs]
        if len(kinds) < 5 or kinds[0] != "l" or kinds[-1] != "l" or kinds.count("c") < 4: continue
        cs = [p for k, p in segs if k == "c"]
        a, b = cs[0][0], cs[-1][3]
        bx, by, _ = min(sp.bores, key=lambda q: math.hypot(q[0] - (a[0] + b[0]) / 2, q[1] - (a[1] + b[1]) / 2))
        ga = math.degrees(math.atan2(a[1] - by, a[0] - bx)); gb = math.degrees(math.atan2(b[1] - by, b[0] - bx))
        out.append(abs((ga - gb + 180) % 360 - 180))
    return out

def _drawn_note(sp, read=None):
    """Where the slot floor value comes from: one series value (data/series-common.csv, RULING E), read from the drawings to 0.01 mm."""
    got = f"; this drawing reads {read:.3f}" if read else ""
    return (f"the series value {sp.slot.floor_half:g} of data/series-common.csv (one value for every profile, RULING E; read from the drawings to 0.01 mm when the generator was written{got})")

# overall size printed on the drawing (S33 p.2689): the three angled shapes print none
PRINTED_SIZE = {"404020": (40.0, 40.0), "R404020": (40.0, 40.0), "R2020": (20.0, 20.0), "3030": (30.0, 30.0), "3060": (30.0, 60.0), "3090": (30.0, 90.0), "30120": (30.0, 120.0), "6060": (60.0, 60.0), "6090": (60.0, 90.0), "60120": (60.0, 120.0),
                "5050": (50.0, 50.0), "50100": (50.0, 100.0), "100100": (100.0, 100.0), "606030": (60.0, 60.0)}
# the free sections that are a plain square with the slot centred on a face, so the drawing's top slot is read as the model's (the 6 series 3030)
SQUARE_FREE = {"3030", "3060", "3090", "30120"}
CORNER_NOTE_6 = "the printed 4-R2 (the model's four outer corners)"
CORNER_NOTE = {"3030": "the printed 4-R2 (the model's four outer corners)", "3060": "the printed 4-R2 (the model's four outer corners)",
               "3090": "the printed 4-R2 (the model's four outer corners)", "30120": "the printed 4-R2 (the model's four outer corners)",
               "6060": "the printed 4-R2 (the model's four outer corners)", "6090": "the printed 4-R2 (the model's four outer corners)", "60120": "the printed 4-R2 (the model's four outer corners)",
               "5050": "the printed 4-R2 (the model's four outer corners)", "50100": "the printed 4-R2 (the model's four outer corners)", "100100": "the printed 4-R2 (the model's four outer corners)",
               "606030": "the printed 5-R2 (the model's five convex outer corners; the sixth, inside corner is the printed R0.3)"}

def _local(lines, fr):
    """Segments in the slot frame: x along the travel direction, y along the outward normal from the outer face (the slot goes to negative y)."""
    (cx, cy), n, t = fr[0], fr[1], fr[2]
    f = lambda p: (((p[0] - cx) * t[0] + (p[1] - cy) * t[1]), ((p[0] - cx) * n[0] + (p[1] - cy) * n[1]))
    return [(f(a), f(b)) for a, b in lines]

def _groove_drawn(sp):
    """How the section drawing of a free section shows the slot-floor groove."""
    return ("the 2014 section drawing shows a flat floor" if sp.series == 6 else "the section drawings draw a 0.6 wide groove (90 degrees; 1.04 on the HFSR5-404020)")

def free_dimensions(code, props, drw):
    """The rows of a free section: the printed numbers against ours (read from the built end face), and the drawing's reading where it lines up."""
    e = ext.parse(code); sp = e.spec; s = sp.slot
    ours_lines = [(ed.a, ed.b) for lp in props["loops"] for ed in lp if not ed.arc]
    fr = pr.free_of(sp).frames; fr = fr[sorted(fr)[0]]
    reach, half = s.depth + 0.5, s.cavity / 2 + 1.0       # 6.5 and 7 on the 5 series: the slot is 6 deep (+ the 0.3 groove); a cavity wall 7.5 from the face is not the slot
    o = _slot(_local(ours_lines, fr), 0.0, reach, half)
    c = {}
    if drw and sp.key in SQUARE_FREE:
        c = _slot([tuple(map(tuple, q)) for k, q in drw["segments"] if k == "l"], sp.h / 2, reach, half)
    u0, u1, v0, v1 = props["bbox"]
    pw, ph = PRINTED_SIZE.get(sp.key, (None, None))
    dw = dh = None
    if drw:
        xs = [q[0] for k, p in drw["segments"] for q in p]; ys = [q[1] for k, p in drw["segments"] for q in p]
        dw, dh = max(xs) - min(xs), max(ys) - min(ys)
    printed_bores = sorted({b[2] for b in sp.bores} | {b[2] for b in sp.loop_bores})
    rd = props["radii"]
    rows = [
        {"item": "Overall width", "tier": 1 if pw else 2, "printed": pw, "drawing": dw, "ours": u1 - u0, "tol": 0.005 if pw else 0.7,
         "note": "printed (the drawing's scale is set from it)" if pw else "not printed on this drawing: built from the printed base 20, the printed angle and the printed 10; the drawing is the reference"},
        {"item": "Overall height", "tier": 1 if ph else 2, "printed": ph, "drawing": dh, "ours": v1 - v0, "tol": 0.005 if ph else 0.7,
         "note": "printed (the drawing's scale is set from it)" if ph else "not printed on this drawing: built from the printed base 20, the printed angle and the printed 10; the drawing is the reference"},
        {"item": "Slot mouth", "tier": 1, "printed": s.mouth, "drawing": c.get("mouth"), "ours": o["mouth"], "tol": 0.005, "note": "Details of Slot"},
        {"item": "Slot cavity width", "tier": 1, "printed": s.cavity, "drawing": c.get("cavity"), "ours": o["cavity"], "tol": 0.005, "note": "Details of Slot"},
        {"item": "Lip thickness", "tier": 1, "printed": s.lip, "drawing": c.get("lip"), "ours": o["lip"], "tol": 0.005, "note": "Details of Slot"},
        {"item": "Slot depth (face to floor)", "tier": 1, "printed": s.depth, "drawing": c.get("depth"), "ours": o["depth"], "tol": 0.005, "note": "Details of Slot: 2 + 4"},
        {"item": "Bore diameter", "tier": 1, "printed": printed_bores[0] if printed_bores else None, "drawing": None,
         "ours": 2 * min((float(r) for r in rd if abs(float(r) * 2 - printed_bores[0]) < 0.01), default=float("nan")), "tol": 0.005, "note": "O4.2 / O3.3 on the drawing"},
        {"item": "Corner round R%g (arcs of that radius in ours: %d)" % (sp.corner_r, rd.get(f"{sp.corner_r:g}", 0)), "tier": 1, "printed": sp.corner_r, "drawing": None,
         "ours": sp.corner_r if rd.get(f"{sp.corner_r:g}") else None, "tol": 0.005,
         "note": CORNER_NOTE.get(sp.key, "the printed 4-R1 / 5-R1 / 3-R1") + " (the model may also have cavity rounds of that radius)"}]
    for d in printed_bores[1:]:                                  # a section with more than one printed bore diameter (the 3030: O6.8 centre bore and O4.2 corner holes)
        rows.append({"item": f"Bore diameter O{d:g}", "tier": 1, "printed": d, "drawing": None,
                     "ours": 2 * min((float(r) for r in rd if abs(float(r) * 2 - d) < 0.01), default=float("nan")), "tol": 0.005, "note": f"O{d:g} on the drawing"})
    if sp.series == 6:
        corner = [b for b in sp.bores if abs(b[2] - 4.2) < 0.01]       # the O4.2 corner holes (the 6060 has none)
        if corner:
            xs = sorted(b[0] for b in corner)
            ours_pitch = xs[-1] - xs[0]
            db = [b for b in (_bores_drawing(drw) if drw else []) if abs(b[2] - 4.2) < 0.3 and abs(b[1]) > sp.h / 2 - 5]
            rows.append({"item": "Corner holes O4.2: distance between centers", "tier": 1 if sp.key == "3030" else 2, "printed": 23.2 if sp.key == "3030" else None,
                         "drawing": (max(b[0] for b in db) - min(b[0] for b in db)) if db else None, "ours": ours_pitch, "tol": 0.005 if sp.key == "3030" else 0.3,
                         "note": ("the printed 23.2 wins over the drawn 23.25 (sources.toml row 7007)" if sp.key == "3030" else
                                  "printed where the page prints it (53.2 across on the 60 mm sizes), else the 3030's 23.2 across (the drawing reads 23.25; sources.toml row 7012)")})
        if sp.key == "3030":
            rows.append({"item": "Core between opposite slot floors", "tier": 1, "printed": sp.core, "drawing": (2 * (sp.h / 2 - c["depth"])) if c else None,
                         "ours": sp.h - 2 * o["depth"], "tol": 0.005, "note": "the printed 12"})
        read = c.get("floor_half")
        note6 = (f"drawn only, not dimensioned: the 6 series value {s.floor_half:g} of data/series-common.csv (RULING E: one value for the series; measured from this drawing to "
                 f"0.001 mm, which reads {read:.3f}); the wall end follows from it and the printed depth and cavity (sources.toml row 7003)" if read else
                 f"drawn only, not dimensioned: the 6 series value {s.floor_half:g} of data/series-common.csv (sources.toml row 7003)")
        tipd = [r for r, a, b in (_arc_radii_drawing(drw) if drw and sp.key in SQUARE_FREE else []) if abs(max(a[1], b[1]) - sp.h / 2) < 0.05 and abs(abs(a[0]) - s.mouth / 2) < 0.5]
        rows += [
            {"item": "Cavity wall end / 45 degree flank start (from the face)", "tier": 2, "printed": None, "drawing": c.get("d0"), "ours": o["d0"],
             "tol": 0.05, "not_independent": True, "note": note6},
            {"item": "Slot floor half width", "tier": 2, "printed": None, "drawing": read, "ours": o["floor_half"], "tol": 0.05, "not_independent": True, "note": note6},
            {"item": "Lip-tip round (R%g arcs in ours: %d, two per slot)" % (s.tip_r, rd.get(f"{s.tip_r:g}", 0)), "tier": 2, "printed": None,
             "drawing": (sum(tipd) / len(tipd)) if tipd else None, "ours": s.tip_r if rd.get(f"{s.tip_r:g}") else None, "tol": 0.05,
             "note": "drawn as an arc here, not sized (sources.toml row 7003)"}]
    if s.groove_d:
        rows += [
            {"item": "Slot-floor center groove depth", "tier": 1, "printed": s.groove_d, "drawing": None, "ours": o["groove_d"], "tol": 0.02,
             "note": f"printed on the Slot Bottom Details ({groove_src(sp.key)[0]}): 0.3"},
            {"item": "Slot-floor center groove width at the floor (from the printed 120 degrees)", "tier": 1,
             "printed": round(2 * s.groove_d * math.tan(math.radians(sp.groove_angle / 2)), 4), "drawing": None, "ours": o["groove_w"], "tol": 0.02,
             "difference": f"{_groove_drawn(sp)}; the printed 120 degrees is used (sources.toml row {GROOVE_ROW[sp.key]})",
             "note": "2 x 0.3 x tan 60 from the printed depth and angle"}]
        if s.side_d:
            rows += [{"item": "Slot-floor side grooves, center to center", "tier": 1, "printed": 2 * s.side_at, "drawing": None, "ours": o["side_at"], "tol": 0.02,
                      "note": f"printed on the Slot Bottom Details of the EFS form ({groove_src(sp.key)[0]}): +-1.2"},
                     {"item": "Slot-floor side groove depth", "tier": 2, "printed": None, "drawing": None, "ours": o["side_d"], "tol": 0.02,
                      "not_independent": True, "note": "drawn, not dimensioned: 0.245 read from the Slot Bottom Details; the 139 degrees beside it is printed"}]
    else:
        rows.append({"item": "Slot-floor center groove depth (none)", "tier": 2, "printed": None, "drawing": c.get("groove_d"), "ours": o["groove_d"], "tol": 0.02,
                     "note": f"no groove is printed and the drawing's floor is a straight line (sources.toml row {GROOVE_ROW[sp.key]})"})
    return rows

def dimensions(code, props, drw):
    if ext.parse(code).spec.mill_axis:
        return milled_dimensions(code, props, drw)
    if ext.parse(code).spec.free:
        return free_dimensions(code, props, drw)
    e = ext.parse(code); sp = e.spec; s = sp.slot
    top = sp.h / 2
    cx = -sp.slots["T"][0] if sp.slots.get("T") else 0.0          # the top slot's centre along x (the T side runs toward -x)
    sh = lambda L: [((a[0] - cx, a[1]), (b[0] - cx, b[1])) for a, b in L]
    ours_lines = [(ed.a, ed.b) for lp in props["loops"] for ed in lp if not ed.arc]
    drw_lines = [tuple(map(tuple, p)) for k, p in drw["segments"] if k == "l"] if drw else []
    o = _slot(sh(ours_lines), top)
    c = _slot(sh(drw_lines), top) if drw else {}
    u0, u1, v0, v1 = props["bbox"]
    radii = _arc_radii_drawing(drw) if drw else []
    tip_d = [r for r, a, b in radii if abs(max(a[1], b[1]) - top) < 0.05 and min(abs(abs(a[0]) - abs(cx) - s.mouth / 2), abs(abs(a[0]) - abs(cx) + s.mouth / 2)) < 0.5]
    near = lambda q: abs(q[0]) > sp.w / 2 - 2 * sp.corner_r - 0.05 and abs(q[1]) > sp.h / 2 - 2 * sp.corner_r - 0.05
    cor_d = [r for r, a, b in radii if near(a) and near(b)]
    bore_d = _bore_drawing(drw) if drw else None
    rd = props["radii"]
    vcy = max(sp.void_at)                  # the topmost central cavity is the one measured (the others repeat it)
    shv = lambda L: [((a[0], a[1] - vcy), (b[0], b[1] - vcy)) for a, b in L]
    v_c = _void(shv(drw_lines), top - vcy, s.depth, sp.void.fh, sp.w / 2 - 0.5, sp.void.r) if drw and sp.void else {}
    v_o = _void(shv(ours_lines), top - vcy, s.depth, sp.void.fh, sp.w / 2 - 0.5, sp.void.r) if sp.void else {}
    bores_o = sorted({(round(ed.c[0], 3), round(ed.c[1], 3)) for lp in props["loops"] for ed in lp
                      if ed.arc and (ed.full or (sp.cross and abs(ed.r - sp.cross.bore_r) < 1e-3))})
    bores_d = _bores_drawing(drw) if drw else []
    M = lambda label: next((float(r[3]) for r in e_rows if r[1] == label), None)
    e_rows = []
    rows = [
        {"item": "Overall width", "tier": 1, "printed": sp.w, "drawing": None, "ours": u1 - u0, "tol": 0.005, "note": "the drawing's scale is set from this"},
        {"item": "Overall height", "tier": 1, "printed": sp.h, "drawing": None, "ours": v1 - v0, "tol": 0.005, "note": "the drawing's scale is set from this"},
        {"item": "Slot mouth", "tier": 1, "printed": s.mouth, "drawing": c.get("mouth"), "ours": o["mouth"], "tol": 0.005},
        {"item": "Slot cavity width", "tier": 1, "printed": s.cavity, "drawing": c.get("cavity"), "ours": o["cavity"], "tol": 0.005},
        {"item": "Lip thickness", "tier": 1, "printed": s.lip, "drawing": c.get("lip"), "ours": o["lip"], "tol": 0.005},
        {"item": "Slot depth (face to floor)", "tier": 1, "printed": s.depth, "drawing": c.get("depth"), "ours": o["depth"], "tol": 0.005},
        ({"item": "Core between opposite slot floors", "tier": 1, "printed": sp.h - 2 * s.depth, "drawing": (2 * (top - c["depth"])) if c else None,
          "ours": 2 * (top - o["depth"]), "tol": 0.005} if not sp.void else
         {"item": "Core (slot floor to central cavity roof)", "tier": 1, "printed": sp.core, "drawing": (top - c["depth"] - vcy - v_c["hh"]) if c and v_c else None,
          "ours": top - o["depth"] - vcy - v_o["hh"], "tol": 0.005}) if not sp.cross else
        ({"item": "Distance between opposite slot floors", "tier": 1, "printed": sp.h - 2 * s.depth, "drawing": (2 * (top - c["depth"])) if c else None,
          "ours": 2 * (top - o["depth"]), "tol": 0.005}),
        {"item": "Center bore diameter", "tier": 1, "printed": sp.bores[0][2] if sp.bores else None, "drawing": bore_d,
         "ours": 2 * min((float(r) for r in rd if abs(float(r) * 2 - (sp.bores[0][2] if sp.bores else 0)) < 0.01), default=float("nan")), "tol": 0.005},
        {"item": "Outer corner radius (count in ours: %d)" % rd.get(f"{sp.corner_r:g}", 0), "tier": 1, "printed": sp.corner_r,
         "drawing": (sum(cor_d) / len(cor_d)) if cor_d else None, "ours": sp.corner_r if rd.get(f"{sp.corner_r:g}") == 4 else None, "tol": 0.005},
        {"item": "Lip-tip round (R%g arcs in ours: %d%s)" % (s.tip_r, rd.get(f"{s.tip_r:g}", 0),
                  f" = {2 * sum(len(v) for v in sp.slots.values())} lip tips + {8 * len(sp.void_at)} cavity corners" if sp.void else ""),
         "tier": 2, "printed": None,
         "drawing": (sum(tip_d) / len(tip_d)) if tip_d else None, "ours": s.tip_r if rd.get(f"{s.tip_r:g}") else None, "tol": 0.05,
         "note": ("drawn as an arc here" if tip_d else "drawn sharp here") + ", not sized"},
        {"item": "Cavity wall end / 45 degree flank start (from the face)", "tier": 2, "printed": None, "drawing": c.get("d0"), "ours": o["d0"],
         "tol": 0.05, "not_independent": True, "note": _drawn_note(sp, c.get("d0"))},
        {"item": "Slot floor half width", "tier": 2, "printed": None, "drawing": c.get("floor_half"), "ours": o["floor_half"], "tol": 0.05,
         "not_independent": True, "note": _drawn_note(sp, c.get("floor_half"))},
    ]
    if sp.cross:
        cr = sp.cross
        cr_o = _cross(ours_lines, cr, sp, top); cr_c = _cross(drw_lines + _straight_c(drw["segments"]), cr, sp, top) if drw else {}
        op_o = _opening_ours(props, cr); op_c = _opening_drawing(drw, sp) if drw else []
        rows += [{"item": "Core (slot floor to central cavity wall)", "tier": 1, "printed": sp.core, "drawing": cr_c.get("core"), "ours": cr_o.get("core"), "tol": 0.005,
                  "note": "the 8 of the 6 / 8 / 12 / 8 / 6 chain"},
                 {"item": "Central cavity width (wall to wall)", "tier": 1, "printed": 2 * cr.wall, "drawing": cr_c.get("width"), "ours": cr_o.get("width"), "tol": 0.005,
                  "note": "the 12 of the 6 / 8 / 12 / 8 / 6 chain"},
                 {"item": "Lip over the arm tip (face to cavity roof)", "tier": 1, "printed": s.lip, "drawing": cr_c.get("lip"), "ours": cr_o.get("lip"), "tol": 0.005,
                  "note": "the 2 at the top center"},
                 {"item": "Web between a slot flank and the cavity flank", "tier": 1, "printed": cr.web, "drawing": cr_c.get("web"), "ours": cr_o.get("web"), "tol": 0.005,
                  "note": "the 1.5 on the diagonal leader; it places the cavity flank, so the drawing's own reading (1.506) is the check"},
                 {"item": "Bore pitch (center to center)", "tier": 1, "printed": sp.pitch, "drawing": (bores_d[-1][1] - bores_d[0][1]) if len(bores_d) == 4 else None,
                  "ours": (bores_o[-1][1] - bores_o[0][1]) if len(bores_o) == 4 else None, "tol": 0.005, "note": "the 10 / 20 / 10 dimension"},
                 {"item": "Central cavity arm width at the tip (wall to wall)", "tier": 2, "printed": None, "drawing": _arm_drawing(drw, cr), "ours": cr_o.get("arm"), "tol": 0.05,
                  "not_independent": True, "note": "drawn, not dimensioned; measured from this drawing"},
                 {"item": "Opening of each bore (angle between the ends of its arc, degrees)", "tier": 2, "printed": None,
                  "drawing": (sum(op_c) / len(op_c)) if op_c else None, "ours": (sum(op_o) / len(op_o)) if op_o else None, "tol": 3.0, "not_independent": True,
                  "note": "drawn, not dimensioned; measured from this drawing (60 degrees: the drawn sides lie at 57.6 to 60 degrees, slightly slanted)"}]
    if sp.pocket:
        pk = sp.pocket; pm_o = _pocket_measure(ours_lines, sp); pm_c = _pocket_measure(drw_lines, sp) if drw else {}
        nm = "drawn, not dimensioned; measured from this drawing (the mean of the straight pieces, higher precision)"
        rows += [{"item": "Corner hollow: skin (outer face to the hollow's wall)", "tier": 2, "printed": None, "drawing": pm_c.get("skin"), "ours": pm_o.get("skin"), "tol": 0.05, "not_independent": True, "note": nm},
                 {"item": "Corner hollow: wing line (x + y in the hollow's frame)", "tier": 2, "printed": None, "drawing": pm_c.get("wing"), "ours": pm_o.get("wing"), "tol": 0.05, "not_independent": True, "note": nm},
                 {"item": "Corner hollow: arm half width", "tier": 2, "printed": None, "drawing": pm_c.get("arm"), "ours": pm_o.get("arm"), "tol": 0.05, "not_independent": True, "note": nm},
                 {"item": "Bore lobe radius (R%g arcs in ours: %d)" % (sp.lobes.r, rd.get(f"{sp.lobes.r:g}", 0)), "tier": 2, "printed": None, "drawing": None,
                  "ours": sp.lobes.r if rd.get(f"{sp.lobes.r:g}") else None, "tol": 0.05, "not_independent": True,
                  "note": "drawn, not dimensioned: fitted to the drawn lobes when the generator was written (R 1.291 to 1.305), not re-read here"}]
    if sp.hollow:
        hl = sp.hollow; hm_o = _hollow_measure(ours_lines, sp); hm_c = _hollow_measure(drw_lines, sp) if drw else {}
        u_ = 0.209                                                     # the drawing's uncertainty: half its line width (0.567 pt = 0.418 mm)
        rows += [{"item": "Core (slot floor to cavity wall)", "tier": 1, "printed": sp.core, "drawing": hm_c.get("core"), "ours": hm_o.get("core"), "tol": 0.005,
                  "note": "the 8 x 8 around each bore"},
                 {"item": "Web between the two cavities" if hl.kind == "two" else "Web between the central and an outer cavity", "tier": 1 if hl.kind == "two" else 2,
                  "printed": hl.mweb if hl.kind == "two" else None, "drawing": hm_c.get("mweb"), "ours": hm_o.get("mweb"), "tol": 0.005 if hl.kind == "two" else 0.05,
                  **({"note": "the 1.5 between the two cavities"} if hl.kind == "two" else {"not_independent": True, "note": "drawn, not dimensioned; measured from this drawing"})}]
        if hl.kind == "two":
            rows.append({"item": "Lip over the arm tip (face to cavity roof)", "tier": 1, "printed": s.lip, "drawing": hm_c.get("lip"), "ours": hm_o.get("lip"), "tol": 0.005,
                         "note": "the 2 over the arm"})
        else:
            rows.append({"item": "Leg (face to cavity roof)", "tier": 1, "printed": hl.leg, "drawing": hm_c.get("leg"), "ours": hm_o.get("leg"), "tol": 0.005,
                         "note": "the 3.5 at the top of the outer cavity"})
        rows.append({"item": "Web between a slot flank and the cavity flank", "tier": 2, "printed": None, "drawing": hm_c.get("fweb"), "ours": hm_o.get("fweb"), "tol": 0.05,
                     "note": f"drawn {hm_c.get('fweb', float('nan')):.3f}, not dimensioned on this page; ours is the series value 1.5 of data/series-common.csv, drawn 1.506 on the 4040 (S1 p.530) with the same slot flank as here "
                             f"(RULING E: not back-solved; sources.toml rows 5005 to 5007)"})
    if sp.void:
        nb = len(sp.bores)
        rows += [{"item": "Bore pitch (center to center)", "tier": 1, "printed": sp.pitch, "drawing": ((bores_d[-1][1] - bores_d[0][1]) / (nb - 1)) if len(bores_d) == nb else None,
                  "ours": ((bores_o[-1][1] - bores_o[0][1]) / (nb - 1)) if len(bores_o) == nb else None, "tol": 0.005,
                  "note": "the 10 / 20 / 10 dimension" if nb == 2 else f"the 10 / 20 / ... / 10 dimensions: the span of the {nb} bores over {nb - 1}"},
                 ({"item": "Leg (outer face to central cavity wall)", "tier": 1, "printed": 2.0, "drawing": (sp.w / 2 - v_c["hw"]) if v_c else None,
                   "ours": sp.w / 2 - v_o["hw"], "tol": 0.005, "note": "the 2 at the left leg: it fixes the cavity wall at +-8"} if sp.void_hw_printed else
                  {"item": "Central cavity width (wall to wall)", "tier": 2, "printed": None, "drawing": 2 * v_c["hw"] if v_c else None, "ours": 2 * v_o["hw"], "tol": 0.05,
                   "not_independent": True, "note": "drawn, not dimensioned; measured from this drawing" + ("; back-solved from the printed area on this profile (RULING D), see the notes" if sp.void.r == 0 else "")}),
                 {"item": "Central cavity wall length (shoulder to shoulder)", "tier": 2, "printed": None, "drawing": 2 * v_c["sh"] if v_c else None, "ours": 2 * v_o["sh"],
                  "tol": 0.05, "not_independent": True, "note": "drawn, not dimensioned; measured from this drawing (the wall runs between the shoulders%s)" % (f", the R{sp.void.r:g} rounds included" if sp.void.r else "") }]
    if s.groove_d and sp.groove_angle:
        rows += [{"item": "Slot-floor center groove depth", "tier": 1, "printed": s.groove_d, "drawing": c.get("groove_d"), "ours": o["groove_d"], "tol": 0.02,
                  "note": f"printed on the Slot Bottom Details ({groove_src(sp.key)[0]}): 0.3"},
                 {"item": "Slot-floor center groove width at the floor (from the printed 120 degrees)", "tier": 1,
                  "printed": round(2 * s.groove_d * math.tan(math.radians(sp.groove_angle / 2)), 4), "drawing": c.get("groove_w"), "ours": o["groove_w"], "tol": 0.02,
                  "difference": f"the section drawing draws a 0.6 wide groove (90 degrees); the printed 120 degrees is used (sources.toml row {GROOVE_ROW[sp.key]})",
                  "note": "2 x 0.3 x tan 60 from the printed depth and angle; the section drawing itself draws it 0.6 wide (90 degrees): see the notes"}]
    elif s.groove_d or (c and c.get("groove_d", 0) > 1e-3):
        rows += [{"item": "Slot-floor center groove depth", "tier": 2, "printed": None, "drawing": c.get("groove_d"), "ours": o["groove_d"], "tol": 0.02,
                  "not_independent": True, "note": "drawn, not dimensioned; measured from this drawing"},
                 {"item": "Slot-floor center groove width", "tier": 2, "printed": None, "drawing": c.get("groove_w"), "ours": o["groove_w"], "tol": 0.02,
                  "not_independent": True, "note": "drawn, not dimensioned; measured from this drawing"}]
    return rows

def independent(code, props, build):
    sp = ext.parse(code).spec
    if sp.mill_axis:
        return milled_independent(code, props, build)
    pub = sorted(sp.published_i); got = sorted((props["Iu"], props["Iv"]))
    rows = [{"item": "Sectional area, mm2", "published": sp.published_area, "ours": props["area"], "tol_pct": 0.3,
             "how": "exact integral over the built end face; the table prints 3 figures",
             **({"conflict": CONFLICTS[(sp.key, "area")]} if (sp.key, "area") in CONFLICTS else {})},
            {"item": "Second moment, smaller, mm4", "published": pub[0], "ours": got[0], "tol_pct": 1.0, "how": "exact integral about the centroid; 3 printed figures"},
            {"item": "Second moment, larger, mm4", "published": pub[1], "ours": got[1], "tol_pct": 1.0, "how": "exact integral about the centroid; 3 printed figures"}]
    if sp.series == 8 and (sp.key, "area") in CONFLICTS:
        rows[0]["tol_pct"] = 0.5 / sp.published_area * 100
        rows[0]["how"] = "exact integral over the built end face; the table prints whole mm2, and the gap is a declared conflict"
    rows[0]["rounding"] = 0.5                                   # the table prints whole mm2
    if sp.key in MOMENT_UNIT:                                   # half a unit of the last printed digit, where the profile records it
        for r, unit in zip(rows[1:3], MOMENT_UNIT[sp.key]):
            r["rounding"] = unit / 2
            r["how"] = f"exact integral about the centroid; printed to {len(str(int(r['published'] // unit)))} figures (+-{unit / 2:g})"
    for r, lab in zip(rows[1:3], ("smaller", "larger")):          # declared: the band is the printed rounding itself, so a stale declaration shows
        why = moment_conflict(sp.key, lab)
        if why:
            r.update(conflict=why, tol_pct=r["rounding"] / r["published"] * 100)
    pol = next((float(r[3]) for r in build["spec_rows"] if str(r[1]).startswith("polar moment")), None)
    if pol:
        prow = {"item": "Ix + Iy from SolidCraft's own inertia tensor, mm4", "published": sum(pub), "ours": pol, "tol_pct": 1.0,
                "how": "component.properties of the inserted part (a mesh integral)"}
        if sp.free and (sp.key, "moments") in CONFLICTS:      # the same declared conflict seen through SolidCraft's tensor (as the spec check's row)
            prow.update(conflict=CONFLICTS[(sp.key, "moments")], tol_pct=sum(MOMENT_UNIT[sp.key]) / 2 / sum(pub) * 100)
        elif sp.free and (moment_conflict(sp.key, "smaller") or moment_conflict(sp.key, "larger")):
            # the two moments are declared one by one above, so the tensor is held to the section's own Ix + Iy (as the spec check's row)
            prow.update(item="Ix + Iy from SolidCraft's own inertia tensor against the section's own moments, mm4", published=rows[1]["ours"] + rows[2]["ours"],
                        how="component.properties of the inserted part (a mesh integral) against the exact moments of the built section; the printed moments are declared above")
        rows.append(prow)
    return rows

# the sweep of RULING E (2, 3): the drawn-only dimension of the cavities, per profile that has it: (series-common row or own name, label, own to one profile)
SWEEP_ROWS = (("arm_hw", "arm half width", False), ("arm_r", "arm round", False), ("core_r", "core round", False), ("notch_deg", "bore opening (degrees)", False),
              ("notch_r", "opening round", False), ("web", "web at the slot flank", False), ("mweb", "web between the cavities", False),
              ("cham", "web-end chamfer", True), ("cav_r", "cavity round", True))
_SWEEP_FIELDS = {"4040": {"arm_hw": "cross.arm_hw", "arm_r": "cross.arm_r", "notch_deg": "cross.notch_deg", "notch_r": "cross.notch_r", "web": "cross.web"},
                 "4060": {"arm_hw": "hollow.arm_hw", "arm_r": "hollow.arm_r", "core_r": "hollow.core_r", "web": "hollow.fweb", "mweb": "hollow.mweb", "cham": "hollow.cham"},
                 "4080": {"core_r": "hollow.core_r", "notch_deg": "hollow.notch_deg", "notch_r": "hollow.notch_r", "web": "hollow.fweb", "mweb": "hollow.mweb", "cav_r": "hollow.cav_r"}}
_SWEEP_RANGE = {"arm_hw": (0.3, 4.5), "arm_r": (0.01, 2.0), "core_r": (0.01, 4.0), "notch_deg": (5.0, 70.0), "notch_r": (0.01, 2.5), "web": (0.3, 3.0),
                "mweb": (0.3, 3.0), "cham": (0.0, 4.0), "cav_r": (0.01, 3.0)}

def _with_field(p, field, v):
    import dataclasses
    kind, f = field.split(".")
    if kind == "hollow":
        return dataclasses.replace(p, hollow=dataclasses.replace(p.hollow, **{f: v}))
    c = dataclasses.replace(p.cross, **{f: v})
    if f in ("web", "arm_hw"):             # the cavity flank is placed from the web
        c = dataclasses.replace(c, flank_c=(c.bore_c - p.slot.floor_half) + (p.h / 2 - p.slot.depth) - c.web * math.sqrt(2))
    return dataclasses.replace(p, cross=c)

def _roots(p, field, lo, hi, target, n=140):
    def f(v):
        try: return pr.expected_area(_with_field(p, field, v)) - target
        except Exception: return None
    out = []; prev = None
    for i in range(n + 1):
        v = lo + (hi - lo) * i / n; d = f(v)
        if d is None: prev = None; continue
        if prev is not None and prev[1] * d <= 0:
            a, b, fa = prev[0], v, prev[1]
            for _ in range(45):
                m = (a + b) / 2; fm = f(m)
                if fm is None: break
                if fa * fm <= 0: b = m
                else: a, fa = m, fm
            out.append((a + b) / 2)
        prev = (v, d)
    return out

_SWEEPS = None
def shared_sweeps():
    """{row: {profile: (shift to the printed area, shift to the nearer band edge) or (None, None)}} for the drawn-only cavity dimensions of the
    4040, 4060 and 4080 (the smallest shift found; None when no value in a wide range reaches it)."""
    global _SWEEPS
    if _SWEEPS is None:
        out = {}
        for k, fields in _SWEEP_FIELDS.items():
            p = P[k]; pa = p.published_area; ours = pr.expected_area(p)
            edge = pa + _band(p) if ours > pa else pa - _band(p)
            for name, field in fields.items():
                v0 = eval_field(p, field); lo, hi = _SWEEP_RANGE[name]
                shifts = []
                for target in (pa, edge):
                    r = _roots(p, field, lo, hi, target)
                    shifts.append(min((x - v0 for x in r), key=abs) if r else None)
                out.setdefault(name, {})[k] = tuple(shifts)
        _SWEEPS = out
    return _SWEEPS

def eval_field(p, field):
    kind, f = field.split(".")
    return getattr(p.hollow if kind == "hollow" else p.cross, f)

def fmt_shift(v):
    a, b = v
    return (f"{a:+.3f}" if a is not None else "unreachable") + (f" ({b:+.3f})" if b is not None else " (unreachable)")

def _band(p):
    """The checker's band on the printed area: 0.3 %, never below half a unit of the printed digit (0.5 mm2)."""
    return max(0.003 * p.published_area, 0.5)

def _area_with(p, **kw):
    """Our exact area with some slot or section values changed (a one-off what-if; nothing is built from it)."""
    import dataclasses
    slot = dataclasses.replace(p.slot, **{k: v for k, v in kw.items() if k in ("d0", "floor_half", "groove_d", "groove_w", "tip_r", "depth")})
    other = {k: v for k, v in kw.items() if k in ("corner_r", "bores")}
    return pr.expected_area(dataclasses.replace(p, slot=slot, **other))

def floor_interval(p):
    """The slot floor half width f (d0 = f: the flank closes at 45 degrees) for which our area is inside the checker's band of the printed
    area, to 0.001 mm: (lo, hi), or None."""
    b = _band(p); ok = [f / 1000 for f in range(2700, 3100) if abs(_area_with(p, d0=f / 1000, floor_half=f / 1000) - p.published_area) <= b]
    return (min(ok), max(ok)) if ok else None

def systematic_causes():
    """Ours minus printed area (mm2) under each candidate systematic cause, one list per cause over the profiles in P (the systematic-cause test)."""
    out = {}
    cases = {"the old 90 degree groove (0.3 x 0.6)": lambda p: dict(groove_w=0.6),
             "no groove": lambda p: dict(groove_d=0.0, groove_w=0.0),
             "no lip-tip rounds": lambda p: dict(tip_r=0.0),
             "sharp outer corners": lambda p: dict(corner_r=0.0),
             "slot depth 6.2": lambda p: dict(depth=6.2)}
    for name, f in cases.items():
        out[name] = [_area_with(p, **f(p)) - p.published_area for p in P.values()]
    out["bores counted solid"] = [(pr.expected_area(p) - p.published_area + sum(math.pi * (d / 2) ** 2 for *_, d in p.bores)) if not p.cross else None for p in P.values()]
    return out

def systematic_text():
    t = systematic_causes(); ks = ", ".join(P)
    fm = lambda v: "n/a" if v is None else f"{v:+.2f}"
    parts = [f"{n} {' '.join(fm(v) for v in vs)}" for n, vs in t.items() if n not in ("bores counted solid", "slot depth 6.2")]
    bs = [v for v in t["bores counted solid"] if v is not None]; sd = t["slot depth 6.2"]
    parts.append(f"bores counted solid {min(bs):+.1f} to {max(bs):+.1f} (the four-bore 4040's bores belong to its cavity loop)")
    parts.append(f"slot depth 6.2 {max(sd):+.1f} to {min(sd):+.1f}")
    return (f"Systematic-cause test: ours minus printed area (mm2) for {ks} under each candidate cause: " + "; ".join(parts) + ". "
            f"With none of them do the seven agree, the gaps have both signs and each candidate moves all seven the same way, so no single cause (a shared drawing error, the groove, the rounds) explains them. "
            f"At the shared values: {' '.join(f'{pr.expected_area(p) - p.published_area:+.2f}' for p in P.values())}.")

def _drawn_slot(drw, sp):
    """The slot values read off the drawing ({} when there is no drawing)."""
    if not drw:
        return {}
    cx = -sp.slots["T"][0] if sp.slots.get("T") else 0.0
    lines = [tuple(map(tuple, p)) for k, p in drw["segments"] if k == "l"]
    return _slot([((a[0] - cx, a[1]), (b[0] - cx, b[1])) for a, b in lines], sp.h / 2)

def _fweb_needed(sp):
    """The web between a slot flank and the cavity flank that would make our area the printed one (the back-solve RULING E refuses), to 0.001."""
    lo, hi = 1.3, 1.8
    f = lambda w: pr.expected_area_with_fweb(sp, w) - sp.published_area
    for _ in range(40):
        m = (lo + hi) / 2
        if f(lo) * f(m) <= 0: hi = m
        else: lo = m
    return (lo + hi) / 2

BACKSOLVED_USED = {"45A20": 8.0, "30A20": 8.023}     # the values in data/shape.csv (status derived)
# the sweep behind each declared conflict (the same figures as data/conflicts.csv, which the checks quote): which drawn values were tried, how far, what was reached
CONFLICT_SWEEP = {
    "3030": "the slot floor half width is the only value of this section that is drawn and not printed (4.587, read to 0.001 mm): 4.577 would bring the area to the band, but every 6 series size shares it, "
            "so nothing is moved (RULING E). Without the printed groove the section is 332.35 mm2, inside the band.",
    "6090": "the shared web of the 6 series cavity (2.0 drawn) is the only value that moves the 6090's area enough: about 1.93 closes it (1.95 gives 1151.41 mm2, 1.9 gives 1147.61), but 1.95 takes the 6060 to 966.79 (-0.43 %) "
            "and the 3060 to 589.79 (-0.37 %), both outside their bands; every other cavity value is read from the vector outline to 0.003 mm, so nothing is moved (RULING E).",
    "100100": "the chamber's 354.5 mm of walls would have to move 0.64 mm everywhere to close the 227.38 mm2 gap, 2.1 times u = 0.30 mm (half the 0.595 mm drawn line width), so no one drawn-only value "
              "moved within u (ruling D) reaches the band 2036.9 to 2049.1, and the shared series values do not move for one profile (RULING E).",
    "404020": "the seven drawn-only dimensions (the diagonal wall and the walls of the two side channels) were each moved up to u = 0.165 mm (ruling D) and jointly; the area reaches 427.6 mm2 at best "
              "(band 428.5 to 429.5), but only with the moments lowered to about 65600 (band 66050 to 66150); the closest least-squares compromise of the area and moment bands leaves the area 1.56 mm2 above its band "
              "and the moments 106 mm4 below theirs. The printed 8, 2, 5-R1 and the shared slot and web values are not moved (ruling E).",
    "45A20": "the nine drawn-only dimensions (the slot face and cap distances, the wall, boss and flank positions) were each moved up to u = 0.165 mm and jointly; they lower the moments only at the cost of the area, "
             "and the closest compromise of the area and both moment bands (all nine at their bounds) leaves the area 0.41 mm2 below its band, Ix 62 mm4 above and Iy 29 mm4 above theirs. "
             "The printed 10, 20 and 45 degrees are followed; the 8.0 wall is already a ruling-D back-solve.",
    "R2020": "the five drawn-only dimensions of the cavity (the boss radius, the bore opening sides and the slot web positions) were each moved up to u = 0.165 mm and jointly; the area reaches 152.5 mm2 at best "
             "(band 152.5 to 153.5), and then the moments are 5546, 104 below their band (5650 to 5750); the closest compromise (all five at their bounds) leaves the moments 151 mm4 below it. "
             "The printed R15, the arc wall 1, O3.3 and the shared slot values are not moved. The printed mass 0.42 also disagrees with the page's own density group (153 x 2.69 = 0.412 kg/m).",
    # the 8 series (S37): one-at-a-time sweeps of each shared value that shapes the section, from the drawing's own values
    "84040": "each of the 3 shared drawn values that shape this section was moved alone toward the printed area band; every one needs more than its reading tolerance u (ruling D): lobe8 1 would move +0.106 mm (7.0 u); lobe_offset8 4.596 would move +0.961 mm (8.0 u); relief8 0.4 would move +0.544 mm (36.2 u). The shared values are not moved for one profile (RULING E), so nothing is moved.",
    "84080": "each of the 8 shared drawn values that shape this section was moved alone toward the printed area band; every one needs more than its reading tolerance u (ruling D): lobe8 1 would move +0.099 mm (6.6 u); lobe_offset8 4.596 would move +0.903 mm (7.5 u); narrow_skin8 3 would move -0.161 mm (10.7 u); narrow_chamber_flank8 12.893 would move +0.170 mm (11.3 u); chamber_neck8 7.5 would move +0.192 mm (12.8 u); chamber_roof8 12.5 would move +0.210 mm (14.0 u); relief8 0.4 would move +0.510 mm (34.0 u); chamber_round8 1 would move -3.117 mm (103.9 u). The shared values are not moved for one profile (RULING E), so nothing is moved.",
    "88080": "each of the 6 shared drawn values that shape this section was moved alone toward the printed area band; every one needs more than its reading tolerance u (ruling D): wide_chamber_flank8 27.033 would move +0.148 mm (9.8 u); bore_core_radius8 6 would move -0.310 mm (10.3 u); wide_skin8 2.5 would move -0.208 mm (13.8 u); chamber_neck8 7.5 would move +0.230 mm (15.3 u); bore_neck_line8 14.139 would move +0.599 mm (39.9 u); chamber_round8 1 would move -4.034 mm (134.5 u). The shared values are not moved for one profile (RULING E), so nothing is moved.",
    "840160": "each of the 8 shared drawn values that shape this section was moved alone toward the printed area band; every one needs more than its reading tolerance u (ruling D): lobe8 1 would move +0.075 mm (5.0 u); narrow_skin8 3 would move -0.081 mm (5.4 u); lobe_offset8 4.596 would move +0.686 mm (5.7 u); narrow_chamber_flank8 12.893 would move +0.086 mm (5.7 u); chamber_neck8 7.5 would move +0.097 mm (6.5 u); chamber_roof8 12.5 would move +0.106 mm (7.1 u); relief8 0.4 would move +0.388 mm (25.8 u); chamber_round8 1 would move -1.579 mm (52.6 u). The shared values are not moved for one profile (RULING E), so nothing is moved.",
    "880160": "each of the 13 shared drawn values that shape this section was moved alone toward the printed area band; every one needs more than its reading tolerance u (ruling D): chamber_roof8 12.5 would move +0.075 mm (5.0 u); end_chamber_inner_roof8 29.5 would move -0.089 mm (5.9 u); end_chamber_flank8 55.319 would move +0.094 mm (6.3 u); wall_52p5 52.5 would move +0.186 mm (12.4 u); wide_chamber_flank8 27.033 would move +0.188 mm (12.5 u); central_skin8 5 would move -0.191 mm (12.7 u); central_chamber_end8 27.5 would move +0.197 mm (13.1 u); end_chamber_inner_flank8 1.253 would move -0.239 mm (16.0 u); central_neck_edge8 27.322 would move +0.471 mm (31.4 u); central_chamber_flank8 7.321 would move -0.471 mm (31.4 u); shoulder_round8 3 would move +1.912 mm (127.5 u); chamber_round8 1 would move -7.153 mm (238.4 u); neck_round8 0.5 would move +5.818 mm (387.9 u). The shared values are not moved for one profile (RULING E), so nothing is moved.",
    "8808040": "each of the 12 shared drawn values that shape this section was moved alone toward the printed area band; every one needs more than its reading tolerance u (ruling D): lobe8 1 would move -0.020 mm (1.3 u); lobe_offset8 4.596 would move -0.181 mm (1.5 u); chamber_roof8 12.5 would move -0.031 mm (2.0 u); chamber_neck8 7.5 would move -0.036 mm (2.4 u); l_chamber_diagonal8 0.751 would move +0.046 mm (3.1 u); wide_skin8 2.5 would move +0.048 mm (3.2 u); wide_chamber_flank8 27.033 would move -0.051 mm (3.4 u); l_chamber_skin8 2.5 would move +0.081 mm (5.4 u); relief8 0.4 would move -0.102 mm (6.8 u); end_chamber_inner_flank8 1.253 would move +0.102 mm (6.8 u); chamber_round8 1 would move +0.581 mm (19.4 u); neck_round8 0.5 would move +16.811 mm (1120.8 u). The shared values are not moved for one profile (RULING E), so nothing is moved.",
    'E30300': '30300 independent scales: printed 30 gives 0.774600000 pt/mm; printed 300 gives 0.774633333 pt/mm (ratio 0.999956969). The complete 300 envelope is closed, with 22 interface slots, ten bores and nine chambers; no break or partial-view cut is present. All enclosed vector loops, deduplicated, are integrated below. Vector integrated area 2619.528906 mm2; scales from width/height 0.774600000/0.774633333 pt/mm. The chamber walls 2.6 inside the faces and 18 across are printed (S41 p.2728) and are not moved. chamber_round6efs: linear shifts A/Imin/Imax = +41.40u/+0.22u/-333.53u; at -u/+u A/Imin/Imax = 2596.093/272080.305/21087311.893 / 2613.456/273843.742/21201266.712. panel_chamber_neck6efs: linear shifts A/Imin/Imax = -7.74u/-0.04u/+67.98u; at -u/+u A/Imin/Imax = 2646.582/277909.861/21394350.577 / 2553.754/267327.920/20835226.954. panel_chamber_flank6efs: linear shifts A/Imin/Imax = -4.65u/-0.05u/+40.61u; at -u/+u A/Imin/Imax = 2679.928/276236.636/21597304.513 / 2525.231/268836.869/20661484.110. panel_roof_pitch6: linear shifts A/Imin/Imax = -21.96u/-19.29u/+190.73u; at -u/+u A/Imin/Imax = 2616.161/272814.506/21212040.429 / 2583.429/272794.711/21012774.308. panel_roof_radius6efs: linear shifts A/Imin/Imax = -19.66u/-14.40u/+170.78u; at -u/+u A/Imin/Imax = 2616.388/272814.567/21213420.259 / 2579.831/272788.056/20990875.567. relief300_side: linear shifts A/Imin/Imax = -5.35u/-0.20u/+38.04u; at -u/+u A/Imin/Imax = 2666.882/273626.219/21607661.948 / 2532.557/271747.409/20608416.337.',
}

DRAWN_AREA = {k: v.split(' (')[0] for k, v in {'5050': '856.24 (outer fill 1546.68 minus the chamber 495.26 and the four bore loops 195.18, 0.857 pt/mm)', '50100': '1598.30 (outer fill 3563.81 minus the three chambers 1965.51, 0.8625 pt/mm; the series slot outer is 15.3 larger)', '100100': '1815.24 (outer fill 8098.88 minus the chamber 6146.74 and four circles 136.9, 0.8615 pt/mm)', '606030': '857.29 (outer fill 1736.42 minus the two chambers 702.93, three bores 107.7 and five holes 68.5, 0.8333 pt/mm)'}.items()}   # the drawing's own filled area, mm2 (outer fill minus every chamber, bore and hole fill)
PRINTED_6 = {"60120": "the bosses between the bores 6 thick and 10 long (S41 p.2729)", "50100": "the 18 across the central chamber (S42 p.2731)",
             "606030": "the 2 at the ends of the two arms (S42 p.2730)"}          # cavity walls the 2019 US page prints
SECTION_6 = {
    "5050": ("the {w:g} x {h:g} section (four plain faces, each rounded R{r:g} at the corners)",
             "the central chamber (R6 cores about the four bores, walls at 4 from the center, 45 degree arms at the series web from the slot flanks) and the four bores' own loops (each a circle with three notches, the fourth side being the chamber's wall), read from the vector outline"),
    "50100": ("the {w:g} x {h:g} section (four plain faces, each rounded R{r:g} at the corners)",
              "the upper, central and lower chambers read from the vector outline (the upper and lower ones carry the keyhole bores)"),
    "100100": ("the {w:g} x {h:g} section (four plain faces, each rounded R{r:g} at the corners)",
               "the one large chamber read from the vector outline"),
    "606030": ("the L-shaped 60 x 60 section (six faces; the upper-left 30 x 30 quarter is missing, five outer corners rounded R{r:g} and the inside corner R0.3)",
               "the two chambers read from the vector outline"),
}

def free_notes(code, props, drw):
    """What a reader needs to know about a free section: what was printed, what was drawn, what was followed, what is declared."""
    e = ext.parse(code); sp = e.spec; s = sp.slot; dn = density(e.material, sp.page.split(' ', 1)[0])
    whose = ("pooled with the other 2014 pages that state this material (this page's printed mass of one decimal allows a wide range, so it moves nothing)"
             if sp.key == "3030" or sp.key.startswith("E") else "pooled with the other 2014 pages that state this material (S36: 2014 pages 2-573 to 2-577; a declared area conflict leaves a size out)" if sp.page.startswith("S36")
             else "as the group of this page's own figures")
    dens = (f"Density: the catalog prints none, so it is set per stated material ({e.type}: {e.material}), {whose}: {density_text(dn)}. "
            f"By it this shape weighs {props['area'] * dn.value / 1000:.3f} kg/m against the printed {sp.published_mass:g}.")
    if sp.key == "3030":
        n = [f"This section is built from the table data/shape.csv (src/free.py): the {sp.w:g} square (four plain faces, each rounded R{sp.corner_r:g} at the corners) with one slot "
             f"of the 6 series in each face (mouth {s.mouth:g}, lip {s.lip:g}, cavity {s.cavity:g}, depth {s.depth:g}, core {sp.core:g}), the O6.8 center bore and four O4.2 corner holes. "
             f"Printed on the drawing: every number just listed, the {sp.w:g} square, 4-R{sp.corner_r:g}, O6.8, 4-O4.2 and their 23.2 spacing. Drawn and not dimensioned: the slot floor half width "
             f"{s.floor_half:g} (the wall end {s.d0:g} follows from it) and the R{s.tip_r:g} lip-tip rounds, read from the vector outline to 0.001 mm (sources.toml row 7003). "
             f"Matching them again is not independent evidence; the independent evidence is the printed area, mass and moments (section 4), met without any back-solve; the area is a declared conflict, 0.28 mm2 below its band (row 7005).",
             "Printed beats drawn: the drawing puts the corner holes at +-11.625 (23.25 apart); the printed 23.2 is used (+-11.6, 0.025 off each center, inside u = 0.2385 mm; sources.toml row 7007).",
             dens]
    elif sp.key.startswith('E'):
        n = [f"EFS6 {sp.w:g} x {sp.h:g}: printed envelope, pitch, slot and O6.8 tapped bores; the printed chamber walls (2.6 inside the faces, 18 across; S41 p.2728) and named drawn necks, flanks, rounds and bore reliefs in series-common.csv, placed by chamber-design6efs.csv and src/efs6.py (sources rows 9101-9103). No back-solve.",
             "Rounds use one named radius for each feature. Drawn dimensions carry half-stroke uncertainty u; they are measured features, not printed guarantees. Integrated area, moments, independent vector distances and single-feature sweeps follow under this profile key.", dens, CONFLICT_SWEEP[sp.key]]
    elif sp.series == 8:
        n = [f"8 series section {sp.w:g} x {sp.h:g}, built from printed envelope and shared slot dimensions (sources.toml row 9001); chamber-design8.csv names tangent chamber constructions; series-common.csv holds their measured values and uncertainties (row 9002). No back-solve. Shared values live once in series-common.csv.",
             "The lip-tip rounds, slot-floor groove, chamber walls, bore reliefs and inner rounds are measured, not printed dimensions. Comparing them with the drawing again is not independent evidence. Printed product-table area, mass and moments remain independent checks; declared gaps are reported as CONFLICT.",
             "End tapping follows p.757 (row 9003): the 80160 taps four outer bores only. SolidCraft insertion and the drawing overlay still require validation.", dens]
    elif sp.series == 6:
        nsl = sum(1 for ed in pr.free_of(sp).frames)
        ncorner = len([b for b in sp.bores if b[2] < 5])
        shape6 = SECTION_6.get(sp.key, ("the {w:g} x {h:g} section (four plain faces, each rounded R{r:g} at the corners)", "the central cavity read from the vector outline (its walls, the R6 bore cores and the rounds)"))
        outline6 = shape6[0].format(w=sp.w, h=sp.h, r=sp.corner_r)
        nb6 = len(pr.tap_bores(sp)); nbores6 = len(sp.bores) + len(sp.loop_bores) - ncorner
        n = [f"This section is built from the table data/shape.csv (src/free.py): {outline6} with {nsl} slots "
             f"of the 6 series (mouth {s.mouth:g}, lip {s.lip:g}, cavity {s.cavity:g}, depth {s.depth:g}), {shape6[1]}, "
             f"{nbores6} O6.8 bores" + (" (each a keyhole in the cavity outline)" if sp.loop_bores and sp.key in ("6090", "60120", "50100") else "") + (f" and {ncorner} O4.2 corner holes" if ncorner else "") + f". Printed on the drawing: {PRINTED_6[sp.key] + ', ' if sp.key in PRINTED_6 else ''}the {sp.w:g} and {sp.h:g}, {5 if sp.key == "606030" else 4}-R{sp.corner_r:g}, O6.8 and the slot numbers just listed ({nb6} bores carry the end tapping, S2 p.757). Drawn and not dimensioned: the slot floor half width "
             f"{s.floor_half:g} (the wall end {s.d0:g} follows from it), the R{s.tip_r:g} lip-tip rounds, {("the O4.2 corner holes (their spacing along the section is printed: 53.25, 83.2 or 113.2; across it is 23.2 or 53.2), " if sp.key not in ("606030",) else "the corner holes sit at the printed 23.2 apart, 3.4 from the faces, ") if ncorner else ""}and {'every other' if sp.key in PRINTED_6 else 'every'} cavity wall, read from the vector outline to 0.001 mm "
             f"(sources.toml rows 7003, 7011, 7012, 7013). The cavity wall is the slot outline offset inward by the series web {sp.shape_web:g}. Matching them again is not independent evidence; the independent "
             f"evidence is the printed area, mass and moments (section 4).",
             dens] + ([f"The drawing's own filled area (outer fill minus every chamber, bore and hole fill at the drawing's pt/mm) is {DRAWN_AREA[sp.key]} mm2; ours {props['area']:.2f}; printed {sp.published_area:g}."] if sp.key in DRAWN_AREA else [])
    else:
        n = [f"This section is built from the table data/shape.csv (src/free.py): closed loops of lines (a normal angle and a distance from the bore axis or the square's center), "
             f"circle arcs and lines parallel to a slot flank at the shared 1.5 web, each junction rounded where the drawing rounds it. The slot is the series' shared one "
             f"(mouth {s.mouth:g}, lip {s.lip:g}, cavity {s.cavity:g}, depth {s.depth:g}, floor half width {s.floor_half:g}, R{s.tip_r:g} tips): the same numbers as the 2688 and 2014 pages, "
             f"drawn the same here (sources.toml row 6111). The cavity walls, bosses, flanks and rounds are measured from the drawing (tier 2), so matching them again is not independent evidence; "
             f"the independent evidence is the printed area and moments (section 4).",
             f"Lip-tip round R{s.tip_r:g}: printed on the page's slot detail.",
             dens]
    if sp.key in BACKSOLVED:
        what, u, reading, rows = BACKSOLVED[sp.key]
        n.append(f"RULING (D): the {what} is back-solved from the printed area within the drawing's uncertainty (+-{u:g} mm, half the drawn line width): the drawing reads {reading:g} "
                 f"(sources.toml rows {rows}). It is a fit to the printed area, not a measurement.")
    if sp.key in ("30A20", "45A20"):
        n.append("Printed beats drawn: the drawing puts the base face about 0.5 mm farther from the bore than the printed 10, and the second bore 0.5 mm higher than the printed (8.26) / (7.1); "
                 "the printed numbers are followed, so the outline distance to the drawing shows that offset. The 30A drawing shows 25.4 degrees between the slot faces where 30 is printed: the printed 30 is used.")
    if sp.key in BACKSOLVED:
        what, u, reading, _ = BACKSOLVED[sp.key]; used = BACKSOLVED_USED[sp.key]
        n.append(f"Ruling-D back-solve in numbers: drawn {reading:g}, used {used:g}, moved {abs(reading - used):.3f} mm against u = {u:g} mm (inside it), so the back-solve accounts for "
                 f"{abs(reading - used):.3f} mm of the outline distance to the drawing at that face; the rest is the printed-beats-drawn offset below.")
    if sp.key in ("30A20", "45A20"):
        n.append("The printed labels that win over the drawing on this shape: the printed 10 mm from the base face to the bore axis (the drawing sits about 0.5 mm off it)"
                 + (" and the printed 30 degrees between the slot faces (the drawing shows 25.4)" if sp.key == "30A20" else " and the printed 45 degrees") + ". "
                 "The outline rows of this proof stay OUTSIDE by that offset and are not tuned.")
    ix, iy = sorted((props["Iu"], props["Iv"]))
    pubs = {"area": ("Sectional area", sp.published_area, props["area"], "mm2"), "mass": ("Mass", sp.published_mass, props["area"] * dn.value / 1000, "kg/m"),
            "smaller": ("Smaller second moment", sorted(sp.published_i)[0], ix, "mm4"), "larger": ("Larger second moment", sorted(sp.published_i)[1], iy, "mm4")}
    for row in ("area", "mass", "smaller", "larger"):
        if (mass_conflict(sp.key, e.material) if row == "mass" else (sp.key, "moments" if row in ("smaller", "larger") else row) in CONFLICTS):
            lab, v, o, unit = pubs[row]
            n.append(f"Declared conflict, {lab.lower()}: vendor {v:g} {unit}, ours {o:.4g} {unit}, {(o - v) / v * 100:+.2f} %.")
    if (sp.key, "area") in CONFLICTS or (sp.key, "moments") in CONFLICTS:
        n.append("Single-feature sensitivity evidence: " + CONFLICT_SWEEP[sp.key])
    for row in ("area", "mass", "moments"):
        if (mass_conflict(sp.key, e.material) if row == "mass" else (sp.key, row) in CONFLICTS):
            n.append(f"SOURCE CONFLICT, {row} (declared in data/conflicts.csv, shown as CONFLICT, never counted as a match): {CONFLICTS[(sp.key, row)]}")
    if s.groove_d and sp.groove_angle:
        n.append(f"Slot-floor center groove: {groove_src(sp.key)[1] or 'the page'} prints its depth ({s.groove_d:g}) and its angle ({sp.groove_angle:g} degrees included) on the Slot Bottom Details, so the width at the floor "
                 f"({s.groove_w:.4f}) is derived. {_groove_drawn(sp)[0].upper()}{_groove_drawn(sp)[1:]}: the printed values are used (sources.toml row {GROOVE_ROW[sp.key]})."
                 + (f" The EFS form has one more groove either side, centered {s.side_at:g} from the center line at {s.side_angle:g} degrees (printed); their depth {s.side_d:g} and the flat between the grooves are read from that detail." if s.side_d else ""))
    if sp.key == "R404020":
        n.append("Wrench access holes are not offered on this profile (S3 p.759 prints a dash), so none is modeled. "
                 f"End tapping is M5 depth 15 on the ringed bore(s), from the 2014 table (S2); the 2019 alteration pages (P.2862) are not available to confirm it.")
    elif sp.series == 6:
        n.append("Wrench access holes (S3 p.759 lists the 6 series with a hole diameter of 5 or 8) are valid alterations; the generator refuses them as not modeled here, so nothing checks a hole"
                 + (" (the V and P codes of this size carry a dash on p.2-760 and are refused as not offered)" if sp.key in ("50100", "E30300") else "") + ". "
                 f"End tapping is {sp.tap[0]} depth {sp.tap[1]:g} on the {len(sp.tapped)} O6.8 bore(s) only, from the 2014 table (S2 p.757)" + ("; the four corner holes are not tapped" if any(b[2] < 5 for b in sp.bores) else "") + " (sources.toml rows 7006, 7015).")
    else:
        n.append(f"Wrench access holes (S3 p.759) are valid alterations on the {sp.series} series; the generator refuses them as not modeled here, so nothing checks a hole."
                 + (" The V and P codes of this size carry a dash on p.2-760 and are refused as not offered." if sp.key == "880160" else "")
                 + (" End tapping is M4 depth 12 on the ringed O3.3 bore, from the 2014 table (S2 p.757)." if sp.key == "R2020" else
                    " End tapping is M5 depth 15 on the ringed bore(s), from the 2014 table (S2); the 2019 alteration pages (P.2862) are not available to confirm it."))
    n.append("The catalog prints no section modulus: the Z values above have nothing to be checked against.")
    return n

def notes(code, props, drw):
    if ext.parse(code).spec.mill_axis:
        return milled_notes(code, props, drw)
    if ext.parse(code).spec.free:
        return free_notes(code, props, drw)
    e = ext.parse(code); sp = e.spec; s = sp.slot; dn = density(e.material, sp.page.split(' ', 1)[0])
    conflict = (sp.key, "area") in CONFLICTS
    read = _drawn_slot(drw, sp)
    got = read.get("floor_half") if read else None
    first = (f"Cavity wall end ({s.d0:g}) and slot floor half width ({s.floor_half:g}) are not printed and are one value (the 45 degree flank closes on the printed cavity {s.cavity:g} and depth {s.depth:g}). "
             f"They are the series value of data/series-common.csv (RULING E): one value for all seven profiles, read from their drawings to 0.01 mm (this drawing reads {got:.3f}) "
             f"when the generator was written, so matching it again is not independent evidence. No profile may move it alone: the 2020 once did (a RULING D back-solve to 2.90, removed). "
             f"The area band shows why no value fits all: the floor half width that keeps each profile's area inside its band (0.3 %, never below 0.5 mm2) is "
             + "; ".join(f"{k} {iv[0]:.3f} to {iv[1]:.3f}" if iv else f"{k} none" for k, iv in ((k, floor_interval(p)) for k, p in P.items()))
             + f". The 2020 needs at most {floor_interval(P['2020'])[1]:.3f}, the 2060 and 2080 at least {floor_interval(P['2060'])[0]:.3f} and {floor_interval(P['2080'])[0]:.3f}: they pull in opposite directions, so by RULING E 3 the error is not in the floor.") if got else (
             f"Cavity wall end ({s.d0:g}) and slot floor half width ({s.floor_half:g}) are not printed: the series value of data/series-common.csv (RULING E), read from the drawings when the generator was written, so matching it again is not independent evidence.")
    n = [first,
         f"Lip-tip round R{s.tip_r:g}: not sized on this page; R0.3 is measured from the arcs of the 2020 drawing, S1 p.529 (sources.toml row 13).",
         f"Density: the catalog prints none (searched: the extrusion pages, technical pages 2-753 to 2-761, selection pages "
         f"2-513 to 2-525, the metal table), so it is set per stated material ({e.type}: {e.material}): {density_text(dn)}. "
         f"It comes from the printed masses and areas, so the mass per meter is a check of our area against the printed area, not "
         f"independent evidence, and is not in section 4: by it, this profile weighs {props['area'] * dn.value / 1000:.3f} kg/m against "
         f"the printed {sp.published_mass:g}."]
    if s.groove_d and sp.groove_angle:
        ns = sum(len(v) for v in sp.slots.values())
        cut = ns * s.groove_d * s.groove_w / 2; cut90 = ns * s.groove_d * 0.6 / 2
        gsrc, gpage = groove_src(sp.key)
        lw = drw["stroke_mm"] if drw else float("nan")
        where = (f"the page prints its depth ({s.groove_d:g}) and its angle ({sp.groove_angle:g} degrees included) on the Slot Bottom Details" if not gpage else
                 f"this 2014 page prints no angle, but the {gpage} Slot Bottom Details ({gsrc}, \"Common to All Series\", same table values) print the depth ({s.groove_d:g}) and the angle ({sp.groove_angle:g} degrees included)")
        n.append(f"Slot-floor center groove: {where}, so the width at the "
                 f"floor ({s.groove_w:.4f}) is derived and the groove is tier 1. The section drawing on this page draws it 0.3 deep and 0.6 wide (90 degrees; the drawing column above): "
                 f"{(s.groove_w - 0.6) / 2:.2f} mm per side, {(s.groove_w - 0.6) / 2 / lw:.1f} line widths of this drawing ({lw:.2f} mm), so the outline distance can hardly tell the two apart. "
                 f"The printed values are used (a printed number beats a measured one; sources.toml row {GROOVE_ROW[sp.key]}). "
                 f"Over the {ns} slots it removes {cut:.2f} mm2 of section ({cut90:.2f} mm2 for the 0.6 wide groove).")
        pa, a = sp.published_area, props["area"]
        n.append(f"Area: ours {a:.2f} mm2 against the printed {pa:g} (the table prints a whole number, so {pa - 0.5:g} to {pa + 0.5:g}): {a - pa:+.2f} mm2, {(a / pa - 1) * 100:+.2f} %. "
                 f"That is {'inside' if abs(a - pa) <= 0.5 else 'outside'} the printed rounding and {'inside' if abs(a - pa) <= max(0.003 * pa, 0.5) else 'OUTSIDE'} the checker's 0.3 % band ({max(0.003 * pa, 0.5):.2f} mm2), the band used for every printed area here. "
                 f"Without the groove the section would be {a + cut:.2f} mm2, {'further from' if abs(a + cut - pa) > abs(a - pa) else 'nearer to'} the printed value.")
    elif s.groove_d:
        cut = sum(len(v) for v in sp.slots.values()) * s.groove_d * s.groove_w / 2
        n.append(f"Slot-floor center groove ({s.groove_d:g} deep x {s.groove_w:g} wide): drawn but not dimensioned; modeled from the drawing's scale and marked so in the part text. It removes {cut:.2f} mm2 of section.")
        pa, a = sp.published_area, props["area"]
        lo, hi = pa - 0.5, pa + 0.5            # the table prints the area as a whole number: 183 means 182.5 to 183.5
        if not lo <= a <= hi:
            inside = lo <= a + cut <= hi
            n.append(f"The independent area moved the wrong way with the groove: the catalog prints {pa:g} mm2, a whole number, so it "
                     f"means {lo:g} to {hi:g}. Without the groove the section is {a + cut:.2f} mm2 ({'inside' if inside else 'outside'} that range); "
                     f"with it, {a:.2f} mm2, just outside. This is evidence that MISUMI's printed area may not include the groove, or that "
                     f"the groove is smaller than the drawing shows. The groove stays modeled (a drawn feature is taken from the drawing's "
                     f"scale and marked){'' if conflict else ', and the area is still within the 0.3 % band used for every printed area'}.")
    if sp.cross:
        c = sp.cross
        n.append(f"Central cavity between the four bore cores: one closed inner loop, with the four O{2 * c.bore_r:g} bores part of it (each bore is open toward the center over "
                 f"{2 * c.notch_deg:g} degrees, so there are no separate bore circles in the section). Printed: the walls at +-{c.wall:g} (the 6 / 8 / 12 / 8 / 6 chain), the lip {s.lip:g} over the arm tip, "
                 f"and the web {c.web:g} between a slot flank and the cavity flank (which places the 45 degree flank). Drawn but not dimensioned, so measured from this drawing and marked so in "
                 f"the part text: the arm's half width {c.arm_hw:g} at its tip, the bore openings (half angle {c.notch_deg:g} degrees about the diagonal, the two sides straight and radial from the "
                 f"bore center), the R{c.notch_r:g} where those sides meet the core faces, and the R{c.arm_r:g} on the arm tip corners. These values were read from this drawing when the generator "
                 f"was written, so matching it again is not independent evidence: the independent evidence is the published area and the moments of inertia.")
        n.append(f"The catalog prints lx = ly = {sp.published_i[0]:g} mm4: both are compared with ours.")
        if conflict:
            ea = pr.expected_area(sp); pa = sp.published_area; mi = sum(sp.published_i)
            r0 = pr.nearest_material_r(sp); da = props["area"] - (pa + 0.5)
            jo = props["Iu"] + props["Iv"]; slack = jo - (mi - 100.0)
            n.append(f"SOURCE CONFLICT (declared in data/conflicts.csv, shown as CONFLICT, never counted as a match): the catalog's printed area {pa:g} mm2 "
                     f"cannot be reached with its printed dimensions and its printed moments. The check, which anyone can redo: "
                     f"(1) ours is {props['area']:.2f} mm2 (exact: {ea:.2f}) with Ix + Iy = {jo:.0f} mm4; the printed {sp.published_i[0]:g} each mean "
                     f"{mi - 100:.0f} to {mi + 100:.0f} for the sum (3 figures, half a unit each). "
                     f"(2) Reaching the printed area (at most {pa + 0.5:g}) takes out at least {da:.2f} mm2, while "
                     + (f"Ix + Iy may drop by at most {slack:.0f}. " if slack > 0 else f"ours is already {-slack:.0f} mm4 below the lowest sum the printed moments allow, so Ix + Iy may not drop at all. ") +
                     f"(3) No material lies nearer the center than {r0:.2f} mm (the central loop, which carries the printed walls at +-{sp.cross.wall:g}), so "
                     f"taking out {da:.2f} mm2 anywhere lowers Ix + Iy by at least {da:.2f} x {r0:.2f}^2 = {da * r0 ** 2:.0f} mm4, "
                     + (f"{da * r0 ** 2 / slack:.1f} times what the printed moments allow. " if slack > 0 else "when they allow no drop. ") +
                     f"(4) So no section with the printed dimensions has both the printed area and the printed moments, unless material also goes back "
                     f"in further out, which would move printed outer dimensions. Ours follows the drawing (see the outline distance); its moments "
                     f"({props['Iu']:.0f} and {props['Iv']:.0f}, {(props['Iu'] / sp.published_i[0] - 1) * 100:+.2f} %) are inside the checker's 1 % band but "
                     f"{sp.published_i[0] - MOMENT_UNIT[sp.key][0] / 2 - max(props['Iu'], props['Iv']):.0f} mm4 below the printed rounding ({sp.published_i[0] - MOMENT_UNIT[sp.key][0] / 2:g} to {sp.published_i[0] + MOMENT_UNIT[sp.key][0] / 2:g}), "
                     f"so they are declared in the same conflict (data/conflicts.csv) and shown as CONFLICT, not as a match. The printed mass {sp.published_mass:g} kg/m agrees with the printed area "
                     f"({sp.published_mass / pa * 1e3:.2f} g/cm3), so the mass row is in conflict for the same reason. Nothing was changed to make a row pass.")
            n.append(f"This profile is left out of the density back-solve: its printed area contradicts its own printed moments (above), so it cannot "
                     f"say anything about the density.")
    if conflict and not sp.cross:
        ea = pr.expected_area(sp); pa = sp.published_area
        n.append(f"SOURCE CONFLICT (declared in data/conflicts.csv, shown as CONFLICT, never counted as a match): the catalog's printed area {pa:g} mm2 is not met by the section of the printed dimensions and the series values: "
                 f"ours is {props['area']:.2f} mm2 (exact: {ea:.2f}), {ea - pa:+.2f} against the printed value (the printed rounding is {pa - 0.5:g} to {pa + 0.5:g}, the checker's band {pa - _band(sp):.2f} to {pa + _band(sp):.2f}). "
                 f"The declaration: " + CONFLICTS[(sp.key, "area")])
        if sp.key == "2020":
            n.append(f"What this declaration rests on, said plainly: the printed dimensions plus the shared series values give {ea:.2f} mm2; the moments agree with the printed ones "
                     f"({props['Iu']:.0f} against {sp.published_i[0]:g}, inside the printed rounding +-{MOMENT_UNIT[sp.key][0] / 2:g}); this profile has no drawn dimension of its own to fit; and no joint value of the slot floor serves it and the 2060 and 2080 (above). "
                     f"The 4040's argument, that all material lies too far from the center for the moments to allow the missing area, does not hold here: {abs(ea - pa):.2f} mm2 could be added near the center without moving the moments beyond their rounding, "
                     f"so the printed area and the printed moments are not shown to contradict each other. What is shown is that this section, built from what the page prints and what the series shares, is {abs(ea - pa):.2f} mm2 short of the printed area, "
                     f"that no single value reached by fitting (a floor, the groove, the rounds, the corners) closes it for all seven profiles, and that the shared floor is not the 2020's to move. " + systematic_text())
        n.append(f"This profile is left out of the density back-solve (data/materials.csv): its printed area is declared in conflict, so it cannot say anything about the density.")
    if sp.void:
        v = sp.void
        cav = f"Each of the {len(sp.void_at)} central cavities between the bore cores" if len(sp.void_at) > 1 else "Central cavity between the two bore cores"
        wall = (f"half width {v.hw:g} (printed: the leg 2 outside it)" if sp.void_hw_printed else f"half width {v.hw:g}")
        rtxt = f"R{v.r:g} on its eight shoulder corners" if v.r else "no rounds on its corners (the drawing shows them sharp)"
        n.append(f"{cav} ({wall}, walls between +-{v.sh:g}, {rtxt}, 45 degree flanks): {'the shoulders and rounds are ' if sp.void_hw_printed else ''}drawn but "
                 f"not dimensioned; modeled from the drawing's scale and marked so in the part text. Its roof and floor ({v.hh:g} from {'its' if len(sp.void_at) > 1 else 'the'} center line) follow from the printed "
                 f"bore pitch {sp.pitch:g} and core {sp.core:g}. These values were read from this drawing when the generator was written, so matching it again is not independent "
                 f"evidence: the independent evidence is the published area and the moments of inertia, and the cavit{'ies remove' if len(sp.void_at) > 1 else 'y removes'} about {len(sp.void_at) * abs(pr._shoelace([(x, y) for x, y, _ in pr.void_outline(sp)])):.0f} mm2 "
                 f"of the section, so they would not agree if it were wrong.")
        n.append(f"The catalog prints lx = {min(sp.published_i):g} and ly = {max(sp.published_i):g} mm4 without saying which axis is which, so the smaller and the larger are "
                 "compared with the smaller and the larger of ours.")
    if sp.void_hw_printed or sp.hollow:
        got = sorted((props["Iu"], props["Iv"])); pub = sorted(sp.published_i); pa, a = sp.published_area, props["area"]
        xm = sp.w / 2
        rd = [u / 2 for u in MOMENT_UNIT[sp.key]]      # half a unit of the last printed digit (the smaller and the larger, in step with `pub`)
        txt = [f"{lab} moment {g_:.0f} against {p_:g} ({(g_ / p_ - 1) * 100:+.2f} %, {'inside the printed rounding' if abs(g_ - p_) <= r_ else format(abs(g_ - p_) - r_, '.0f') + ' beyond the printed rounding'} of +-{r_:g})"
               for lab, g_, p_, r_ in zip(("smaller", "larger"), got, pub, rd)]
        n.append("Section properties against the table's rounding: " + "; ".join(txt) + (". The declared source conflict (above) covers the area" + (" and the mass" if mass_conflict(sp.key, e.material) else "")
                 + "; each moment beyond its printed rounding is declared with it, the other is not." if conflict else
                 ". Every row is inside the checker's bands (area 0.3 %, moments 1 %), which is what counts as matching here (as for the 2014 profiles)."))
        dA, dI = a - (pa + 0.5), got[0] - (pub[0] + rd[0])
        if dA > 0 and dI > 0 and not conflict:
            n.append(f"Why this is not declared a source conflict, and how near it is: ours lies above the printed rounding in the area ({dA:.2f} mm2 beyond {pa + 0.5:g}) and in the smaller moment ({dI:.0f} mm4 beyond {pub[0] + rd[0]:g}) together, while each is inside its band. "
                     f"Material taken out lowers the smaller moment by at most {xm * xm:g} per mm2 (the outer face at x = {xm:g} is the farthest material), so closing the moment needs at least {dI / xm ** 2:.2f} mm2 out of the outer faces, "
                     f"which are printed dimensions, while the area may fall by at most {a - (pa - 0.5):.2f} mm2 and still be inside its rounding. No drawn-only feature does it alone (swept one at a time: sources.toml row 4007). Nothing was changed.")
    if sp.hollow:
        hl = sp.hollow
        if hl.kind == "two":
            n.append(f"Two closed cavities between the bore cores (one above the {hl.mweb:g} web, one below). Printed: the core {sp.core:g} x {sp.core:g} about each bore, the web {hl.mweb:g} between the cavities and the lip {s.lip:g} over the arm. "
                     f"Drawn but not dimensioned, so measured from this drawing and marked so in the part text: the arm half width {hl.arm_hw:g} with its R{hl.arm_r:g} rounds, the R{hl.core_r:g} on the inner corner of each core, and the {hl.cham:g} chamfer on each end of the web.")
        else:
            n.append(f"Three closed cavities: an outer one at each end and a central one holding the four middle bores (O{sp.bores[0][2]:g}, each open into the cavity over its {2 * hl.notch_deg:g} degree sides with R{hl.notch_r:g} rounds). Printed: the core {sp.core:g} x {sp.core:g} about each bore "
                     f"and the leg {hl.leg:g}. Drawn but not dimensioned, so measured from this drawing and marked so in the part text: the web {hl.mweb:g} between the cavities, the R{hl.cav_r:g} on the cavity corners, the R{hl.core_r:g} on the inner corner of each core and the bore openings.")
        w4040 = pr.P["4040"].cross.web; e60, e80 = pr.expected_area_with_fweb(P["4060"], 1.5) - P["4060"].published_area, pr.expected_area_with_fweb(P["4080"], 1.5) - P["4080"].published_area
        n.append(f"Web between a slot flank and the cavity flank: {hl.fweb:g}, the series value of data/series-common.csv (RULING E): {w4040:g} on the 4040 too (drawn 1.506, S1 p.530), drawn 1.500 on this page and on the other two profiles that have it. "
                 f"It was once back-solved per profile from the printed area, to {_fweb_needed(P['4060']):.3f} on the 4060 and {_fweb_needed(P['4080']):.3f} on the 4080; that is refused now: a shared value may not move for one profile alone, "
                 f"and the two pull in opposite directions (at 1.5 the 4060 is {e60:+.2f} mm2, {e60 / P['4060'].published_area * 100:+.2f} %, and the 4080 {e80:+.2f} mm2, {e80 / P['4080'].published_area * 100:+.2f} %), "
                 f"which by RULING E 3 says the error is not in this web. The same holds for the other shared cavity dimensions (sweep below). "
                 f"The arm half width, the arm and core rounds, the web between the cavities and the bore openings are series values too, shared with the 4040 / 4060 / 4080 as listed in data/series-common.csv.")
        if conflict:
            sw = shared_sweeps()
            u_ = 0.209
            lines = []
            for name, label, own in SWEEP_ROWS:
                vals = {k: sw[name][k] for k in sw[name]}
                lines.append(f"{label}: " + ", ".join(f"{k} {fmt_shift(v)}" for k, v in vals.items()) + (" (this profile's own)" if own else ""))
            n.append(f"Sweep (RULING E 2 and 3): each drawn-only dimension moved alone, the rest as built, until our area equals the printed one (and, in brackets, the nearer edge of the checker's 0.3 % band); "
                     f"the drawing's uncertainty is u = {u_:g} mm (half the 0.418 mm line width; the angle of an opening 1.3 degrees at its 8.9 mm side). " + "; ".join(lines) +
                     f". Two profiles needing a shared value to move in opposite directions (the arm half width, the core round, the web between the cavities, the web at the slot flank) is evidence the error is not in that value; "
                     f"none of the profile's own values reaches the printed area within u. Hence the declared conflict. " + systematic_text())
    if sp.pocket:
        pk = sp.pocket; lb = sp.lobes
        n.append(f"Corner hollows and lobed bore: the printed values are the overall {sp.w:g} x {sp.h:g}, the 6 / 12 slot chain, the 13 core, the O{sp.bores[0][2]:g} bore and the 4-R{sp.corner_r:g} corners. "
                 f"Everything else in the four corner hollows (skin {pk.skin:g}, outer round R{pk.ro:g}, lobe-tip rounds R{pk.rl:g}, wing line x + y = {pk.wing:g}, arm half width {pk.hw:g} with a semicircular end R{pk.hw:g} whose center is {pk.cap:g} "
                 f"along each axis) and in the bore (four lobes R{lb.r:g} at {lb.d:g} from the bore axis, necks {lb.w:g} either side of the diagonal) is drawn but not dimensioned: measured from the vertex coordinates of the two drawings "
                 f"(sources.toml rows 6003 and 6004), one value for both profiles because they are drawn the same; the model is centered on the outline (the drawn bore center is 0.16 mm off, drawing noise). "
                 f"Matching the drawing again is not independent evidence: the independent evidence is the published area and moments.")
        if sp.void:
            v = sp.void
            n.append(f"2550 central cavity: roof and floor at +-{v.hh:g} (the slot floor less the printed core {sp.core:g}), roof half width {v.fh:g}, 45 degree chamfers, shoulder height {v.sh:g} (as drawn), walls at +-{v.hw:g}, no rounds (drawn sharp). "
                     f"RULING (D) on the area: with every drawn value the section is 504.68 mm2, +0.334 % of the printed {sp.published_area:g}, just outside the 0.3 % band. Re-measured at 0.001 mm it stays. Back-solved: ONE value drawn on this profile alone, the cavity half width, drawn 11.2, used {v.hw:g} "
                     f"(a shift of {v.hw - 11.2:+.3f} mm against u = 0.224 mm, half the 0.567 pt line at 1.2644 pt/mm: {(v.hw - 11.2) / 0.224:.2f} u), so the area meets the printed {sp.published_area:g}: ours is {props['area']:.3f} mm2, mass {props['area'] * dn.value / 1000:.4f} kg/m against the printed {sp.published_mass:g}, "
                     f"moments {min(props['Iu'], props['Iv']):.0f} and {max(props['Iu'], props['Iv']):.0f} against {min(sp.published_i):g} and {max(sp.published_i):g} (inside the 1 % band, beyond the printed rounding). The drawn cavity width line (22.399) then reads {2 * (v.hw - 11.2):.3f} off ours, inside u. "
                     f"Why not another value: the shoulder height would need +0.164 and draws the cavity wall 0.330 off (1.5 u); +0.017 only reaches the band edge (504.51), not the printed value; the roof half width needs +0.525, beyond u; the corner hollows, lobes and slot are shared and are not moved for one profile (RULING E). "
                     f"This is a fit to the printed area, not a measurement (sources.toml row 6006); no conflict is declared.")
        else:
            pa = sp.published_area; mi = sum(sp.published_i); r0 = 3.4; da = pa - 0.5 - props["area"]; jo = props["Iu"] + props["Iv"]
            n.append(f"SOURCE CONFLICT (declared in data/conflicts.csv, sources.toml rows 6005 to 6007; shown as CONFLICT, never counted as a match), after RULING (D): (1) the drawing re-measured at 0.001 mm gives {props['area']:.2f} mm2, "
                     f"{(props['area'] / pa - 1) * 100:+.1f} % of the printed {pa:g}; (2) reaching {pa - 0.5:g} takes {da:.2f} mm2 more material, and no material lies nearer the center than the bore wall at {r0:g} mm, so Ix + Iy would rise by at least "
                     f"{da:.2f} x {r0:g}^2 = {da * r0 ** 2:.0f} mm4, while ours ({jo:.0f}) is already {jo - (mi + 100):.0f} above the highest sum the printed {sp.published_i[0]:g} each allow ({mi + 100:g}); "
                     f"(3) no single drawn-only dimension closes it within u = 0.225 mm (half the 0.450 mm line; the nearest, the skin, needs +0.48 mm), and the shared slot floor half width ({s.floor_half:g}, one value on every profile) is not moved for one profile. "
                     f"The printed mass {sp.published_mass:g} kg/m belongs to about 299 mm2, not to {pa:g} (0.867 kg/m): it is nearer ours ({props['area'] * dn.value / 1000:.4f} kg/m at {dn.value:g}) but 0.0058 above its own rounding, so it is declared with the area. "
                     f"Our moments ({props['Iu']:.0f}) are {props['Iu'] - (sp.published_i[0] + 50):.0f} mm4 above the printed rounding and are declared with it. Nothing was changed to make a row pass.")
            n.append("This profile is left out of the density back-solve: its printed area contradicts its own printed moments, so it cannot say anything about the density.")
    if not sp.wrench_modelled:
        n.append("Wrench access holes (S3 p.759) are valid alterations on this profile; the generator refuses them as not modeled, so nothing here checks a hole.")
    tips_x = [-o + sg * s.mouth / 2 for o in sp.slots.get("T", [0.0]) for sg in (1, -1)]
    if drw and not [1 for k, p in drw["segments"] if k == "c" and abs(max(p[0][1], p[3][1]) - sp.h / 2) < 0.05 and min(abs(p[0][0] - tx) for tx in tips_x) < 0.5]:
        n.append(f"This drawing shows the lip tips sharp, with no arc at the slot mouth; the model rounds them with R{s.tip_r:g} as the 2020 drawing shows for the 5 series. "
                 f"The rounds move the outline by at most {s.tip_r * (2 ** 0.5 - 1):.3f} mm at each of the {2 * sum(len(v) for v in sp.slots.values())} tips (under half the drawing's line width) and take {2 * sum(len(v) for v in sp.slots.values()) * s.tip_r ** 2 * (1 - math.pi / 4):.2f} mm2 of section.")
    if sp.key == "2080":
        s40, s60, s80 = (min(P[k].published_i) for k in ("2040", "2060", "2080"))
        n.append(f"The smaller moment is about the long axis, so each added 20 mm cell adds the same amount. The catalog's own values step "
                 f"{s40:g} (2040) -> {s60:g} (2060) -> {s80:g} (2080), i.e. {s60 - s40:+g} then {s80 - s60:+g}; ours step by the same amount each time. "
                 f"A 2080 value consistent with the catalog's own 2040 and 2060 is about {2 * s60 - s40:g}, which is why ours sits at "
                 f"{(min(props['Iu'], props['Iv']) / s80 - 1) * 100:+.2f} % of the printed {s80:g} (inside the 1 % band; nothing was changed for it).")
    n.append("The catalog prints no section modulus: the Z values above have nothing to be checked against.")
    return n


# ---- the milled HFSP5 (S35 p.2690) ---------------------------------------------------------------------------------------------------------
def _milled_frame(sp):
    """The frame ((center of the slot on its nominal face), outward normal, travel direction) of the first slot that opens on a milled face."""
    if sp.free:
        for sid in sorted(pr.free_of(sp).frames):
            (cx, cy), n, t, _ = pr.free_of(sp).frames[sid]
            if (sp.mill_axis == "Z" and abs(n[1]) > 0.5) or (sp.mill_axis == "Y" and abs(n[0]) > 0.5):
                return ((cx, cy), n, t)
    side = "T" if sp.mill_axis == "Z" else "R"
    n, t, c, _ = pr.side_frame(sp, side); off = sp.slots[side][0]
    return ((c[0] + off * t[0], c[1] + off * t[1]), n, t)

def _milled_slot(sp, props):
    """The slot on a milled face, read from our built end face with the face where the milling leaves it (`mill` in from the nominal one)."""
    lines = [(ed.a, ed.b) for lp in props["loops"] for ed in lp if not ed.arc]
    s = sp.slot
    return _slot(_local(lines, _milled_frame(sp)), -sp.mill, s.depth + 0.5, s.cavity / 2 + 1.0)

def milled_dimensions(code, props, drw):
    """The rows of an HFSP5: T, A and the milled lip as the page prints them, the milled depth as derived, the slot and bores of the HFS5 section it is cut from
    (their page), the rounds the milling removes or leaves."""
    e = ext.parse(code); sp = e.spec; s = sp.slot
    u0, u1, v0, v1 = props["bbox"]
    ours_t = (v1 - v0) if sp.mill_axis == "Z" else (u1 - u0)
    ours_a = (u1 - u0) if sp.mill_axis == "Z" else (v1 - v0)
    base_t = sp.h if sp.mill_axis == "Z" else sp.w
    o = _milled_slot(sp, props)
    rd = props["radii"]; base = sp.base
    n_slots = len(pr.free_of(sp).frames) if sp.free else sum(len(v) for v in sp.slots.values())
    n_milled = check_milled_slots(sp)
    where = "the model's Z" if sp.mill_axis == "Z" else "the model's Y"
    printed_bores = sorted({b[2] for b in sp.bores} | {b[2] for b in sp.loop_bores})
    schematic = bool(drw) and sp.skey not in DRAWINGS and bool(DRAWINGS.get(sp.key, {}).get("schematic"))     # only p.2690's fallback drawing is schematic
    rows = [
        {"item": "T: overall size across the two milled faces", "tier": 1, "printed": sp.size_t, "drawing": None, "ours": ours_t, "tol": 0.005,
         "note": f"printed in the table of S35 p.2690 (T +-0.05; the note on the slot detail says +-0.1, the table value is used, sources.toml row 8006); along {where}. The drawing has no scale"},
        {"item": "A: the overall size the other way", "tier": 1, "printed": sp.size_a, "drawing": None, "ours": ours_a, "tol": 0.005,
         "note": "printed in the table of S35 p.2690; the milled faces do not change it"},
        {"item": "Milled depth, each face (derived: base size less T, over two)", "tier": 2, "printed": None, "drawing": None, "ours": (base_t - ours_t) / 2, "tol": 0.005,
         "not_independent": True, "note": f"NOT printed: derived from the printed T and the base section's printed {base_t:g} ((size - T) / 2 = {(base_t - sp.size_t) / 2:g}); the one value mill_d of data/series-common.csv, the same on every size (sources.toml row 8004)"},
        {"item": "Lip thickness on a milled face (outer face to the slot's roof)", "tier": 1, "printed": s.lip - sp.mill, "drawing": None, "ours": o["lip"], "tol": 0.005,
         "note": f"printed 1.6 on the slot detail of S35 p.2690 (the base lip {s.lip:g} less the milled {sp.mill:g}; the page prints 1.6, the base page prints the 2)"},
        {"item": "Slot mouth", "tier": 1, "printed": s.mouth, "drawing": None, "ours": o["mouth"], "tol": 0.005, "note": f"the HFS5 section's slot, not printed again on the HFSP5 page"},
        {"item": "Slot cavity width", "tier": 1, "printed": s.cavity, "drawing": None, "ours": o["cavity"], "tol": 0.005, "note": "the HFS5 section's slot"},
        {"item": "Slot depth, milled face to floor (derived: base depth less the milled depth)", "tier": 2, "printed": s.depth - sp.mill, "drawing": None, "ours": o["depth"], "tol": 0.005,
         "not_independent": True, "note": f"derived from the printed {s.depth:g} and the derived {sp.mill:g}"},
        {"item": "Bore diameter", "tier": 1, "printed": printed_bores[0] if printed_bores else None, "drawing": None,
         "ours": 2 * min((float(r) for r in rd if abs(float(r) * 2 - printed_bores[0]) < 0.01), default=float("nan")) if printed_bores else None, "tol": 0.005,
         "note": "the HFS5 section's bore (its page)"},
        {"item": "Outer corner rounds R%g still present (arcs of that radius in ours: %d; the milling cuts them through, 0.4 < %g)" % (sp.corner_r, rd.get(f"{sp.corner_r:g}", 0), sp.corner_r),
         "tier": 1, "printed": sp.corner_r, "drawing": None, "ours": sp.corner_r if rd.get(f"{sp.corner_r:g}") else None, "tol": 0.005,
         "note": "the HFS5 section's printed 4-R1; the milled faces cut each of the four through, the arc stays"}]
    kept = 2 * (n_slots - n_milled)
    if kept:
        rows.append({"item": "Lip-tip rounds R%g on the unmilled faces (arcs in ours: %d)" % (s.tip_r, rd.get(f"{s.tip_r:g}", 0)), "tier": 2, "printed": None, "drawing": None,
                     "ours": s.tip_r if rd.get(f"{s.tip_r:g}") else None, "tol": 0.05,
                     "note": f"R0.3 of the HFS5 section on the {n_slots - n_milled} slot(s) of the faces that are not milled; the {n_milled} slot(s) on the milled faces have lost theirs (0.4 > 0.3): that row is dropped"})
    return rows

def check_milled_slots(sp):
    """The number of slots that open on a milled face (the same count as src/check.py milled_slots, which proof.py does not import)."""
    if sp.free:
        return sum(1 for (_, n, *_r) in pr.free_of(sp).frames.values() if (sp.mill_axis == "Z" and abs(n[1]) > 0.5) or (sp.mill_axis == "Y" and abs(n[0]) > 0.5))
    return sum(len(v) for side, v in sp.slots.items() if (sp.mill_axis == "Z" and abs(pr.side_frame(sp, side)[0][1]) > 0.5) or (sp.mill_axis == "Y" and abs(pr.side_frame(sp, side)[0][0]) > 0.5))

def milled_removed_area(sp):
    """The area the two milling planes cut off the HFS5 section (exact clip of its outline, src/profiles.py)."""
    return pr.expected_area(pr._unmilled(sp)) - pr.expected_area(sp)

def milled_independent(code, props, build):
    """Section 4 of an HFSP5: S35 p.2690 prints no area, mass or moment, so there is no independent row. The one row here is a consistency check: the HFS5 section's
    printed area less the strip our exact clip removes, against the end face SolidCraft built. It is NOT independent (the base area is the 4040's, 2020's ... own
    printed one and the strip comes from our clip), and a declared source conflict of the base section carries over."""
    sp = ext.parse(code).spec
    base = P[sp.base]; removed = milled_removed_area(sp)
    row = {"item": f"Consistency, not independent: HFS5 {sp.base} printed area less the removed strip, mm2", "published": base.published_area - removed, "ours": props["area"], "tol_pct": 0.3,
           "not_independent": True, "rounding": 0.5,
           "how": f"p.2690 prints no area, mass or moment. This is the base section's printed {base.published_area:g} (S1/S31/S33 table) less {removed:.3f} mm2 that our exact clip of its outline removes with the two milled faces: it checks the built end face, not the catalog."}
    if (sp.skey, "area") in CONFLICTS:
        row["conflict"] = CONFLICTS[(sp.skey, "area")]
    return [row]

def milled_notes(code, props, drw):
    e = ext.parse(code); sp = e.spec; s = sp.slot
    removed = milled_removed_area(sp)
    base_drw = bool(drw) and sp.skey in DRAWINGS                   # the overlay is the HFS5 drawing (milled_drawing)
    n = [f"Section 4 has no independent evidence: S35 p.2690 prints no sectional area, mass or moment of the HFSP5. It prints T and A of each size (T +-0.05 in the table, +-0.1 in the note: the table is used), the "
         f"milled lip 1.6 of the slot detail, the length range 100 to 3000 mm, and the alterations. The one area row is the HFS5 {sp.base} section's printed {P[sp.base].published_area:g} mm2 less the {removed:.3f} mm2 "
         f"our clip removes, marked not independent.",
         f"Milled depth {sp.mill:g} per face: not printed. It is (size - T) / 2 on every size, and the base lip {s.lip:g} less the printed 1.6 gives the same; one value for the series (data/series-common.csv mill_d, "
         f"RULING E), never tuned. Everything else is the HFS5 section's own, at its shared values: the page says so (\"for detailed dimensions and shapes except the slots on the milled surface, A and T, refer to the drawing of the "
         f"product without P\").",
         f"The milling cuts the outline of the HFS5 section with two planes {sp.mill:g} inside its faces: the R{sp.corner_r:g} corner rounds are cut through, the R{s.tip_r:g} lip-tip rounds of the slots on a milled face "
         f"are gone ({sp.mill:g} > {s.tip_r:g}), and nothing else reaches the strips (src/profiles.py inner_clear). The page marks the milled faces in blue; the cut ends are not anodized.",
         f"Orientation: the page draws every type with T on the vertical and A on the horizontal, so T lies along the model's Z for all of them on the page. Our section keeps its HFS5 section's axes: the sizes on the page's "
         f"horizontal list (4020, 5025, 6020, 8020, 6040, 8040) have T along the model's Y here (data/milled.csv axis Y), a quarter turn from the page's drawing. Both lie in the same section; "
         f"the page prints no direction for a part in space (sources.toml row 8009)."]
    if base_drw:
        n.append(f"Drawing: the page's own drawings are schematic (no scale is printed, the drawn proportions differ from the printed A : T, and the square type is the one-slot 2020 drawn for every square size), so they are read for the layout only. "
                 f"The overlay is the HFS5 {sp.skey} drawing instead, with the two milled faces left out of the summary as listed places (the figure in brackets is the whole outline): "
                 f"that drawing is of the unmilled section, so the milled faces differ from it by {sp.mill:g} mm by construction.")
    else:
        n.append(f"Drawing: the overlay is the page's own drawing for this shape (S35 p.2690, outline 0.565 pt, the milled faces blue at 1.413 pt). It is schematic: no scale is printed, and the scale here is set from the "
                 f"printed A and T (mean of the two axes; the x/y ratio is shown with the drawing). The drawn proportions differ from the printed A : T, and the drawing's interior is a generic section, "
                 f"so a distance of about a line width is not expected; read the overlay for the layout (slots, bores, cavities, the two milled faces), not for tenths of a millimeter. Dimensions printed on the page are "
                 f"in the rows above, not read from the drawing.")
    return n

# EFS6 drawing entries: the type-specific sections, not the HFS outlines.
DRAWINGS["E30300"] = {"url": "https://us.misumi-ec.com/pdf/fa/2019/2019_US_2728.pdf", "page": 0, "clip": [439, 306, 464, 540], "stroke_pt": 0.567, "pad": 0.3, "zoom": [-9, 0, 9, 15]}

# Integrated named-feature sections; reproduced by the committed recipe tests.

# Integrated named-feature sections; reproduced by the committed recipe tests.
EFS6_SECTION = {'E30300': {'area': 2602.5791512289193, 'radii': {0.3: 44, 2.0: 4, 1.0: 344, 1.8: 18, 3.4: 40}}}
