"""tools/proof hooks for the MISUMI extrusions: where each profile's catalogue drawing is, the slot dimensions read off the drawing
and off the built section, and the catalogue table's section values (area, mass, Ix, Iy) as independent checks."""
from __future__ import annotations
import math
from runtime.proof import drawing as dr
from . import ext, profiles as pr

S1 = "https://in.misumi-ec.com/pdf/fa/2014/p2_529.pdf"
# Per profile: the drawing on the catalogue page (clip in page points, top-left origin; `tools/proof strokes` lists the line widths)
DRAWINGS = {
    "2020": {"url": S1, "page": 0, "clip": [40, 195, 125, 300], "stroke_pt": 0.567, "zoom": [-7.5, 3.2, 7.5, 10.6],
             "source_html": 'MISUMI FA catalogue 2014, page 2-529 (<a href="https://in.misumi-ec.com/pdf/fa/2014/p2_529.pdf">PDF</a>)'},
}
DENSITY = 2.70    # g/cm3, aluminium; the catalogue prints no density

def part(code):
    """The checker's own reading of the code (nothing is built from it)."""
    return ext.parse(code.strip().upper())

def drawing(code):
    e = ext.parse(code); sp = e.spec
    if e.profile not in DRAWINGS:
        raise SystemExit(f"no drawing location for profile {e.profile} yet: add it to DRAWINGS in src/proof.py "
                         "(find the clip and line width with `tools/proof strokes <pdf> <page> <x0,y0,x1,y1>`)")
    d = dict(DRAWINGS[e.profile]); d.update(size_mm=(sp.w, sp.h), origin_mm=(0.0, 0.0), plane="x", at=0.0)
    return d

def _slot(lines, top):
    """Slot dimensions of the slot opening upward at the section's top edge (v = top), from straight segments ((u, v), (u, v))."""
    L = [(a, b) for a, b in lines if all(abs(x) < 7 and top - 7.5 < y < top - 0.05 for x, y in (a, b))]
    hor = [(a, b) for a, b in L if abs(a[1] - b[1]) < 1e-3]; ver = [(a, b) for a, b in L if abs(a[0] - b[0]) < 1e-3]
    long_h = [(a, b) for a, b in hor if abs(a[0] - b[0]) > 1]
    floor = min(a[1] for a, b in long_h); roof = max(a[1] for a, b in long_h)
    cav = max(abs(a[0]) for a, b in ver)
    wall = [y for a, b in ver if abs(abs(a[0]) - cav) < 1e-3 for y in (a[1], b[1])]
    fh = max(max(abs(a[0]), abs(b[0])) for a, b in long_h if abs(a[1] - floor) < 1e-3)
    gw = 2 * min(min(abs(a[0]), abs(b[0])) for a, b in long_h if abs(a[1] - floor) < 1e-3)
    low = min(y for a, b in L for x, y in (a, b))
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

def _bore_drawing(drw):
    best = None
    for op, w, segs in drw["all_paths_mm"]:
        pts = [q for k, p in segs for q in p]
        if not pts: continue
        u0, u1 = min(q[0] for q in pts), max(q[0] for q in pts); v0, v1 = min(q[1] for q in pts), max(q[1] for q in pts)
        if abs((u1 - u0) - (v1 - v0)) < 0.02 and 2 < u1 - u0 < 8 and abs(u0 + u1) < 0.1 and abs(v0 + v1) < 0.1 and all(k == "c" for k, _ in segs):
            best = (u1 - u0 + v1 - v0) / 2      # path geometry: the line is drawn centred on the circle
    return best

