"""MISUMI flat head locating pins, press fit: code parser and dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.1586 and 1587 (file
2019_US_1586_002). Public catalog pages only; no MISUMI CAD. Sizes are compared in hundredths of a millimeter, as
parametric/*/generator.rhai does.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI flat head locating pin"
NOT_A_CODE = (f"not a {NAME} ordering code; write it as JPDA8-12, SJPDPC10-14.01 or CFPDC12-P15.97-L12-B3.5 "
              "(2019 US catalog pp.1586-1587)")


def _load(name):
    return {str(r["key"]): r for r in read_csv(DATA / name)}


def _h(value):
    return int(round(100 * float(value)))


TYPES = _load("types.csv")
FITS = _load("fits.csv")
SELECTABLE = _load("selectable.csv")
CONFIGURABLE = _load("configurable.csv")
FREE = _load("free.csv")
TAPS = _load("taps.csv")
TABLES = {"selectable": SELECTABLE, "configurable": CONFIGURABLE, "free": FREE}
PILOTS = {k: float(r["pilot"]) for k, r in _load("tap_holes.csv").items()}
LIMITS = {k: float(r["value"]) for k, r in _load("limits.csv").items()}
_N = r"[0-9]+(?:\.[0-9]+)?"
CODE = re.compile(r"^(%s)(DPA|DPC|DA|DC)([0-9]{1,2})-(?:P(%s)-L(%s)-B(%s)|(P?%s))(?:-([A-Z]{1,5}))?(?:-([A-Z]{1,5}))?$"
                  % ("|".join(sorted(TYPES, key=len, reverse=True)), _N, _N, _N, _N), re.I)


@dataclass
class Pin:
    code: str
    part_type: str
    tol_code: str           # DA, DPA (P from the list), DC, DPC (P in 0.01 steps)
    fit: str                # tolerance of D: m6 or p6
    d: float                # D, the shank
    p: float                # P, the head
    l: float                # L, shank end to the shoulder
    b: float                # B, shoulder to the head end
    c: float                # C on the shank end
    head_c: float           # C on the head end; with CN the printed most, 0.5
    guide: float            # length of the insertion guide of the p6 pins
    alteration: str         # "", MH, RC or CN
    m: str                  # thread of MH, else ""
    depth: float            # its depth from the head end, else 0
    pilot: float            # its tap hole as drawn (approximate), else 0
    material: str
    surface: str
    page: str
    source: str = "S1"


def hundredths(text):
    """Hundredths of a millimeter of 4, 4.5 or 4.00, else None."""
    whole, _, rest = text.partition(".")
    if len(whole) > 3 or rest[2:].strip("0"):
        return None
    return int(whole) * 100 + int((rest + "00")[:2])


def two(value):
    return f"{value // 100}.{value % 100:02d}"


def one(value):
    """One decimal, as the page writes B: 5.0."""
    return f"{value // 100}.{value % 100 // 10}"


def short(value):
    return two(value).rstrip("0").rstrip(".")


def _refuse(code, why, page):
    raise ValueError(f"{code}: {why} (2019 US catalog p.{page})")


def _form(code, typ, tol, d_code, p_text, long):
    """The printed table the code asks for; a type with another form's sizes is refused with the code it should be."""
    form = FITS[tol]["form"]
    if TYPES[typ]["kind"] == "free":
        if form == "selectable":
            _refuse(code, f"DA and DPA, with P from the list, are printed for the JP types only, not {typ}; {typ} takes DC and DPC", "1586")
        if not long:
            _refuse(code, f"{typ} needs P, L and B, as in CFPDC12-P15.97-L12-B3.5", "1587")
        return "free"
    if long:
        _refuse(code, f"L and B are fixed by D for {typ}; write it as {typ}{tol}{d_code}-{p_text}", "1586")
    if p_text.startswith("P"):
        _refuse(code, f"P is written without its letter for {typ}; write it as {typ}{tol}{d_code}-{p_text[1:]}", "1586")
    return form


def _head(code, typ, tol, d_code, name, row, text, page):
    value = hundredths(text)
    if name == "selectable":
        listed = str(row["p"]).split("|")
        if value is None or short(value) not in listed:
            _refuse(code, f"P {text} is not listed for {typ}{tol}{d_code}; listed: {', '.join(listed)}", page)
        return value
    low, high = _h(row["p_min"]), _h(row["p_max"])
    if value is None or not low <= value <= high:
        _refuse(code, f"P {text} is not offered for D {d_code}: {two(low)} to {two(high)} in 0.01 steps", page)
    return value


