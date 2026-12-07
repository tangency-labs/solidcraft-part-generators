"""MISUMI aluminium extrusion cross-sections (5 series 2020): the catalogue dimensions and the outline they give, for the checker.

Every number is cited in sources.toml: "labelled" = printed on the catalogue drawing, "measured" = read from the vertex
coordinates of the vector drawing in the catalogue PDF (accuracy about 0.05 mm), "approximate" = not printed and not
measurable on the page (the part description says so).
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from pathlib import Path
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"

@dataclass(frozen=True)
class SlotDim:
    mouth: float        # opening between the lip tips
    lip: float          # lip thickness (outer face to cavity roof)
    cavity: float       # cavity width
    d0: float           # depth where the cavity wall ends and the 45 degree flank starts
    floor_half: float   # half width of the slot floor
    depth: float        # outer face to slot floor
    tip_r: float        # round on each lip tip outer corner
    groove_d: float = 0.0   # centre V-groove of the slot floor: depth below the floor (0 = none); measured from the drawing
    groove_w: float = 0.0   # its width at the floor

    def check(self):
        # the flank is 45 degrees: horizontal run equals vertical run
        run = self.cavity / 2 - self.floor_half
        assert abs((self.depth - self.d0) - run) < 0.06, (self.depth, self.d0, run)

@dataclass(frozen=True)
class Profile:
    key: str                 # "2020"
    series: int              # 5 or 6
    w: float                 # extent along sketch x (world Y)
    h: float                 # extent along sketch y (world Z)
    corner_r: float
    slot: SlotDim
    slots: dict              # side R/T/L/B -> offsets along the side (see side_frame)
    bores: tuple = ()        # (x, y, diameter) separate circles in the sketch
    tap: tuple = ("M5", 15.0)
    published_area: float = 0.0
    published_i: tuple = (0.0, 0.0)   # catalogue Ix, Iy in mm4 (axis naming as the catalogue's, compared sorted)
    page: str = ""
    # wrench access holes: H, J, K and the diameters allowed
    wrench_hjk: tuple = (10.0, 20.0, 20.0)
    wrench_d: tuple = (7.35,)
    published_mass: float = 0.0   # catalogue mass per metre, kg/m

# ---- one row per profile in data/profiles.csv (S1 p.529). The 45 degree flank is checked at load.

def _slots(txt):
    return {side.split(":")[0]: [num(o) for o in side.split(":")[1].split(";")] for side in txt.split("|")}

def _bores(txt):
    return tuple(tuple(num(v) for v in b.split(":")) for b in txt.split("|")) if txt else ()

P = {}
for _r in read_csv(DATA / "profiles.csv"):
    _sd = SlotDim(mouth=num(_r["mouth"]), lip=num(_r["lip"]), cavity=num(_r["cavity"]), d0=num(_r["d0"]),
                  floor_half=num(_r["floor_half"]), depth=num(_r["depth"]), tip_r=num(_r["tip_r"]),
                  groove_d=num(_r["groove_d"]) or 0.0, groove_w=num(_r["groove_w"]) or 0.0)
    _sd.check()
    P[_r["key"]] = Profile(_r["key"], int(_r["series"]), num(_r["w"]), num(_r["h"]), num(_r["corner_r"]), _sd, _slots(_r["slots"]),
                           _bores(_r["bores"]),
                           (_r["tap_thread"], num(_r["tap_depth"])), num(_r["published_area"]),
                           (num(_r["published_ix"]), num(_r["published_iy"])), _r["cite"],
                           (num(_r["wrench_h"]), num(_r["wrench_j"]), num(_r["wrench_k"])),
                           tuple(num(d) for d in _r["wrench_d"].split("|")), num(_r["published_mass"]))

# ---- geometry -----------------------------------------------------------------------------
SIDES = "RTLB"   # CCW: right (+x) first, then top (+y), left, bottom
def side_frame(p: Profile, side: str):
    """(outward normal n, tangent t, centre point of the side's outer face, half length). t = n rotated +90 degrees,
    the direction of travel of the CCW outline; offsets in p.slots are measured along t from the side's centre."""
    hx, hy = p.w / 2, p.h / 2
    return {"R": ((1, 0), (0, 1), (hx, 0), hy), "T": ((0, 1), (-1, 0), (0, hy), hx),
            "L": ((-1, 0), (0, -1), (-hx, 0), hy), "B": ((0, -1), (1, 0), (0, -hy), hx)}[side]

def slot_local(s: SlotDim):
    """Slot outline in (u along t, v depth) from the first lip tip to the last, with a fillet tag."""
    m, w, f = s.mouth / 2, s.cavity / 2, s.floor_half
    floor = [(-f, s.depth, ""), (f, s.depth, "")]
    if s.groove_d:
        gw = s.groove_w / 2
        floor = [(-f, s.depth, ""), (-gw, s.depth, ""), (0.0, s.depth + s.groove_d, ""), (gw, s.depth, ""), (f, s.depth, "")]
    return [(-m, 0.0, "mouth"), (-m, s.lip, ""), (-w, s.lip, ""), (-w, s.d0, "")] + floor + [
            (w, s.d0, ""), (w, s.lip, ""), (m, s.lip, ""), (m, 0.0, "mouth")]

def slot_point(p: Profile, side: str, off: float, u: float, v: float):
    """Sketch point at (u along the side's tangent, v depth) of the slot on `side` whose centre is `off` along it."""
    n, t, c, _ = side_frame(p, side)
    uu = off + u
    return (c[0] + uu * t[0] - v * n[0], c[1] + uu * t[1] - v * n[1])

def outline(p: Profile):
    """Closed outline CCW: list of (x, y, tag), tag in {"", "corner", "mouth"}. The corner point of a side's start comes first."""
    pts = []
    for side in SIDES:
        n, t, c, half = side_frame(p, side)
        # start corner of this side: centre - half * t
        pts.append((c[0] - half * t[0], c[1] - half * t[1], "corner"))
        for off in sorted(p.slots.get(side, [])):
            for u, v, tag in slot_local(p.slot):
                uu = off + u
                pts.append((c[0] + uu * t[0] - v * n[0], c[1] + uu * t[1] - v * n[1], tag))
    return pts

def _shoelace(poly):
    return sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
               for i in range(len(poly))) / 2

