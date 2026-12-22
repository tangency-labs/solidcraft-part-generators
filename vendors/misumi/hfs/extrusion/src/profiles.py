"""MISUMI aluminum extrusion cross-sections (5 series 2020, 2040 and 4040): the catalog dimensions and the outline they give, for the checker.

Every number is cited in sources.toml: "labeled" = printed on the catalog drawing, "measured" = read from the vertex
coordinates of the vector drawing in the catalog PDF (accuracy about 0.05 mm), "approximate" = not printed and not
measurable on the page (the part description says so).
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from pathlib import Path
from runtime.table import read_csv, num
from .common import load as load_rows, fills as common_fills, applies as common_applies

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
    side_at: float = 0.0    # the EFS slot floor has a groove on each side of the center one, this far from it (0 = none)
    side_d: float = 0.0     # depth of each side groove: measured
    side_angle: float = 0.0 # its included angle, printed

    @property
    def side_edges(self) -> tuple:
        """(u of a side groove's edge toward the center, u of its outer edge) on the floor. The flank toward the center is as steep as the center
        groove's; the outer one follows from the printed included angle."""
        inner = math.atan2(self.groove_d, self.groove_w / 2)
        outer = math.pi - math.radians(self.side_angle) - inner
        return self.side_at - self.side_d / math.tan(inner), self.side_at + self.side_d / math.tan(outer)

    def check(self):
        # the flank is 45 degrees: horizontal run equals vertical run
        run = self.cavity / 2 - self.floor_half
        assert abs((self.depth - self.d0) - run) < 0.06, (self.depth, self.d0, run)

@dataclass(frozen=True)
class Void:
    """The closed central cavity of the two-bore profiles (2040): drawn between the two bore cores, not dimensioned (measured from
    the drawing). Symmetric about both axes: flat roof and floor 2 * hh apart, 45 degree flanks down to the shoulder at +-sh, the
    straight walls at +-hw, and a round of radius r on each of its eight corners at the shoulders."""
    hw: float           # half width: the wall at +-hw
    hh: float           # half height of the flat roof / floor (= pitch / 2 - core / 2, both printed)
    sh: float           # shoulder height: the walls run between +-sh
    r: float            # round on the shoulder corners (eight, drawn)
    fh: float           # half width of the flat roof / floor (the slot floor half width: the same 45 degree flank)

@dataclass(frozen=True)
class Cross:
    """The central cavity of the four-bore profile (4040): drawn, not fully dimensioned. One closed loop, symmetric about both axes and
    both diagonals: four arms (a rib of `arm_hw` half width ends 2 from each face, `end` from the center line) widening by 45 degree
    flanks to the walls at +-`wall` (printed: 6 / 8 / 12 / 8 / 6), and at each of the four diagonals the bore: the O4.2 circle, open
    over a wedge of +-`notch_deg` about the diagonal toward the center whose two straight sides run radially out to the core's faces
    (round `notch_r` where they meet a face). The arm tip corners are rounded `arm_r`. The flank lies `web` (printed 1.5) from the
    slot's own flank, which fixes its position (x + y = flank_c in the first quadrant)."""
    wall: float         # cavity wall at +-wall = pitch / 2 - core / 2 (printed pitch 20, core 8; also the printed 12 between the walls)
    end: float          # arm tip at +-end = h / 2 - lip (printed lip 2)
    arm_hw: float       # half width of an arm at its tip: measured
    web: float          # web between a slot flank and the cavity flank (printed 1.5)
    flank_c: float      # the cavity flank is the line x + y = flank_c (first quadrant): derived from web, the slot flank and the printed numbers
    arm_r: float        # round on the eight arm tip corners: measured
    notch_deg: float    # half angle of the bore's opening toward the centre: measured
    notch_r: float      # round where the opening's sides meet the core's faces (eight corners): measured
    bore_c: float       # bore centre at (+-bore_c, +-bore_c) = pitch / 2
    bore_r: float       # printed O4.2 / 2

@dataclass(frozen=True)
class Hollow:
    """The cavities of the two-column profiles with closed bore cores (4060 and 4080): drawn, only partly dimensioned. Each is one closed
    loop of lines and arcs. `kind` "two" (4060): two cavities, one above and one below the web (`mweb`, printed 1.5), each wrapping the two
    bore cores of its half (core 8 x 8 about each bore, inner corner round `core_r`), with an arm of half width `arm_hw` at the middle of
    each outer face (the lip 2 over it, printed) and a flank `fweb` from each slot's flank. `kind` "three" (4080): an outer cavity at each
    end (wall `leg` from the face, printed 3.5) with the two corner bores' cores in it, and a central cavity (the web `mweb` from the outer
    ones) into which the four middle bores open: each a circle opened over +-`notch_deg` about the direction away from the nearest slot row,
    its two sides straight and radial, round `notch_r` where they meet the circle. Corner rounds: `arm_r` (the 4060's arm and nook corners),
    `cav_r` (the 4080's cavity corners)."""
    kind: str
    arm_hw: float       # half width of the arm / nook (4060): measured
    arm_r: float        # round on the arm and nook corners (4060): measured
    fweb: float         # web between a slot flank and the cavity's flank, square to both: drawn, not printed (the back-solved dimension, see sources.toml)
    mweb: float         # web between two cavities: printed (4060 1.5) or measured (4080)
    core_r: float       # round on the inner corner of each bore core: measured
    cham: float         # 4060: leg of the 45 degree chamfer on each end of the web between the cavities: measured
    cav_r: float        # 4080: round on the cavity corners: measured
    notch_deg: float    # 4080: half angle of each middle bore's opening: measured
    notch_r: float      # 4080: round where an opening's sides meet the bore circle: measured
    leg: float          # 4080: face to the outer cavity's wall (printed 3.5); the roof of its top arm is the same distance in

@dataclass(frozen=True)
class Pocket:
    """The hollow in each outer corner of the 25 series sections (2525, 2550): drawn, not dimensioned (all measured, sources.toml rows 6001 to 6004).
    In the corner (+, +) of a square of half side X = w / 2 (the other corners are its mirror images): the top edge y = e and the right edge x = e
    with e = X - `skin`, the outer corner round `ro`, and on the inner side an arm of half width `hw` along the diagonal that ends in a half circle
    of radius `hw` whose center is (`cap`, `cap`); the arm widens at the wing line x + y = `wing` (square to the diagonal) into two lobes of radius
    `rl` that are tangent to the wing line and to the edge. One closed loop of lines and arcs per corner, symmetric about the diagonal."""
    skin: float         # outer face to the hollow's edge (the 1.3 skin)
    ro: float           # round on the hollow's outer corner
    rl: float           # round at each of the two lobe tips
    wing: float         # the wing line x + y = wing
    hw: float           # half width of the arm; also the radius of its end
    cap: float          # the arm's end is a half circle centred at (cap, cap)

@dataclass(frozen=True)
class Lobes:
    """The center bore of the 25 series sections with its four small holes (2525, 2550): the O6.8 bore (printed) is open over +-asin(`w` / R)
    about each diagonal into a neck of half width `w` whose sides run parallel to the diagonal out to a lobe, a circle of radius `r` whose center
    is `d` from the bore axis on the diagonal. One closed loop per bore: four bore arcs, four necks, four lobes (drawn, not dimensioned,
    sources.toml row 6003). The pink ring of the drawing is the catalog's marker for the tapping position, not geometry."""
    r: float            # lobe radius
    d: float            # lobe centre to bore axis, along the diagonal
    w: float            # half width of the neck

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
    core: float = 0.0             # printed 8: slot floor to the next cavity or slot floor (2020: floor to floor)
    pitch: float = 0.0            # printed 20 on the 2040: bore to bore (and the side slots' centre distance)
    void: Void | None = None      # the central cavity (2040), None when the section has none
    wrench_modelled: bool = True  # wrench access holes modelled for this profile (S3 p.759)
    cross: Cross | None = None    # the central cavity of the four-bore profile (4040); its bores are part of that loop, not separate circles
    void_at: tuple = (0.0,)       # centres (y) of the closed central cavities: one on the 2040, two on the 2060, three on the 2080 (data/profiles.csv void_at)
    groove_angle: float = 0.0     # included angle of the slot-floor groove, printed in the Slot Bottom Details (120 degrees; GROOVE_SRC), 0 = a groove measured from the drawing
    void_hw_printed: bool = False  # the cavity's wall distance is printed (the 2 on S31 p.2688), not measured
    edition: str = ""             # how the part text names the catalogue edition of this row's source ("" = the 2014 pages)
    hollow: "Hollow | None" = None   # the cavities of the 4060 / 4080 (closed loops of lines and arcs), None on the other profiles
    pocket: "Pocket | None" = None   # the hollow in each outer corner (2525, 2550), None on the other profiles
    lobes: "Lobes | None" = None     # the bores with their four small holes (2525, 2550): the bores are then part of these loops, not separate circles
    shape_web: float = 0.0        # free sections: the web between a slot flank and a cavity (the shared web, series-common.csv)
    free: bool = False            # a section from the table data/shape.csv (src/free.py): the angled, L-shaped and arched shapes of S33 p.2689
    tapped: tuple = ()            # free sections: which of `bores` carry the tapping ring (indices); the other sections tap every bore
    loop_bores: tuple = ()        # free sections: a bore that is part of a cavity's loop, not a separate circle: (x, y, diameter)
    mill_d: float = 0.0           # the depth milled off a milled face of the HFSP5 (data/series-common.csv mill_d), on the profiles it applies to
    mill_axis: str = ""           # "" = not a milled section; "Z" or "Y": the axis the two milled faces are normal to (T runs along it; data/milled.csv)
    base: str = ""                # a milled section: the key of the HFS5 section it is cut from
    size: str = ""                # a milled section: the size as the HFSP5 code writes it (4020 ...)
    size_a: float = 0.0           # a milled section: the printed A and T (S35 p.2690)
    size_t: float = 0.0

    hollow_side8: float = 0.0
    hollow_skin8: float = 0.0
    hollow_r8: float = 0.0

    @property
    def skey(self) -> str:
        """The key of the section's own data (the HFS5 section a milled one is cut from, else the profile itself)."""
        return self.base or self.key

    @property
    def mill(self) -> float:
        """The depth milled off each of the two faces at the ends of T: 0 on a section that is not milled."""
        return self.mill_d if self.mill_axis else 0.0

    @property
    def extent(self) -> tuple:
        """Overall (Y, Z) of the part's section: the section's w and h, less 2 x the milled depth along the milled axis."""
        return (self.w - (2 * self.mill if self.mill_axis == "Y" else 0.0), self.h - (2 * self.mill if self.mill_axis == "Z" else 0.0))

    @property
    def groove_sid(self) -> str:
        """The id of the source whose Slot Bottom Details give the groove (a milled section: its HFS5 section's page, the HFSP5 page prints none)."""
        return (P[self.base].page if self.base else self.page).split(" ", 1)[0]

# ---- one row per profile in data/profiles.csv (S1 p.529). The 45 degree flank is checked at load.

def _slots(txt):
    return {side.split(":")[0]: [num(o) for o in side.split(":")[1].split(";")] for side in txt.split("|")}

def _bores(txt):
    return tuple(tuple(num(v) for v in b.split(":")) for b in txt.split("|")) if txt else ()

# how the part text names a source's catalogue edition ("" = the 2014 pages of the first source; the 6 series page names its year); and the source whose
# product table (mass, area, moments) a profile's published figures come from (S22 for the 2014 pages' tables; the 2019 page holds its own)
EDITION = {"S41": "2019 (US) ","S37": "2014 ","S31": "2019 (US) ", "S33": "2019 (US) ", "S34": "2014 ", "S36": "2014 ", "S35": "2019 (US) "}
TABLE_SRC = {"S1": "S22"}
# where the slot-floor groove (depth and included angle) is printed, by the profile's own source: the 2014 pages print no angle, the 2019 US
# page 2686 does for all series (Slot Bottom Details, "Common to All Series"); (source id + page, how the part text names it, "" when it is the profile's own page)
# drawn-only dimension back-solved from the printed area (RULING D): profile -> (what, uncertainty u in mm: half the drawn line width of its 2014 drawing,
# the drawing's reading of it, sources.toml rows)
BACKSOLVED = {"2020": ("slot floor half width (d0 follows: the flank closes at 45 degrees)", 0.15, 2.939, "11, 12"),
              "45A20": ("distance of the left wall's inner face from the bore axis", 0.165, 8.113, "6102"),
              "30A20": ("distance of the cap's inner face from the bore axis", 0.165, 8.187, "6102")}
GROOVE_SRC = {"S41": ("S41 p.2728", ""),"S37": ("S37 p.631", ""),"S1": ("S32 p.2686", "2019 (US) p.2686"), "S31": ("S31 p.2688", ""), "S33": ("S33 p.2689", "")}
# the 2014 pages of the 6 series print no slot bottom; the 2019 US page of each size does (0.3 and 120 degrees on every one)
GROOVE_SRC6 = {"3030": ("S38 p.2723", "2019 (US) p.2723"), "3060": ("S39 p.2725", "2019 (US) p.2725"), "6060": ("S40 p.2727", "2019 (US) p.2727"),
               **{k: ("S41 p.2728", "2019 (US) p.2728") for k in ("3090", "30120")}, **{k: ("S41 p.2729", "2019 (US) p.2729") for k in ("6090", "60120")},
               "606030": ("S42 p.2730", "2019 (US) p.2730"), **{k: ("S42 p.2731", "2019 (US) p.2731") for k in ("5050", "50100", "100100")}}
def groove_src(key: str) -> tuple:
    """(source id and page, how the part text names that page, "" = the profile's own page) of the printed groove of one profile."""
    p = P[key]
    return GROOVE_SRC6.get(p.skey) or GROOVE_SRC[p.groove_sid]
P = {}
# one merged row per profile: data/profiles.csv (the profile's own values) plus data/series-common.csv (RULING E: every shared value is
# defined there once; a profile row that carries its own value for a shared column is refused)
ROWS, COMMON = load_rows(DATA / "profiles.csv", DATA / "series-common.csv")
for _r in ROWS:
    _sd = SlotDim(mouth=num(_r["mouth"]), lip=num(_r["lip"]), cavity=num(_r["cavity"]), d0=num(_r["d0"]),
                  floor_half=num(_r["floor_half"]), depth=num(_r["depth"]), tip_r=num(_r["tip_r"]),
                  groove_d=num(_r["groove_d"]) or 0.0, groove_w=num(_r["groove_w"]) or 0.0,
                  side_at=num(_r["groove_side_at"]) or 0.0, side_d=num(_r["groove_side_d"]) or 0.0, side_angle=num(_r["groove_side_angle"]) or 0.0)
    _sd.check()
    _ga = num(_r["groove_angle"]) if _r.get("groove_angle") else 0.0
    if _ga:        # printed included angle and depth: the width follows (the table's groove_w is that derived value, checked here)
        assert abs(_sd.groove_w - 2 * _sd.groove_d * math.tan(math.radians(_ga / 2))) < 1e-6, (_r["key"], _sd.groove_w)
    _void = None
    if _r["void_hw"]:
        _void = Void(num(_r["void_hw"]), num(_r["void_hh"]), num(_r["void_sh"]), num(_r["void_r"]) or 0.0,
                     num(_r["void_fh"]) if _r.get("void_fh") else _sd.floor_half)
        # the roof is the bore core's underside: bore centre minus half the printed core (8), both printed
        assert abs(_void.hh - (num(_r["pitch"]) / 2 - num(_r["core"]) / 2)) < 1e-9, _r["key"]
    _cross = None
    if _r["cross_web"]:
        _hh = num(_r["void_hh"]); _b = _bores(_r["bores"])[0]
        assert abs(_hh - (num(_r["pitch"]) / 2 - num(_r["core"]) / 2)) < 1e-9, _r["key"]
        _c = num(_r["pitch"]) / 2
        # the cavity flank is parallel to the slot's flank at the printed web: x + y = (c - floor_half) + (h / 2 - depth) - web * sqrt(2)
        _fc = (_c - _sd.floor_half) + (num(_r["h"]) / 2 - _sd.depth) - num(_r["cross_web"]) * math.sqrt(2)
        _cross = Cross(_hh, num(_r["h"]) / 2 - _sd.lip, num(_r["cross_arm_hw"]), num(_r["cross_web"]), _fc, num(_r["cross_arm_r"]),
                       num(_r["cross_notch_deg"]), num(_r["cross_notch_r"]), _c, _b[2] / 2)
    _hollow = None
    if _r.get("hollow"):
        _hollow = Hollow(_r["hollow"], *(num(_r[c]) or 0.0 for c in ("arm_hw", "arm_r", "fweb", "mweb", "core_r", "cham", "cav_r", "notch_deg", "notch_r", "leg")))
    _pocket = Pocket(*(num(_r[c]) for c in ("pk_skin", "pk_ro", "pk_rl", "pk_wing", "pk_hw", "pk_cap"))) if _r.get("pk_skin") else None
    _lobes = Lobes(num(_r["lobe_r"]), num(_r["lobe_d"]), num(_r["lobe_w"])) if _r.get("lobe_r") else None
    P[_r["key"]] = Profile(_r["key"], int(_r["series"]), num(_r["w"]), num(_r["h"]), num(_r["corner_r"]), _sd, _slots(_r["slots"]) if _r["slots"] else {},
                           _bores(_r["bores"]),
                           (_r["tap_thread"], num(_r["tap_depth"])), num(_r["published_area"]),
                           (num(_r["published_ix"]), num(_r["published_iy"])), _r["cite"],
                           (num(_r["wrench_h"]), num(_r["wrench_j"]), num(_r["wrench_k"])),
                           tuple(num(d) for d in _r["wrench_d"].split("|")), num(_r["published_mass"]),
                           num(_r["core"]), num(_r["pitch"]) or 0.0, _void, bool(num(_r["wrench_modelled"])), _cross,
                           tuple(num(v) for v in _r["void_at"].split("|")) if _r.get("void_at") else (0.0,), _ga,
                           bool(_r.get("void_hw_printed")), EDITION.get(_r["cite"].split(" ", 1)[0], ""), _hollow, _pocket, _lobes,
                           num(_r["shape_web"]) if _r.get("shape_web") else 0.0,
                           bool(_r.get("shape")), tuple(int(v) for v in _r["tapped"].split("|")) if _r.get("tapped") else (), _bores(_r["loop_bores"]) if _r.get("loop_bores") else (),
                           num(_r["mill_d"]) if _r.get("mill_d") else 0.0,
                           hollow_side8=num(_r["hollow_side8"]) or 0.0, hollow_skin8=num(_r["hollow_skin8"]) or 0.0, hollow_r8=num(_r["hollow_r8"]) or 0.0)

# ---- the milled sections of the HFSP5 (S35 p.2690): each is an HFS5 section with the two faces at the ends of T milled by mill_d --------------------
MILLED_CSV = read_csv(DATA / "milled.csv")
def _milled_profile(r: dict) -> "Profile":
    """The profile of one data/milled.csv row, cut from the HFS5 section it names. Refuses a row whose printed A and T do not follow from the
    base section and the milled depth (T = the base dimension across the milled faces less 2 x mill_d, A = the other one), or whose milled lip
    is not the printed 1.6 (params.csv lip_milled)."""
    import dataclasses
    b = P[r["base"]]
    if not b.mill_d:
        raise ValueError(f"data/milled.csv: {r['size']}: the base {r['base']} has no mill_d (data/series-common.csv)")
    across, along = (b.h, b.w) if r["axis"] == "Z" else (b.w, b.h)
    if abs(num(r["t"]) - (across - 2 * b.mill_d)) > 1e-9 or abs(num(r["a"]) - along) > 1e-9:
        raise ValueError(f"data/milled.csv: {r['size']}: printed T {r['t']} / A {r['a']} do not follow from the base {r['base']} "
                         f"({b.w:g} x {b.h:g}) milled by {b.mill_d:g} on the {r['axis']} faces")
    lip_m = num(next(x["value"] for x in read_csv(DATA / "params.csv") if x["name"] == "lip_milled"))
    if abs(b.slot.lip - b.mill_d - lip_m) > 1e-9:
        raise ValueError(f"data/milled.csv: {r['size']}: the lip {b.slot.lip:g} less the milled depth {b.mill_d:g} is not the printed {lip_m:g}")
    return dataclasses.replace(b, key="P" + r["size"], mill_axis=r["axis"], base=r["base"], size=r["size"], size_a=num(r["a"]), size_t=num(r["t"]),
                               page=f"{r['source']} p.2690", edition=EDITION[r["source"]], published_area=0.0, published_i=(0.0, 0.0), published_mass=0.0)
MILLED = {}
for _m in MILLED_CSV:
    P["P" + _m["size"]] = MILLED[_m["size"]] = _milled_profile(_m)

# ---- the shared dimensions (RULING E) -------------------------------------------------------------------------------------------
# where each shared field of data/series-common.csv lives on a loaded Profile
_ACCESS = {"hollow_side8": lambda p: p.hollow_side8, "hollow_skin8": lambda p: p.hollow_skin8, "hollow_r8": lambda p: p.hollow_r8,
    "corner_r": lambda p: p.corner_r, "mouth": lambda p: p.slot.mouth, "lip": lambda p: p.slot.lip, "cavity": lambda p: p.slot.cavity,
    "depth": lambda p: p.slot.depth, "d0": lambda p: p.slot.d0, "floor_half": lambda p: p.slot.floor_half, "tip_r": lambda p: p.slot.tip_r,
    "groove_d": lambda p: p.slot.groove_d, "groove_w": lambda p: p.slot.groove_w, "groove_angle": lambda p: p.groove_angle,
    "groove_side_at": lambda p: p.slot.side_at, "groove_side_d": lambda p: p.slot.side_d, "groove_side_angle": lambda p: p.slot.side_angle,
    "core": lambda p: p.core, "pitch": lambda p: p.pitch, "bore_d": lambda p: tuple(sorted({b[2] for i, b in enumerate(list(p.bores) + (list(p.loop_bores) if p.tapped else [])) if not p.tapped or i in p.tapped})),
    "tap_thread": lambda p: p.tap[0], "tap_depth": lambda p: p.tap[1], "wrench_h": lambda p: p.wrench_hjk[0],
    "wrench_j": lambda p: p.wrench_hjk[1], "wrench_k": lambda p: p.wrench_hjk[2], "wrench_d": lambda p: p.wrench_d,
    "void_hw": lambda p: p.void.hw, "void_sh": lambda p: p.void.sh, "void_r": lambda p: p.void.r,
    "cross_web": lambda p: p.cross.web, "cross_arm_hw": lambda p: p.cross.arm_hw, "cross_arm_r": lambda p: p.cross.arm_r,
    "cross_notch_deg": lambda p: p.cross.notch_deg, "cross_notch_r": lambda p: p.cross.notch_r,
    "shape_web": lambda p: p.shape_web, "fweb": lambda p: p.hollow.fweb, "mweb": lambda p: p.hollow.mweb, "arm_hw": lambda p: p.hollow.arm_hw, "arm_r": lambda p: p.hollow.arm_r,
    "core_r": lambda p: p.hollow.core_r, "notch_deg": lambda p: p.hollow.notch_deg, "notch_r": lambda p: p.hollow.notch_r,
    "lobe_r": lambda p: p.lobes.r, "lobe_d": lambda p: p.lobes.d, "lobe_w": lambda p: p.lobes.w,
    "pk_skin": lambda p: p.pocket.skin, "pk_ro": lambda p: p.pocket.ro, "pk_rl": lambda p: p.pocket.rl, "pk_wing": lambda p: p.pocket.wing,
    "pk_hw": lambda p: p.pocket.hw, "pk_cap": lambda p: p.pocket.cap, "mill_d": lambda p: p.mill_d,
}

def _as_value(field: str, txt: str):
    if field in ("tap_thread",):
        return txt
    if field == "wrench_d":
        return tuple(num(v) for v in txt.split("|"))
    if field == "bore_d":
        return (num(txt),)
    return num(txt)

def shared_values(profiles: dict | None = None) -> list[tuple]:
    """Every shared dimension as it stands on the loaded profiles: (common row name, profile key, field, value on the Profile, value in the table)."""
    profiles = P if profiles is None else profiles
    out = []
    for r in COMMON:
        ap = common_applies(r)
        for f, only in common_fills(r):
            for k, p in profiles.items():
                if (ap is not None and k not in ap) or (only is not None and k not in only):
                    continue
                out.append((r["name"], k, f, _ACCESS[f](p), _as_value(f, r["value"])))
    return out

def shared_mismatches(series: int, profiles: dict | None = None) -> list[str]:
    """Where two profiles of this series carry different values for a dimension listed as shared in data/series-common.csv, or where a profile
    differs from the table: one line each. [] when every shared dimension is the same on every profile that has it."""
    profiles = P if profiles is None else profiles
    mine = {k: p for k, p in profiles.items() if p.series == series}
    seen: dict[str, dict[str, object]] = {}
    out = []
    for name, k, f, got, want in shared_values(mine):
        seen.setdefault(name, {})[f"{k}.{f}"] = got
        close = (all(abs(a - b) < 1e-9 for a, b in zip(got, want)) and len(got) == len(want)) if isinstance(got, tuple) else (
            abs(got - want) < 1e-9 if isinstance(got, (int, float)) else got == want)
        if not close:
            out.append(f"{k} {f} is {got} where series-common.csv {name} gives {want}")
    for name, vals in seen.items():
        if len({v for v in vals.values()}) > 1:
            out.append(f"{name}: " + ", ".join(f"{a} = {b}" for a, b in vals.items()))
    return out

# ---- geometry -----------------------------------------------------------------------------
SIDES = "RTLB"   # CCW: right (+x) first, then top (+y), left, bottom
def side_frame(p: Profile, side: str):
    """(outward normal n, tangent t, center point of the side's outer face, half length). t = n rotated +90 degrees,
    the direction of travel of the CCW outline; offsets in p.slots are measured along t from the side's center."""
    hx, hy = p.w / 2, p.h / 2
    return {"R": ((1, 0), (0, 1), (hx, 0), hy), "T": ((0, 1), (-1, 0), (0, hy), hx),
            "L": ((-1, 0), (0, -1), (-hx, 0), hy), "B": ((0, -1), (1, 0), (0, -hy), hx)}[side]

def slot_local(s: SlotDim):
    """Slot outline in (u along t, v depth) from the first lip tip to the last, with a fillet tag."""
    m, w, f = s.mouth / 2, s.cavity / 2, s.floor_half
    floor = [(-f, s.depth, ""), (f, s.depth, "")]
    if s.groove_d:
        gw = s.groove_w / 2
        half = [(0.0, s.depth + s.groove_d, ""), (gw, s.depth, "")]
        if s.side_d:
            a, b = s.side_edges
            half += [(a, s.depth, ""), (s.side_at, s.depth + s.side_d, ""), (b, s.depth, "")]
        half.append((f, s.depth, ""))
        floor = [(-u, v, tag) for u, v, tag in reversed(half[1:])] + half
    return [(-m, 0.0, "mouth"), (-m, s.lip, ""), (-w, s.lip, ""), (-w, s.d0, "")] + floor + [
            (w, s.d0, ""), (w, s.lip, ""), (m, s.lip, ""), (m, 0.0, "mouth")]

def slot_point(p: Profile, side: str, off: float, u: float, v: float):
    """Sketch point at (u along the side's tangent, v depth) of the slot on `side` whose center is `off` along it."""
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

def void_outline(p: Profile, cy: float = 0.0):
    """The outline of the central cavity centered at height cy, counter-clockwise: list of (x, y, rounded). The eight shoulder corners
    are rounded (R void.r)."""
    v = p.void
    if v is None:
        return []
    f, fx = v.fh, v.fh + (v.hh - v.sh)          # roof half width; where the 45 degree flank meets the shoulder line
    o = [(v.hw, -v.sh, True), (v.hw, v.sh, True), (fx, v.sh, True), (f, v.hh, False), (-f, v.hh, False), (-fx, v.sh, True),
         (-v.hw, v.sh, True), (-v.hw, -v.sh, True), (-fx, -v.sh, True), (-f, -v.hh, False), (f, -v.hh, False), (fx, -v.sh, True)]
    return [(x, y + cy, r) for x, y, r in o]

# ---- the four-bore profile's cavity: an exact closed loop of lines and arcs ------------------------------------------------------
def _fillet_chain(pts, radii):
    """A polyline through `pts` whose interior vertex i is rounded with radius radii[i] (0 = sharp): [("L", p, q) | ("A", center, r, a0, sweep)],
    the arc turning with the polyline (a0 the angle of its first tangent point about the center, sweep signed, radians)."""
    n = len(pts); cut = []
    for i in range(1, n - 1):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
        l1, l2 = math.hypot(x1 - x0, y1 - y0), math.hypot(x2 - x1, y2 - y1)
        d1, d2 = ((x1 - x0) / l1, (y1 - y0) / l1), ((x2 - x1) / l2, (y2 - y1) / l2)
        r = radii[i]
        if not r:
            cut.append(((x1, y1), (x1, y1), None)); continue
        phi = math.atan2(d1[0] * d2[1] - d1[1] * d2[0], d1[0] * d2[0] + d1[1] * d2[1])      # signed turn, left positive
        t = r * math.tan(abs(phi) / 2)
        assert t < min(l1, l2) - 1e-9, (pts[i], r)
        a = (x1 - d1[0] * t, y1 - d1[1] * t); b = (x1 + d2[0] * t, y1 + d2[1] * t)
        nx, ny = (-d1[1], d1[0]) if phi > 0 else (d1[1], -d1[0])
        c = (a[0] + nx * r, a[1] + ny * r)
        cut.append((a, b, (c, r, math.atan2(a[1] - c[1], a[0] - c[0]), phi)))
    segs = []; cur = pts[0]
    for i, (a, b, arc) in enumerate(cut, 1):
        if math.dist(cur, a) > 1e-12: segs.append(("L", cur, a))
        if arc: segs.append(("A",) + arc)
        cur = b
    if math.dist(cur, pts[-1]) > 1e-12: segs.append(("L", cur, pts[-1]))
    return segs

def _rot(q, k):
    """Point q turned by k quarter turns counter-clockwise."""
    x, y = q
    for _ in range(k % 4): x, y = -y, x
    return (x, y)

def _rot_seg(s, k):
    if s[0] == "L": return ("L", _rot(s[1], k), _rot(s[2], k))
    return ("A", _rot(s[1], k), s[2], s[3] + k * math.pi / 2, s[4])

def cross_loop(p: Profile):
    """The central cavity's loop, counter-clockwise (the cavity on the left): list of ("L", p, q) and ("A", center, r, a0, sweep). The
    first quadrant's chain runs from the end of the bore (+,+) arc, out along its radial side to the wall, up the wall, along the
    flank, round the +y arm's tip and back down the other side to the next bore; the other three are that chain turned by quarter turns."""
    c = p.cross
    if c is None: return []
    b = math.radians(45.0 - c.notch_deg)                    # the opening's sides lie at 225 deg -+ notch_deg: here 15 deg off the axes
    ca, sa = math.cos(b), math.sin(b)
    t = (c.bore_c - c.wall) / ca                            # the radial side from the bore centre to the core's face
    e1 = (c.bore_c - c.bore_r * ca, c.bore_c - c.bore_r * sa)    # where it leaves the bore circle (the side meeting the x = wall face)
    yw = c.bore_c - t * sa
    ys = c.flank_c - c.wall; ya = c.flank_c - c.arm_hw      # flank from (wall, ys) to (arm_hw, ya)
    mir = lambda q: (-q[0], q[1])
    pts = [e1, (c.wall, yw), (c.wall, ys), (c.arm_hw, ya), (c.arm_hw, c.end), (-c.arm_hw, c.end), (-c.arm_hw, ya), (-c.wall, ys), (-c.wall, yw), mir(e1)]
    rad = [0, c.notch_r, 0, 0, c.arm_r, c.arm_r, 0, 0, c.notch_r, 0]
    chain = _fillet_chain(pts, rad)
    # after each chain the arc of the next bore (-,+) (the chain's end point lies at -15 deg about that bore's centre, its other side at
    # 285 deg): 300 degrees counter-clockwise round the far side
    out = []
    a0 = math.atan2(-c.bore_r * sa, c.bore_r * ca)
    arc = ("A", (-c.bore_c, c.bore_c), c.bore_r, a0, 2 * math.pi - 2 * math.radians(c.notch_deg))
    for k in range(4):
        out += [_rot_seg(s, k) for s in chain] + [_rot_seg(arc, k)]
    return out

# ---- the 4060 / 4080 cavities: closed loops of lines and arcs, built from half and quarter chains by symmetry --------------------
def _map_seg(s, f, det):
    """A segment under the point map `f` (a reflection or a rotation by half a turn; det its determinant, -1 for a reflection)."""
    if s[0] == "L": return ("L", f(s[1]), f(s[2]))
    c, r, a0 = s[1], s[2], s[3]
    st = f((c[0] + r * math.cos(a0), c[1] + r * math.sin(a0))); c2 = f(c)
    return ("A", c2, r, math.atan2(st[1] - c2[1], st[0] - c2[0]), s[4] * det)

def _rev_seg(s):
    return ("L", s[2], s[1]) if s[0] == "L" else ("A", s[1], s[2], s[3] + s[4], -s[4])

def _rev(chain):
    return [_rev_seg(s) for s in reversed(chain)]

_MX = (lambda q: (-q[0], q[1]), -1); _MY = (lambda q: (q[0], -q[1]), -1); _R2 = (lambda q: (-q[0], -q[1]), 1)
def _xf(chain, m):
    return [_map_seg(s, *m) for s in chain]

def hollow_loops(p: Profile):
    """The closed cavities of the 4060 / 4080, each counter-clockwise (the cavity on the left): a list of loops of ("L", p, q) and
    ("A", center, r, a0, sweep). Every straight edge is placed from printed numbers (the slot, the core 8, the bore pitch 20, the lip 2,
    the leg 3.5, the web 1.5 between the cavities) and the web `fweb` from each slot's 45 degree flank; the rest is measured (Hollow)."""
    h = p.hollow
    if h is None: return []
    s = p.slot; hx, hy, pt = p.w / 2, p.h / 2, p.pitch / 2; fh, dep, k = s.floor_half, s.depth, h.fweb * math.sqrt(2)
    if h.kind == "two":
        mw, xw = h.mweb / 2, pt + fh                           # the web's half thickness; the wall beside its ends (pitch / 2 + slot floor half width)
        c_top = (pt - fh) + (hy - dep) - k                     # x + y of the flank beside a top slot's left flank
        c_side = (hx - dep) + (2 * pt - fh) - k                # x + y of the flank beside the lower flank of the right slot at y = pitch
        c_mid = fh - (hx - dep) + k                            # y - x of the flank beside the upper flank of the right slot at y = 0
        ln, un, yb, xc = pt - h.arm_hw, pt + h.arm_hw, 2 * pt - p.core / 2, pt - p.core / 2
        pts = [(0, mw), (xw - h.cham, mw), (xw, mw + h.cham), (xw, xw + c_mid), (ln - c_mid, ln), (hx - s.lip, ln), (hx - s.lip, un), (c_side - un, un),
               (c_side - yb, yb), (xc, yb), (xc, c_top - xc), (h.arm_hw, c_top - h.arm_hw), (h.arm_hw, hy - s.lip), (0, hy - s.lip)]
        rad = [0, 0, 0, 0, h.arm_r, h.arm_r, h.arm_r, h.arm_r, 0, h.core_r, 0, h.arm_r, h.arm_r, 0]
        half = _fillet_chain(pts, rad)
        up = half + _rev(_xf(half, _MX))
        return [up, _rev(_xf(up, _MY))]
    # "three": the outer cavity at the top end, the central cavity, the outer cavity at the bottom end
    rh = pt + p.core / 2                                       # the central cavity's roof (the top of the middle bores' cores)
    sh_ = pt - p.core / 2                                      # its shelf and the wall beside it (the foot of the middle bores' cores)
    s0 = rh + h.mweb                                           # the outer cavity's floor
    c_lo = (pt + fh) - (hx - dep) + k                          # y - x of the outer cavity's flank beside the upper flank of the right slot at y = pitch / 2
    c_hi = (hx - dep) + (3 * pt - fh) - k                      # x + y of its flank beside the lower flank of the right slot at y = 3 pitch / 2
    c_in = (hx - dep) + (pt - fh) - k                          # x + y of the central cavity's flank beside the lower flank of that slot
    yb, xc, wl, rf = 3 * pt - p.core / 2, pt - p.core / 2, hx - h.leg, hy - h.leg
    pts = [(0, s0), (s0 - c_lo, s0), (wl, wl + c_lo), (wl, c_hi - wl), (c_hi - yb, yb), (xc, yb), (xc, c_hi - xc), (c_hi - rf, rf), (0, rf)]
    rad = [0, h.cav_r, h.cav_r, h.cav_r, h.cav_r, h.core_r, h.cav_r, h.cav_r, 0]
    half = _fillet_chain(pts, rad)
    top = half + _rev(_xf(half, _MX))
    # the central cavity: the first quadrant's chain from the middle of the wall (wl, 0) to the middle of the roof (0, rh), past the opening of the
    # bore at (pt, pt): its two sides are radial from the bore centre, at +-notch_deg about straight down, and each meets the circle through a round
    R, r, a, B = p.bores[0][2] / 2, h.notch_r, math.radians(h.notch_deg), (pt, pt)
    d_o = (math.sin(a), -math.cos(a)); d_i = (-math.sin(a), -math.cos(a))      # the outer and the inner side's direction away from the bore centre
    t_t = math.sqrt((R + r) ** 2 - r ** 2)                                      # along a side, from the bore centre to where the round touches it
    T_o = (B[0] + t_t * d_o[0], B[1] + t_t * d_o[1]); T_i = (B[0] + t_t * d_i[0], B[1] + t_t * d_i[1])
    n_o = (-d_o[1], d_o[0]); n_i = (d_i[1], -d_i[0])                            # towards the material
    F_o = (T_o[0] + r * n_o[0], T_o[1] + r * n_o[1]); F_i = (T_i[0] + r * n_i[0], T_i[1] + r * n_i[1])
    ang = lambda c, q: math.atan2(q[1] - c[1], q[0] - c[0])
    P_o = (B[0] + R * math.cos(ang(B, F_o)), B[1] + R * math.sin(ang(B, F_o)))
    P_i = (B[0] + R * math.cos(ang(B, F_i)), B[1] + R * math.sin(ang(B, F_i)))
    t_a = (c_in - 2 * pt) / (d_o[0] + d_o[1])                                   # along the outer side to the flank x + y = c_in
    V_a = (B[0] + t_a * d_o[0], B[1] + t_a * d_o[1])
    t_w = (B[1] - sh_) / -d_i[1]; W = (B[0] + t_w * d_i[0], B[1] + t_w * d_i[1])  # where the inner side meets the shelf
    c1 = _fillet_chain([(wl, 0), (wl, c_in - wl), V_a, T_o], [0, h.cav_r, 0, 0])
    two_pi = 2 * math.pi
    mid = [("A", F_o, r, ang(F_o, T_o), -((ang(F_o, T_o) - ang(F_o, P_o)) % two_pi)),
           ("A", B, R, ang(B, F_o), (ang(B, F_i) - ang(B, F_o)) % two_pi),
           ("A", F_i, r, ang(F_i, P_i), -((ang(F_i, P_i) - ang(F_i, T_i)) % two_pi))]
    c2 = _fillet_chain([T_i, W, (xc, sh_), (xc, rh), (0, rh)], [0, r, r, h.cav_r, 0])
    Q = c1 + mid + c2
    cen = Q + _rev(_xf(Q, _MX)) + _xf(Q, _R2) + _rev(_xf(Q, _MY))
    return [top, cen, _rev(_xf(top, _MY))]

# ---- the 25 series: corner pockets and the bores with their small holes -------------------------------------------------------------
def _shift_seg(s, dx, dy):
    if s[0] == "L": return ("L", (s[1][0] + dx, s[1][1] + dy), (s[2][0] + dx, s[2][1] + dy))
    return ("A", (s[1][0] + dx, s[1][1] + dy), s[2], s[3], s[4])

def pocket_chain(pk: Pocket, half: float):
    """The pocket in the corner (+, +) of a square of half side `half`: one closed loop, counter-clockwise (the hollow on the left): the top edge
    running left, the lobe tip, the wing line down to the arm, the arm's side, its half-circle end, the other side, the wing line again, the
    second lobe tip, the right edge running up, and the outer round."""
    r2 = math.sqrt(2.0)
    e = half - pk.skin; yl = e - pk.rl; xl = pk.wing + pk.rl * r2 - yl      # the lobe tip's centre (xl, yl): tangent to the edge y = e and to the wing line
    t1 = (xl - pk.rl / r2, yl - pk.rl / r2)                                  # where the wing line leaves the lobe tip
    a = pk.hw * r2
    v1 = ((pk.wing - a) / 2, (pk.wing + a) / 2); v2 = (v1[1], v1[0])         # where the wing line meets the arm's two sides (y - x = +-a)
    c1 = (pk.cap - pk.hw / r2, pk.cap + pk.hw / r2); c2 = (c1[1], c1[0])     # the ends of the half circle
    q = math.pi / 4
    return [("L", (e - pk.ro, e), (xl, e)),
            ("A", (xl, yl), pk.rl, math.pi / 2, 3 * q),
            ("L", t1, v1), ("L", v1, c1),
            ("A", (pk.cap, pk.cap), pk.hw, 3 * q, math.pi),
            ("L", c2, v2), ("L", v2, (t1[1], t1[0])),
            ("A", (yl, xl), pk.rl, 5 * q, 3 * q),
            ("L", (e, xl), (e, e - pk.ro)),
            ("A", (e - pk.ro, e - pk.ro), pk.ro, 0.0, math.pi / 2)]

def pocket_loops(p: Profile):
    """The pockets of the section, one loop per outer corner, counter-clockwise: the corner (+, +) chain placed at the section's corner
    (the section is p.w wide and p.h high; the pocket sits in a p.w square against the end), the others mirrored."""
    if p.pocket is None: return []
    base = pocket_chain(p.pocket, p.w / 2)
    dy = p.h / 2 - p.w / 2
    top = [_shift_seg(s, 0.0, dy) for s in base]
    out = []
    for m in (None, _MX, _R2, _MY):
        if m is None: out.append(top)
        else:
            if m is _R2: out.append(_xf(top, _R2))
            else: out.append(_rev(_xf(top, m)))
    return out

def lobe_chain(lb: Lobes, bore_r: float):
    """The bore group about its axis at the origin: one closed loop, counter-clockwise (the hole on the left): four times (the bore arc between two
    openings, the neck out to the lobe along one side of the diagonal, the lobe's arc round its far side, the neck back along the other side)."""
    q = math.pi / 4
    phi = math.asin(lb.w / bore_r)                                           # half the opening on the bore, about the diagonal
    sj = lb.d - math.sqrt(lb.r ** 2 - lb.w ** 2)                              # where the neck meets the lobe, along the diagonal
    u = (math.cos(q), math.sin(q)); v = (-u[1], u[0])
    pt = lambda s, t: (s * u[0] + t * v[0], s * u[1] + t * v[1])
    b1 = (bore_r * math.cos(q - phi), bore_r * math.sin(q - phi)); b2 = (bore_r * math.cos(q + phi), bore_r * math.sin(q + phi))
    j1, j2, c = pt(sj, -lb.w), pt(sj, lb.w), pt(lb.d, 0.0)
    ang = math.atan2(-lb.w, -(lb.d - sj))
    unit = [("A", (0.0, 0.0), bore_r, -(q - phi), 2 * (q - phi)), ("L", b1, j1), ("A", c, lb.r, q + ang, -2 * ang), ("L", j2, b2)]
    return [_rot_seg(s, k) for k in range(4) for s in unit]

def lobe_loops(p: Profile):
    """One loop per bore of a section with lobes (the bore group about each bore center)."""
    if p.lobes is None: return []
    return [[_shift_seg(s, bx, by) for s in lobe_chain(p.lobes, d / 2)] for bx, by, d in p.bores]


def nearest_material_r(p: Profile, n: int = 400) -> float:
    """The smallest distance from the section's center to any of its material (on the four-bore profile: the central loop, sampled
    n points per segment; the material nearest the center lies on that loop)."""
    best = float("inf")
    for s in cross_loop(p):
        for i in range(n + 1):
            u = i / n
            if s[0] == "L":
                (x0, y0), (x1, y1) = s[1], s[2]; x, y = x0 + u * (x1 - x0), y0 + u * (y1 - y0)
            else:
                (cx, cy), r, a0, sw = s[1], s[2], s[3], s[4]; x, y = cx + r * math.cos(a0 + u * sw), cy + r * math.sin(a0 + u * sw)
            best = min(best, math.hypot(x, y))
    return best

_GL = None
def _gauss(n=16):
    """Gauss-Legendre nodes and weights on [0, 1] (exact for polynomials to degree 2n - 1; the arcs' integrands are trigonometric
    polynomials of low degree, so 16 nodes agree with the closed form to machine precision)."""
    global _GL
    if _GL is None:
        nodes = []
        for i in range(1, n + 1):
            x = math.cos(math.pi * (i - 0.25) / (n + 0.5))
            for _ in range(60):                     # Newton on the Legendre polynomial P_n
                p0, p1 = 1.0, x
                for k in range(2, n + 1): p0, p1 = p1, ((2 * k - 1) * x * p1 - (k - 1) * p0) / k
                dp = n * (x * p1 - p0) / (x * x - 1)
                dx = p1 / dp; x -= dx
                if abs(dx) < 1e-15: break
            p0, p1 = 1.0, x
            for k in range(2, n + 1): p0, p1 = p1, ((2 * k - 1) * x * p1 - (k - 1) * p0) / k
            dp = n * (x * p1 - p0) / (x * x - 1)
            nodes.append(((x + 1) / 2, 1 / ((1 - x * x) * dp * dp)))
        _GL = nodes
    return _GL

def loop_integrals(segs):
    """(area, integral of y^2 dA, integral of x^2 dA) of the region a closed counter-clockwise loop of lines and arcs encloses, about the
    origin, from Green's theorem along the boundary."""
    A = Ix = Iy = 0.0
    for s in segs:
        for t, w in _gauss():
            if s[0] == "L":
                (x0, y0), (x1, y1) = s[1], s[2]
                x, y, dx, dy = x0 + t * (x1 - x0), y0 + t * (y1 - y0), x1 - x0, y1 - y0
            else:
                (cx, cy), r, a0, sw = s[1], s[2], s[3], s[4]
                th = a0 + t * sw
                x, y, dx, dy = cx + r * math.cos(th), cy + r * math.sin(th), -r * math.sin(th) * sw, r * math.cos(th) * sw
            A += w * (x * dy - y * dx) / 2
            Ix += w * (-y ** 3 * dx / 3)
            Iy += w * (x ** 3 * dy / 3)
    return A, Ix, Iy

def _round_area(interior: float, r: float) -> float:
    """Area between a sharp corner of the given interior angle (radians) and its round of radius r."""
    return r * r * (1 / math.tan(interior / 2) - (math.pi - interior) / 2)

def _corner_angles(poly):
    """Per vertex of a counter-clockwise polygon: (angle between the two edges, True when the vertex is convex). At a reflex vertex
    (an inward step of the void) the material's corner is the sharp one: rounding it takes material away."""
    out = []
    for i, (x, y) in enumerate(poly):
        ax, ay = poly[i - 1]; bx, by = poly[(i + 1) % len(poly)]
        a = math.atan2(ay - y, ax - x); b = math.atan2(by - y, bx - x)
        d = abs(a - b) % (2 * math.pi)
        out.append((min(d, 2 * math.pi - d), (x - ax) * (by - y) - (y - ay) * (bx - x) > 0))
    return out

def _round_gain(ang, convex, r):
    """Area the void gains (+) or loses (-) when the corner is rounded: a convex corner of the hole gives material back, a reflex one takes it."""
    return _round_area(ang, r) if convex else -_round_area(ang, r)

def _shoelace(poly):
    return sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
               for i in range(len(poly))) / 2

