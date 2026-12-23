"""The checker's own reading of a MISUMI aluminum extrusion ordering code (5 series 2020, 2040, 4040, 2060, 2080, 4060, 4080, 2525, 2550, the other shapes of p.2689 and the 6 series 3030): what the part must be.

SolidCraft makes the part (the design hfs-extrusion and its code reader, generator.rhai). This reading is independent of both: it
reads data/*.csv itself, and tools/check compares the part SolidCraft inserted with it. Every dimension is cited in sources.toml
(S-numbers in comments refer to it); cross-section numbers live in data/profiles.csv, read by profiles.py.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from .profiles import P, DATA, CONFLICTS, groove_src
from runtime import hyphen
from runtime.table import read_csv, num

class CodeError(ValueError):
    """The ordering code is not valid; the message says why."""

class NotPrinted(CodeError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""

class NotModelled(CodeError):
    """The code is valid MISUMI grammar, but this generator does not model that option or profile (yet)."""

# ---- grammar tables (docs/grammar.md) -------------------------------------------------------------
# Types drawn here: code -> (material, surface). S1 p.529. A row with `profiles` set applies to those profiles only (NFS on 2020).
_NOT_SOLD = {r["key"]: r["message"] for r in read_csv(DATA / "not_sold.csv")}
_TYPE_ROWS = read_csv(DATA / "types.csv")
TYPES5 = {_r["type"]: (_r["material"], _r["surface"]) for _r in _TYPE_ROWS if _r["series"] == "5"}
TYPES6 = {_r["type"]: (_r["material"], _r["surface"]) for _r in _TYPE_ROWS if _r["series"] == "6"}
TYPES8 = {_r["type"]: (_r["material"], _r["surface"]) for _r in _TYPE_ROWS if _r["series"] == "8"}
TYPES_OF = {5: TYPES5, 6: TYPES6, 8: TYPES8}
TYPE_BY_PROFILE = {(_r["type"], _pf): (_r["material"], _r["surface"]) for _r in _TYPE_ROWS for _pf in _r["profiles"].split("|") if _pf}
TYPES = {**TYPES5, **TYPES6, **TYPES8}
GENERIC_TYPES = {_r["type"] for _r in _TYPE_ROWS if not _r["profiles"]}     # sold in every profile modelled
def listed_for(profile: str) -> list:
    """The types a cited catalog lists in this profile: those with a row for it, and the generic ones (S1 p.529 / p.530 type tables). A profile
    belongs to one series, and so do its types."""
    sd = P[profile].series if profile in P else 5
    return sorted(t for t in TYPES_OF[sd] if (t, profile) in TYPE_BY_PROFILE or t in GENERIC_TYPES)
def types_for(profile: str) -> list:
    """The types sold in this profile: the listed ones without those the 2019 US catalog no longer lists (data/not_sold.csv)."""
    return [t for t in listed_for(profile) if f"{t}:{profile}" not in _NOT_SOLD]
# Valid catalogue types whose cross-section is not drawn here: the 5 series types of the 1-slot to 3-slot pages, and the 6 series types of the pages
# 2-571 to 2-573 (the sections without the four corner holes, the light and the high-rigidity types, the flat-sided ones) and p.757's NFS6 / NFSB6.
OTHER_TYPES = {"NFSF5", "HFSF5", "HFSFB5", "NFST5", "HFST5", "HFSTB5", "HFSH5", "HFSC5",
               "NEFS6", "NEFSB6", "GFS6", "NFSL6", "HFSL6", "HFSLB6", "NFS6", "NFSB6",
               "HFSF6", "HFSFB6", "NEFSF6", "EFSF6", "EFSFB6", "NFSF6", "HFST6", "HFSTB6", "NEFST6", "EFST6", "EFSTB6", "HFSH6", "EFSH6", "HFSC6", "EFSC6"}
PROFILES = {5: {k for k, p in P.items() if p.series == 5 and not p.mill_axis}, 6: {k for k, p in P.items() if p.series == 6}}   # profiles modelled: their drawing was read and proved (one pull request each)
# valid profiles of the same catalogue pages not modelled yet. The 6 series: the sizes the tapping table (S2 p.757) lists with the 3030 (p.573 3060, p.576 3090,
# 30120 and 30300, p.579 5050, 50100 and 100100, p.575 6060, p.577 6090 and 60120, p.578 606030)
PROFILES[8] = {k for k, p in P.items() if p.series == 8}
NOT_YET = {5: set(), 6: set(), 8: {"840120"}}
OTHER_TYPES |= {"NEFS8", "NEFSB8", "NFS8", "NFSB8", "EFS8", "EFSB8", "NFSL8", "HFSL8", "HFSLB8", "GFS8", "HFSF8", "HFSFB8", "HFST8", "HFSTB8", "HFSH8", "HFSC8", "NEFSF8", "NEFST8", "EFSF8", "EFSFB8", "EFST8", "EFSTB8", "EFSH8", "EFSC8", "GFSF8", "GFST8", "HFSP8", "GFSP8", "HFSHP8", "HFSMG8", "HFSFMG8", "HFSMGQ8", "HFSR8", "HFS30A8", "HFS45A8", "HFS60A8", "HFS45TR8"}
_PARAMS = {_r["name"]: _r["value"] for _r in read_csv(DATA / "params.csv")}
# Fixed-length (K) codes the product tables sell: (type, profile) -> lengths (data/fixed.csv, S22 p.529 / p.530).
FIXED = {(_r["type"], _p): sorted(int(v) for v in _r["lengths"].split("|")) for _r in read_csv(DATA / "fixed.csv") for _p in _r["profiles"].split("|")}
FIXED_ONLY = set(_PARAMS["fixed_only"].split("|"))      # <type>:<profile> sold only in a fixed length
L_MIN, L_MAX, L_STEP = (float(_PARAMS[k]) for k in ("l_min", "l_max", "l_step"))   # S1, S10: 50-4000 mm, 0.5 mm steps
L_MIN_MILLED, L_MAX_MILLED = (float(_PARAMS[k]) for k in ("l_min_milled", "l_max_milled"))   # S35 p.2690: the HFSP5 comes in 100-3000 mm, 0.5 mm steps
# The milled sizes: the HFSP5 is ordered as HFSP5-<size> (S35 p.2690); the generator names the profile P<size>.
MILLED_TYPE = "HFSP5"
MILLED_TOKENS = sorted(k[1:] for k, p in P.items() if p.mill_axis)         # the sizes the page sells
MILLED_ALTS = "LTP, RTP, TPW, Z5 / Z6 with XA to XE, D7 with AV to EV"

# The shapes of S33 p.2689 are ordered as <type>-<size>: HFS30A5-20 (30, 45 and 60 fill the blanks of "HFS__A5"), HFS5-404020, HFSR5-404020, HFSR5-2020.
# The generator names their profiles 30A20, 45A20, 60A20, 404020, R404020 and R2020 (the type's own marks and the size).
_ANGLED = re.compile(r"^HFS(30|45|60)A5$")
def profile_key(typ: str, token: str) -> str:
    """The profile a type and the size in the code name: HFS30A5 + 20 -> 30A20, HFSR5 + 2020 -> R2020, anything else is the size itself."""
    if typ in ("EFS6", "EFSB6"):
        return "E" + token
    if typ.endswith("8"):
        return "8" + token
    m = _ANGLED.match(typ)
    if m:
        return f"{m.group(1)}A{token}"
    if typ == MILLED_TYPE:
        return "P" + token
    return "R" + token if typ == "HFSR5" else token

def token_of(key: str) -> str:
    """The size as the ordering code writes it (the part after the type): 30A20 -> 20, R2020 -> 2020."""
    if key.startswith("E"):
        return key[1:]
    if key.startswith("8") and key in P and P[key].series == 8:
        return key[1:]
    if key[0] in "RP":
        return key[1:]
    return key.split("A", 1)[1] if "A" in key else key

def milled_sentence(sp) -> str:
    """The part text's sentence about the milling (S35 p.2690): the two faces, T and A as printed, the depth, and the way the model lies."""
    ax = "Z" if sp.mill_axis == "Z" else "Y"
    return (f", milled on the two faces {sp.size_t:g} +-0.05 apart ({sp.mill:g} mm off each; A = {sp.size_a:g}), the section of the HFS5 {sp.base} "
            f"with T along the model's {ax}")

