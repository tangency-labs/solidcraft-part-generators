"""tools/proof hooks for the MISUMI extrusions (5 series 2020, 2040, 4040, 2060, 2080, 4060, 4080): where each profile's catalogue drawing is, the slot dimensions read off the drawing
and off the built section, and the catalogue table's section values (area, mass, Ix, Iy) as independent checks."""
from __future__ import annotations
import math
from runtime.proof import drawing as dr
from . import ext, profiles as pr

S1 = "https://in.misumi-ec.com/pdf/fa/2014/p2_529.pdf"
S31 = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_2688.pdf"
_S31_HTML = 'MISUMI FA catalogue 2019 (US), page 2688 (<a href="https://us.misumi-ec.com/pdf/fa/2019/2019_US_2688.pdf">PDF</a>, the two-page spread 2688 / 2689)'
# Per profile: the drawing on the catalogue page (clip in page points, top-left origin; `tools/proof strokes` lists the line widths)
DRAWINGS = {
    "2020": {"url": S1, "page": 0, "clip": [40, 195, 125, 300], "stroke_pt": 0.567, "zoom": [-7.5, 3.2, 7.5, 10.6],
             "source_html": 'MISUMI FA catalogue 2014, page 2-529 (<a href="https://in.misumi-ec.com/pdf/fa/2014/p2_529.pdf">PDF</a>)'},
    # the same PDF holds both pages of the spread (2-529 left, 2-530 right): the 2040 drawing is the one on the right half
    "4040": {"url": S1, "page": 0, "clip": [570, 305, 665, 395], "stroke_pt": 0.567, "zoom": [4.0, 4.0, 14.0, 14.0],
             "source_html": 'MISUMI FA catalogue 2014, page 2-530 (<a href="https://in.misumi-ec.com/pdf/fa/2014/p2_529.pdf">PDF</a>, the two-page spread 2-529 / 2-530)'},
    "2040": {"url": S1, "page": 0, "clip": [630, 160, 760, 275], "stroke_pt": 0.567, "zoom": [-10.5, 0.5, 4.5, 7.9],
             "source_html": 'MISUMI FA catalogue 2014, page 2-530 (<a href="https://in.misumi-ec.com/pdf/fa/2014/p2_529.pdf">PDF</a>, the two-page spread 2-529 / 2-530)'},
}
DRAWINGS["2060"] = {"url": S31, "page": 0, "clip": [62, 290, 118, 408], "stroke_pt": 0.589, "zoom": [-10.5, 11.0, 4.5, 30.5], "source_html": _S31_HTML}
DRAWINGS["2080"] = {"url": S31, "page": 0, "clip": [215, 285, 290, 408], "stroke_pt": 0.568, "pad": 0.3, "zoom": [-10.5, 11.0, 4.5, 40.5], "source_html": _S31_HTML}
DRAWINGS["4060"] = {"url": S31, "page": 0, "clip": [145, 296, 203, 382], "stroke_pt": 0.567, "pad": 0.3, "zoom": [-10.5, 21.0, 4.5, 30.5], "source_html": _S31_HTML}
DRAWINGS["4080"] = {"url": S31, "page": 0, "clip": [309, 296, 369, 410], "stroke_pt": 0.567, "pad": 0.3, "zoom": [-10.5, 31.0, 4.5, 40.5], "source_html": _S31_HTML}
_S33_HTML = 'MISUMI FA catalogue 2019 (US), page 2689 (<a href="https://us.misumi-ec.com/pdf/fa/2019/2019_US_2688.pdf">PDF</a>, the right-hand page of the two-page spread 2688 / 2689)'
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
from .profiles import P, density, density_text, CONFLICTS, GROOVE_SRC, BACKSOLVED, MOMENT_UNIT   # per stated material (data/materials.csv); declared source conflicts (data/conflicts.csv)

# the sources.toml row of each profile's slot-floor groove
GROOVE_ROW = {"2020": 1906, "2040": 2007, "4040": 3007, "2060": 4005, "2080": 4005, "4060": 5002, "4080": 5002,
              "30A20": 6007, "45A20": 6007, "60A20": 6007, "404020": 6007, "R404020": 6007, "R2020": 6007}

def part(code):
    """The checker's own reading of the code (nothing is built from it)."""
    return ext.parse(code.strip().upper())

def drawing(code):
    e = ext.parse(code); sp = e.spec
    if e.profile not in DRAWINGS:
        raise SystemExit(f"no drawing location for profile {e.profile} yet: add it to DRAWINGS in src/proof.py "
                         "(find the clip and line width with `tools/proof strokes <pdf> <page> <x0,y0,x1,y1>`)")
    d = dict(DRAWINGS[e.profile]); d.setdefault("size_mm", (sp.w, sp.h)); d.setdefault("origin_mm", (0.0, 0.0)); d.update(plane="x", at=0.0)
    return d