_FREE = {}
def tap_bores(p: Profile) -> list:
    """The bores that carry the end tapping, (x, y, d): `tapped` indexes the separate circles (`bores`) first and then the bores that are part of a cavity loop (`loop_bores`);
    every bore when a section has no `tapped` (the sections that are not free tap each of their bores)."""
    allb = list(p.bores) + list(p.loop_bores)
    return [allb[i] for i in p.tapped] if p.tapped else list(p.bores)

def tap_arcs(p: Profile, bore) -> int:
    """How many thread features one tapped bore carries: one per arc of its wall. A plain bore or a keyhole is one arc; a lobed bore (the 2525 and 2550's, and the 5050's with
    its four notches) is four arcs between the lobes or notches, counted from the free loops (the arcs of the bore's radius about its center)."""
    if p.lobes:
        return 4
    if p.free:
        bx, by, d = bore
        n = sum(1 for segs in free_of(p).loops.values() for s in segs
                if s[0] == "A" and abs(s[1][0] - bx) < 1e-3 and abs(s[1][1] - by) < 1e-3 and abs(s[2] - d / 2) < 1e-3)
        return max(n, 1)
    return 1

def free_of(p: Profile):
    """The closed loops of a free section (src/free.py), built once from data/shape.csv and the shared slot."""
    if p.skey not in _FREE:
        from . import free
        if p.key.startswith("E"):
            from .efs6 import section
            _FREE[p.skey] = section(p, DATA)
            return _FREE[p.skey]
        _FREE[p.skey] = free.build(DATA / "shape.csv", p.skey, p.slot, p.shape_web, p.corner_r)
        if p.series == 8:
            free.inner8(_FREE[p.skey], p, DATA / "chamber-design8.csv")
    return _FREE[p.skey]