def expected_area(p: Profile) -> float:
    """Section area from the dimensions: outline minus the round-offs of the outer corners and lip tips, minus the bores."""
    a = abs(_shoelace([(x, y) for x, y, _ in outline(p)]))
    a -= 4 * p.corner_r ** 2 * (1 - math.pi / 4)
    n_slots = sum(len(v) for v in p.slots.values())
    a -= n_slots * 2 * p.slot.tip_r ** 2 * (1 - math.pi / 4)
    for _, _, d in p.bores:
        a -= math.pi * (d / 2) ** 2
    return a

def all_bores(p: Profile):
    return list(p.bores)

def _poly_moments(poly):
    """(area, Ix, Iy) of a polygon about the origin (Ix = integral y^2 dA, Iy = integral x^2 dA), signed by orientation."""
    A = Ix = Iy = 0.0
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]; x1, y1 = poly[(i + 1) % n]
        cr = x0 * y1 - x1 * y0
        A += cr
        Ix += (y0 * y0 + y0 * y1 + y1 * y1) * cr
        Iy += (x0 * x0 + x0 * x1 + x1 * x1) * cr
    return A / 2, Ix / 12, Iy / 12

def expected_moments(p: Profile):
    """(Ix, Iy) about the section centre from the outline and bores (round-offs of the corners and lip tips included)."""
    o = [(x, y) for x, y, _ in outline(p)]
    _, ix, iy = _poly_moments(o)
    sgn = 1 if _shoelace(o) > 0 else -1
    ix, iy = ix * sgn, iy * sgn
    # the round-offs (outer corners R, lip tips R): each takes away a spandrel of area r^2 (1 - pi/4) whose centroid lies
    # 0.2234 r from the sharp corner along both edges
    q = 1 - math.pi / 4
    n = len(outline(p))
    ol = outline(p)
    for i, (x, y, tag) in enumerate(ol):
        if tag not in ("corner", "mouth"):
            continue
        r = p.corner_r if tag == "corner" else p.slot.tip_r
        ax, ay, _ = ol[(i - 1) % n]; bx, by, _ = ol[(i + 1) % n]
        ul = math.hypot(ax - x, ay - y); vl = math.hypot(bx - x, by - y)
        cx = x + 0.2234 * r * ((ax - x) / ul + (bx - x) / vl)
        cy = y + 0.2234 * r * ((ay - y) / ul + (by - y) / vl)
        sa = r * r * q
        ix -= sa * cy * cy; iy -= sa * cx * cx
    for bx, by, d in p.bores:
        r = d / 2; ar = math.pi * r * r
        ix -= math.pi * r ** 4 / 4 + ar * by * by
        iy -= math.pi * r ** 4 / 4 + ar * bx * bx
    return ix, iy

if __name__ == "__main__":
    for k, p in P.items():
        ea = expected_area(p); ix, iy = expected_moments(p)
        print(k, "area", round(ea, 2), "published", p.published_area, f"{(ea/p.published_area-1)*100:+.2f}%",
              "I", round(ix), round(iy), "published", p.published_i)
