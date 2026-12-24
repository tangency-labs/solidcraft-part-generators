"""HIWIN RG series (high rigidity roller type) linear guideway: ordering-code parser and catalog dimensions.

Source (every number below): HIWIN "Linear Guideway" catalog G99TE24-2410 (2024), RG Series, High Rigidity Roller Type,
https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf   (id S17 in sources.toml; printed page numbers)
  - model number grammar: section 2-9-3, catalog p.152-153; block and rail types: Tables 2-9-2 and 2-9-3, p.153-154
  - preload classes and stiffness: section 2-9-6, p.156-157 (Tables 2-9-13, 2-9-14)
  - dust-protection codes and the block length they give: section 2-9-8, p.160-161 (Table 2-9-22)
  - rail standard/maximum lengths, pitch P, end distance Es, L = (n-1)*P + 2*E: section 2-9-12, Table 2-9-29, p.165
  - block and rail dimensions: section 2-9-13 "Dimensions for RG series" tables (1) RGH-CA/HA p.166, (3) RGW-CC/HC p.168,
    (6) RGR-T, the rail mounted from the bottom, p.171
Public catalog facts only; no vendor CAD used. The roller tracks of rail and block and the flange outline of the RGW block are
not given as dimensions, so the generated parts are the catalog envelopes (WR x HR rail; W x L1 x (H - H1) block with the rail
channel cut out, end caps and seals to the length L) with exact mounting holes.

Block naming: the second letter of a catalog block name is the load class (C heavy, H super heavy), the third the mounting
(A from the top, C from the top or the bottom). The tables list RGH-CA / RGH-HA (square, mounting A) and RGW-CC / RGW-HC (flange,
mounting C). Every block drawing carries the legend "6-Mxl" (RGH) or "6-M" (RGW): six mounting holes. RGH: two columns C apart
times three rows (the two flank rows at B apart and one row on the rail axis). RGW: four flange holes (C x B) and two holes on the
rail axis C1 apart.
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass
from pathlib import Path
from runtime.table import read_csv, num

class CodeError(ValueError):
    """The ordering code is not valid; the message says why."""

class NotModelled(CodeError):
    """Valid HIWIN grammar that this generator does not build."""

SIZES = ("15", "20", "25", "30", "35", "45", "55", "65")
DATA = Path(__file__).resolve().parent.parent / "data"

def _cls(r, k):
    """(C, L1, L) of the heavy (ca / cc, load C) or super heavy (ha / hc, load H) block of one size; None when the row is absent."""
    L1 = num(r["L1_" + k])
    if L1 is None:
        return None
    return (num(r["C_" + k]) if "C_" + k in r else num(r["C"]), L1, num(r["L_" + k]))

_RGH = {_r["size"]: _r for _r in read_csv(DATA / "rgh.csv")}
_RGW = {_r["size"]: _r for _r in read_csv(DATA / "rgw.csv")}
# Center-row thread of an RGW block: not printed; p.168 front view, scaled (data/center-holes.csv).
CENTER_DEPTH = {r["size"]: num(r["center_depth"]) for r in read_csv(DATA/"center-holes.csv")}
RAILS = {}
for _r in read_csv(DATA / "rails.csv"):
    RAILS[_r["size"]] = dict(WR=num(_r["WR"]), HR=num(_r["HR"]), D=num(_r["D"]), h=num(_r["h"]), d=num(_r["d"]), P=num(_r["P"]),
                             Es=num(_r["Es"]), bolt=_r["bolt"])
# Rail mounted from the bottom (T), p.171 table (6): the same section and hole pattern with a thread S of depth h (hT here) from the base.
RAIL_KG_M_BOTTOM = {}
for _r in read_csv(DATA / "rails-bottom.csv"):
    RAILS[_r["size"]].update(S=_r["S"], tap=num(_r["S"][1:]), hT=num(_r["hT"]))
    RAIL_KG_M_BOTTOM[_r["size"]] = num(_r["rail_kg_m"])
_GREASE = {(_r["series"], _r["size"], _r["load"]): num(_r["G"]) for _r in read_csv(DATA / "supplement.csv")}   # grease fitting G, p.166 / p.168
_PARAMS = {_r["name"]: _r["value"] for _r in read_csv(DATA / "params.csv")}
# RGW underside, drawn but not printed (p.168): {name: (value, reading uncertainty)}
UNDERSIDE = {_r["name"]: (num(_r["value"]), num(_r["uncertainty"])) for _r in read_csv(DATA / "underside.csv")}
# End caps, drawn but not printed (p.166, p.168): {name: (value, reading uncertainty)}
END_CAP = {_r["name"]: (num(_r["value"]), num(_r["uncertainty"])) for _r in read_csv(DATA / "end-cap.csv")}
MAX_LEN = num(_PARAMS["max_len"])      # Table 2-9-29
MIN_LEN = num(_PARAMS["min_len"])      # Table 2-9-2: rail length 100 ~ 4000
DUST = {_r["size_load"]: {k: num(_r[k]) for k in ("SS", "ZZ", "DD", "KK")} for _r in read_csv(DATA / "dust.csv")}   # Table 2-9-22

def cap_dims(size: str) -> tuple[float, float]:
    """(width, top height above the rail base) of the end caps of one size, the same for RGH and RGW.

    The size 35 views on p.166 and p.168 show one cap: 69.4 mm wide with its top 47.2 mm above the rail base. The tables agree for
    every size: L, L1, K2, H - H2 and H - H3 are equal for RGH and RGW. So the width is taken from the narrower RGH block and the
    height from the lower RGW block, and the cap never reaches past either steel body.
    """
    return (round(num(_RGH[size]["W"]) * END_CAP["width_per_square_width"][0], 6),
            round(num(_RGW[size]["H"]) * END_CAP["top_per_flange_height"][0], 6))

def block_dims(kind: str, size: str, load: str, mount: str) -> dict:
    """kind H (square) or W (flange); load C (heavy) or H (super heavy); mount A or C. Raises CodeError / NotModelled."""
    if kind in ("L", "S", "F"):
        raise NotModelled(f"RG{kind} ({ {'L': 'square, low', 'S': 'square, ultra low', 'F': 'flange, ultra low'}[kind] }) is valid HIWIN grammar; "
                          "its dimension table is not modeled here (pp.167,169-170; RGH and RGW only)")
    if kind == "H" and mount != "A":
        raise CodeError(f"RGH is mounted from the top only: RGH{size}{load}A (p.166 lists RGH-CA / RGH-HA)")
    if kind == "W" and mount != "C":
        raise CodeError(f"RGW has mounting code C (top or bottom): RGW{size}{load}C (p.168 lists RGW-CC / RGW-HC)")
    row = (_RGH if kind == "H" else _RGW)[size]
    cl = _cls(row, ("ca" if kind == "H" else "cc") if load == "C" else ("ha" if kind == "H" else "hc"))
    if cl is None:
        raise CodeError(f"RG{kind}{size}{load}{mount} is not in the catalog table (no row for it: the RG15 tables list the heavy load C block only; pp.166,168)")
    C, L1, L = cl
    d = dict(H=num(row["H"]), H1=num(row["H1"]), N=num(row["N"]), W=num(row["W"]), B=num(row["B"]), B1=num(row["B1"]),
             C=C, L1=L1, L=L, n_holes=6)
    if kind == "H":
        d.update(M=row["M"], M_depth=num(row["l"]), hole="thread")        # Mxl (e.g. M4x8): depth l
        d.update(C1=None)                                                 # three rows at the same C: B apart and one on the rail axis
    else:
        d.update(M=row["M"], M_depth=num(row["T1"]), hole="thread", C1=num(row["C1"]))  # p.168 hidden bore bottom, distinct from side-step depth T
    return d

# Model number, section 2-9-3: RG W 35 C C E 2 R 1640 E ZA P II + KK/E2+RC  (spaces optional). Rail mounting R: from the top, T: from the bottom.
SET = re.compile(
    r"^RG(?P<kind>[HWLSF])\s*(?P<size>\d{2})\s*(?P<load>[CH])\s*(?P<mount>[AC])\s*(?P<eblock>E)?\s*(?P<n>\d+)\s*"
    r"(?P<rm>[RT])\s*(?P<length>\d+(?:\.\d+)?)\s*(?P<erail>E)?\s*(?P<preload>Z0|ZA|ZB)?\s*(?P<prec>SP|UP|[CHP])?\s*"
    r"(?P<rails>[IVXLCDM]+)?\s*(?:\+\s*(?P<opt>.*))?$", re.I)
RAIL = re.compile(
    r"^RGR\s*(?P<size>\d{2})\s*(?P<rm>[RT])\s*(?P<length>\d+(?:\.\d+)?)\s*(?P<erail>E)?\s*(?P<prec>SP|UP|[CHP])?\s*"
    r"(?:\+\s*(?P<opt>.*))?$", re.I)
BLOCK = re.compile(
    r"^RG(?P<kind>[HWLSF])\s*(?P<size>\d{2})\s*(?P<load>[CH])\s*(?P<mount>[AC])\s*(?P<eblock>E)?\s*(?P<preload>Z0|ZA|ZB)?\s*"
    r"(?P<prec>SP|UP|[CHP])?\s*(?:\+\s*(?P<opt>.*))?$", re.I)

@dataclass
class RgSet:
    code: str
    kind: str                 # "set", "rail" or "block"
    series: str               # "RGH" / "RGW" (block) or "RGR"
    size: str
    load: str | None
    mount: str | None         # block mounting A/C
    rail_mount: str | None    # R from the top (counterbore), T from the bottom (thread)
    n_blocks: int
    rail_length: float
    holes: int
    end_distance: float
    preload: str | None
    precision: str | None
    dust: str | None          # None (standard end seal + bottom seal), "ZZ", "DD" or "KK"
    options: str | None
    block: dict | None
    rail: dict | None
    notes: list
    material: str = "carbon steel"      # the RG chapter prints no stainless option

def end_range(P: float, Es: float) -> tuple[float, float]:
    """Nonstandard E has no printed minimum; p.165 caps it at P/2."""
    return 0.0, P / 2

def holes_for(length: float, P: float, Es: float) -> tuple[int, float]:
    """Prefer standard Es; otherwise center the largest pattern with positive E.

    S17 p.165 gives L=(n-1)P+2E and E<=P/2 for nonstandard rails.
    Zero E would place a hole on the cut face, so use E=P/2 at pitch multiples.
    """
    standard = (length - 2 * Es) / P
    if standard >= 1 and abs(standard - round(standard)) < 1e-9:
        return round(standard) + 1, Es
    n = int((length - 1e-9) // P) + 1
    return n, (length - (n - 1) * P) / 2

def _mm(value: float) -> str:
    """A length in a message, to 0.001 mm, without a trailing .0; generator.rhai shown() writes the same."""
    return str(math.floor(value * 1000.0 + 0.5) / 1000.0).removesuffix(".0")

def end_hole_diameter(rail: dict, mount: str) -> float:
    """Widest printed diameter of a mounting hole: the counterbore D of R (p.166, 168), the nominal thread S of T (p.171)."""
    return rail["D"] if mount == "R" else rail["tap"]

def working_lengths(length: float, rail: dict, mount: str, needed: float = 0.0) -> list[float]:
    """The nearest shorter and longer rail with whole end holes, for a length `end_holes` refuses.

    Such a length lies at most one hole diameter beyond a multiple of P. The multiple itself works (E = P/2), and so does the
    first whole mm past the diameter; a standard length in between has the printed Es. A rail out of the catalog range or
    shorter than `needed` (the ordered blocks) is left out.
    """
    diameter = end_hole_diameter(rail, mount)
    shorter = math.floor((length - 1e-9) / rail["P"]) * rail["P"]
    longer = math.floor(shorter + diameter) + 1.0
    standard = shorter + math.fmod(2 * rail["Es"], rail["P"])
    if standard < length:
        shorter = standard
    if length < standard < longer:
        longer = standard
    return [x for x in (shorter, longer) if max(MIN_LEN, needed) <= x <= MAX_LEN]

def end_holes(length: float, E: float, rail: dict, mount: str, needed: float = 0.0) -> None:
    """Refuse a rail whose end holes run into the end face.

    S17 p.165 prints no smallest E (note 3: a different E is agreed with HIWIN), so this is geometry and not a catalog limit.
    One hole less is no way out: E would be more than P/2, which p.165 rules out.
    """
    diameter = end_hole_diameter(rail, mount)
    if E > diameter / 2:
        return
    hole = f"{_mm(diameter)} mm counterbore" if mount == "R" else f"M{_mm(diameter)} thread"
    near = " or ".join(f"{_mm(x)} mm" for x in working_lengths(length, rail, mount, needed))
    raise NotModelled(f"p.165: on a {_mm(length)} mm rail the end holes sit E = {_mm(E)} mm from the rail ends, so the {hole} runs into "
                      f"the end face; nearest rail length that works: {near}; any other E is agreed with HIWIN (note 3)")

def _size(size):
    if size not in RAILS:
        raise CodeError(f"RG size {size}: catalog sizes are {', '.join(SIZES)} (p.152-153)")

MAX_BLOCKS = 4          # the designs model 1, 2, 3 and 4 blocks on one rail
GAP_BEYOND_G = 5.0      # mm: the gap between neighboring blocks is the fitting length G plus this; a drawing choice, not a catalog value
SPECIAL_BLOCK = ("special block E (p.152-153) has no printed dimensions: the catalog gives its dimensions on request only, "
                 "so it is not modeled; order the standard block without E")
SPECIAL_RAIL = ("special rail E (p.152-153) has no printed dimensions: the catalog gives its dimensions on request only, "
                "so it is not modeled; order the standard rail without E")

def block_gap(series, size, load):
    """Gap between neighboring blocks: the grease fitting length G of the block plus GAP_BEYOND_G, so a fitting never reaches the next block."""
    return _GREASE[(series, size, load)] + GAP_BEYOND_G

def _fit(series, size, load, count, block_length, rail_length):
    """The ordered blocks, the gap between them and a grease fitting G beyond each outer block must fit the rail. -> their length"""
    G = _GREASE[(series, size, load)]
    needed = count * block_length + (count - 1) * (G + GAP_BEYOND_G) + 2 * G
    if needed > rail_length:
        raise CodeError("the ordered blocks with their grease fittings and the gaps between blocks do not fit on the rail: "
                        "order fewer blocks or a longer rail (p.152; grease fitting G, p.166, 168)")
    return needed

def _numeral(m, c):
    """Matched-rail numeral (p.152): a single rail has none; RG has no material letter, so only I, V and X occur."""
    roman = m['rails'].upper()
    if not re.fullmatch(r'M*(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})', roman):
        raise CodeError('matched rails require canonical Roman numerals (p.152)')
    if any(ch in 'MLCD' for ch in roman):
        raise CodeError('the matched-rail numeral uses I, V and X only: L, C, D and M are not offered for RG (p.152)')
    if roman == 'I':
        fixed = re.sub(r"\s+", "", (c[:m.start('rails')] + c[m.end('rails'):]).upper())
        raise CodeError(f'a single rail has no numeral: order {fixed} (p.152)')

def _rail_checks(size, length):
    _size(size)
    if length > MAX_LEN:
        raise CodeError(f"rail length {length:g} mm above the maximum {MAX_LEN:g} mm (Table 2-9-29, p.165)")
    if length < MIN_LEN:
        raise CodeError(f"rail length {length:g} mm below the catalog minimum {MIN_LEN:g} mm (Table 2-9-2, p.153)")

def _options(opt):
    """Options after '+': ('ZZ' | 'DD' | 'KK' | None, rest). The dust-protection code gives the block length of Table 2-9-22; the
    others (E2 self-lubricant, RC reinforced cap, ...) are parsed and not drawn."""
    if not opt:
        return None, opt
    tokens = re.split(r"[/+]", opt.upper())
    if any(t not in ('ZZ', 'DD', 'KK', 'E2', 'RC') for t in tokens):
        raise CodeError('accessories must be ZZ, DD, KK, E2 or RC (model number p.152-153)')
    if len(set(tokens)) != len(tokens) or sum(t in ('ZZ', 'DD', 'KK') for t in tokens) > 1:
        raise CodeError('choose one dust-protection code, without repeated accessories (p.152)')
    m = re.search(r"(?<![A-Z0-9])(ZZ|DD|KK)(?![A-Z0-9])", opt.upper())
    return (m.group(1) if m else None), opt

def _block(m, size):
    """Block dimensions for a parsed set / block code, with the preload and accuracy validity of the model number."""
    kind, load, mount = m["kind"].upper(), m["load"].upper(), m["mount"].upper()
    if kind in ('S', 'F') and m['opt'] and 'E2' in re.split(r'[/+]', m['opt'].upper()):
        raise CodeError('E2 does not apply to RGS/RGF (p.152 note 4)')
    b = block_dims(kind, size, load, mount)
    dust, _ = _options(m["opt"])
    if m.re is BLOCK and m['opt'] and 'RC' in re.split(r'[/+]', m['opt'].upper()):
        raise CodeError('RC is a rail cap option, absent from the interchangeable block form (p.152-153)')
    if dust:
        b = dict(b, L=DUST[f"{size}{load}"][dust])
    return b, dust

def _precision(prec, allowed, what):
    p = (prec or "").upper() or None
    if p and p not in allowed:
        raise CodeError(f"accuracy class {p} is not offered for {what}: the RG series has {', '.join(allowed)} there (model number, p.152-153)")
    return p

def parse(code: str) -> RgSet:
    c = code.strip()
    m = RAIL.match(c)
    if m:
        size = m["size"]; length = float(m["length"]); rm = m["rm"].upper()
        if m['opt'] and m['opt'].upper() != 'RC':
            raise CodeError('a rail ordered alone allows RC only after + (model number p.153)')
        _size(size)
        _rail_checks(size, length)
        if m["erail"]:
            raise NotModelled(SPECIAL_RAIL)
        prec = _precision(m["prec"], ("H", "P"), "a rail ordered alone (interchangeable rail)")
        r = RAILS[size]
        n, E = holes_for(length, r["P"], r["Es"])
        end_holes(length, E, r, rm)
        notes = []
        return RgSet(code=code, kind="rail", series="RGR", size=size, load=None, mount=None, rail_mount=rm, n_blocks=0,
                     rail_length=length, holes=n, end_distance=E, preload=None, precision=prec, dust=None,
                     options=m["opt"], block=None, rail=r, notes=notes)
    m = SET.match(c)
    if m:
        size = m["size"]
        _size(size)
        b, dust = _block(m, size)
        if m["eblock"]:
            raise NotModelled(SPECIAL_BLOCK)
        length = float(m["length"]); rm = m["rm"].upper()
        _rail_checks(size, length)
        if m["erail"]:
            raise NotModelled(SPECIAL_RAIL)
        prec = _precision(m["prec"], ("H", "P", "SP", "UP"), "a rail with blocks (non-interchangeable set)")
        r = RAILS[size]
        n, E = holes_for(length, r["P"], r["Es"])
        if m['rails']:
            _numeral(m, c)
        nb = int(m["n"])
        if nb < 1:
            raise CodeError("a set has at least one block (the digit before R is the number of blocks per rail; p.152)")
        if nb > MAX_BLOCKS:
            raise NotModelled(f"{nb} blocks on one rail is not modeled: the designs cover 1 to {MAX_BLOCKS} blocks (p.152)")
        end_holes(length, E, r, rm, _fit("RG" + m["kind"].upper(), size, m["load"].upper(), nb, b["L"], length))
        notes = []
        return RgSet(code=code, kind="set", series="RG" + m["kind"].upper(), size=size, load=m["load"].upper(),
                     mount=m["mount"].upper(), rail_mount=rm, n_blocks=nb, rail_length=length, holes=n, end_distance=E,
                     preload=(m["preload"] or "").upper() or None, precision=prec, dust=dust,
                     options=m["opt"], block=b, rail=r, notes=notes)
    m = BLOCK.match(c)
    if m:
        size = m["size"]
        _size(size)
        b, dust = _block(m, size)
        if m["eblock"]:
            raise NotModelled(SPECIAL_BLOCK)
        pre = (m["preload"] or "").upper() or None
        if pre == "ZB":
            raise CodeError("the interchangeable block form has preload Z0 or ZA only (model number, p.152); ZB belongs to a set "
                            "(non-interchangeable)")
        prec = _precision(m["prec"], ("H", "P"), "an interchangeable block")
        notes = []
        return RgSet(code=code, kind="block", series="RG" + m["kind"].upper(), size=size, load=m["load"].upper(),
                     mount=m["mount"].upper(), rail_mount=None, n_blocks=1, rail_length=0.0, holes=0, end_distance=0.0,
                     preload=pre, precision=prec, dust=dust, options=m["opt"], block=b, rail=RAILS[size], notes=notes)
    compact = re.sub(r"\s+", "", c.upper())
    if compact.startswith('RG') and not compact.startswith('RGR'):
        if len(compact) < 7:
            raise CodeError('block fields require type, size, load and mounting (p.152)')
        if compact[2] not in 'HWLSF':
            raise CodeError('block type must be H,W,L,S,F (p.152)')
        _size(compact[3:5])
        if compact[5] not in 'CH':
            raise CodeError('load class must be C or H (p.152)')
        if compact[6] not in 'AC':
            raise CodeError('mounting must be A or C (p.152)')
        raise CodeError('preload, accuracy, count, rail mounting or suffix violates model number field order (p.152)')
    raise CodeError(f"{code!r}: expected a set RG<H|W><size><C|H><A|C><n>R<length>[Z0|ZA|ZB][H|P|SP|UP], e.g. RGH20CA2R1000ZAH, "
                    "a rail RGR<size>R<length>, e.g. RGR25R1240, or a block RGW25CC")