def free_section(p: Profile):
    """(area, centroid, Ix, Iy, Ixy) of a free section about its centroid."""
    from . import free
    return free.section(milled_free(p) if p.mill_axis else free_of(p), p.bores)

def free_arc_counts(p: Profile) -> dict:
    """{radius (3 places): number of arcs} over all the loops of a free section (rounds, bosses, bores that are part of a loop)."""
    out = {}
    for segs in free_of(p).loops.values():
        for seg in segs:
            if seg[0] == "A":
                k = round(seg[2], 3); out[k] = out.get(k, 0) + 1
    return out

# ---- milling (the HFSP5): the section cut by the two planes T / 2 from its centre ---------------------------------------------------
_TAU = 2 * math.pi

def _outer_segs(p: Profile):
    """The outer boundary of a section that is not a free one, counter-clockwise, as lines and arcs: the outline with the printed R1 corner
    rounds and the R0.3 lip-tip rounds (the slots, with their floor grooves, are part of it)."""
    ol = outline(p)
    s = next(i for i, (_, _, tag) in enumerate(ol) if not tag)               # an unrounded vertex to start the closed chain at
    ring = ol[s:] + ol[:s]
    pts = [(x, y) for x, y, _ in ring] + [(ring[0][0], ring[0][1])]
    radii = [0.0] + [p.corner_r if tag == "corner" else p.slot.tip_r if tag == "mouth" else 0.0 for _, _, tag in ring[1:]] + [0.0]
    return _fillet_chain(pts, radii)