FREE_NOTES = {"3030": ("; the slot floor half width and the four lip-tip rounds are measured from the drawing, not printed dimensions, "
                       "and the four corner holes sit at the printed 23.2 center distance")}
_FREE_NOTE_6 = ("; the slot floor half width, the lip-tip rounds, the O4.2 corner holes and the cavity walls and rounds are measured from the drawing, not printed dimensions, "
                "and where the printed table and the drawing disagree the part follows the drawing (declared source conflicts, see the generator's PROVENANCE)")
FREE_NOTES.update({k: _FREE_NOTE_6 for k in ("3060", "3090", "30120", "6060", "6090", "60120", "5050", "50100", "100100", "606030")})
FREE_NOTE = ("; the cavity walls, bosses and rounds of this section are measured from the drawing, not printed dimensions, and where the printed table and the "
             "drawing disagree the part follows the drawing (declared source conflicts, see the generator's PROVENANCE)")

def free_note(key: str) -> str:
    """The sentence of a free section's part text about what is drawn and not printed (FREE_NOTES, else the other shapes' FREE_NOTE); tools/tables
    writes it into the design's table so the code reader says the same."""
    return FREE_NOTES.get(key, FREE_NOTE)

def groove_tail(key: str) -> str:
    """What the part text adds to the sentence on the printed slot-floor groove: how this page's own drawing shows it, and the side grooves of the EFS
    form; tools/tables writes it into the design's table so the code reader says the same."""
    s = P[key].slot
    if s.side_d:
        return (f"(with two side grooves {s.side_at:g} beside it at the printed {s.side_angle:g} degrees; their depth {s.side_d:g} and the flat between "
                "the grooves are read from the drawing)")
    return "(this page's section drawing shows a flat floor)" if P[key].series == 6 else "(this page's section drawing shows it smaller)"