def _slot(lines, top):
    """Slot dimensions of the slot opening upward at the section's top edge (v = top), from straight segments ((u, v), (u, v))."""
    L = [(a, b) for a, b in lines if all(abs(x) < 7 and top - 7.5 < y < top + 0.001 for x, y in (a, b))]
    hor = [(a, b) for a, b in L if abs(a[1] - b[1]) < 1e-3]; ver = [(a, b) for a, b in L if abs(a[0] - b[0]) < 1e-3]
    long_h = [(a, b) for a, b in hor if abs(a[0] - b[0]) > 1]
    floor = min(a[1] for a, b in long_h); roof = max(a[1] for a, b in long_h)
    cav = max(abs(a[0]) for a, b in ver)
    wall = [y for a, b in ver if abs(abs(a[0]) - cav) < 1e-3 for y in (a[1], b[1])]
    fh = max(max(abs(a[0]), abs(b[0])) for a, b in long_h if abs(a[1] - floor) < 1e-3)
    gw = 2 * min(min(abs(a[0]), abs(b[0])) for a, b in long_h if abs(a[1] - floor) < 1e-3)
    low = min(y for a, b in L for x, y in (a, b) if y > floor - 0.5)
    return {"mouth": 2 * min(abs(a[0]) for a, b in ver), "lip": top - roof, "cavity": 2 * cav, "d0": top - min(wall),
            "floor_half": fh, "depth": top - floor,
            "groove_d": floor - low, "groove_w": gw if floor - low > 1e-3 else 0.0}

def _arc_radii_drawing(drw):
    """Radii of the quarter-circle Beziers of the outline: |dx| and |dy| of a quarter arc are both its radius."""
    out = []
    for k, p in drw["segments"]:
        if k == "c":
            dx, dy = abs(p[3][0] - p[0][0]), abs(p[3][1] - p[0][1])
            if abs(dx - dy) < 0.02: out.append((round((dx + dy) / 2, 3), p[0], p[3]))
    return out

def _bores_drawing(drw):
    """The round paths of the drawing that are bores: [(centre u, centre v, diameter)], one per bore (a bore is drawn twice: its outline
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
    is centred at v = 0, with `top` shifted the same way: {hw, sh, hh} or {} when there is none. Roof: the horizontal line over the slot
    floor's width between the bore cores; walls: the vertical lines at the greatest distance from the centre line (inside `wmax`, so not
    the outer face) that cross the cavity's centre height; shoulder: the end of such a wall plus the round r at that corner."""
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
    """The same from the drawing: the angle, about the bore centre, between the two ends of the ring's arcs."""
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

def _drawn_note(sp):
    if sp.key in BACKSOLVED:
        what, u, reading, rows = BACKSOLVED[sp.key]
        return (f"back-solved from the printed area within the drawing's uncertainty (+-{u:g}): the drawing reads {reading:g}, ours is {sp.slot.floor_half:g} "
                f"(RULING D, sources.toml rows {rows})")
    return "read from this drawing when the generator was written"

# overall size printed on the drawing (S33 p.2689): the three angled shapes print none
PRINTED_SIZE = {"404020": (40.0, 40.0), "R404020": (40.0, 40.0), "R2020": (20.0, 20.0)}

def _local(lines, fr):
    """Segments in the slot frame: x along the travel direction, y along the outward normal from the outer face (the slot goes to negative y)."""
    (cx, cy), n, t = fr[0], fr[1], fr[2]
    f = lambda p: (((p[0] - cx) * t[0] + (p[1] - cy) * t[1]), ((p[0] - cx) * n[0] + (p[1] - cy) * n[1]))
    return [(f(a), f(b)) for a, b in lines]