def _lengths(code, d_code, row, l_text, b_text):
    low, high = _h(row["l_min"]), _h(row["l_max"])
    l = hundredths(l_text)
    if l is None or l % 100 or not low <= l <= high:
        _refuse(code, f"L {l_text} is not offered for D {d_code}: {low // 100} to {high // 100} in 1 mm steps", "1587")
    low, high = _h(row["b_min"]), _h(row["b_max"])
    b = hundredths(b_text)
    if b is None or b % 10 or not low <= b <= high:
        _refuse(code, f"B {b_text} is not offered for D {d_code}: {one(low)} to {one(high)} in 0.1 steps", "1587")
    return l, b


def _alteration(code, d_code, p, b, alt, alt2):
    if not alt:
        return
    if alt2:
        _refuse(code, "only one alteration is made on a pin; the page shows no code with two", "1587")
    if alt not in ("MH", "RC", "CN"):
        _refuse(code, f"alteration {alt} is not printed; printed: MH, RC, CN", "1587")
    if alt == "MH":
        if d_code not in TAPS:
            _refuse(code, f"MH is printed for D {', '.join(TAPS)} only", "1587")
        need = _h(TAPS[d_code]["depth"]) + _h(LIMITS["mh_wall"])
        if b < need:
            _refuse(code, f"MH needs B {short(need)} or more for D {d_code}", "1587")
    if alt == "RC" and p - 100 * int(d_code) < _h(LIMITS["rc_gap"]):
        _refuse(code, f"RC needs P-D {short(_h(LIMITS['rc_gap']))} or more", "1587")
    if alt == "CN" and int(d_code) < LIMITS["cn_d"]:
        _refuse(code, f"CN is printed for D {short(_h(LIMITS['cn_d']))} or more", "1587")


def parse(code: str, **opts) -> Pin:
    if opts:
        raise ValueError(f"{NAME}s have no order options")
    given = code.strip().upper()
    if not (found := CODE.match(given)):
        raise ValueError(NOT_A_CODE)
    typ, tol, d_code, p_long, l_text, b_text, p_plain, alt, alt2 = (v or "" for v in found.groups())
    p_text = p_long or p_plain
    name = _form(given, typ, tol, d_code, p_text, bool(l_text))
    page = "1587" if name == "free" else "1586"
    table = TABLES[name]
    if d_code not in table:
        _refuse(given, f"D {d_code} is not listed for {typ}{tol}; listed: {', '.join(table)}", page)
    if name == "selectable" and d_code in str(TYPES[typ]["no_d"]).split("|"):
        _refuse(given, f"D {d_code} is not available for {typ}{tol}: the page prints a dash", "1587")
    row = table[d_code]
    p = _head(given, typ, tol, d_code, name, row, p_text, page)
    number = f"{typ}{tol}{d_code}-"
    if name == "free":
        l, b = _lengths(given, d_code, row, l_text, b_text)
        number += f"P{two(p)}-L{l // 100}-B{one(b)}"
    else:
        l, b = _h(row["l"]), _h(row["b"])
        number += short(p) if name == "selectable" else two(p)
    _alteration(given, d_code, p, b, alt, alt2)
    tap = TAPS[d_code] if alt == "MH" else None
    kind, c = TYPES[typ], float(row["c"])
    return Pin(code=number + (f"-{alt}" if alt else ""), part_type=typ, tol_code=tol, fit=FITS[tol]["fit"], d=float(d_code), p=p / 100, l=l / 100,
               b=b / 100, c=c, head_c=LIMITS["cn_most"] if alt == "CN" else c, guide=float(row["guide"]) if FITS[tol]["fit"] == "p6" else 0,
               alteration=alt, m=tap["m"] if tap else "", depth=float(tap["depth"]) if tap else 0, pilot=PILOTS[tap["m"]] if tap else 0,
               material=kind["material"], surface=kind["surface"], page=page)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["JPDA8-12", "SJPDPC10-14.01", "CFPDC12-P15.97-L12-B3.5"]:
        print(parse(c))