def dimensions(code, props, drw):
    e = ext.parse(code); sp = e.spec; s = sp.slot
    top = sp.h / 2
    ours_lines = [(ed.a, ed.b) for lp in props["loops"] for ed in lp if not ed.arc]
    o = _slot(ours_lines, top)
    c = _slot([tuple(map(tuple, p)) for k, p in drw["segments"] if k == "l"], top) if drw else {}
    u0, u1, v0, v1 = props["bbox"]
    radii = _arc_radii_drawing(drw) if drw else []
    tip_d = [r for r, a, b in radii if abs(max(a[1], b[1]) - top) < 0.05 and abs(abs(a[0]) - s.mouth / 2) < 0.5]
    near = lambda q: abs(q[0]) > sp.w / 2 - 2 * sp.corner_r - 0.05 and abs(q[1]) > sp.h / 2 - 2 * sp.corner_r - 0.05
    cor_d = [r for r, a, b in radii if near(a) and near(b)]
    bore_d = _bore_drawing(drw) if drw else None
    rd = props["radii"]
    M = lambda label: next((float(r[3]) for r in e_rows if r[1] == label), None)
    e_rows = []
    rows = [
        {"item": "Overall width", "tier": 1, "printed": sp.w, "drawing": None, "ours": u1 - u0, "tol": 0.005, "note": "the drawing's scale is set from this"},
        {"item": "Overall height", "tier": 1, "printed": sp.h, "drawing": None, "ours": v1 - v0, "tol": 0.005, "note": "the drawing's scale is set from this"},
        {"item": "Slot mouth", "tier": 1, "printed": s.mouth, "drawing": c.get("mouth"), "ours": o["mouth"], "tol": 0.005},
        {"item": "Slot cavity width", "tier": 1, "printed": s.cavity, "drawing": c.get("cavity"), "ours": o["cavity"], "tol": 0.005},
        {"item": "Lip thickness", "tier": 1, "printed": s.lip, "drawing": c.get("lip"), "ours": o["lip"], "tol": 0.005},
        {"item": "Slot depth (face to floor)", "tier": 1, "printed": s.depth, "drawing": c.get("depth"), "ours": o["depth"], "tol": 0.005},
        {"item": "Core between opposite slot floors", "tier": 1, "printed": sp.h - 2 * s.depth, "drawing": (2 * (top - c["depth"])) if c else None,
         "ours": 2 * (top - o["depth"]), "tol": 0.005},
        {"item": "Centre bore diameter", "tier": 1, "printed": sp.bores[0][2] if sp.bores else None, "drawing": bore_d,
         "ours": 2 * min((float(r) for r in rd if abs(float(r) * 2 - (sp.bores[0][2] if sp.bores else 0)) < 0.01), default=float("nan")), "tol": 0.005},
        {"item": "Outer corner radius (count in ours: %d)" % rd.get(f"{sp.corner_r:g}", 0), "tier": 1, "printed": sp.corner_r,
         "drawing": (sum(cor_d) / len(cor_d)) if cor_d else None, "ours": sp.corner_r if rd.get(f"{sp.corner_r:g}") == 4 else None, "tol": 0.005},
        {"item": "Lip-tip round (count in ours: %d)" % rd.get(f"{s.tip_r:g}", 0), "tier": 2, "printed": None,
         "drawing": (sum(tip_d) / len(tip_d)) if tip_d else None, "ours": s.tip_r if rd.get(f"{s.tip_r:g}") else None, "tol": 0.05,
         "note": "drawn as an arc here, not sized; R0.3 printed in S5 p.756"},
        {"item": "Cavity wall end / 45 degree flank start (from the face)", "tier": 2, "printed": None, "drawing": c.get("d0"), "ours": o["d0"],
         "tol": 0.05, "not_independent": True, "note": "read from this drawing when the generator was written"},
        {"item": "Slot floor half width", "tier": 2, "printed": None, "drawing": c.get("floor_half"), "ours": o["floor_half"], "tol": 0.05,
         "not_independent": True, "note": "read from this drawing when the generator was written"},
    ]
    if s.groove_d or (c and c.get("groove_d", 0) > 1e-3):
        rows += [{"item": "Slot-floor centre groove depth", "tier": 2, "printed": None, "drawing": c.get("groove_d"), "ours": o["groove_d"], "tol": 0.02,
                  "not_independent": True, "note": "drawn, not dimensioned; measured from this drawing"},
                 {"item": "Slot-floor centre groove width", "tier": 2, "printed": None, "drawing": c.get("groove_w"), "ours": o["groove_w"], "tol": 0.02,
                  "not_independent": True, "note": "drawn, not dimensioned; measured from this drawing"}]
    return rows

def independent(code, props, build):
    sp = ext.parse(code).spec
    pub = sorted(sp.published_i); got = sorted((props["Iu"], props["Iv"]))
    rows = [{"item": "Sectional area, mm2", "published": sp.published_area, "ours": props["area"], "tol_pct": 0.3,
             "how": "exact integral over the built end face; the table prints 3 figures"},
            {"item": f"Mass, kg/m (area x {DENSITY:g} g/cm3)", "published": sp.published_mass, "ours": props["area"] * DENSITY / 1000,
             "tol_pct": 0.05 / sp.published_mass * 100 if abs(sp.published_mass * 10 - round(sp.published_mass * 10)) < 1e-9 else 0.005 / sp.published_mass * 100,
             "how": "half a unit of the printed digit; the catalogue prints no density"},
            {"item": "Second moment, smaller, mm4", "published": pub[0], "ours": got[0], "tol_pct": 1.0, "how": "exact integral about the centroid; 3 printed figures"},
            {"item": "Second moment, larger, mm4", "published": pub[1], "ours": got[1], "tol_pct": 1.0, "how": "exact integral about the centroid; 3 printed figures"}]
    pol = next((float(r[3]) for r in build["spec_rows"] if str(r[1]).startswith("polar moment")), None)
    if pol:
        rows.append({"item": "Ix + Iy from SolidCraft's own inertia tensor, mm4", "published": sum(pub), "ours": pol, "tol_pct": 1.0,
                     "how": "component.properties of the inserted part (a mesh integral)"})
    return rows

def notes(code, props, drw):
    sp = ext.parse(code).spec; s = sp.slot
    n = [f"Cavity wall end ({s.d0:g}) and slot floor half width ({s.floor_half:g}) are not printed: they were read from this drawing when the generator was written, so matching it again is not independent evidence.",
         f"Lip-tip round R{s.tip_r:g}: drawn as an arc but not sized on this page; R0.3 is printed on a 5 series section in S5 p.756 (sources.toml row 13).",
         f"Density: the catalogue prints none; mass uses {DENSITY:g} g/cm3."]
    if s.groove_d:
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
                     f"scale and marked), and the area is still within the 0.3 % band used for every printed area.")
    n.append("The catalogue prints no section modulus: the Z values above have nothing to be checked against.")
    return n