def _seg_pt(s, u):
    if s[0] == "L":
        return (s[1][0] + u * (s[2][0] - s[1][0]), s[1][1] + u * (s[2][1] - s[1][1]))
    return (s[1][0] + s[2] * math.cos(s[3] + u * s[4]), s[1][1] + s[2] * math.sin(s[3] + u * s[4]))

def _seg_part(s, u0, u1):
    if s[0] == "L":
        return ("L", _seg_pt(s, u0), _seg_pt(s, u1))
    return ("A", s[1], s[2], s[3] + u0 * s[4], (u1 - u0) * s[4])

def clip_loop(segs, k, c, keep_below):
    """The part of a closed counter-clockwise loop of lines and arcs with coordinate k (0 = x, 1 = y) <= c (keep_below) or >= c, closed along
    the line k = c: wherever the boundary leaves the kept half plane, a chord joins the point it leaves at to the point it comes back at (the
    chord lies in the material: the part cut off is a cap over it). The loop must be simple and the line must cut no segment tangentially."""
    sgn = 1.0 if keep_below else -1.0
    pieces = []
    for s in segs:
        us = [0.0]
        if s[0] == "L":
            a, b = s[1][k], s[2][k]
            if abs(b - a) > 1e-15:
                u = (c - a) / (b - a)
                if 1e-12 < u < 1 - 1e-12:
                    us.append(u)
        else:
            q = (c - s[1][k]) / s[2]
            if abs(q) <= 1.0:
                ths = [math.asin(q), math.pi - math.asin(q)] if k == 1 else [math.acos(q), -math.acos(q)]
                for th in ths:
                    d = (th - s[3]) % _TAU if s[4] > 0 else (s[3] - th) % _TAU
                    u = d / abs(s[4])
                    if 1e-12 < u < 1 - 1e-12:
                        us.append(u)
        us = sorted(set(us)) + [1.0]
        for u0, u1 in zip(us, us[1:]):
            if sgn * (_seg_pt(s, (u0 + u1) / 2)[k] - c) <= 0.0:
                pieces.append(_seg_part(s, u0, u1))
    out = []
    for i, pc in enumerate(pieces):
        out.append(pc)
        e, st = _seg_pt(pc, 1.0), _seg_pt(pieces[(i + 1) % len(pieces)], 0.0)
        if math.dist(e, st) > 1e-9:
            out.append(("L", e, st))
    return out