END_TAP = {"LTP": "L", "RTP": "R", "TPW": "LR"}
HELI_TAP = {"LHP", "RHP", "HPW"}
NOT_MODELLED_ALT = {"SC": "High Precision Cut (tolerance L+-0.2 for L<=1500): recorded, no geometry",
                    "CW": "End face C chamfer (thread chamfer C0.2-0.3): not modeled"}
WRENCH = re.compile(r"^([LR])([CWE])([HVP])$")
NO_WRENCH = {"30A20", "45A20", "60A20", "R2020", "R404020"}      # the p.759 table prints a dash in every column of these

def no_wrench_page(typ: str, prof: str, token: str, side: str, orient: str) -> str | None:
    """The page whose availability table prints a dash for this wrench code, or None. p.760 dashes single vertical and crisscross cells of three
    sizes; the black HFSB8-80160 row leaves the right-hand crisscross cells open."""
    if prof in NO_WRENCH:
        return "p.759"
    dashed = orient != "H" and (f"{typ}-{token}" in ("HFS6-50100", "EFS6-30300", "HFS8-80160")
                                or f"{typ}-{token}" == "HFSB8-80160" and not (orient == "P" and side == "R"))
    return "p.760" if dashed else None
CUT_45 = re.compile(r"^[LR][ABCD]T45$")          # LAT45 to RDT45, S2 p.757
WRENCH_ROWS = {"C": 1, "W": 2, "E": 3}
XDIA = re.compile(r"^X([58])$")                # wrench hole diameter option, 6 series only (S3 p.759 footnote)