def free_dimensions(code, props, drw):
    """The rows of a free section: the printed numbers against ours (read from the built end face), and the drawing's reading where it lines up."""
    e = ext.parse(code); sp = e.spec; s = sp.slot
    ours_lines = [(ed.a, ed.b) for lp in props["loops"] for ed in lp if not ed.arc]
    fr = pr.free_of(sp).frames; fr = fr[sorted(fr)[0]]
    o = _slot(_local(ours_lines, fr), 0.0)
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
        {"item": "Slot mouth", "tier": 1, "printed": s.mouth, "drawing": None, "ours": o["mouth"], "tol": 0.005, "note": "Details of Slot"},
        {"item": "Slot cavity width", "tier": 1, "printed": s.cavity, "drawing": None, "ours": o["cavity"], "tol": 0.005, "note": "Details of Slot"},
        {"item": "Lip thickness", "tier": 1, "printed": s.lip, "drawing": None, "ours": o["lip"], "tol": 0.005, "note": "Details of Slot"},
        {"item": "Slot depth (face to floor)", "tier": 1, "printed": s.depth, "drawing": None, "ours": o["depth"], "tol": 0.005, "note": "Details of Slot: 2 + 4"},
        {"item": "Bore diameter", "tier": 1, "printed": printed_bores[0] if printed_bores else None, "drawing": None,
         "ours": 2 * min((float(r) for r in rd if abs(float(r) * 2 - printed_bores[0]) < 0.01), default=float("nan")), "tol": 0.005, "note": "O4.2 / O3.3 on the drawing"},
        {"item": "Corner round R%g (arcs of that radius in ours: %d)" % (sp.corner_r, rd.get(f"{sp.corner_r:g}", 0)), "tier": 1, "printed": sp.corner_r, "drawing": None,
         "ours": sp.corner_r if rd.get(f"{sp.corner_r:g}") else None, "tol": 0.005, "note": "the printed 4-R1 / 5-R1 / 3-R1 (the model also has the cavity rounds of that radius)"},
        {"item": "Slot-floor centre groove depth", "tier": 1, "printed": s.groove_d, "drawing": None, "ours": o["groove_d"], "tol": 0.02,
         "note": f"printed on the Slot Bottom Details ({GROOVE_SRC[sp.page.split(' ', 1)[0]][0]}): 0.3"},
        {"item": "Slot-floor centre groove width at the floor (from the printed 120 degrees)", "tier": 1,
         "printed": round(2 * s.groove_d * math.tan(math.radians(sp.groove_angle / 2)), 4), "drawing": None, "ours": o["groove_w"], "tol": 0.02,
         "difference": f"the section drawings draw a 0.6 wide groove (90 degrees; 1.04 on the HFSR5-404020); the printed 120 degrees is used (sources.toml row {GROOVE_ROW[sp.key]})",
         "note": "2 x 0.3 x tan 60 from the printed depth and angle"}]
    return rows