def milled_outer(p: Profile):
    """(the outer loop of the unmilled section, the same loop cut by the two milling planes): each plane lies `p.mill` inside the section's
    extreme along the milled axis (Z = the sketch's y, Y = its x)."""
    from . import free
    segs = free_of(p).loops["outer"] if p.free else _outer_segs(p)
    k = 1 if p.mill_axis == "Z" else 0
    bb = free.bbox_of(segs)
    lo, hi = bb[k] + p.mill, bb[k + 2] - p.mill
    return segs, clip_loop(clip_loop(segs, k, hi, True), k, lo, False)

def milled_free(p: Profile):
    """The free section of a milled profile: its outer loop cut by the milling planes (its cavities are not touched, see inner_clear)."""
    import dataclasses
    from . import free
    f = free_of(p)
    _, cut = milled_outer(p)
    return dataclasses.replace(f, loops={**f.loops, "outer": cut}, bbox=free.bbox_of(cut))

def inner_clear(p: Profile) -> bool:
    """True when nothing but the outline reaches the milled strips: every bore, cavity and hollow of the section lies deeper than the milled depth
    (the milling is then exactly the cut of the outer loop)."""
    from . import free
    k = 1 if p.mill_axis == "Z" else 0
    segs = free_of(p).loops["outer"] if p.free else _outer_segs(p)
    bb = free.bbox_of(segs)
    inner = []
    if p.free:
        inner = [s for name, lp in free_of(p).loops.items() if name != "outer" for s in lp]
    else:
        inner = [s for lp in hollow_loops(p) + pocket_loops(p) + lobe_loops(p) for s in lp]
        if p.cross is not None:
            inner += cross_loop(p)
        for vcy in (p.void_at if p.void else ()):
            inner += [("L", a[:2], b[:2]) for a, b in zip(void_outline(p, vcy), void_outline(p, vcy)[1:])]
    lo = min([free.bbox_of([s])[k] for s in inner] + [bb[k] + 9e9])
    hi = max([free.bbox_of([s])[k + 2] for s in inner] + [bb[k + 2] - 9e9])
    ok = lo > bb[k] + p.mill and hi < bb[k + 2] - p.mill
    for bx, by, d in list(p.bores) + list(p.loop_bores):
        c = (bx, by)[k]
        ok = ok and c - d / 2 > bb[k] + p.mill and c + d / 2 < bb[k + 2] - p.mill
    return ok