@dataclass
class Extrusion:
    code: str
    fixed: bool
    type: str
    material: str
    surface: str
    profile: str
    length: float
    end_tap: str = ""                  # "", "L", "R", "LR"
    wrench: dict = field(default_factory=dict)   # side -> dict(rows, orient, shift, axis_name)
    wrench_d: float = 0.0
    high_precision: bool = False
    tolerance: float = 0.5
    notes: list = field(default_factory=list)

    @property
    def spec(self):
        return P[self.profile]

    @property
    def part_number(self) -> str:
        return self.code

    @property
    def description(self) -> str:
        t, dep = self.spec.tap
        d = f"MISUMI aluminum extrusion {self.type}-{token_of(self.profile)} {self.surface.lower()}, {self.material}, L={self.length:g} mm"
        if self.end_tap:
            d += f", end tapped {t} depth {dep:g} ({'both ends' if self.end_tap == 'LR' else 'left end' if self.end_tap == 'L' else 'right end'})"
        if self.spec.mill_axis:
            d += milled_sentence(self.spec)
        for side, w in sorted(self.wrench.items()):
            d += f", {side.lower() == 'l' and 'left' or 'right'} wrench access holes x{w['rows']} {w['axis_name']} d{self.wrench_d:g}"
        if self.spec.groove_angle:
            gpage = groove_src(self.profile)[1]       # "" when the profile's own page prints it
            whose = f"the {gpage} " if gpage else "the page's "
            groove = (f"; the slot-floor center groove follows the printed depth {self.spec.slot.groove_d:g} and "
                      f"{self.spec.groove_angle:g} degree angle of {whose}Slot Bottom Details"
                      + ("" if self.spec.mill_axis else " " + groove_tail(self.profile)))
        else:
            groove = ("; the slot-floor center groove is measured from the drawing, not a printed dimension" if self.spec.slot.groove_d else "")
        if self.spec.void and self.spec.void_hw_printed:
            groove += "; the central cavities (their shoulder height and rounds) are measured from the drawing, not a printed dimension"
        elif self.spec.void and self.spec.void.r == 0:
            groove += ("; the central cavity (its width, its half width, back-solved from the printed sectional area within the drawing's uncertainty, its shoulder height and its chamfers) "
                       "is measured from the drawing, not a printed dimension")
        elif self.spec.void:
            groove += "; the central cavity (its width, shoulder height and rounds) is measured from the drawing, not a printed dimension"
        if self.spec.hollow:
            groove += ("; the two cavities (their rounds and the chamfered web ends) are drawn, not printed"
                       if self.spec.hollow.kind == "two" else
                       "; the three cavities (their rounds, the keyhole openings of the middle bores and the web between them) are drawn, not printed")
        groove += ("; the central cavity (its arm width, the opening of each bore, and rounds) is measured from the drawing, not a printed dimension"
                   if self.spec.cross else "")
        if self.spec.free:
            groove += free_note(self.spec.skey)
        else:
            if self.spec.pocket:
                groove += ("; the four corner hollows (their skin, wing line, arm and rounds) and the four lobes of each bore are measured "
                           "from the drawing, not a printed dimension")
            if self.spec.mill_axis:
                if (self.spec.skey, "area") in CONFLICTS:
                    groove += ("; the HFS5 section this one is cut from has a declared source conflict in its printed sectional area "
                               "(see the generator's PROVENANCE)")
            elif (self.profile, "area") in CONFLICTS and (self.profile, "moments") in CONFLICTS:
                groove += ("; the catalog's printed sectional area and mass disagree with its own printed dimensions, and its moments only just agree with "
                           "them, so this part follows the dimensions (a declared source conflict, see the generator's PROVENANCE)")
            elif (self.profile, "area") in CONFLICTS:
                groove += ("; the catalog's printed sectional area disagrees with its own printed dimensions, so this "
                           "part follows the dimensions (a declared source conflict, see the generator's PROVENANCE)")
        page = self.spec.edition + self.spec.page.split(" ", 1)[1]
        return (d + f". Generated from the published catalog dimensions (MISUMI FA catalog {page}){groove}. Product page: "
                f"https://us.misumi-ec.com/vona2/result/?Keyword={self.type}-{token_of(self.profile)}. Not made, endorsed or checked by MISUMI.")

def sizes_of(series: int) -> list:
    """The sizes of a series drawn here, as the ordering code writes them."""
    return sorted({token_of(k) for k in PROFILES[series]})

def _mm(x: float) -> str:
    return str(int(x)) if x == int(x) else repr(x)

CODE = re.compile(r"^(K?)([A-Z]+(?:\d{2}(?:A|TR))?[568])-(\d{2,6})(?:-(0*[1-9][0-9]{0,5}(?:\.[0-9]+)?))?((?:-[A-Z0-9]+)*)$")

def parse(code: str) -> Extrusion:
    return hyphen.parse(code, read_code, NotPrinted)

