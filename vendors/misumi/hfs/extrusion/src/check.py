"""Spec check for the MISUMI 5 series 2020, 2040, 4040, 2060, 2080, 4060, 4080, 2525 and 2550 extrusions: measures the part SolidCraft inserted with
SolidCraft's inspect commands and compares every dimension with the catalog value (sources.toml ids).

Section properties against the printed table (sources.toml rows 1900-1999): the cross-section area is the end-face area measured
by SolidCraft; the polar moment Ix + Iy comes from SolidCraft's inertia tensor (component.properties, plain codes only); Ix and Iy
separately are computed from the profile geometry (profiles.expected_moments), because SolidCraft's tensor of a long bar carries the
A L^2 / 12 term, which swamps a section moment of a few 10^3 mm4. The catalog prints area to 3 significant figures and moments to
3, so the area band is 0.3 % (never below half a unit of the last printed digit) and the moment band 1 %."""
from __future__ import annotations
import json, math
from runtime.check import Rows, run_measure, cyl_groups, uniq, find_key
from runtime.sc import slug
from . import ext, profiles as pr

POLAR_MAX_L = 1000.0     # mm: SolidCraft's inertia tensor of a long bar drifts from the section's polar moment as L grows (on 0.57.0:
                         # 2020 -1.4 % at 1500 mm and -3.3 % at 4000 mm, 2040 -2.1 % at 4000 mm), so the row is made up to here

def bore_diameter(g, bx, by):
    """Diameter of the bore at (bx, by): the innermost (smallest-radius) full cylinder about that axis, or None. g is cyl_groups(faces):
    {radius: [(origin, axis), ...]}. A boss or wall around the bore (the free sections' cavities) is always larger, so the bore is the
    smallest one by construction; a wrongly sized bore is returned as it is, so the caller's comparison fails."""
    rs = [rr for rr, lst in g.items() for (o, a) in lst if abs(o[1] - bx) < 0.01 and abs(o[2] - by) < 0.01 and abs(abs(a[0]) - 1) < 1e-6]
    return 2 * min(rs) if rs else None

def facing(sp, off):
    """The bottom slot facing the top slot at `off`. The outline runs CCW, so the top side's tangent points -x and the bottom's +x:
    the slot straight below the top one at `off` sits at -off along the bottom side (the 4060/4080 have two slots per face)."""
    assert -off in sp.slots["B"], f"no bottom slot faces the top slot at {off}"
    return -off

def on_shaft(thread):
    """The thread with start and end as X positions on the extrusion, from its left end, whichever way its axis points.

    SolidCraft counts both along the thread's axis from its axis point, so a tap in the wrong end can carry the numbers of a right one."""
    axis, at = thread.get("axis"), thread.get("axis_point")
    if axis is None or at is None:
        return thread
    start, end = sorted(at[0] + axis[0] * thread[key] for key in ("start", "end"))
    return dict(thread, start=start, end=end)


def side_hole_rows(R, e, faces):
    """What the wrench rows do not look at: a hole nobody asked for, one off the section's center line, and one drilled through one wall only."""
    sp = e.spec
    holes = [f for f in faces if f.get("cylinder") and abs(abs(f["cylinder"]["axis"][0]) - 1) > 1e-6]
    asked = []                                                 # (drill direction as an index into x, y, z; position along x)
    for side in e.wrench:
        orient = e.wrench[side]["orient"]
        for name, k in (("H", 1), ("V", 2)):
            if orient not in (name, "P"):
                continue
            xs = ext.wrench_positions(e, side)
            asked += [(k, x) for x in xs]
            label = f"wrench {side}" if orient != "P" else f"wrench {side} {'horizontal' if name == 'H' else 'vertical'}"
            mine = [f for f in holes if abs(abs(f["cylinder"]["axis"][k]) - 1) < 1e-6
                    and (f["cylinder"]["origin"][0] < e.length / 2 if side == "L" else f["cylinder"]["origin"][0] > e.length / 2)]
            off = [abs(f["cylinder"]["origin"][3 - k]) for f in mine]
            R.num(f"{label}: distance off the center line", 0, max(off) if off else None, 0.005, "S3 p.759 drawings")
            # the slot lips are the only walls beyond the slot floor, so a hole through both sides has wall faces out there on both
            floor = sp.extent[k - 1] / 2 - sp.slot.depth
            through = 0
            for x in xs:
                at = [f["centroid"][k] for f in mine if abs(f["cylinder"]["origin"][0] - x) < 0.005 and f.get("centroid")]
                through += bool(at) and min(at) < -floor and max(at) > floor
            R.eq(f"{label}: holes through both walls", len(xs), through, "S3 p.759 drawings")
    extra = {(tuple(round(abs(v), 3) for v in f["cylinder"]["axis"]), round(f["cylinder"]["origin"][0], 3)) for f in holes
             if not any(abs(abs(f["cylinder"]["axis"][k]) - 1) < 1e-6 and abs(f["cylinder"]["origin"][0] - x) < 0.005 for k, x in asked)}
    R.eq("side holes: none besides the requested wrench holes", 0, len(extra), "S3 p.759")


def _dist(B, p, q):
    return {"command": "inspect.measure", "params": {"items": [{"type": "face", "body": B, "point": p}, {"type": "face", "body": B, "point": q}]}}