def _unmilled(p: Profile) -> Profile:
    import dataclasses
    return dataclasses.replace(p, mill_axis="")

def expected_area(p: Profile) -> float:
    """Section area from the dimensions: outline minus the round-offs of the outer corners and lip tips, minus the bores."""
    if p.free:
        return free_section(p)[0]
    if p.mill_axis:                                  # the HFS5 section less what the milling cuts off its outline
        whole, cut = milled_outer(p)
        return expected_area(_unmilled(p)) - (loop_integrals(whole)[0] - loop_integrals(cut)[0])
    a = abs(_shoelace([(x, y) for x, y, _ in outline(p)]))
    a -= 4 * p.corner_r ** 2 * (1 - math.pi / 4)
    n_slots = sum(len(v) for v in p.slots.values())
    a -= n_slots * 2 * p.slot.tip_r ** 2 * (1 - math.pi / 4)
    if p.cross is None and p.lobes is None:          # (on the four-bore profile the bores are part of the cavity's loop; on the 25 series part of the lobe loops)
        for _, _, d in p.bores:
            a -= math.pi * (d / 2) ** 2
    elif p.cross is not None:
        a -= loop_integrals(cross_loop(p))[0]
    for lp in hollow_loops(p) + pocket_loops(p) + lobe_loops(p):
        a -= loop_integrals(lp)[0]
    for vcy in (p.void_at if p.void else ()):
        vo = void_outline(p, vcy)
        poly = [(x, y) for x, y, _ in vo]
        a -= abs(_shoelace(poly))
        for (x, y, rd), (ang, cvx) in zip(vo, _corner_angles(poly)):    # a convex corner of the cavity gives material back, a reflex one takes it
            if rd:
                a += _round_gain(ang, cvx, p.void.r)
    return a