def dimensions(code, props, drw):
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
    v_c = _void(shv(drw_lines), top - vcy, s.depth, s.floor_half, sp.w / 2 - 0.5, sp.void.r) if drw and sp.void else {}
    v_o = _void(shv(ours_lines), top - vcy, s.depth, s.floor_half, sp.w / 2 - 0.5, sp.void.r) if sp.void else {}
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
        {"item": "Centre bore diameter", "tier": 1, "printed": sp.bores[0][2] if sp.bores else None, "drawing": bore_d,
         "ours": 2 * min((float(r) for r in rd if abs(float(r) * 2 - (sp.bores[0][2] if sp.bores else 0)) < 0.01), default=float("nan")), "tol": 0.005},
        {"item": "Outer corner radius (count in ours: %d)" % rd.get(f"{sp.corner_r:g}", 0), "tier": 1, "printed": sp.corner_r,
         "drawing": (sum(cor_d) / len(cor_d)) if cor_d else None, "ours": sp.corner_r if rd.get(f"{sp.corner_r:g}") == 4 else None, "tol": 0.005},
        {"item": "Lip-tip round (R%g arcs in ours: %d%s)" % (s.tip_r, rd.get(f"{s.tip_r:g}", 0),
                  f" = {2 * sum(len(v) for v in sp.slots.values())} lip tips + {8 * len(sp.void_at)} cavity corners" if sp.void else ""),
         "tier": 2, "printed": None,
         "drawing": (sum(tip_d) / len(tip_d)) if tip_d else None, "ours": s.tip_r if rd.get(f"{s.tip_r:g}") else None, "tol": 0.05,
         "note": ("drawn as an arc here" if tip_d else "drawn sharp here") + ", not sized; R0.3 printed in S5 p.756"},
        {"item": "Cavity wall end / 45 degree flank start (from the face)", "tier": 2, "printed": None, "drawing": c.get("d0"), "ours": o["d0"],
         "tol": 0.05, "not_independent": True, "note": _drawn_note(sp)},
        {"item": "Slot floor half width", "tier": 2, "printed": None, "drawing": c.get("floor_half"), "ours": o["floor_half"], "tol": 0.05,
         "not_independent": True, "note": _drawn_note(sp)},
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
                  "note": "the 2 at the top centre"},
                 {"item": "Web between a slot flank and the cavity flank", "tier": 1, "printed": cr.web, "drawing": cr_c.get("web"), "ours": cr_o.get("web"), "tol": 0.005,
                  "note": "the 1.5 on the diagonal leader; it places the cavity flank, so the drawing's own reading (1.506) is the check"},
                 {"item": "Bore pitch (centre to centre)", "tier": 1, "printed": sp.pitch, "drawing": (bores_d[-1][1] - bores_d[0][1]) if len(bores_d) == 4 else None,
                  "ours": (bores_o[-1][1] - bores_o[0][1]) if len(bores_o) == 4 else None, "tol": 0.005, "note": "the 10 / 20 / 10 dimension"},
                 {"item": "Central cavity arm width at the tip (wall to wall)", "tier": 2, "printed": None, "drawing": _arm_drawing(drw, cr), "ours": cr_o.get("arm"), "tol": 0.05,
                  "not_independent": True, "note": "drawn, not dimensioned; measured from this drawing"},
                 {"item": "Opening of each bore (angle between the ends of its arc, degrees)", "tier": 2, "printed": None,
                  "drawing": (sum(op_c) / len(op_c)) if op_c else None, "ours": (sum(op_o) / len(op_o)) if op_o else None, "tol": 3.0, "not_independent": True,
                  "note": "drawn, not dimensioned; measured from this drawing (60 degrees: the drawn sides lie at 57.6 to 60 degrees, slightly slanted)"}]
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
        rows.append({"item": "Web between a slot flank and the cavity flank (back-solved)", "tier": 2, "printed": None, "drawing": hm_c.get("fweb"), "ours": hm_o.get("fweb"), "tol": u_,
                     "not_independent": True,
                     "difference": f"drawn {hm_c.get('fweb', float('nan')):.3f}; ours {hl.fweb:g} is back-solved from the printed sectional area, within the drawing's uncertainty (+-{u_:g} mm, half the line width): sources.toml row {'5005' if hl.kind == 'two' else '5006'}",
                     "note": "drawn, not dimensioned; the model's value is back-solved from the printed area, within the drawing's uncertainty"})
    if sp.void:
        nb = len(sp.bores)
        rows += [{"item": "Bore pitch (centre to centre)", "tier": 1, "printed": sp.pitch, "drawing": ((bores_d[-1][1] - bores_d[0][1]) / (nb - 1)) if len(bores_d) == nb else None,
                  "ours": ((bores_o[-1][1] - bores_o[0][1]) / (nb - 1)) if len(bores_o) == nb else None, "tol": 0.005,
                  "note": "the 10 / 20 / 10 dimension" if nb == 2 else f"the 10 / 20 / ... / 10 dimensions: the span of the {nb} bores over {nb - 1}"},
                 ({"item": "Leg (outer face to central cavity wall)", "tier": 1, "printed": 2.0, "drawing": (sp.w / 2 - v_c["hw"]) if v_c else None,
                   "ours": sp.w / 2 - v_o["hw"], "tol": 0.005, "note": "the 2 at the left leg: it fixes the cavity wall at +-8"} if sp.void_hw_printed else
                  {"item": "Central cavity width (wall to wall)", "tier": 2, "printed": None, "drawing": 2 * v_c["hw"] if v_c else None, "ours": 2 * v_o["hw"], "tol": 0.05,
                   "not_independent": True, "note": "drawn, not dimensioned; measured from this drawing"}),
                 {"item": "Central cavity wall length (shoulder to shoulder)", "tier": 2, "printed": None, "drawing": 2 * v_c["sh"] if v_c else None, "ours": 2 * v_o["sh"],
                  "tol": 0.05, "not_independent": True, "note": "drawn, not dimensioned; measured from this drawing (the wall runs between the shoulders, the R%g rounds included)" % sp.void.r}]
    if s.groove_d and sp.groove_angle:
        rows += [{"item": "Slot-floor centre groove depth", "tier": 1, "printed": s.groove_d, "drawing": c.get("groove_d"), "ours": o["groove_d"], "tol": 0.02,
                  "note": f"printed on the Slot Bottom Details ({GROOVE_SRC[sp.page.split(' ', 1)[0]][0]}): 0.3"},
                 {"item": "Slot-floor centre groove width at the floor (from the printed 120 degrees)", "tier": 1,
                  "printed": round(2 * s.groove_d * math.tan(math.radians(sp.groove_angle / 2)), 4), "drawing": c.get("groove_w"), "ours": o["groove_w"], "tol": 0.02,
                  "difference": f"the section drawing draws a 0.6 wide groove (90 degrees); the printed 120 degrees is used (sources.toml row {GROOVE_ROW[sp.key]})",
                  "note": "2 x 0.3 x tan 60 from the printed depth and angle; the section drawing itself draws it 0.6 wide (90 degrees): see the notes"}]
    elif s.groove_d or (c and c.get("groove_d", 0) > 1e-3):
        rows += [{"item": "Slot-floor centre groove depth", "tier": 2, "printed": None, "drawing": c.get("groove_d"), "ours": o["groove_d"], "tol": 0.02,
                  "not_independent": True, "note": "drawn, not dimensioned; measured from this drawing"},
                 {"item": "Slot-floor centre groove width", "tier": 2, "printed": None, "drawing": c.get("groove_w"), "ours": o["groove_w"], "tol": 0.02,
                  "not_independent": True, "note": "drawn, not dimensioned; measured from this drawing"}]
    return rows