def read_code(code: str) -> Extrusion:
    raw = code
    code = code.strip().upper()
    m = CODE.match(code)
    if not m:
        raise NotPrinted(f"{raw!r}: expected [K]<type>5-<profile>-<length>[-<alteration>...], e.g. HFS5-2020-800-LTP-RTP")
    k, typ, token, length_s, alts_s = m.groups()
    if f"{typ}:{token}" in _NOT_SOLD:
        raise CodeError(_NOT_SOLD[f"{typ}:{token}"])
    prof = profile_key(typ, token)
    series = int(typ[-1])
    if typ in OTHER_TYPES:
        raise NotModelled(f"{typ}: valid {series} series type, but only {sorted(t for t in TYPES if t.endswith(str(series)))} are drawn")
    if typ not in TYPES:
        raise CodeError(f"unknown {series} series type {typ!r}")
    if prof in NOT_YET[series]:
        raise NotModelled(f"{typ}-{token}: valid profile of the catalog, not modeled yet; modeled: {sizes_of(series)}")
    if typ == MILLED_TYPE:
        if prof not in P:
            raise (CodeError if token in sizes_of(series) else NotPrinted)(f"profile {token!r} not available for {typ} here; modeled sizes of the {typ}: {MILLED_TOKENS}")
    elif prof not in PROFILES[series]:
        raise (CodeError if token in sizes_of(series) else NotPrinted)(f"profile {token!r} not available for {typ} here; modeled for the {series} series: {sizes_of(series)}")
    if typ not in types_for(prof):
        raise CodeError(f"{typ}-{token}: {typ} is not sold in the {token} profile (the catalog's type table for {token} lists {types_for(prof)})")
    if length_s is None:          # HFS5-2020-800LTP: the first option starts with the length
        raise (NotPrinted if alts_s[1:2].isdigit() else CodeError)("a length is required: the last number before the alterations, in mm")
    length = float(length_s)
    code = f"{k}{typ}-{token}-{_mm(length)}{alts_s}"          # 800.0 and 0800 are the part number 800
    fixed = bool(k)
    if fixed:
        sold = FIXED.get((typ, prof))
        if not sold:
            raise CodeError(f"K{typ}-{token}: {typ} {token} is not sold as a fixed-length (K) extrusion")
        if length not in sold:
            raise CodeError(f"K{typ}-{token} comes only in {sold} mm, not {_mm(length)}")
    else:
        if f"{typ}:{prof}" in FIXED_ONLY:
            raise CodeError(f"{typ}-{token} comes only in the fixed length K{typ}-{token}-{FIXED[(typ, prof)][0]}")
        lo, hi = (L_MIN_MILLED, L_MAX_MILLED) if typ == MILLED_TYPE else (L_MIN, L_MAX)
        if not (lo <= length <= hi):
            raise CodeError(f"length {_mm(length)} mm outside {lo:g}-{hi:g} mm")
        if abs(length / L_STEP - round(length / L_STEP)) > 1e-9:
            raise CodeError(f"length {_mm(length)} mm is not a multiple of {L_STEP} mm")
    mat, surf = TYPE_BY_PROFILE.get((typ, prof), TYPES[typ])
    e = Extrusion(code=code, fixed=fixed, type=("K" if fixed else "") + typ, material=mat, surface=surf,
                  profile=prof, length=length)
    sp = e.spec
    alts = [a for a in alts_s.split("-") if a]
    if alts and fixed:
        raise CodeError("alterations apply to configurable-length extrusions only (fixed-length K types have none)")
    seen = set()
    xdia = None
    for a in alts:
        if a in seen:
            raise CodeError(f"alteration {a} given twice")
        seen.add(a)
        if sp.mill_axis and a not in END_TAP:
            milled_alteration(a, typ, token)
        if a in END_TAP:
            if set(e.end_tap) & set(END_TAP[a]):
                raise CodeError(f"end tapping given twice for the same end ({a})")
            e.end_tap = "".join(sorted(set(e.end_tap) | set(END_TAP[a])))
        elif a in HELI_TAP:
            raise NotModelled(f"{a}: heli-coil end tapping: parsed, not modeled")
        elif WRENCH.match(a):
            page = no_wrench_page(typ, prof, token, a[0], a[2])
            if page:
                raise CodeError(f"{a}: wrench access holes are not offered on the {typ}-{token} (S3 {page})")
            if not sp.wrench_modelled:
                raise NotModelled(f"{a}: wrench access holes: valid, but not modeled yet on the {token} profile (S3 p.759)")
            side, rows, orient = WRENCH.match(a).groups()
            if side in e.wrench:
                raise CodeError(f"two wrench-hole options for the {'left' if side == 'L' else 'right'} end")
            e.wrench[side] = dict(rows=WRENCH_ROWS[rows], orient=orient, shift=0.0,
                                  axis_name={"H": "horizontal", "V": "vertical", "P": "crisscross"}[orient])   # P: both directions at the same positions (S3 p.759 drawings)
        elif XDIA.match(a):
            xdia = float(XDIA.match(a).group(1))
        elif a in ("FL", "FR"):
            pass
        elif CUT_45.match(a):
            raise NotModelled(f"{a}: 45 degree cut: valid (S2 p.757), not modeled")
        elif a in NOT_MODELLED_ALT:
            if a == "SC":
                if length > 1500:
                    raise CodeError("SC (high precision cut) applies to L <= 1500 mm only")
                e.high_precision = True; e.tolerance = 0.2
                e.notes.append("SC: tolerance L+-0.2 (no geometry change)")
            else:
                raise NotModelled(f"{a}: {NOT_MODELLED_ALT[a]}")
        else:
            raise NotPrinted(f"unknown or unsupported alteration {a!r}")
    # wrench hole diameter: one value for 5 series, X5 / X8 to be given for the 6 series (S3 p.759)
    if e.wrench:
        if len(sp.wrench_d) == 1:
            if xdia is not None:
                raise CodeError("X5/X8 (wrench hole diameter) applies to the 6 series; the 5 series hole is d7.35")
            e.wrench_d = sp.wrench_d[0]
        else:
            if xdia is None:
                raise CodeError("the 6 series wrench hole diameter is selectable: add -X5 or -X8 (S3 p.759 footnote)")
            e.wrench_d = xdia
    elif xdia is not None:
        raise CodeError("X5/X8 sets the wrench hole diameter; there is no wrench hole alteration in this code")
    for a in ("FL", "FR"):
        if a in seen:
            side = a[1]
            if side not in e.wrench:
                raise CodeError(f"{a} shifts a wrench hole on the {'left' if side == 'L' else 'right'} end, but there is none")
            e.wrench[side]["shift"] = 3.0      # S3 p.760: moves the hole 3 mm toward the end (end cap thickness)
    if e.end_tap and 2 * sp.tap[1] > length:
        raise CodeError("tapped holes overlap")
    for side, w in e.wrench.items():
        xs = wrench_positions(e, side)
        d = e.wrench_d
        if min(xs) - d / 2 < 0 or max(xs) + d / 2 > length:
            raise CodeError(f"wrench holes at {xs} do not fit in a {length:g} mm length")
    return e