def expected_area_with_fweb(p: Profile, fweb: float) -> float:
    """The section's area with a different web between a slot flank and the cavity flank (the drawn 1.5 against the back-solved value)."""
    import dataclasses
    return expected_area(dataclasses.replace(p, hollow=dataclasses.replace(p.hollow, fweb=fweb)))

def all_bores(p: Profile):
    """Every Ø4.2 hole of the section: the separate circles, and on the 4080 the four middle ones that open into the central cavity (part of that loop)."""
    out = list(p.bores) + list(p.loop_bores)
    if p.hollow and p.hollow.kind == "three":
        d = p.bores[0][2]; pt = p.pitch / 2
        out += [(sx * pt, sy * pt, d) for sx in (1, -1) for sy in (1, -1)]
    return out

def hollow_arc_counts(p: Profile) -> dict:
    """{radius (3 places): number of arcs} over the hollow loops (rounds and keyhole bores) and, on the 25 series, the corner hollows and the
    lobed bores; {} when the section has none of them."""
    out = {}
    for lp in (hollow_loops(p) if p.hollow else []) + pocket_loops(p) + lobe_loops(p):
        for seg in lp:
            if seg[0] == "A":
                k = round(seg[2], 3); out[k] = out.get(k, 0) + 1
    return out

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
    """(Ix, Iy) about the section center from the outline and bores (round-offs of the corners and lip tips included)."""
    if p.free:
        _, _, ix, iy, _ = free_section(p)
        return ix, iy
    if p.mill_axis:
        whole, cut = milled_outer(p)
        ix, iy = expected_moments(_unmilled(p))
        w, c = loop_integrals(whole), loop_integrals(cut)
        return ix - (w[1] - c[1]), iy - (w[2] - c[2])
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
    if p.cross is None and p.lobes is None:
        for bx, by, d in p.bores:
            r = d / 2; ar = math.pi * r * r
            ix -= math.pi * r ** 4 / 4 + ar * by * by
            iy -= math.pi * r ** 4 / 4 + ar * bx * bx
    elif p.cross is not None:
        _, cx_, cy_ = loop_integrals(cross_loop(p))
        ix -= cx_; iy -= cy_
    for lp in hollow_loops(p) + pocket_loops(p) + lobe_loops(p):
        _, hx_, hy_ = loop_integrals(lp)
        ix -= hx_; iy -= hy_
    for vcy in (p.void_at if p.void else ()):
        vo = void_outline(p, vcy)
        poly = [(x, y) for x, y, _ in vo]
        vx, vy = _poly_moments(poly)[1:]
        sv = 1 if _shoelace(poly) > 0 else -1
        ix -= vx * sv; iy -= vy * sv                     # the cavity is a hole
        # material given back by the shoulder rounds: a spandrel whose centroid lies about 0.2234 r from the corner along the
        # bisector of its two edges (exact for the 90 degree corners; the 135 degree ones weigh 0.002 mm2 each, far below 0.01 %)
        for i, ((x, y, rd), (ang, cvx)) in enumerate(zip(vo, _corner_angles(poly))):
            if not rd:
                continue
            ax, ay = poly[i - 1]; bx, by = poly[(i + 1) % len(poly)]
            ul = math.hypot(ax - x, ay - y); vl = math.hypot(bx - x, by - y)
            cx = x + 0.2234 * p.void.r * ((ax - x) / ul + (bx - x) / vl)
            cy = y + 0.2234 * p.void.r * ((ay - y) / ul + (by - y) / vl)
            sa = _round_gain(ang, cvx, p.void.r)
            ix += sa * cy * cy; iy += sa * cx * cx
    return ix, iy

if __name__ == "__main__":
    for k, p in P.items():
        ea = expected_area(p); ix, iy = expected_moments(p)
        print(k, "area", round(ea, 2), "published", p.published_area, f"{(ea/p.published_area-1)*100:+.2f}%",
              "I", round(ix), round(iy), "published", p.published_i)

# ---- density -------------------------------------------------------------------------------
# Catalog text conflicts use model/item; only profile/row conflicts affect section measurements.
CONFLICTS = {(r["profile"], r["row"]): r["why"] for r in read_csv(DATA / "conflicts.csv") if not r.get("item")}   # declared source conflicts
# the material a declared row holds for ("" = every material). A mass conflict holds only at the density of the material its codes are made of:
# the 2040's holds at A6N01SS-T5 (2.703) and not at A6063SS-T5 (2.72, which has its own fit), so the mass lookups go through mass_conflict().
CONFLICT_MATERIAL = {(r["profile"], r["row"]): (r.get("material") or "").strip() for r in read_csv(DATA / "conflicts.csv") if not r.get("item")}
CONFLICT_ROWS = ("area", "mass", "moments", "moment_smaller", "moment_larger")      # "moments" declares both moments; the other two, one each
for _k in CONFLICTS:
    assert _k[0] in P and _k[1] in CONFLICT_ROWS, f"data/conflicts.csv: unknown profile or row {_k}"