def independent(code, props, build):
    sp = ext.parse(code).spec
    pub = sorted(sp.published_i); got = sorted((props["Iu"], props["Iv"]))
    rows = [{"item": "Sectional area, mm2", "published": sp.published_area, "ours": props["area"], "tol_pct": 0.3,
             "how": "exact integral over the built end face; the table prints 3 figures",
             **({"conflict": CONFLICTS[(sp.key, "area")]} if (sp.key, "area") in CONFLICTS else {})},
            {"item": "Second moment, smaller, mm4", "published": pub[0], "ours": got[0], "tol_pct": 1.0, "how": "exact integral about the centroid; 3 printed figures"},
            {"item": "Second moment, larger, mm4", "published": pub[1], "ours": got[1], "tol_pct": 1.0, "how": "exact integral about the centroid; 3 printed figures"}]
    rows[0]["rounding"] = 0.5                                   # the table prints whole mm2
    if sp.key in MOMENT_UNIT:                                   # half a unit of the last printed digit, where the profile records it
        for r, unit in zip(rows[1:3], MOMENT_UNIT[sp.key]):
            r["rounding"] = unit / 2
            r["how"] = f"exact integral about the centroid; printed to {len(str(int(r['published'] // unit)))} figures (+-{unit / 2:g})"
    if (sp.key, "moments") in CONFLICTS:                        # declared: the band is the printed rounding itself, so a stale declaration shows
        for r in rows[1:3]:
            r.update(conflict=CONFLICTS[(sp.key, "moments")], tol_pct=r["rounding"] / r["published"] * 100)
    pol = next((float(r[3]) for r in build["spec_rows"] if str(r[1]).startswith("polar moment")), None)
    if pol:
        rows.append({"item": "Ix + Iy from SolidCraft's own inertia tensor, mm4", "published": sum(pub), "ours": pol, "tol_pct": 1.0,
                     "how": "component.properties of the inserted part (a mesh integral)"})
    return rows

def pa_bs(sp, reading, props):
    """Our area if the back-solved slot floor were the drawing's reading (the drawn d0 and half width are one value on the 45 degree flank)."""
    import dataclasses
    q = dataclasses.replace(sp, slot=dataclasses.replace(sp.slot, d0=reading, floor_half=reading))
    return pr.expected_area(q) - (pr.expected_area(sp) - props["area"])

def free_notes(code, props, drw):
    """What a reader needs to know about a free section: what was printed, what was drawn, what was followed, what is declared."""
    e = ext.parse(code); sp = e.spec; s = sp.slot; dn = density(e.material, sp.page.split(' ', 1)[0])
    n = [f"This section is built from the table data/shape.csv (src/free.py): closed loops of lines (a normal angle and a distance from the bore axis or the square's centre), "
         f"circle arcs and lines parallel to a slot flank at the shared 1.5 web, each junction rounded where the drawing rounds it. The slot is the series' shared one "
         f"(mouth {s.mouth:g}, lip {s.lip:g}, cavity {s.cavity:g}, depth {s.depth:g}, floor half width {s.floor_half:g}, R{s.tip_r:g} tips): the same numbers as the 2688 and 2014 pages, "
         f"drawn the same here (sources.toml row 6011). The cavity walls, bosses, flanks and rounds are measured from the drawing (tier 2), so matching them again is not independent evidence; "
         f"the independent evidence is the printed area and moments (section 4).",
         f"Lip-tip round R{s.tip_r:g}: printed on the page's slot detail.",
         f"Density: the catalogue prints none, so it is set per stated material ({e.type}: {e.material}), as the group of this page's own figures: {density_text(dn)}. "
         f"By it this shape weighs {props['area'] * dn.value / 1000:.3f} kg/m against the printed {sp.published_mass:g}."]
    if sp.key in BACKSOLVED:
        what, u, reading, rows = BACKSOLVED[sp.key]
        n.append(f"RULING (D): the {what} is back-solved from the printed area within the drawing's uncertainty (+-{u:g} mm, half the drawn line width): the drawing reads {reading:g} "
                 f"(sources.toml rows {rows}). It is a fit to the printed area, not a measurement.")
    if sp.key in ("30A20", "45A20"):
        n.append("Printed beats drawn: the drawing puts the base face about 0.5 mm farther from the bore than the printed 10, and the second bore 0.5 mm higher than the printed (8.26) / (7.1); "
                 "the printed numbers are followed, so the outline distance to the drawing shows that offset. The 30A drawing shows 25.4 degrees between the slot faces where 30 is printed: the printed 30 is used.")
    for row in ("area", "mass", "moments"):
        if (sp.key, row) in CONFLICTS:
            n.append(f"SOURCE CONFLICT, {row} (declared in data/conflicts.csv, shown as CONFLICT, never counted as a match): {CONFLICTS[(sp.key, row)]}")
    if s.groove_d and sp.groove_angle:
        n.append(f"Slot-floor centre groove: the page prints its depth ({s.groove_d:g}) and its angle ({sp.groove_angle:g} degrees included) on the Slot Bottom Details, so the width at the floor "
                 f"({s.groove_w:.4f}) is derived. The section drawings draw it 0.3 deep and 0.6 wide (90 degrees; 1.04 wide on the HFSR5-404020): the printed values are used (sources.toml row {GROOVE_ROW[sp.key]}).")
    n.append("Wrench access holes (S3 p.759) are valid alterations on the 5 series; the generator refuses them as not modelled here, so nothing checks a hole."
             + (" End tapping is refused too: the page rings the O3.3 bore, but the tap size is on the alteration pages (P.2862), which are not available." if not sp.tap[0] else
                " End tapping is M5 depth 15 on the ringed bore(s), from the 2014 table (S2); the 2019 alteration pages (P.2862) are not available to confirm it."))
    n.append("The catalogue prints no section modulus: the Z values above have nothing to be checked against.")
    return n

