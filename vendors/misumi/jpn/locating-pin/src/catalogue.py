"""MISUMI large head locating pins, threaded shank: code parser and dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.1548 and 1549 (file
2019_US_1548_002); S2, p.2429 of the same catalog, for the coarse pitches. Public catalog pages only; no MISUMI CAD. Sizes are compared in
hundredths of a millimeter, as parametric/*/generator.rhai does.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI large head locating pin"
NOT_A_CODE = (f"not a {NAME} ordering code; write it as JPNBB3-3.5, JPNA3-5.20, FPNA5-P6.00-L5-B4.0 or FPNLA8-P9.51-L8-B4.0-ML8 "
              "(2019 US catalog pp.1548-1549)")


def _load(name):
    return {str(r["key"]): r for r in read_csv(DATA / name)}


def _h(value):
    return int(round(100 * float(value)))


TYPES = _load("types.csv")
SELECTABLE = _load("selectable.csv")
CONFIGURABLE = _load("configurable.csv")
FREE = _load("free.csv")
FREE_ML = _load("free_ml.csv")
TABLES = {"selectable": SELECTABLE, "configurable": CONFIGURABLE, "free": FREE, "free_ml": FREE_ML}
THREADS = {k: float(r["pitch"]) for k, r in _load("threads.csv").items()}
LIMITS = {k: float(r["value"]) for k, r in _load("limits.csv").items()}
_N = r"[0-9]+(?:\.[0-9]+)?"
CODE = re.compile(r"^(%s)(BB|A|D)([0-9]{1,2})-(?:P(%s)-L(%s)-B(%s)(?:-ML(%s))?|(P?%s))(?:-([A-Z]+[0-9]*))?$"
                  % ("|".join(sorted(TYPES, key=len, reverse=True)), _N, _N, _N, _N, _N), re.I)


@dataclass
class Pin:
    code: str
    part_type: str
    shape: str              # A round, BB round with P from the list, D diamond
    d: float                # D, the shank and the thread
    p: float                # P, the head
    ml: float               # ML, threaded end to the end of the thread
    l: float                # L, end of ML to the shoulder
    b: float                # B, shoulder to the start of the taper
    nose: float             # m, length of the taper
    w: float                # land width of the diamond, else 0
    sc: float               # width across the wrench flats, else 0
    m: str
    thread: float           # length of the complete thread, from the threaded end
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
    """One decimal, as the page writes B: 4.0."""
    return f"{value // 100}.{value % 100 // 10}"


def short(value):
    return two(value).rstrip("0").rstrip(".")


def _refuse(code, why, page):
    raise ValueError(f"{code}: {why} (2019 US catalog p.{page})")


def _formed(code, typ, shape, d_code, name, p_text, long, ml_text):
    """The sizes the type takes are the ones written, else the code it should be."""
    if name in ("selectable", "configurable"):
        if long:
            _refuse(code, f"L and B are fixed by D for {typ}; write it as {typ}{shape}{d_code}-{p_text}", "1548")
        if p_text.startswith("P"):
            _refuse(code, f"P is written without its letter for {typ}; write it as {typ}{shape}{d_code}-{p_text[1:]}", "1548")
    elif name == "free":
        if not long:
            _refuse(code, f"{typ} needs P, L and B, as in FPNA5-P6.00-L5-B4.0", "1548")
        if ml_text:
            _refuse(code, f"ML is fixed by D for {typ}; only FPNL, GFPNL, SFPNL and CFPNL take ML", "1548")
    elif not ml_text:
        _refuse(code, f"{typ} needs P, L, B and ML, as in FPNLA8-P9.51-L8-B4.0-ML8", "1549")


def _head(code, typ, shape, d_code, name, row, text, page):
    value = hundredths(text)
    if name == "selectable":
        listed = str(row["p"]).split("|")
        if value is None or short(value) not in listed:
            _refuse(code, f"P {text} is not listed for {typ}BB{d_code}; listed: {', '.join(listed)}", page)
        return value
    diamond = shape == "D" and name == "free"
    low, high = _h(row["p_min"]), _h(row["p_max_diamond" if diamond else "p_max"])
    if value is None or not low <= value <= high:
        _refuse(code, f"P {text} is not offered for {'the diamond ' if diamond else ''}D {d_code}: {two(low)} to {two(high)} in 0.01 steps", page)
    return value


def _whole(code, letter, d_code, row, text, page):
    """L or ML, in 1 mm steps."""
    low, high = _h(row[letter.lower() + "_min"]), _h(row[letter.lower() + "_max"])
    value = hundredths(text)
    if value is None or value % 100 or not low <= value <= high:
        _refuse(code, f"{letter} {text} is not offered for D {d_code}: {low // 100} to {high // 100} in 1 mm steps", page)
    return value


def _straight(code, shape, d_code, name, row, text, page):
    """B, in 0.1 mm steps."""
    diamond = shape == "D" and name == "free"
    low, high = _h(row["b_min"]), _h(row["b_max_diamond" if diamond else "b_max"])
    value = hundredths(text)
    if value is None or value % 10 or not low <= value <= high:
        _refuse(code, f"B {text} is not offered for {'the diamond ' if diamond else ''}D {d_code}: {one(low)} to {one(high)} in 0.1 steps", page)
    return value


def _alteration(code, shape, d_code, p, b, alt):
    """The width across the wrench flats in hundredths, 0 without an alteration."""
    if not alt:
        return 0
    if alt == "LAC":
        _refuse(code, "the LAC wrench hole is not modeled: its diameter Q is not printed", "1549")
    if alt == "NNC":
        _refuse(code, "the NNC relief is not modeled: its size is not printed", "1549")
    if not re.fullmatch(r"SC[0-9]{1,2}", alt):
        _refuse(code, f"alteration {alt} is not printed; printed: SC with its width, LAC, NNC", "1549")
    if shape == "D":
        _refuse(code, "SC is not available for the diamond shape", "1549")
    least = max(-(-(p - _h(LIMITS["flat_less_most"])) // 100), int(d_code))
    most = (p - _h(LIMITS["flat_less_least"])) // 100
    if least > most:
        _refuse(code, f"SC is not offered for D {d_code} and P {two(p)}: no whole width is at least D and at most P-1", "1549")
    width = int(alt[2:])
    if not least <= width <= most:
        _refuse(code, f"SC {width} is not offered for D {d_code} and P {two(p)}: {least} to {most} in 1 mm steps", "1549")
    if b <= _h(LIMITS["flat_over_b"]):
        _refuse(code, "SC is modeled for B over 11 only: for B 11 or less the page does not say how far the flats run", "1549")
    return 100 * width


def parse(code: str, **opts) -> Pin:
    if opts:
        raise ValueError(f"{NAME}s have no order options")
    given = code.strip().upper()
    if not (found := CODE.match(given)):
        raise ValueError(NOT_A_CODE)
    typ, shape, d_code, p_long, l_text, b_text, ml_text, p_plain, alt = (v or "" for v in found.groups())
    kind = TYPES[typ]
    name = "selectable" if shape == "BB" else kind["kind"]
    page = "1549" if name == "free_ml" else "1548"
    if shape == "BB" and kind["selectable"] != "yes":
        _refuse(given, f"the P selectable shape BB is printed for JPN, SJPN and CJPN only, not {typ}", "1548")
    if shape == "D" and kind["diamond"] != "yes":
        _refuse(given, f"the diamond shape is not available for {typ}: the page prints a dash", "1549")
    _formed(given, typ, shape, d_code, name, p_long or p_plain, bool(l_text), ml_text)
    table = TABLES[name]
    if d_code not in table:
        _refuse(given, f"D {d_code} is not listed for {typ}{shape}; listed: {', '.join(table)}", page)
    row = table[d_code]
    p = _head(given, typ, shape, d_code, name, row, p_long or p_plain, page)
    number = f"{typ}{shape}{d_code}"
    if l_text:
        l = _whole(given, "L", d_code, row, l_text, page)
        b = _straight(given, shape, d_code, name, row, b_text, page)
        ml = _whole(given, "ML", d_code, row, ml_text, page) if ml_text else _h(row["ml"])
        number += f"-P{two(p)}-L{l // 100}-B{one(b)}" + (f"-ML{ml // 100}" if ml_text else "")
    else:
        l, b, ml = _h(row["l"]), _h(row["b"]), _h(row["ml"])
        number += f"-{short(p) if shape == 'BB' else two(p)}"
    sc = _alteration(given, shape, d_code, p, b, alt)
    # "When L < pitch x 2, the incomplete threaded portion (pitch x 2) is included in ML."
    runout = round(LIMITS["incomplete"] * _h(THREADS["M" + d_code]))
    thread = ml - runout if l < runout else ml
    return Pin(code=number + (f"-SC{sc // 100}" if sc else ""), part_type=typ, shape=shape, d=float(d_code), p=p / 100, ml=ml / 100, l=l / 100,
               b=b / 100, nose=float(row["nose"]), w=float(row["w"]) if shape == "D" else 0, sc=sc / 100, m="M" + d_code, thread=thread / 100,
               material=kind["material"], surface=kind["surface"], page=page)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["JPNA3-5.20", "FPNA5-P6.00-L5-B4.0", "FPNLA8-P9.51-L8-B4.0-ML8"]:
        print(parse(c))
