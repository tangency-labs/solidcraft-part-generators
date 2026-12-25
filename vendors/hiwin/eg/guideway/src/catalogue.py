"""HIWIN EG series (low profile ball type) linear guideway: ordering-code parser and catalog dimensions.

Source (every number below): HIWIN "Linear Guideway" catalog G99TE24-2410 (2024), EG Series, Low Profile Ball Type,
https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf   (id S15 in sources.toml; printed page numbers)
  - model number grammar: section 2-2-3, catalog p.44-45; block and rail types: Tables 2-2-1 and 2-2-2, p.46
  - preload classes: section 2-2-6, p.49 (Tables 2-2-8, 2-2-9: ZB stiffness is printed for every size, EG15 included)
  - rail standard/maximum lengths, pitch P, end distance Es, L = (n-1)*P + 2*E: section 2-2-12, Table 2-2-22, p.56
  - block and rail dimensions: section 2-2-13 "Dimensions for HIWIN EG Series" tables (1) EGH-SA/CA, (2) EGW-SA/CA,
    (3) EGW-SB/CB, p.57-59
Public catalog facts only; no vendor CAD used. Rail and channel profiles are approximate vector measurements,
scaled from the size-25 end view to each printed rail width and height. Mounting dimensions remain printed values.

Block naming: the second letter of a catalog block name is the load class (S medium load = short block, C heavy load = long
block), the third is the mounting (A from the top, B from the bottom, i.e. through holes). The short S blocks have two mounting
holes (2-MxL / 2-M in the drawings, C printed as "-"), the long C blocks four (4-MxL / 4-M).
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

SIZES = ("15", "20", "25", "30", "35")
DATA = Path(__file__).resolve().parent.parent / "data"

def _cls(r, k):
    """(C, L1, L, K1) of the short (sa) or long (ca) block of one size."""
    if k == "sa":
        return (None, num(r["L1_sa"]), num(r["L_sa"]))
    return (num(r["C_ca"]), num(r["L1_ca"]), num(r["L_ca"]))

_EGH = {_r["size"]: _r for _r in read_csv(DATA / "egh.csv")}
_EGW = {_r["size"]: _r for _r in read_csv(DATA / "egw.csv")}
RAILS = {}
for _r in read_csv(DATA / "rails.csv"):
    RAILS[_r["size"]] = dict(WR=num(_r["WR"]), HR=num(_r["HR"]), D=num(_r["D"]), h=num(_r["h"]), d=num(_r["d"]), P=num(_r["P"]),
                             Es=num(_r["Es"]), bolt=_r["bolt"])
_PARAMS = {_r["name"]: _r["value"] for _r in read_csv(DATA / "params.csv")}
MAX_LEN = num(_PARAMS["max_len"])
MAX_LEN_STAINLESS = num(_PARAMS["max_len_stainless"])     # Table 2-2-22 note 4: EGR15 stainless
MIN_LEN = num(_PARAMS["min_len"])                        # Table 2-2-1: rail length 100 ~ 4000
STAINLESS_OK = set(_PARAMS["stainless_sizes"].split("|"))  # model number note 4: EG15C

def block_dims(kind: str, size: str, load: str, mount: str) -> dict:
    """kind H (square) or W (flange); load S (medium, short block) or C (heavy, long block); mount A or B. Raises CodeError."""
    if kind == "H" and mount != "A":
        raise CodeError(f"EGH is mounted from the top only: EGH{size}{load}A (the catalog lists EGH-SA / EGH-CA)")
    row = (_EGH if kind == "H" else _EGW)[size]
    C, L1, L = _cls(row, "sa" if load == "S" else "ca")
    d = dict(H=num(row["H"]), H1=num(row["H1"]), N=num(row["N"]), W=num(row["W"]), B=num(row["B"]), B1=num(row["B1"]),
             C=C, L1=L1, L=L, n_holes=2 if load == "S" else 4)
    if kind == "H":
        d.update(M=row["M"], M_depth=num(row["l"]), hole="thread")        # Mxl (e.g. M4x6): depth l
    elif mount == "B":
        d.update(M=f"O{num(row['hole_d_b']):g}", M_depth=None, hole="through", hole_d=num(row["hole_d_b"]))
    else:
        d.update(M=row["M"], M_depth=num(row["T1"]), hole="thread")       # table (2): M through the flange T1; T is the side-face ledge
    return d

# Model number, section 2-2-3: EG W 25 C A E 2 R 1600 E ZA P M II + DD/E2+RC  (spaces optional). Rail mounting R / U: from the top, T: from the bottom.
SET = re.compile(
    r"^EG(?P<kind>[HW])\s*(?P<size>\d{2})\s*(?P<load>[CS])\s*(?P<mount>[AB])\s*(?P<eblock>E)?\s*(?P<n>\d+)\s*"
    r"(?P<rm>[RUT])\s*(?P<length>\d+(?:\.\d+)?)\s*(?P<erail>E)?\s*(?P<preload>Z0|ZA|ZB)?\s*(?P<prec>SP|UP|[CHP])?\s*"
    r"(?P<mat>M)?\s*(?P<rails>[IVX]+)?\s*(?:\+\s*(?P<opt>.*))?$", re.I)
RAIL = re.compile(
    r"^EGR\s*(?P<size>\d{2})\s*(?P<rm>[RUT])\s*(?P<length>\d+(?:\.\d+)?)\s*(?P<erail>E)?\s*(?P<prec>[CHP])?\s*"
    r"(?P<mat>M)?\s*(?:\+\s*(?P<opt>.*))?$", re.I)
BLOCK = re.compile(
    r"^EG(?P<kind>[HW])\s*(?P<size>\d{2})\s*(?P<load>[CS])\s*(?P<mount>[AB])\s*(?P<eblock>E)?\s*(?P<preload>Z0|ZA)?\s*"
    r"(?P<prec>[CHP])?\s*(?P<mat>M)?\s*(?:\+\s*(?P<opt>.*))?$", re.I)

@dataclass
class EgSet:
    code: str
    kind: str                 # "set", "rail" or "block"
    series: str               # "EGH" / "EGW" (block) or "EGR"
    size: str
    load: str | None
    mount: str | None         # block mounting A/B
    rail_mount: str | None    # R from the top; U and bottom mounting T are refused
    n_blocks: int
    rail_length: float
    holes: int
    end_distance: float
    preload: str | None
    precision: str | None
    material: str
    options: str | None
    block: dict | None
    rail: dict | None
    notes: list

FIT_RULE = "the ordered blocks are longer than this rail: order fewer blocks or a longer rail (pp.45,57-59)"
GAP_BEYOND_G = 5.0      # mm: the drawn gap between neighboring blocks is the fitting length G plus this, where the rail has room

def block_step(kind: str, size: str, L: float, count: int, length: float) -> float:
    """Distance between neighboring block centers. The gap holds a fitting (length G, pp.57-59) at a block end where the rail has
    room, otherwise it is the room there is, down to touching. The fitting never decides whether a set fits: p.50 also allows the
    other end or the side."""
    room = length - count * L
    if room < -1e-9:
        raise CodeError(FIT_RULE)
    gap = num((_EGH if kind == "H" else _EGW)[size]["G"]) + GAP_BEYOND_G
    if count > 1:
        gap = min(gap, max(room, 0.0) / (count - 1))
    return L + gap

def _mm(value: float) -> str:
    """A length in a message, to 0.001 mm, without a trailing .0; generator.rhai shown() writes the same."""
    return str(math.floor(value * 1000.0 + 0.5) / 1000.0).removesuffix(".0")


def whole_holes(diameter: float, pitch: float, count: int, end: float) -> tuple[int, float, str]:
    """Holes, E and note of a rail whose end holes are whole.

    p.56 limits E of a non-standard rail to P/2, but prints no smallest E. Where the most holes would leave an end hole open at the
    end face, the rail gets one hole fewer and says so. Every length from 100 mm has room for two whole holes.
    """
    if end > diameter / 2:
        return count, end, ""
    half = pitch / 2
    return count - 1, end + half, (f"One hole fewer than the pitch allows, so that both end holes stay whole: E = {_mm(end + half)} mm, above the "
                                   f"{_mm(half)} mm (P/2) that p.56 gives as the maximum for a non-standard rail; "
                                   "HIWIN warns of unstable rail ends above it, so ask HIWIN for another E")


def holes_for(length: float, P: float, Es: float, diameter: float) -> tuple[int, float, str]:
    """Symmetric Eq.2.2 placement, p.56; Es describes standard lengths only.

    Choose the unique positive E <= P/2, or one hole fewer where a counterbore
    would cross the end face (whole_holes).
    """
    n = math.ceil(length / P)
    E = (length - (n - 1) * P) / 2
    return whole_holes(diameter, P, n, E)

def _size(size):
    if size not in RAILS:
        raise CodeError(f"EG size {size}: catalog sizes are {', '.join(SIZES)}")

def _rail_mount(rm):
    if rm.upper() == "U":
        raise NotModelled("U rail mounting is not modeled: p.53 Table 2-2-15 gives bolt and cap sizes, but pp.56-59 do not print U counterbore diameter, depth or through-hole diameter")
    if rm.upper() == "T":
        raise NotModelled("EGR rail mounted from the bottom (T) is valid HIWIN grammar, but the catalog prints no tapped-hole "
                          "dimensions for it (tables (1)-(3) on p.57-59 are the top-mounted R rail), so it is not drawn")
    return "R"

def _rail_checks(size, length, stainless):
    _size(size)
    lim = MAX_LEN_STAINLESS if stainless else MAX_LEN
    if length > lim:
        raise CodeError(f"rail length {length:g} mm above the maximum {lim:g} mm" + (" for stainless EGR15 (Table 2-2-22 note 4)" if stainless else ""))
    if length < MIN_LEN:
        raise CodeError(f"rail length {length:g} mm below the catalog minimum {MIN_LEN:g} mm (Table 2-2-1)")

def _material(m, size, load):
    if not m:
        return "carbon steel"
    if size not in STAINLESS_OK or (load not in (None, "C")):
        raise CodeError("stainless steel (M) exists for EG15C only (model number note 4, p.45)")
    return "stainless steel"

def _options(opt):
    """Options after '+': the dust-protection codes ZZ, DD and KK change the block length L (p.53) and are not drawn; the
    others (E2, SE, RC, ...) are parsed and not drawn either (appearance of the block ends / the rail cap)."""
    if opt and re.search(r"(?<![A-Z0-9])(ZZ|DD|KK)(?![A-Z0-9])", opt.upper()):
        raise NotModelled("dust-protection codes ZZ, DD and KK are valid HIWIN grammar; they change the overall block length (p.53), "
                          "which is not drawn: leave the option out for the standard end seal and bottom seal length")
    return opt

def _preload(pre, size):
    pre = (pre or "").upper() or None
    return pre

def parse(code: str) -> EgSet:
    c = code.strip()
    # Special parts require their own drawing; standard envelopes cannot prove them.
    candidate = RAIL.match(c) or SET.match(c) or BLOCK.match(c)
    if candidate:
        fields = candidate.groupdict()
        if fields.get("erail") or fields.get("eblock"):
            raise NotModelled("Special block/rail E requires its specified drawing (p.45)")
        if fields.get("rails"):
            raise NotModelled("Matched multi-rail axis sets require multiple rails (p.45 note 1)")
        if fields.get("opt") is not None:
            raise NotModelled("Optional dust protection and accessories require separate geometry (p.45 note 2)")
    m = RAIL.match(c)
    if m:
        size = m["size"]; length = float(m["length"]); rm = _rail_mount(m["rm"])
        _size(size)
        mat = _material(m["mat"], size, None)
        _rail_checks(size, length, mat == "stainless steel")
        r = RAILS[size]
        n, E, note = holes_for(length, r["P"], r["Es"], r["D"])
        notes = ["E: special rail (non-standard), modeled as standard"] if m["erail"] else []
        notes += [note] if note else []
        return EgSet(code=code, kind="rail", series="EGR", size=size, load=None, mount=None, rail_mount=rm, n_blocks=0,
                     rail_length=length, holes=n, end_distance=E, preload=None, precision=(m["prec"] or "").upper() or None,
                     material=mat, options=_options(m["opt"]), block=None, rail=r, notes=notes)
    m = SET.match(c)
    if m:
        size = m["size"]
        _size(size)
        b = block_dims(m["kind"].upper(), size, m["load"].upper(), m["mount"].upper())
        length = float(m["length"]); rm = _rail_mount(m["rm"])
        mat = _material(m["mat"], size, m["load"].upper())
        _rail_checks(size, length, mat == "stainless steel")
        r = RAILS[size]
        n, E, note = holes_for(length, r["P"], r["Es"], r["D"])
        nb = int(m["n"])
        if nb < 1:
            raise CodeError("a set has at least one block (the digit before R is the number of blocks per rail)")
        block_step(m["kind"].upper(), size, b["L"], nb, length)
        if nb > 2:
            raise NotModelled("Recipe supports at most two blocks per rail; p.45 count is otherwise valid")
        notes = [note] if note else []
        if m["erail"]: notes.append("E: special rail (non-standard), modeled as standard")
        if m["eblock"]: notes.append("E: special block, modeled as standard")
        return EgSet(code=code, kind="set", series="EG" + m["kind"].upper(), size=size, load=m["load"].upper(),
                     mount=m["mount"].upper(), rail_mount=rm, n_blocks=nb, rail_length=length, holes=n, end_distance=E,
                     preload=_preload(m["preload"], size), precision=(m["prec"] or "").upper() or None,
                     material=mat, options=_options(m["opt"]), block=b, rail=r, notes=notes)
    m = BLOCK.match(c)
    if m:
        size = m["size"]
        _size(size)
        b = block_dims(m["kind"].upper(), size, m["load"].upper(), m["mount"].upper())
        mat = _material(m["mat"], size, m["load"].upper())
        notes = ["E: special block, modeled as standard"] if m["eblock"] else []
        return EgSet(code=code, kind="block", series="EG" + m["kind"].upper(), size=size, load=m["load"].upper(),
                     mount=m["mount"].upper(), rail_mount=None, n_blocks=1, rail_length=0.0, holes=0, end_distance=0.0,
                     preload=_preload(m["preload"], size), precision=(m["prec"] or "").upper() or None,
                     material=mat, options=_options(m["opt"]), block=b, rail=RAILS[size], notes=notes)
    raise CodeError(f"{code!r}: expected a set EG<H|W><size><C|S><A|B><n>R<length>[Z0|ZA|ZB][C|H|P], e.g. EGH20CA2R1000ZAH, "
                    "a rail EGR<size>R<length>, e.g. EGR25R1600, or a block EGW25CA")