def notes(code, props, drw):
    if ext.parse(code).spec.free:
        return free_notes(code, props, drw)
    e = ext.parse(code); sp = e.spec; s = sp.slot; dn = density(e.material, sp.page.split(' ', 1)[0])
    conflict = (sp.key, "area") in CONFLICTS
    if sp.key in BACKSOLVED:
        what, u, reading, rows = BACKSOLVED[sp.key]
        first = (f"Cavity wall end ({s.d0:g}) and slot floor half width ({s.floor_half:g}) are not printed and are one value (the 45 degree flank closes on the printed cavity {s.cavity:g} and depth {s.depth:g}). "
                 f"The drawing reads {reading:g} at high precision (vertex coordinates, line width {drw['stroke_mm'] if drw else float('nan'):.2f} mm), which gives a section of {pa_bs(sp, reading, props):.2f} mm2 against the printed {sp.published_area:g} "
                 f"({pa_bs(sp, reading, props) - sp.published_area:+.2f}), outside the checker's band (the lower edge is {sp.published_area - max(0.003 * sp.published_area, 0.5):.2f}). RULING (D): the {what} is back-solved from the printed area {sp.published_area:g} within the drawing's uncertainty "
                 f"(+-{u:g} mm, half the drawn line width): {reading:g} -> {s.floor_half:g}, a shift of {reading - s.floor_half:.3f} mm (sources.toml rows {rows}). "
                 f"The uncertainty is half the line width because the vertex precision says what was drawn, not how accurately it was drawn; the shift would pass even a third of it "
                 f"(+-{u / 3:.3f} mm). "
                 f"So matching the drawing is not independent evidence, and the area row below is a back-solve, not a verification; Ix, Iy and the mass stay in their bands (section 4).")
    else:
        first = f"Cavity wall end ({s.d0:g}) and slot floor half width ({s.floor_half:g}) are not printed: they were read from this drawing when the generator was written, so matching it again is not independent evidence."
    n = [first,
         f"Lip-tip round R{s.tip_r:g}: not sized on this page; R0.3 is printed on a 5 series section in S5 p.756 (sources.toml row 13).",
         f"Density: the catalogue prints none (searched: the extrusion pages, technical pages 2-753 to 2-761, selection pages "
         f"2-513 to 2-525, the metal table), so it is set per stated material ({e.type}: {e.material}): {density_text(dn)}. "
         f"It comes from the printed masses and areas, so the mass per metre is a check of our area against the printed area, not "
         f"independent evidence, and is not in section 4: by it, this profile weighs {props['area'] * dn.value / 1000:.3f} kg/m against "
         f"the printed {sp.published_mass:g}."]
    if s.groove_d and sp.groove_angle:
        ns = sum(len(v) for v in sp.slots.values())
        cut = ns * s.groove_d * s.groove_w / 2; cut90 = ns * s.groove_d * 0.6 / 2
        gsrc, gpage = GROOVE_SRC[sp.page.split(" ", 1)[0]]
        lw = drw["stroke_mm"] if drw else float("nan")
        where = (f"the page prints its depth ({s.groove_d:g}) and its angle ({sp.groove_angle:g} degrees included) on the Slot Bottom Details" if not gpage else
                 f"this 2014 page prints no angle, but the {gpage} Slot Bottom Details ({gsrc}, \"Common to All Series\", same table values) print the depth ({s.groove_d:g}) and the angle ({sp.groove_angle:g} degrees included)")
        n.append(f"Slot-floor centre groove: {where}, so the width at the "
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
        n.append(f"Slot-floor centre groove ({s.groove_d:g} deep x {s.groove_w:g} wide): drawn but not dimensioned; modelled from the drawing's scale and marked so in the part text. It removes {cut:.2f} mm2 of section.")
        pa, a = sp.published_area, props["area"]
        lo, hi = pa - 0.5, pa + 0.5            # the table prints the area as a whole number: 183 means 182.5 to 183.5
        if not lo <= a <= hi:
            inside = lo <= a + cut <= hi
            n.append(f"The independent area moved the wrong way with the groove: the catalogue prints {pa:g} mm2, a whole number, so it "
                     f"means {lo:g} to {hi:g}. Without the groove the section is {a + cut:.2f} mm2 ({'inside' if inside else 'outside'} that range); "
                     f"with it, {a:.2f} mm2, just outside. This is evidence that MISUMI's printed area may not include the groove, or that "
                     f"the groove is smaller than the drawing shows. The groove stays modelled (a drawn feature is taken from the drawing's "
                     f"scale and marked){'' if conflict else ', and the area is still within the 0.3 % band used for every printed area'}.")
    if sp.cross:
        c = sp.cross
        n.append(f"Central cavity between the four bore cores: one closed inner loop, with the four O{2 * c.bore_r:g} bores part of it (each bore is open toward the centre over "
                 f"{2 * c.notch_deg:g} degrees, so there are no separate bore circles in the section). Printed: the walls at +-{c.wall:g} (the 6 / 8 / 12 / 8 / 6 chain), the lip {s.lip:g} over the arm tip, "
                 f"and the web {c.web:g} between a slot flank and the cavity flank (which places the 45 degree flank). Drawn but not dimensioned, so measured from this drawing and marked so in "
                 f"the part text: the arm's half width {c.arm_hw:g} at its tip, the bore openings (half angle {c.notch_deg:g} degrees about the diagonal, the two sides straight and radial from the "
                 f"bore centre), the R{c.notch_r:g} where those sides meet the core faces, and the R{c.arm_r:g} on the arm tip corners. These values were read from this drawing when the generator "
                 f"was written, so matching it again is not independent evidence: the independent evidence is the published area and the moments of inertia.")
        n.append(f"The catalogue prints lx = ly = {sp.published_i[0]:g} mm4: both are compared with ours.")
        if conflict:
            ea = pr.expected_area(sp); pa = sp.published_area; mi = sum(sp.published_i)
            r0 = pr.nearest_material_r(sp); da = props["area"] - (pa + 0.5)
            jo = props["Iu"] + props["Iv"]; slack = jo - (mi - 100.0)
            n.append(f"SOURCE CONFLICT (declared in data/conflicts.csv, shown as CONFLICT, never counted as a match): the catalogue's printed area {pa:g} mm2 "
                     f"cannot be reached with its printed dimensions and its printed moments. The check, which anyone can redo: "
                     f"(1) ours is {props['area']:.2f} mm2 (exact: {ea:.2f}) with Ix + Iy = {jo:.0f} mm4; the printed {sp.published_i[0]:g} each mean "
                     f"{mi - 100:.0f} to {mi + 100:.0f} for the sum (3 figures, half a unit each). "
                     f"(2) Reaching the printed area (at most {pa + 0.5:g}) takes out at least {da:.2f} mm2, while "
                     + (f"Ix + Iy may drop by at most {slack:.0f}. " if slack > 0 else f"ours is already {-slack:.0f} mm4 below the lowest sum the printed moments allow, so Ix + Iy may not drop at all. ") +
                     f"(3) No material lies nearer the centre than {r0:.2f} mm (the central loop, which carries the printed walls at +-{sp.cross.wall:g}), so "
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
    if sp.void:
        v = sp.void
        cav = f"Each of the {len(sp.void_at)} central cavities between the bore cores" if len(sp.void_at) > 1 else "Central cavity between the two bore cores"
        wall = (f"half width {v.hw:g} (printed: the leg 2 outside it)" if sp.void_hw_printed else f"half width {v.hw:g}")
        n.append(f"{cav} ({wall}, walls between +-{v.sh:g}, R{v.r:g} on its eight shoulder corners, 45 degree flanks): {'the shoulders and rounds are ' if sp.void_hw_printed else ''}drawn but "
                 f"not dimensioned; modelled from the drawing's scale and marked so in the part text. Its roof and floor ({v.hh:g} from {'its' if len(sp.void_at) > 1 else 'the'} centre line) follow from the printed "
                 f"bore pitch {sp.pitch:g} and core {sp.core:g}. These values were read from this drawing when the generator was written, so matching it again is not independent "
                 f"evidence: the independent evidence is the published area and the moments of inertia, and the cavit{'ies remove' if len(sp.void_at) > 1 else 'y removes'} about {len(sp.void_at) * abs(pr._shoelace([(x, y) for x, y, _ in pr.void_outline(sp)])):.0f} mm2 "
                 f"of the section, so they would not agree if it were wrong.")
        n.append(f"The catalogue prints lx = {min(sp.published_i):g} and ly = {max(sp.published_i):g} mm4 without saying which axis is which, so the smaller and the larger are "
                 "compared with the smaller and the larger of ours.")
    if sp.void_hw_printed or sp.hollow:
        got = sorted((props["Iu"], props["Iv"])); pub = sorted(sp.published_i); pa, a = sp.published_area, props["area"]
        xm = sp.w / 2
        rd = [u / 2 for u in MOMENT_UNIT[sp.key]]      # half a unit of the last printed digit (the smaller and the larger, in step with `pub`)
        txt = [f"{lab} moment {g_:.0f} against {p_:g} ({(g_ / p_ - 1) * 100:+.2f} %, {'inside the printed rounding' if abs(g_ - p_) <= r_ else format(abs(g_ - p_) - r_, '.0f') + ' beyond the printed rounding'} of +-{r_:g})"
               for lab, g_, p_, r_ in zip(("smaller", "larger"), got, pub, rd)]
        n.append("Section properties against the table's rounding: " + "; ".join(txt) + ". Every row is inside the checker's bands (area 0.3 %, moments 1 %), which is what counts as matching here (as for the 2014 profiles).")
        dA, dI = a - (pa + 0.5), got[0] - (pub[0] + rd[0])
        if dA > 0 and dI > 0:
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
        n.append(f"Web between a slot flank and the cavity flank: drawn {1.5:g} on this drawing, not printed. A model with the drawn {1.5:g} has a sectional area off the printed {sp.published_area:g} by {pr.expected_area_with_fweb(sp, 1.5) - sp.published_area:+.2f} mm2, "
                 f"beyond the table's rounding. Ruling: re-measure at higher precision; then back-solve this one drawn-only dimension from the printed area, only within the drawing's uncertainty (+-0.209 mm, half the 0.418 mm line width) and keep the other printed values in band; only beyond that uncertainty is a row a declared conflict. "
                 f"The back-solved value is {hl.fweb:g} ({hl.fweb - 1.5:+.4f} from the drawn 1.5), inside the uncertainty, so no conflict is declared (sources.toml row {'5005' if hl.kind == 'two' else '5006'}; the sweep of every other drawn-only feature is row 5007). "
                 f"This is a fit to the printed area, not a measurement: the same drawn web back-solves to {pr.P['4060'].hollow.fweb:g} on the 4060 and {pr.P['4080'].hollow.fweb:g} on the 4080, "
                 "so it is not one shared real value, and a printed web dimension, if MISUMI publishes one, overrides both.")
    if not sp.wrench_modelled:
        n.append("Wrench access holes (S3 p.759) are valid alterations on this profile; the generator refuses them as not modelled, so nothing here checks a hole.")
    tips_x = [-o + sg * s.mouth / 2 for o in sp.slots.get("T", [0.0]) for sg in (1, -1)]
    if drw and not [1 for k, p in drw["segments"] if k == "c" and abs(max(p[0][1], p[3][1]) - sp.h / 2) < 0.05 and min(abs(p[0][0] - tx) for tx in tips_x) < 0.5]:
        n.append(f"This drawing shows the lip tips sharp, with no arc at the slot mouth; the model rounds them with R{s.tip_r:g} as the 2020 drawing and S5 p.756 show for the 5 series. "
                 f"The rounds move the outline by at most {s.tip_r * (2 ** 0.5 - 1):.3f} mm at each of the {2 * sum(len(v) for v in sp.slots.values())} tips (under half the drawing's line width) and take {2 * sum(len(v) for v in sp.slots.values()) * s.tip_r ** 2 * (1 - math.pi / 4):.2f} mm2 of section.")
    if sp.key == "2080":
        s40, s60, s80 = (min(P[k].published_i) for k in ("2040", "2060", "2080"))
        n.append(f"The smaller moment is about the long axis, so each added 20 mm cell adds the same amount. The catalogue's own values step "
                 f"{s40:g} (2040) -> {s60:g} (2060) -> {s80:g} (2080), i.e. {s60 - s40:+g} then {s80 - s60:+g}; ours step by the same amount each time. "
                 f"A 2080 value consistent with the catalogue's own 2040 and 2060 is about {2 * s60 - s40:g}, which is why ours sits at "
                 f"{(min(props['Iu'], props['Iv']) / s80 - 1) * 100:+.2f} % of the printed {s80:g} (inside the 1 % band; nothing was changed for it).")
    n.append("The catalogue prints no section modulus: the Z values above have nothing to be checked against.")
    return n