def clear_x(e):
    """An x where no tap or wrench hole touches, to probe the plain section."""
    busy = []
    if "L" in e.end_tap: busy.append((0, e.spec.tap[1] + 1))
    if "R" in e.end_tap: busy.append((e.length - e.spec.tap[1] - 1, e.length))
    for s in e.wrench:
        for x in ext.wrench_positions(e, s): busy.append((x - e.wrench_d / 2 - 1, x + e.wrench_d / 2 + 1))
    for step in range(int(e.length)):
        c = e.length / 2 + (step // 2 + 1) * (1 if step % 2 else -1) * 1.0
        if 0 < c < e.length and not any(a <= c <= b for a, b in busy):
            return c
    return e.length / 2

def _w(x, p):      # sketch point -> world point at length position x
    return [x, p[0], p[1]]

def slot_pt(fr, u, v):
    """Sketch point at (u along the travel direction, v depth) of the slot whose frame (center, outward normal, travel direction) is `fr`."""
    (cx, cy), n, t = fr[0], fr[1], fr[2]
    return (cx + u * t[0] - v * n[0], cy + u * t[1] - v * n[1])

def first_frame(sp):
    """The frame of the first slot (lowest id) of a free section."""
    fs = pr.free_of(sp).frames
    return fs[sorted(fs)[0]]

def milled_normal(sp, n):
    """True when a side whose outward normal is n (sketch x, y) is one of the two milled faces of an HFSP5 (axis Z: the faces normal to the sketch's y)."""
    return (sp.mill_axis == "Z" and abs(n[1]) > 0.5) or (sp.mill_axis == "Y" and abs(n[0]) > 0.5)

def mill_in(sp, n):
    """How far in the outer face with outward normal n (sketch x, y) lies after milling: `mill` on the HFSP5's two milled faces, else 0. A wall
    measured from such a face is that much thinner than the base section's printed value."""
    return sp.mill if sp.mill_axis and milled_normal(sp, n) else 0.0

def less_milled(text, m0):
    return f"{text} less the milled {m0:g}" if m0 else text

def milled_slots(sp):
    """How many slots open on a milled face: the milling takes their R0.3 lip-tip rounds off (0.4 > 0.3)."""
    if not sp.mill_axis:
        return 0
    if sp.free:
        return sum(1 for (_, n, *_r) in pr.free_of(sp).frames.values() if milled_normal(sp, n))
    return sum(len(v) for side, v in sp.slots.items() if milled_normal(sp, pr.side_frame(sp, side)[0]))

# printed counts of the R1 rounds of each shape (S33 p.2689 "4-R1", "5-R1", "3-R1")
# and of the 3030 (S34 p.571 "4-R2")
CORNER_PRINTED = {"84040": 4, "84080": 4, "88080": 4, "840160": 4, "880160": 4, "8808040": 5,"30A20": 4, "45A20": 4, "60A20": 4, "404020": 5, "R404020": 4, "R2020": 3, "3030": 4, "3060": 4, "3090": 4, "30120": 4, "6060": 4, "6090": 4, "60120": 4, "5050": 4, "50100": 4, "100100": 4, "606030": 5,
                  "E30300": 4, }      # the EFS6 share the HFS6 outlines (S34 p.571 "4-R2")
# the free sections whose first slot's floor lies the printed core from the opposite slot's floor (the 3030: S34 p.571 "12", the common 30 - 2 x 9)
CORE_OPPOSITE = {"3030"}

def free_probes(e, x):
    """The slot's printed numbers on the first slot of a free section, and the printed core 8 of the two 404020 shapes."""
    sp = e.spec; s = sp.slot; B = e.code; src = sp.page
    fr = first_frame(sp)
    lip0 = sp.mill if milled_normal(sp, fr[1]) else 0.0                     # a slot on a milled face: its lip starts `mill` in
    P_ = lambda u, v: _w(x, slot_pt(fr, u, v))
    m, w = s.mouth / 2, s.cavity / 2
    out = [("slot mouth width", s.mouth, f"{src} '{s.mouth:g}'", _dist(B, P_(-m, s.lip / 2), P_(m, s.lip / 2))),
           ("slot cavity width", s.cavity, f"{src} '{s.cavity:g}'", _dist(B, P_(-w, (s.lip + s.d0) / 2), P_(w, (s.lip + s.d0) / 2))),
           ("lip thickness", s.lip - lip0, f"{src} '{s.lip:g}' less the milled {lip0:g}" if lip0 else f"{src} '{s.lip:g}'", _dist(B, P_(m + 1.5, lip0), P_(m + 1.5, s.lip)))]
    if sp.skey in ("404020", "R404020"):
        # the printed 8 beside a bore: the floor of the right slot of the lower block to the cavity wall 8 away (x = 14 and x = 6 from the centre)
        u = (s.floor_half + s.groove_w / 2) / 2
        out.append(("core (slot floor to cavity wall, printed 8)", 8.0, f"{src} '8'", _dist(B, _w(x, (14.0, -10.0 + u)), _w(x, (6.0, -10.0 + u)))))
    if sp.skey in CORE_OPPOSITE:
        u = s.floor_half / 2                 # off the centre bore, on both floors
        out.append(("core (slot floor to the opposite slot floor)", sp.core, f"{src} core '{sp.core:g}'", _dist(B, P_(u, s.depth), P_(u, s.depth + sp.core))))
    return out

def probes(e, x):
    """(label, spec, source id, command) distance probes at length position x."""
    sp = e.spec; s = sp.slot; B = e.code
    if sp.free:
        return free_probes(e, x)
    out = []
    side = "T"; off = sp.slots[side][0]
    sp_ = lambda sd, o, u, v: _w(x, pr.slot_point(sp, sd, o, u, v))
    m, w = s.mouth / 2, s.cavity / 2
    src = sp.page
    out.append(("slot mouth width", s.mouth, f"{src} '{s.mouth:g}'", _dist(B, sp_(side, off, -m, s.lip / 2), sp_(side, off, m, s.lip / 2))))
    out.append(("slot cavity width", s.cavity, f"{src} '{s.cavity:g}'", _dist(B, sp_(side, off, -w, (s.lip + s.d0) / 2), sp_(side, off, w, (s.lip + s.d0) / 2))))
    lip0 = sp.mill if milled_normal(sp, pr.side_frame(sp, side)[0]) else 0.0      # a slot on a milled face: its lip starts `mill` in (the printed 1.6 on the HFSP5)
    out.append(("lip thickness", s.lip - lip0, f"{src} '{s.lip:g}' less the milled {lip0:g}" if lip0 else f"{src} '{s.lip:g}'", _dist(B, sp_(side, off, m + 1.5, lip0), sp_(side, off, m + 1.5, s.lip))))
    u = (s.floor_half + s.groove_w / 2) / 2 if s.groove_d else 0.0     # beside the centre groove when there is one
    if sp.cross:
        # four bore cores around a central cavity (4040). Printed: the core 8 (slot floor to the cavity wall), the cavity 12 between its
        # walls, the lip 2 over the arm's tip, the web 1.5; measured from the drawing (tier 2): the arm's width
        c = sp.cross; tag = "measured from the drawing, not printed"
        yy = (off_L := sp.slots["L"][0])                          # a left slot; its floor beside the groove, on the side away from the bore's opening
        out.append(("distance between opposite slot floors (T to B)", sp.h - 2 * s.depth, f"{src} derived: height less two slot depths",
                    _dist(B, sp_("T", off, u, s.depth), sp_("B", -off, -u, s.depth))))
        out.append(("core (slot floor to central cavity wall)", sp.core, f"{src} core '{sp.core:g}'",
                    _dist(B, sp_("L", off_L, -u, s.depth), _w(x, (-c.wall, -(off_L - u))))))
        out.append(("central cavity width (wall to wall)", 2 * c.wall, f"{src} '12'",
                    _dist(B, _w(x, (-c.wall, -(off_L - u))), _w(x, (c.wall, -(off_L - u))))))
        m0 = mill_in(sp, (0.0, 1.0))
        out.append(("lip over the arm tip (outer face to cavity roof)", sp.slot.lip - m0, less_milled(f"{src} '{sp.slot.lip:g}'", m0),
                    _dist(B, _w(x, (0.0, sp.h / 2 - m0)), _w(x, (0.0, c.end)))))
        out.append(("web between a slot flank and the cavity flank", c.web, f"{src} '{c.web:g}'",
                    _dist(B, _w(x, flank_pt(sp, "slot")), _w(x, flank_pt(sp, "cavity")))))
        out.append(("central cavity arm width (tip, wall to wall)", 2 * c.arm_hw, f"{src} drawing, {tag}",
                    _dist(B, _w(x, (-c.arm_hw, (c.flank_c - c.arm_hw + c.end) / 2)), _w(x, (c.arm_hw, (c.flank_c - c.arm_hw + c.end) / 2)))))
        return out
    if sp.hollow:
        return out + hollow_probes(sp, x, sp_, u, src, B)
    if sp.void is None:
        out.append(("core width (slot floor to floor)", sp.h - 2 * s.depth, f"{src} core",
                    _dist(B, sp_("T", off, u, s.depth), sp_("B", facing(sp, off), -u, s.depth))))
        return out
    # two bore cores around a central cavity (2040): the printed core 8 runs from a slot floor to the cavity's roof (or floor); the
    # cavity itself is drawn, not dimensioned (sources.toml row 2005): measured from the drawing, marked tier 2
    v = sp.void; cy = max(sp.void_at); vl = lambda a, b: _w(x, (a, b + cy)); tag = "measured from the drawing, not printed"
    out.append(("distance between opposite slot floors (T to B)", sp.h - 2 * s.depth, f"{src} derived: height less two slot depths",
                _dist(B, sp_("T", off, u, s.depth), sp_("B", facing(sp, off), -u, s.depth))))
    out.append(("core (slot floor to central cavity)", sp.core, f"{src} core '{sp.core:g}'", _dist(B, sp_("T", off, u, s.depth), vl(-u, v.hh))))
    if len(sp.void_at) > 1:      # two cavities apart by the bore pitch: the core between them is the printed 8 as well (cavity floor to the next cavity's roof)
        lo = sorted(sp.void_at)[-2]
        out.append(("core between two central cavities", sp.core, f"{src} core '{sp.core:g}'", _dist(B, vl(-u, -v.hh), _w(x, (-u, lo + v.hh)))))
    if sp.void_hw_printed:
        m0 = mill_in(sp, (-1.0, 0.0))
        out.append(("leg (outer face to central cavity wall)", sp.w / 2 - v.hw - m0, less_milled(f"{src} '2'", m0), _dist(B, _w(x, (-sp.w / 2 + m0, cy)), _w(x, (-v.hw, cy)))))
    out.append(("central cavity width (wall to wall)", 2 * v.hw, f"{src} drawing, {tag}" if not sp.void_hw_printed else f"{src} '2' (outer face to wall)",
                _dist(B, vl(-v.hw, 0.0), vl(v.hw, 0.0))))
    out.append(("central cavity height (roof to floor)", 2 * v.hh, f"{src} '12'" if sp.void_hw_printed else f"{src} drawing, {tag}; roof = bore center less half the core",
                _dist(B, vl(0.0, v.hh), vl(0.0, -v.hh))))
    out.append(("central cavity wall length (shoulder to shoulder)", 2 * v.sh, f"{src} drawing, {tag}", _dist(B, vl(v.hw - 0.5, v.sh), vl(v.hw - 0.5, -v.sh))))
    return out

def hollow_probes(sp, x, sp_, u, src, B):
    """The 4060 and 4080: the printed core 8, the printed webs and legs, and the drawn web between a slot flank and the cavity flank (sources.toml
    rows 5001-5012). Point pairs lie on two faces; the distance is square to both."""
    s = sp.slot; hl = sp.hollow; out = []; tag = "measured from the drawing, not printed"
    p = sp.pitch; H = sp.h / 2; Wd = sp.w / 2; fd = hl.fweb * math.sqrt(2)
    off = sp.slots["T"][0]
    out.append(("distance between opposite slot floors (T to B)", sp.h - 2 * s.depth, f"{src} derived: height less two slot depths",
                _dist(B, sp_("T", off, u, s.depth), sp_("B", facing(sp, off), -u, s.depth))))
    y0 = p if hl.kind == "two" else p / 2                      # the bore row whose core is probed: its slot floor and the cavity wall beside it
    out.append(("core (slot floor to cavity wall)", sp.core, f"{src} core '{sp.core:g}'",
                _dist(B, _w(x, (Wd - s.depth, y0 + u)), _w(x, (Wd - s.depth - sp.core, y0)))))
    if hl.kind == "two":
        out.append(("web between the two cavities", hl.mweb, f"{src} '{hl.mweb:g}'", _dist(B, _w(x, (0.0, hl.mweb / 2)), _w(x, (0.0, -hl.mweb / 2)))))
        m0 = mill_in(sp, (0.0, 1.0))
        out.append(("lip over the arm tip (outer face to cavity roof)", s.lip - m0, less_milled(f"{src} '{s.lip:g}'", m0), _dist(B, _w(x, (0.0, H - m0)), _w(x, (0.0, H - s.lip)))))
        cm = s.floor_half - Wd + s.depth + fd                  # the cavity flank beside the right slot's upper flank lies on y - x = cm
        xw = p / 2 + s.floor_half; ln = p / 2 - hl.arm_hw
        m = ((xw + ln - cm) / 2, (xw + cm + ln) / 2)             # the middle of that flank
    else:
        out.append(("web between the central and an outer cavity", hl.mweb, f"{src} drawing 1.500; the 4060's printed 1.5 (data/series-common.csv)",
                    _dist(B, _w(x, (0.0, p / 2 + sp.core / 2)), _w(x, (0.0, p / 2 + sp.core / 2 + hl.mweb)))))
        m0 = mill_in(sp, (0.0, 1.0))
        out.append(("leg (outer face to cavity roof)", hl.leg - m0, less_milled(f"{src} '{hl.leg:g}'", m0), _dist(B, _w(x, (0.0, H - m0)), _w(x, (0.0, H - hl.leg)))))
        s0 = p / 2 + sp.core / 2 + hl.mweb; clo = p / 2 + s.floor_half - Wd + s.depth + fd; wl = Wd - hl.leg
        chi = Wd - s.depth + 1.5 * p - s.floor_half - fd; yw = (clo + chi) / 2          # the middle of the outer cavity's wall
        m1 = mill_in(sp, (1.0, 0.0))
        out.append(("leg (outer face to cavity wall)", hl.leg - m1, less_milled(f"{src} '{hl.leg:g}'", m1), _dist(B, _w(x, (Wd - m1, yw)), _w(x, (wl, yw)))))
        m = ((s0 - clo + wl) / 2, (s0 + wl + clo) / 2)
    # the foot of that point on the right slot's 45 degree flank (the printed-to-drawn web, square to both faces)
    foot = (m[0] + hl.fweb / math.sqrt(2), m[1] - hl.fweb / math.sqrt(2))
    out.append(("web between a slot flank and the cavity flank", hl.fweb, f"{src} drawing 1.500; the series web 1.5 (data/series-common.csv)", _dist(B, _w(x, foot), _w(x, m))))
    return out

def flank_pt(sp, which):
    """A point in the middle of the flank of the +y slot at x = +pitch / 2 (`slot`: its left flank) or of the cavity's flank beside it
    (`cavity`), in the section's coordinates: the two are parallel, the printed web 1.5 apart."""
    s = sp.slot; c = sp.cross; y0 = sp.h / 2 - s.depth
    if which == "slot":
        return (c.bore_c - s.floor_half - (s.depth - s.d0) / 2, y0 + (s.depth - s.d0) / 2)
    xa, xb = c.wall, c.arm_hw
    return ((xa + xb) / 2, c.flank_c - (xa + xb) / 2)

def _slot_depth(sp, side, off, faces):
    """Depth of one slot: its planar floor (a piece of it, the groove splits the floor) against the side's outer face, from model.faces."""
    n, t, c, _ = pr.side_frame(sp, side)
    fy, fz = pr.slot_point(sp, side, off, 0.0, sp.slot.depth)         # the floor's centre in the section (world Y, Z)
    ax = 1 if n[0] else 2                                             # the world axis the floor's normal lies along
    fl = [f for f in faces if f.get("plane_normal") and abs(abs(f["plane_normal"][ax]) - 1) < 1e-6
          and abs(f["centroid"][3 - ax] - (fz if ax == 1 else fy)) < sp.slot.floor_half and abs(f["centroid"][ax] - (fy if ax == 1 else fz)) < 0.01]
    if not fl:
        return None
    cen = fl[0]["centroid"]
    return c[0] * n[0] + c[1] * n[1] - (cen[1] * n[0] + cen[2] * n[1])

def free_slot_rows(R, sp, faces):
    """Depth of every slot of a free section (its planar floor against the outer face) and the groove of the first one (two flank planes)."""
    s = sp.slot; src = sp.page
    frames = pr.free_of(sp).frames
    for i, sid in enumerate(sorted(frames)):
        (cx, cy), n, t, _ = frames[sid]
        fc = (cx - s.depth * n[0], cy - s.depth * n[1])
        fl = [f for f in faces if f.get("plane_normal") and abs(abs(f["plane_normal"][1] * n[0] + f["plane_normal"][2] * n[1]) - 1) < 1e-6
              and abs((f["centroid"][1] - fc[0]) * t[0] + (f["centroid"][2] - fc[1]) * t[1]) < s.floor_half
              and abs((f["centroid"][1] - fc[0]) * n[0] + (f["centroid"][2] - fc[1]) * n[1]) < 0.01]
        dep = (cx * n[0] + cy * n[1]) - (fl[0]["centroid"][1] * n[0] + fl[0]["centroid"][2] * n[1]) if fl else None
        R.num("slot depth (outer face to floor)" if i == 0 else f"slot depth, slot {i + 1} (outer face to floor)", s.depth, dep, 0.005, f"{src} depth '{s.depth:g}'")
    if not s.groove_d:
        return
    (cx, cy), n, t, _ = frames[sorted(frames)[0]]
    fc = (cx - s.depth * n[0], cy - s.depth * n[1])
    sl = math.atan2(s.groove_d, s.groove_w / 2)                  # the flank's slope against the floor (30 degrees for the printed 120)
    gv = [f for f in faces if f.get("plane_normal")
          and abs(abs(f["plane_normal"][1] * t[0] + f["plane_normal"][2] * t[1]) - math.sin(sl)) < 1e-6
          and abs((f["centroid"][1] - fc[0]) * t[0] + (f["centroid"][2] - fc[1]) * t[1]) < s.groove_w / 2
          and -s.groove_d - 1e-6 < (f["centroid"][1] - fc[0]) * n[0] + (f["centroid"][2] - fc[1]) * n[1] < 1e-6]
    planes = {}
    for f in gv:
        nn = f["plane_normal"]; planes.setdefault((round(nn[1], 6), round(nn[2], 6)), (nn[1], nn[2], nn[1] * f["centroid"][1] + nn[2] * f["centroid"][2]))
    gsrc = f"{pr.groove_src(sp.key)[0]} Slot Bottom Details '{s.groove_d:g}', '{sp.groove_angle:g} deg'"
    R.eq("slot-floor center groove: two flank planes in the first slot", 2, len(planes), gsrc, "printed depth and angle; the width follows")
    if len(planes) == 2:
        (a1, b1, d1), (a2, b2, d2) = planes.values()
        det = a1 * b2 - a2 * b1
        ap = ((d1 * b2 - d2 * b1) / det, (a1 * d2 - a2 * d1) / det)               # the groove bottom: where the two planes meet
        R.num("slot-floor center groove depth", s.groove_d, (fc[0] - ap[0]) * n[0] + (fc[1] - ap[1]) * n[1], 0.005, gsrc, "printed depth and angle; the width follows")
        ff = fc[0] * n[0] + fc[1] * n[1]                                           # the floor plane n . p = ff
        us = []
        for a, b, d in ((a1, b1, d1), (a2, b2, d2)):
            dd = a * n[1] - b * n[0]
            py = (d * n[1] - b * ff) / dd; pz = (a * ff - d * n[0]) / dd
            us.append((py - fc[0]) * t[0] + (pz - fc[1]) * t[1])
        R.num("slot-floor center groove width", s.groove_w, abs(us[0] - us[1]), 0.005, gsrc, "printed depth and angle; the width follows")
    if s.side_d:
        side_groove_rows(R, sp, faces, fc, n, t, gsrc.split(" '")[0])

def side_groove_rows(R, sp, faces, fc, n, t, gsrc):
    """The groove either side of the center one in the first slot (EFS form): the two flank planes of each, their bottom and the angle between them."""
    s = sp.slot
    for name, sg in (("first", 1), ("second", -1)):
        planes = {}
        for f in faces:
            nn = f.get("plane_normal")
            if not nn:
                continue
            u = (f["centroid"][1] - fc[0]) * t[0] + (f["centroid"][2] - fc[1]) * t[1]; v = (f["centroid"][1] - fc[0]) * n[0] + (f["centroid"][2] - fc[1]) * n[1]
            a = nn[1] * t[0] + nn[2] * t[1]; b = nn[1] * n[0] + nn[2] * n[1]           # the normal in the slot's own axes (u along the floor, v outward)
            if s.groove_w / 2 < sg * u < s.floor_half and -s.side_d - 1e-3 < v < -1e-6 and abs(a) > 1e-3 and abs(b) > 1e-3:
                k = 1.0 if b > 0 else -1.0
                planes.setdefault((round(k * a, 6), round(k * b, 6)), (k * a, k * b, k * (a * u + b * v)))
        R.eq(f"slot-floor side groove, {name}: two flank planes", 2, len(planes), gsrc, "the EFS form of the slot bottom")
        if len(planes) == 2:
            (a1, b1, d1), (a2, b2, d2) = planes.values()
            det = a1 * b2 - a2 * b1
            R.num(f"slot-floor side groove, {name}: center from the slot's center line", s.side_at, sg * (d1 * b2 - d2 * b1) / det, 0.005, f"{gsrc} '{s.side_at:g}'")
            R.num(f"slot-floor side groove, {name}: included angle (degrees)", s.side_angle, 180.0 - math.degrees(math.acos(min(1.0, a1 * a2 + b1 * b2))), 0.05, f"{gsrc} '{s.side_angle:g} deg'")
            R.num(f"slot-floor side groove, {name}: depth", s.side_d, -(a1 * d2 - a2 * d1) / det, 0.005, f"{gsrc} drawing", "measured from the drawing, not printed")

# ---- printed walls, chambers, cores and webs inside a section ---------------------------------------------------------------------
# Each is (what, a, b, printed, source): a and b are about where the two arrows of the printed dimension end, (across, up) from the section's
# center. They only pick the two faces, which are parallel planes square to a-b; the distance is measured between the faces of the part.
R2_ = math.sqrt(0.5)

def _chain(axis, start, numbers, at, src, names=("core", "chamber")):
    """A printed dimension chain along an axis (0 = across, 1 = up) from `start`: cores and chambers in turn, `at` the place beside it on the other axis."""
    out = []; p = lambda v: (v, at) if axis == 0 else (at, v)
    for k, v in enumerate(numbers):
        out.append((f"{names[k % len(names)]} {'across' if axis == 0 else 'up'}, {start:g} to {start + v:g}", p(start), p(start + v), v, f"{src} '{v:g}'"))
        start += v
    return out

def _arm(x, y, half, floor, printed, src):
    """The arm between the two slots that meet at a corner, square to their 45 degree flanks. (x, y): the bore they face, `half` its distance to their
    floors, `floor` the half width of a floor."""
    sx, sy = math.copysign(1, x), math.copysign(1, y)
    a = (x + sx * (floor + 1.6), y + sy * (half + 1.6))                       # on the flank of the slot in the top or bottom face
    return ("arm between the two slots of a corner (flank to flank)", a, (a[0] + sx * printed * R2_, a[1] - sy * printed * R2_), printed, src)

def _web6(x, y, up, src):
    """The web 2 of the 6 series between a slot in the right outer face (at x, centered at y) and the chamber above it (up = 1) or below it (-1), square to
    the slot's flank."""
    a = (x - 7.2, y + up * 6.4)
    return ("web between a slot flank and the chamber flank", a, (a[0] - 2.0 * R2_, a[1] + up * 2.0 * R2_), 2.0, src)

def _hollow(where, x, y, src):
    """The square hollow in the outer corner (x, y) of an 8 series section: 6 x 6, 2 inside both outer faces."""
    sx, sy = math.copysign(1, x), math.copysign(1, y); u, v = x - 5 * sx, y - 5 * sy
    return [(f"{where} corner hollow: skin beside it", (x, v), (x - 2 * sx, v), 2.0, f"{src} '2'"),
            (f"{where} corner hollow: width", (x - 2 * sx, v), (x - 8 * sx, v), 6.0, f"{src} '6'"),
            (f"{where} corner hollow: skin {'over' if sy > 0 else 'under'} it", (u, y), (u, y - 2 * sy), 2.0, f"{src} '2'"),
            (f"{where} corner hollow: height", (u, y - 2 * sy), (u, y - 8 * sy), 6.0, f"{src} '6'")]

_WEB6 = "S36 p.576 and p.577 '2' (printed on the 3090 and 6090; the series web here)"
PRINTED_WALLS = {
    # 5 series
    "4040": _chain(0, -14.0, (8.0, 12.0, 8.0), 10.0, "S1 p.530") + _chain(1, -14.0, (8.0, 12.0, 8.0), 10.0, "S1 p.530") + [_arm(-10.0, 10.0, 4.0, 2.94, 1.5, "S1 p.530 '1.5'")],
    "2060": _chain(1, -24.0, (8.0, 12.0) * 2 + (8.0,), 1.7, "S31 p.2688") + [_arm(0.1, -20.0, 4.0, 2.94, 1.5, "S31 p.2688 '1.5'")],
    "2080": _chain(1, -34.0, (8.0, 12.0) * 3 + (8.0,), 1.7, "S31 p.2688") + [_arm(0.1, -30.0, 4.0, 2.94, 1.5, "S31 p.2688 '1.5'")],
    "4060": [("core up, 16 to 24", (10.0, 16.0), (10.0, 24.0), 8.0, "S31 p.2688 '8'")],
    "30A20": [("left wall", (-10.0, -2.0), (-8.0, -2.0), 2.0, "S33 p.2689 '2'")],
    "404020": [("wall under the bottom channel", (0.0, -20.0), (0.0, -18.0), 2.0, "S33 p.2689 '2'"),
               ("wall beside the left channel", (-20.0, 0.0), (-18.0, 0.0), 2.0, "S33 p.2689 '2' (printed at the bottom, drawn the same here)"),
               ("core up, 6 to 14", (-10.0, 6.0), (-10.0, 14.0), 8.0, "S33 p.2689 '8'")],
    "R404020": [("core up, -14 to -6", (10.0, -14.0), (10.0, -6.0), 8.0, "S33 p.2689 '8'"),
                ("core up, 6 to 14", (-10.0, 6.0), (-10.0, 14.0), 8.0, "S33 p.2689 '8' (printed on the lower block, drawn the same here)")],
    # 6 series
    "3060": [("core across, -6 to 6", (-6.0, 15.0), (6.0, 15.0), 12.0, "S36 p.573 '12'"), ("chamber wall to outer face", (13.0, 0.0), (15.0, 0.0), 2.0, "S36 p.573 '2'"),
             _web6(15.0, -15.0, 1, _WEB6)],
    "3090": _chain(1, -36.0, (12.0, 18.0) * 2 + (12.0,), 2.5, "S41 p.2728")
            + [("core across, -6 to 6", (-6.0, 30.0), (6.0, 30.0), 12.0, "S41 p.2728 '12'"), ("chamber wall to outer face", (12.0, 15.0), (15.0, 15.0), 3.0, "S41 p.2728 '3'"),
               _arm(0.1, 30.0, 6.0, 4.587, 2.0, "S41 p.2728 '2'"), _web6(15.0, 0.0, 1, "S41 p.2728 '2'")],
    "30120": _chain(1, -51.0, (12.0, 18.0) * 3 + (12.0,), 2.5, "S41 p.2728")
             + [("core across, -6 to 6", (-6.0, 45.0), (6.0, 45.0), 12.0, "S41 p.2728 '12'"), ("chamber wall to outer face", (12.0, 0.0), (15.0, 0.0), 3.0, "S41 p.2728 '3'"),
                _web6(15.0, -15.0, 1, _WEB6)],
    "6060": [("chamber roof to top face", (0.0, 27.0), (0.0, 30.0), 3.0, "S36 p.575 '3'"), _web6(30.0, -15.0, 1, _WEB6)],
    "6090": [("chamber wall to outer face", (27.0, 15.0), (30.0, 15.0), 3.0, "S41 p.2729 '3'"), ("wall behind the middle slot", (19.0, 0.0), (21.0, 0.0), 2.0, "S41 p.2729 '2'"),
             _web6(30.0, 0.0, -1, "S41 p.2729 '2'")],
    "60120": [(f"boss thickness, {side}{where}", (x, y - 3.0), (x, y + 3.0), 6.0, "S41 p.2729 '6'") for where, y in (("", 15.0), (", lower web", -15.0)) for side, x in (("right", 15.0), ("left", -15.0))]
             + [("core across, 9 to 21", (9.0, 45.0), (21.0, 45.0), 12.0, "S41 p.2729 '12'"), ("core up, 39 to 51", (15.0, 39.0), (15.0, 51.0), 12.0, "S41 p.2729 '12'"),
                _web6(30.0, 15.0, 1, _WEB6)],
    "5050": [_web6(25.0, -10.0, 1, _WEB6)],
    "50100": [("central chamber, wall to wall", (10.6, -9.0), (10.6, 9.0), 18.0, "S42 p.2731 '18'"), ("central chamber, wall to wall on the left", (-10.6, -9.0), (-10.6, 9.0), 18.0, "S42 p.2731 '18'"),
              ("central chamber, narrow middle", (1.0, -7.0), (1.0, 7.0), 14.0, "S36 p.579 '14'"), ("central chamber to the right outer face", (20.0, 1.0), (25.0, 1.0), 5.0, "S36 p.579 '5'"),
              ("central chamber to the left outer face", (-20.0, 1.0), (-25.0, 1.0), 5.0, "S36 p.579 '5' (printed on the right, drawn the same here)"),
              _web6(25.0, 15.0, 1, _WEB6)],
    "100100": [("chamber floor to the bottom face", (0.0, -50.0), (0.0, -45.0), 5.0, "S36 p.579 '5'"),
               ("chamber roof to the top face", (0.0, 45.0), (0.0, 50.0), 5.0, "S36 p.579 '5' (printed at the bottom, drawn the same here)"), _web6(50.0, -15.0, 1, _WEB6)],
    "606030": [("wall at the end of the lower arm", (0.0, -30.0), (0.0, -28.0), 2.0, "S42 p.2730 '2'"),
               ("wall at the end of the right arm", (28.0, 0.0), (30.0, 0.0), 2.0, "S42 p.2730 '2' (printed at the bottom, drawn the same here)"),
               ("core across, -21 to -9", (-21.0, -15.0), (-9.0, -15.0), 12.0, "S42 p.2730 '12'"), ("core up, 9 to 21", (15.0, 9.0), (15.0, 21.0), 12.0, "S42 p.2730 '12'"),
               ("web between a slot flank and the chamber flank", (7.2, 8.6), (7.2 + 2.0 * R2_, 8.6 - 2.0 * R2_), 2.0, _WEB6)],      # the slot in the inner face at x = 0
    "E30300": _chain(1, -141.0, (12.0, 18.0) * 9 + (12.0,), 3.0, "S41 p.2728")
              + [("chamber wall to outer face", (12.4, 120.0), (15.0, 120.0), 2.6, "S41 p.2728 '2.6'"), ("core across, -6 to 6", (-6.0, 135.0), (6.0, 135.0), 12.0, "S41 p.2728 '12'"),
                 _arm(0.1, 135.0, 6.0, 4.587, 2.0, "S41 p.2728 '2'")],
    # 8 series
    "84040": _hollow("upper right", 20.0, 20.0, "S37 p.631"),
    "84080": _hollow("upper left", -20.0, 40.0, "S37 p.633") + [("chamber wall to outer face", (17.0, 0.0), (20.0, 0.0), 3.0, "S37 p.633 '3'")],
    "88080": _hollow("upper left", -40.0, 40.0, "S37 p.635") + [("chamber roof to top face", (0.0, 37.5), (0.0, 40.0), 2.5, "S37 p.635 '2.5'")],
    "840160": _hollow("upper right", 20.0, 80.0, "S37 p.636") + _chain(1, -67.5, (15.0, 25.0) * 3 + (15.0,), 3.0, "S37 p.636")
              + [("chamber wall to outer face", (17.0, 0.0), (20.0, 0.0), 3.0, "S37 p.636 '3'")],
    "880160": _hollow("upper right", 40.0, 80.0, "S37 p.631 to p.636") + [("end chamber wall to outer face", (-40.0, -40.0), (-35.0, -40.0), 5.0, "S37 p.636 '5'")],
    "8808040": _hollow("lower right", 40.0, -40.0, "S37 p.637") + _hollow("lower left", -40.0, -40.0, "S37 p.637")
               + [("chamber wall to outer face", (37.5, 0.0), (40.0, 0.0), 2.5, "S37 p.637 '2.5'"),
                  ("core across, 12.5 to 27.5", (12.5, -20.0), (27.5, -20.0), 15.0, "S37 p.637 '15'"), ("core up, -27.5 to -12.5", (20.0, -27.5), (20.0, -12.5), 15.0, "S37 p.637 '15'")]}
# the one printed wall between two arcs: (what, outer radius, inner radius, their common center, printed, source)
PRINTED_ARC_WALLS = {"R2020": ("arc wall", 15.0, 14.0, (5.0, -5.0), 1.0, "S33 p.2689 '1'")}
BOSS_60120 = 10.0       # S41 p.2729: the boss of the 60120, from the inner side wall to where the web between the bosses begins

def web_faces_60120(sp):
    """Where the four flat faces of the 60120's two webs lie (up, at the center line), to pick them; the web's thickness is drawn, not printed."""
    return sorted(a[1] for lp in pr.free_of(sp).loops.values() for kind, a, b, *_ in lp
                  if kind == "L" and abs(a[1] - b[1]) < 1e-9 and abs(a[0] + b[0]) < 1e-6 and abs(a[1]) < 20.0)

# The shape revision (docs/designs.md) the code reader passes for new input. A part saved without the parameter is revision 1 and keeps the released walls:
# those that were not the printed value, as they were released (README "Shape revisions").
SHAPE_REVISION = 2
RELEASED_WALLS = {**{("60120", what): 5.875 for what, *_ in PRINTED_WALLS["60120"] if what.startswith("boss")},
                  **{("50100", what): 17.92 for what, *_ in PRINTED_WALLS["50100"] if "wall to wall" in what},
                  **{("606030", what): 2.157 for what, *_ in PRINTED_WALLS["606030"] if what.startswith("wall at the end")}}

def _plane(faces, p, n):
    """Where the planar face at the point p with the normal +-n lies along n; None when no face is there. A face can come in pieces (a slot floor on both
    sides of its groove): the piece farthest from its place counts, so one moved piece cannot hide behind the others. A cylinder is never a wall, though
    model.faces can report a normal for it (the pocket arc in each EFS6 chamber wall)."""
    want = p[0] * n[0] + p[1] * n[1]; beside = p[1] * n[0] - p[0] * n[1]
    at = [f["centroid"][1] * n[0] + f["centroid"][2] * n[1] for f in faces if f.get("plane_normal") and not f.get("cylinder")
          and abs(abs(f["plane_normal"][1] * n[0] + f["plane_normal"][2] * n[1]) - 1) < 1e-6
          and abs(f["centroid"][2] * n[0] - f["centroid"][1] * n[1] - beside) < 4.5]
    at = [v for v in at if abs(v - want) < 0.7]
    return max(at, key=lambda v: abs(v - want)) if at else None

def boss_rows(R, sp, faces, areas, length):
    """The printed length of the 60120's bosses, each from the inner side wall to where the flat web begins. `areas`: the measured areas of the four web
    faces, in the order of web_faces_60120; with the face's center they give both ends of the flat web."""
    for z, area in zip(web_faces_60120(sp), areas):
        mid = [f["centroid"][1] for f in faces if f.get("plane_normal") and abs(abs(f["plane_normal"][2]) - 1) < 1e-6
               and abs(f["centroid"][2] - z) < 0.3 and abs(f["centroid"][1]) < 4.5]
        for side, sx in (("right", 1.0), ("left", -1.0)):
            wall = _plane(faces, (19.0 * sx, z), (1.0, 0.0))
            got = None if wall is None or len(mid) != 1 else abs(wall) - sx * mid[0] - area / length / 2
            R.num(f"boss length from the inner side wall, {side}, web face at {z:g}", BOSS_60120, got, 0.005, "S41 p.2729 '10'")

def wall_rows(R, sp, faces, revision=SHAPE_REVISION):
    """The printed walls of a section (PRINTED_WALLS). `revision` is the shape_revision the part was built with: 1 for a saved part without the parameter."""
    for what, a, b, printed, src in PRINTED_WALLS.get(sp.skey, []):
        d = math.dist(a, b); n = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        ends = []; cut = 0.0
        for p, out in ((a, (-n[0], -n[1])), (b, n)):                          # an end on a milled outer face (HFSP5) lies `mill` further in
            reach = p[0] * out[0] + p[1] * out[1]
            m = mill_in(sp, out) if abs(reach - (sp.w if abs(n[0]) > 0.5 else sp.h) / 2) < 0.01 else 0.0
            ends.append((p[0] - m * out[0], p[1] - m * out[1])); cut += m
        want, note = printed - cut, ""
        if revision < 2 and (sp.skey, what) in RELEASED_WALLS:
            want = RELEASED_WALLS[(sp.skey, what)]; note = f"shape revision {revision}: the wall as released; the catalog prints {printed:g}"
        lo, hi = (_plane(faces, p, n) for p in ends)
        R.num(what, want, None if lo is None or hi is None else abs(hi - lo), 0.005, less_milled(src, cut), note)
    if sp.skey in PRINTED_ARC_WALLS:
        what, ro, ri, c, printed, src = PRINTED_ARC_WALLS[sp.skey]
        def arc(r):
            near = [(abs(f["cylinder"]["radius"] - r), f["cylinder"]["radius"], f["cylinder"]["origin"][1:3]) for f in faces if f.get("cylinder")
                    and abs(f["cylinder"]["radius"] - r) < 0.45 and math.dist(f["cylinder"]["origin"][1:3], c) < 0.5]
            return min(near)[1:] if near else None
        o, k = arc(ro), arc(ri)
        R.num(what, printed, None if o is None or k is None else o[0] - k[0] - math.dist(o[1], k[1]), 0.005, src, "the thinnest place between the two arcs")

def check(e, sc, out):
    sp = e.spec; s = sp.slot; B = e.code; L = e.length; src = sp.page
    x = clear_x(e)
    pb = probes(e, x)
    ew, eh = sp.extent
    if sp.free:
        endpt = [0, *slot_pt(first_frame(sp), s.mouth / 2 + 1.5, 1.0)]       # in the lip beside the first slot
    else:
        endpt = [0, ew / 2 - 2.0, eh / 2 - (s.lip - (sp.mill if sp.mill_axis == "Z" else 0.0)) / 2]
    cmds = [{"command": "inspect.measure", "params": {}},
            {"command": "model.faces", "params": {"body": B}},
            {"command": "model.threads", "params": {}},
            {"command": "inspect.measure", "params": {"items": [{"type": "face", "body": B, "point": endpt}]}},
            {"command": "component.metadata", "params": {"component": B}},
            {"command": "document.metadata", "params": {}}] + [c for *_, c in pb] + [
            {"command": "component.properties", "params": {"component": B}}] + (
            [{"command": "inspect.measure", "params": {"items": [{"type": "face", "body": B, "point": [x, 0.0, z]}]}} for z in web_faces_60120(sp)] if sp.key == "60120" else [])
    r = run_measure(sc, cmds, out, slug(e.code))
    m = r[0]
    faces = r[1]["faces"] if isinstance(r[1], dict) else r[1][0]["faces"]
    th = [on_shaft(t) for t in r[2]["threads"]]
    endface = r[3]["items"][0]["area_mm2"]
    cm, dm = r[4], r[5]
    R = Rows()
    body = m["bodies"][0]; bb = body["bbox"]
    R.eq("one closed body", 1, m["body_count"] if body["closed"] else 0, src)
    ew, eh = sp.extent
    if sp.mill_axis:      # the HFSP5's printed T and A (data/milled.csv), the section drawn across and along the milled faces
        tt, aa = sp.size_t, sp.size_a
        t_axis = 2 if sp.mill_axis == "Z" else 1
        a_axis = 3 - t_axis
        R.num("overall T (across the milled faces)", tt, bb["max"][t_axis] - bb["min"][t_axis], 0.005, f"{src} 'T {tt:g}'", f"the model's {sp.mill_axis}-normal faces; the page prints T +-0.05")
        R.num("overall A (the other way)", aa, bb["max"][a_axis] - bb["min"][a_axis], 0.005, f"{src} 'A {aa:g}'")
    R.num("overall width (Y)", ew, bb["max"][1] - bb["min"][1], 0.005, f"{src} '{ew:g}'")
    R.num("overall height (Z)", eh, bb["max"][2] - bb["min"][2], 0.005, f"{src} '{eh:g}'")
    R.num("length (X)", L, bb["max"][0] - bb["min"][0], 0.005, f"{src} L range", f"spec tol +-{e.tolerance}")
    props = r[6 + len(pb)]
    for (label, spec, sid, _), res in zip(pb, r[6:6 + len(pb)]):
        R.num(label, spec, res["distance_mm"], 0.005, sid)
    # slot depth: the planar floor face of the first top slot against the outer face (from model.faces)
    if sp.free:
        free_slot_rows(R, sp, faces)
        if sp.key == "60120":
            boss_rows(R, sp, faces, [q["items"][0]["area_mm2"] for q in r[7 + len(pb):]], L)
    else:
        fp = pr.slot_point(sp, "T", sp.slots["T"][0], 0.0, s.depth)
        for side in pr.SIDES:
            for k, off in enumerate(sorted(sp.slots.get(side, []))):
                R.num("slot depth (outer face to floor)" if (side, k) == ("T", 0) else f"slot depth, {side} slot {k + 1} (outer face to floor)", s.depth,
                      _slot_depth(sp, side, off, faces), 0.005, f"{src} depth '{s.depth:g}'")
    wall_rows(R, sp, faces)
    if s.groove_d and not sp.free:
        # centre V-groove of the top slot's floor: two flank planes (a wrench hole may cut each into pieces). Any piece's centroid
        # lies on its plane, so the planes are known exactly; their intersection is the groove bottom, their crossings of the floor
        # plane its edges.
        sl = math.atan2(s.groove_d, s.groove_w / 2)           # the flank's slope against the floor (30 degrees for the printed 120)
        gv = [f for f in faces if f.get("plane_normal") and abs(abs(f["plane_normal"][1]) - math.sin(sl)) < 1e-6
              and abs(f["centroid"][1] - fp[0]) < s.groove_w / 2 and fp[1] - s.groove_d < f["centroid"][2] < fp[1]]
        planes = {}
        for f in gv:
            n = f["plane_normal"]; planes.setdefault((round(n[1], 6), round(n[2], 6)), (n[1], n[2], n[1] * f["centroid"][1] + n[2] * f["centroid"][2]))
        gsrc, gnote = ((f"{pr.groove_src(sp.key)[0]} Slot Bottom Details '{s.groove_d:g}', '{sp.groove_angle:g} deg'", "printed depth and angle; the width follows") if sp.groove_angle
                       else (f"{src} drawing", "measured from the drawing, not printed"))
        R.eq("slot-floor center groove: two flank planes in the top slot" if sp.groove_angle else "slot-floor center groove: 45 degree planes in the top slot",
             2, len(planes), gsrc, gnote)
        if len(planes) == 2:
            (a1, b1, d1), (a2, b2, d2) = planes.values()
            det = a1 * b2 - a2 * b1
            z_apex = (a1 * d2 - a2 * d1) / det
            ys = sorted((d - b * fp[1]) / a for a, b, d in ((a1, b1, d1), (a2, b2, d2)))
            R.num("slot-floor center groove depth", s.groove_d, fp[1] - z_apex, 0.005, gsrc, gnote)
            R.num("slot-floor center groove width", s.groove_w, ys[1] - ys[0], 0.005, gsrc, gnote)
    ea = pr.expected_area(sp)
    R.num("cross-section area vs drawing", ea, endface, 0.001 * ea, f"{src} drawing", "area from the dimensions")
    tsrc = ""
    if sp.mill_axis:      # the HFSP5 page prints no area, mass or moment: no published row exists, our exact clip of the HFS5 section (expected_area, expected_moments) is the expectation
        ix, iy = pr.expected_moments(sp); pub = sorted((ix, iy))
    else:
        pa = sp.published_area
        tsrc = pr.TABLE_SRC.get(sp.page.split(" ", 1)[0], sp.page.split(" ", 1)[0]) + " " + src.split(" ", 1)[1]      # the product table: S22 p.529 / p.530 for the 2014 pages, S31 p.2688 for its own
        area_row = (f"cross-section area vs published {pa:g}", pa, endface, max(0.003 * pa, 0.5), tsrc)
        if (sp.key, "area") in pr.CONFLICTS:
            # 8 series gaps are declared against the table's whole-mm2 rounding.
            if sp.series == 8:
                area_row = (*area_row[:3], 0.5, area_row[4])
            R.conflict(*area_row, pr.CONFLICTS[(sp.key, "area")] + " (data/conflicts.csv)")
        else:
            R.num(*area_row, "published to 3 figures: band 0.3 % of the value, never below half a unit (0.5 mm2)")
        pm = sp.published_mass
        half = pr.MASS_HALF[sp.key]                 # half a unit of the printed digit, from the printed decimals ("3.10" is +-0.005, "3.1" is +-0.05)
        dn = pr.density(e.material, sp.page.split(' ', 1)[0])
        mass_row = (f"mass per meter vs published {pm:g} kg/m (consistency)", pm, endface * dn.value * 1e-3, half, tsrc)
        if pr.mass_conflict(sp.key, e.material):
            R.conflict(*mass_row, pr.mass_conflict(sp.key, e.material) + " (data/conflicts.csv)")
        else:
            R.num(*mass_row, f"area x {pr.density_text(dn)} (data/materials.csv): a check of our area against the printed area, not "
                             f"independent of it; band is half a unit of the printed digit")
        ix, iy = pr.expected_moments(sp)
        got = sorted((ix, iy)); pub = sorted(sp.published_i)
        for lab, g_, p_, u in (("smaller", got[0], pub[0], pr.MOMENT_UNIT[sp.skey][0]), ("larger", got[1], pub[1], pr.MOMENT_UNIT[sp.skey][1])):
            name = f"moment of inertia ({lab}), catalog section integration vs published (not a part measurement)"
            why = pr.moment_conflict(sp.key, lab)
            if why:      # declared: checked against the printed rounding, so it fails once it comes back inside it
                R.conflict(name, p_, g_, u / 2, tsrc, why + " (data/conflicts.csv)")
            else:
                R.num(name, p_, g_, 0.01 * p_, tsrc, "computed from the profile geometry (sources.toml 1900-1999); 1 % band, the table prints 3 figures")
    # RULING (E): a dimension listed in data/series-common.csv is one value for every profile of the series that has it: compare the
    # loaded profiles of this series field by field (against each other and against the table)
    mism = pr.shared_mismatches(sp.series)
    n_shared = len(pr.shared_values({k: p for k, p in pr.P.items() if p.series == sp.series}))
    R.true("catalog data consistency: no two profiles of the series carry different values for a shared dimension", not mism,
           "data/series-common.csv", "; ".join(mism) if mism else f"RULING (E): {n_shared} values, each defined once and read by every profile that has it")
    if not e.end_tap and not e.wrench and L <= POLAR_MAX_L:
        tot = props.get("total", props) if isinstance(props, dict) else {}
        tens = tot.get("inertia_g_mm2")
        vol, mass = body["volume_mm3"], body.get("mass_g") or m["total"].get("mass_g")
        polar = tens[0][0] * vol / (mass * L) if tens and mass else None
        pname = "polar moment Ix + Iy vs published (SolidCraft inertia tensor)"
        if sp.mill_axis:      # computed from the section clip, no published value: the tensor of SolidCraft against the exact moments
            R.num("polar moment Ix + Iy vs the exact clip of the section (SolidCraft inertia tensor)", sum(pub), polar, 0.01 * sum(pub), f"{src} drawing",
                  "I_xx / (rho L) from component.properties against expected_moments of the milled outline; no printed value exists on this page")
        elif sp.free and (sp.key, "moments") in pr.CONFLICTS:      # the same declared conflict, seen through SolidCraft's own inertia tensor (mesh integral: it varies a little with the length)
            R.conflict(pname, sum(pub), polar, sum(pr.MOMENT_UNIT[sp.skey]) / 2, tsrc,
                       pr.CONFLICTS[(sp.key, "moments")] + " (data/conflicts.csv; the same conflict through SolidCraft's inertia tensor, which varies by about 0.5 % with the length)")
        elif sp.free and (pr.moment_conflict(sp.key, "smaller") or pr.moment_conflict(sp.key, "larger")):
            # the smaller and larger moments are declared one by one against the printed table (rows above), so the tensor is checked
            # against the model's own Ix + Iy: the part SolidCraft built has the section the moment rows describe
            R.num("polar moment Ix + Iy vs the section's own moments (SolidCraft inertia tensor)", sum(pr.expected_moments(sp)), polar, 0.01 * sum(pr.expected_moments(sp)), f"{src} drawing",
                  "I_xx / (rho L) from component.properties against expected_moments of the section; the printed moments are declared conflicts (data/conflicts.csv)")
        else:
            R.num(pname, sum(pub), polar, 0.01 * sum(pub), tsrc,
                  "I_xx / (rho L) from component.properties; mesh integral, planar faces exact, bores within 0.1 %")
    g = cyl_groups(faces)
    for bx, by, d in pr.all_bores(sp):
        hits = [(o, a) for (o, a) in g.get(round(d / 2, 3), []) if abs(o[1] - bx) < 0.01 and abs(o[2] - by) < 0.01]
        R.true(f"bore O{d:g} at ({bx:g}, {by:g})", len(hits) >= 1, src)
    n_bore = {}
    for _, _, d in pr.all_bores(sp):
        n_bore[round(d / 2, 3)] = n_bore.get(round(d / 2, 3), 0) + 1
    for rr, cnt in sorted(n_bore.items()):
        got_n = len({(round(o[1], 2), round(o[2], 2)) for o, a in g.get(rr, []) if abs(abs(a[0]) - 1) < 1e-6})
        R.eq(f"bores O{2 * rr:g} (count)", cnt, got_n, src)
    hc = pr.hollow_arc_counts(sp)
    n_corner = len([1 for o, a in g.get(round(sp.corner_r, 3), []) if abs(abs(a[0]) - 1) < 1e-6])
    if sp.free:
        fc = pr.free_arc_counts(sp)
        R.at_least(f"outer corners R{sp.corner_r:g} (count): the printed {CORNER_PRINTED[sp.skey]}-R{sp.corner_r:g}", CORNER_PRINTED[sp.skey], n_corner, src, f"'{CORNER_PRINTED[sp.skey]}-R{sp.corner_r:g}'")
        n_tips = 2 * len(pr.free_of(sp).frames) - 2 * milled_slots(sp)
        for rr, cnt in sorted(fc.items()):
            if rr == round(s.tip_r, 3):
                cnt -= 2 * milled_slots(sp)
            n_r = len([1 for o, a in g.get(rr, []) if abs(abs(a[0]) - 1) < 1e-6])
            if rr == round(s.tip_r, 3):
                R.at_least(f"lip-tip and other rounds R{rr:g} (count; {n_tips} are the slots' lip tips)", cnt, n_r, f"{src} drawing", "measured; R0.3 printed on the page's slot detail")
            elif rr != round(sp.corner_r, 3):
                R.at_least(f"arcs R{rr:g} of the outline and cavities (count)", cnt, n_r, f"{src} drawing", "R15 / R20 printed on the page, the others measured from the drawing")
            else:
                R.at_least(f"rounds R{rr:g} of the outline and cavities (count, as built)", cnt, n_r, f"{src} drawing", "measured from the drawing; the printed count is the row above")
    elif hc.get(round(sp.corner_r, 3)):
        R.at_least(f"outer corners R{sp.corner_r:g} (count, with the cavity rounds of the same radius)", 4 + hc[round(sp.corner_r, 3)], n_corner, src, f"'4-R{sp.corner_r:g}'")
    else:
        R.eq(f"outer corners R{sp.corner_r:g} (count)", 4, n_corner, src, f"'4-R{sp.corner_r:g}'")
    n_tips = 2 * sum(len(v) for v in sp.slots.values()) - 2 * milled_slots(sp)       # the milled faces' slots have lost their R0.3 lip-tip rounds
    if sp.void and round(sp.void.r, 3) == round(s.tip_r, 3):
        n_tips += 8 * len(sp.void_at)                                # the eight rounds of each central cavity have the same radius
    n_tips += hc.get(round(s.tip_r, 3), 0)                            # the hollow's rounds of the tip radius (4060 arms)
    if sp.cross and round(sp.cross.arm_r, 3) == round(s.tip_r, 3):
        n_tips += 8                                                  # so have the eight rounds of the arm tips
    if not sp.free:
        R.at_least(f"lip-tip rounds R{s.tip_r:g} (count)", n_tips, len(g.get(round(s.tip_r, 3), [])), f"{src} drawing", "measured")
    if sp.void and sp.void.r > 0 and round(sp.void.r, 3) != round(s.tip_r, 3):
        R.at_least(f"central cavity rounds R{sp.void.r:g} (count)", 8 * len(sp.void_at), len(g.get(round(sp.void.r, 3), [])), f"{src} drawing", "measured from the drawing, not printed")
    for rr, cnt in sorted(hc.items()):
        if rr in (round(s.tip_r, 3), round(sp.corner_r, 3)) or rr * 2 in {round(d, 3) for *_, d in pr.all_bores(sp)}:
            continue                                                   # counted above, or a bore
        R.at_least(f"cavity rounds R{rr:g} (count)", cnt, len(g.get(rr, [])), f"{src} drawing", "measured from the drawing, not printed")
    if sp.cross:
        R.at_least(f"opening rounds R{sp.cross.notch_r:g} (count)", 8, len(g.get(round(sp.cross.notch_r, 3), [])), f"{src} drawing", "measured from the drawing, not printed")
    if not e.end_tap and not e.wrench:
        R.num("volume = area x L", ea * L, body["volume_mm3"], 0.001 * L * 2, "derived")
    thread, depth = sp.tap
    tapped = pr.tap_bores(sp) if sp.free else list(sp.bores)                                         # the printed number of tapped holes per end (S2 p.757): 4 on the 4060 and 4080 (the four outer bores)
    if e.end_tap:
        # the modelled hole of a tapped end is the printed pilot bore (the ISO tap drill), the thread on it is cosmetic: sources.toml row 1905
        for bx, by, d in tapped:
            dia = bore_diameter(g, bx, by)
            R.num(f"tapped bore ({bx:g}, {by:g}): diameter of the {thread} thread's hole = printed pilot bore", d, dia, 0.005,
                  "S1 drawing, S2 p.757", "tap drill, not the nominal thread diameter")
    for side in e.end_tap:
        sel =[t for t in th if (t["start"] < 1 if side == "L" else t["end"] > L - 1) and t["designation"] == thread]
        arcs = [pr.tap_arcs(sp, b) for b in tapped]                  # the lobed bore is four arcs between its lobes or notches, one thread feature on each
        R.eq(f"tap {side}: {thread} threads present", sum(arcs), len(sel), "S2 p.757",
             f"{len(tapped)} tapped hole(s) per end" + (f", {max(arcs)} thread features on the arcs of each bore" if max(arcs) > 1 else ""))
        for (bx, by, _), n in zip(tapped, arcs):
            here = [t for t in sel if t.get("axis_point") is not None and math.dist(t["axis_point"][1:3], (bx, by)) < 0.01]
            R.eq(f"tap {side}: {thread} on the bore at ({bx:g}, {by:g})", n, len(here), "S2 p.757")
        if sel:
            lens = [t["end"] - t["start"] for t in sel]
            if side in e.wrench:
                R.true(f"tap {side}: depth <= {depth:g} (wrench hole interrupts)", max(lens) <= depth + 0.01, "S2 p.757", f"{max(lens):.2f}")
            else:
                R.num(f"tap {side}: depth", depth, max(lens), 0.01, f"S2 p.757 '{thread} Depth {depth:g}'")
    R.eq("threads: none besides the requested end taps", len(e.end_tap) * sum(pr.tap_arcs(sp, b) for b in tapped), len(th), "S2 p.757")
    side_hole_rows(R, e, faces)
    for side in e.wrench:
        xs = ext.wrench_positions(e, side)
        d = e.wrench_d
        orient = e.wrench[side]["orient"]
        # P (crisscross) drills both directions at the same positions (S3 p.759 drawings); each direction is checked on its own.
        for name, axis in (("H", (0, 1, 0)), ("V", (0, 0, 1))):
            hs = [(rr, o, a) for rr, cylinders in g.items() for (o, a) in cylinders if abs(abs(a[1]) - axis[1]) < 1e-6 and abs(abs(a[2]) - axis[2]) < 1e-6
                  and (o[0] < L / 2 if side == "L" else o[0] > L / 2)]      # this end's holes only (the other end may use the same axis)
            label = f"wrench {side}" if orient != "P" else f"wrench {side} {'horizontal' if name == 'H' else 'vertical'}"
            if orient not in (name, "P"):
                continue
            diameters = [2 * rr for rr, _, _ in hs]
            # Report the worst measured diameter, so an extra wrong bore cannot hide.
            actual = max(diameters, key=lambda value: abs(value - d)) if diameters else None
            R.num(f"{label}: diameter", d, actual, 0.001, "S3 p.759 'd'")
            got_x = uniq([o[0] for rr, o, a in hs])
            R.eq(f"{label}: hole count", len(xs), len(got_x), "S3 p.759 rows")
            for i, (sx, gx) in enumerate(zip(sorted(xs), got_x)):
                R.num(f"{label}: hole {i + 1} position", sx, gx, 0.005, "S3 p.759 H/J/K from the end")
    R.eq("part number metadata", e.code, (cm.get("metadata") or cm).get("part_number"), "-")
    return R