def mass_conflict(key: str, material: str):
    """The declared reason for the profile's mass row at this material's density, or None (a row with a material holds only for that material)."""
    why = CONFLICTS.get((key, "mass"))
    if why is None:
        return None
    scope = CONFLICT_MATERIAL[(key, "mass")]
    return why if not scope or scope == material else None


def moment_conflict(key: str, which: str):
    """The declared reason for the profile's `smaller` or `larger` moment (a row of its own, or the row "moments" for both), or None."""
    return CONFLICTS.get((key, f"moment_{which}")) or CONFLICTS.get((key, "moments"))

# the unit of the last printed digit of each profile's two moments, smaller then larger (x 10^4 mm4 as printed: 2020: 0.742 and 0.742;
# 2040: 1.358 and 5.13; 4040: 8.89 and 8.89; 2060: 1.97 and 15.98; 2080: 2.56 and 36.0; 4060: 12.63 and 27.0; 4080: 18.29 and 63.3)
MOMENT_UNIT = {"E30300": (1000.,1000.), "84040": (1000., 1000.), "84080": (1000., 1000.), "88080": (1000., 1000.), "840160": (1000., 10000.), "880160": (10000., 10000.), "8808040": (1000., 1000.),"2020": (10.0, 10.0), "2040": (10.0, 100.0), "4040": (100.0, 100.0), "2060": (100.0, 100.0), "2080": (100.0, 1000.0),
               "4060": (100.0, 1000.0), "4080": (100.0, 1000.0), "2525": (100.0, 100.0), "2550": (100.0, 100.0),
               # S33 p.2689 (x 10^4 mm4, two decimals: 100 mm4): 30A 0.80 / 0.98, 45A 0.82 / 0.92, 60A 0.86 / 0.92, 404020 6.61, R404020 5.95, R2020 0.57
               "30A20": (100.0, 100.0), "45A20": (100.0, 100.0), "60A20": (100.0, 100.0), "404020": (100.0, 100.0), "R404020": (100.0, 100.0),
               "R2020": (100.0, 100.0),
               # S34 p.571 (x 10^4 mm4, two decimals: 100 mm4): 3030 2.83 / 2.83
               "3030": (100.0, 100.0),
               # S36 p.573 / p.575 (x 10^4 mm4): 3060 5.33 / 20.56 (100 mm4 both), 3090 8.44 / 66.28 (100, 100), 30120 11.19 / 152.2 (100, 1000)
               "3060": (100.0, 100.0), "3090": (100.0, 100.0), "30120": (100.0, 1000.0),
               # S36 p.575 / p.577 (x 10^4 mm4, one decimal: 1000 mm4): 6060 41.4 / 41.4, 6090 52.6 / 111.0, 60120 69.0 / 246.7
               "6060": (1000.0, 1000.0), "6090": (1000.0, 1000.0), "60120": (1000.0, 1000.0),
               # S36 p.579 / p.578 (x 10^4 mm4): 5050 21.60 / 21.60 (two decimals: 100 mm4), 50100 42.40 / 153.5 (100, 1000), 100100 265.2 / 265.2 (1000, 1000), 606030 27.3 / 27.3 (1000, 1000)
               "5050": (100.0, 100.0), "50100": (100.0, 1000.0), "100100": (1000.0, 1000.0), "606030": (1000.0, 1000.0)}

def _half(txt: str) -> float:
    """Half a unit of the last printed digit of a table value ("0.88" -> 0.005, "183" -> 0.5, "3.10" -> 0.005, "3.1" -> 0.05): from the printed
    text, never from the float (3.10 and 3.1 are the same number and different rounding bands)."""
    return 0.5 * 10 ** -(len(txt.split(".")[1]) if "." in txt else 0)

# the half unit of each profile's printed mass, from the text of data/profiles.csv (the number of printed decimals)
MASS_HALF = {r["key"]: _half(r["published_mass"].strip()) for r in read_csv(DATA / "profiles.csv") if r.get("published_mass", "").strip()}

def _types_of(material: str) -> set:
    """The profiles whose product-table row lists a type of this material (data/types.csv; an empty profiles cell = every profile)."""
    out = set()
    for r in read_csv(DATA / "types.csv"):
        if r["material"] == material:
            out |= set(r["profiles"].split("|")) if r["profiles"] else set(P)
    return out & set(P)

@dataclass(frozen=True)
class Density:
    material: str
    value: float          # g/cm3, used everywhere for this material
    basis: str            # "back-solved" or "nominal"
    lo: float             # the printed figures' range for this material (the intersection); nan when none
    hi: float
    used: tuple           # profiles whose printed mass and area set the range
    left_out: tuple       # profiles left out (a declared area conflict) or whose range misses the others'
    source: str

def _grouped() -> set:
    """Source ids that have a density group of their own (data/materials.csv rows named "<material> [<source id>]")."""
    return {r["material"].split("[")[1].rstrip("]") for r in read_csv(DATA / "materials.csv") if "[" in r["material"]}

def _round_inside(lo: float, hi: float) -> float:
    """The midpoint of the fit range [lo, hi], rounded to the fewest decimals (2, then 3, then 4) that keep it inside the range: the value is
    never outside what the printed figures allow, and never has more digits than that needs."""
    mid = (lo + hi) / 2
    for nd in (2, 3, 4):
        v = round(mid, nd)
        if lo <= v <= hi:
            return v
    raise ValueError(f"no value inside the fit range {lo:.5f} to {hi:.5f}")


def density(material: str, group: str = "") -> Density:
    """The density of one stated material (sources: data/materials.csv). The order: a value the maker prints; else one back-solved
    from THIS material's printed figures (printed mass per meter / printed sectional area, each with half a unit of its last digit,
    intersected over the profiles whose row lists a type of this material; the value is the range's midpoint rounded to the fewest decimals, 2 to 4, that keep it inside the range); else, when that range is wider than 1 % either way, the
    alloy's published nominal value, cited. Never another alloy's value, never the value that makes a row pass. A profile with a
    declared area conflict is left out (its printed area contradicts its own printed moments)."""
    grouped = group if group in _grouped() else ""
    row = next(r for r in read_csv(DATA / "materials.csv") if r["material"] == (f"{material} [{grouped}]" if grouped else material))
    lo, hi = 0.0, float("inf"); used, out = [], []
    for r in read_csv(DATA / "profiles.csv"):
        k = r["key"]
        if k not in _types_of(material):
            continue
        sid = r["cite"].split(" ", 1)[0]
        if (grouped and sid != grouped) or (not grouped and sid in _grouped()):
            continue                         # a source with a density group of its own is never pooled with the others of the same alloy name
        if (k, "area") in CONFLICTS:
            out.append(k); continue
        m, a = r["published_mass"].strip(), r["published_area"].strip()
        hm, ha = _half(m), _half(a)
        l2, h2 = (num(m) - hm) / (num(a) + ha) * 1e3, (num(m) + hm) / (num(a) - ha) * 1e3
        if max(lo, l2) > min(hi, h2):
            out.append(k); continue
        lo, hi = max(lo, l2), min(hi, h2); used.append(k)
    if not used:
        lo = hi = float("nan")
    src = f'{row["source"]} {row["page"]}'
    if row["basis"] == "nominal":
        return Density(material, num(row["density"]), "nominal", lo, hi, tuple(used), tuple(out), src)
    if not used or (hi - lo) / 2 > 0.01 * (hi + lo) / 2:
        raise ValueError(f"{material}: the printed figures do not fix a density (range {lo:.3f} to {hi:.3f}); give a nominal value in data/materials.csv")
    return Density(material, _round_inside(lo, hi), "back-solved", lo, hi, tuple(used), tuple(out), src)

def density_text(d: Density) -> str:
    """One sentence for a check row or a proof note."""
    if d.basis == "nominal":
        rng = (f" (this material's only printed mass allows {d.lo:.2f} to {d.hi:.2f}, too wide to fix it)" if d.used else
               f" (the only profile with a printed mass of this material, {', '.join(d.left_out)}, has a declared area conflict and is left out)" if d.left_out else "")
        return f"{d.value:.2f} g/cm3 for {d.material}: the alloy's published nominal density ({d.source}){rng}"
    lo_ = f"; left out: {', '.join(d.left_out)} (declared area conflict)" if d.left_out else ""
    return (f"{d.value:g} g/cm3 for {d.material}, back-solved from this material's printed mass and printed area "
            f"({', '.join(d.used)}: {d.lo:.3f} to {d.hi:.3f}; the midpoint rounded to the fewest decimals that keep it inside the range){lo_}")