_Z_ALT = re.compile(r"^Z[56]$")
_XA_ALT = re.compile(r"^X[A-E][0-9]+(?:\.[0-9]+)?$")
_D_ALT = re.compile(r"^D7$")
_AV_ALT = re.compile(r"^[A-E]V[0-9]+(?:\.[0-9]+)?$")

def milled_alteration(a: str, typ: str, token: str):
    """An alteration of an HFSP5 other than end tapping (S35 p.2690): the counterbore (Z5 / Z6 with XA to XE) and the wrench hole (D7 with AV to EV) are valid
    and refused as not modeled; anything else is not an alteration of this page. Always raises."""
    if _Z_ALT.match(a) or _XA_ALT.match(a):
        raise NotModelled(f"{a}: counterboring of the {typ}: valid (S35 p.2690), not modeled: the page prints the diameters and the position range, not the depth or the walls it passes")
    if _D_ALT.match(a) or _AV_ALT.match(a):
        raise NotModelled(f"{a}: wrench hole drilling of the {typ}: valid (S35 p.2690), not modeled: the page prints the diameter and the position range, not the walls it passes")
    raise NotPrinted(f"alteration {a!r} is not listed for the {typ} on p.2690 (it lists {MILLED_ALTS})")

def wrench_positions(e: Extrusion, side: str) -> list[float]:
    """Distance of each wrench-hole center from x=0 (the left end)."""
    w = e.wrench[side]
    Hh, J, K = e.spec.wrench_hjk
    H = Hh - w["shift"]
    offs = [H, H + J, H + J + K][: w["rows"]]
    return offs if side == "L" else [e.length - o for o in offs]
