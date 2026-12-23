"""MISUMI locating pins, spherical small head, tapped shank: code parser and dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.1580 and 1581 (file
2019_US_1580_002). Public catalog pages only; no MISUMI CAD. Sizes are compared in hundredths of a millimeter, as
parametric/*/generator.rhai does.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI locating pin"
NOT_A_CODE = (f"not a {NAME} ordering code; write it as JPQSTB6-4, JPQSTA6-4.00 or FPQSTA6-P4.00-L10-B5.5 "
              "(2019 US catalog pp.1580-1581)")


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


def _h(value):
    return int(round(100 * float(value)))


TYPES = _load("types.csv")
SELECTABLE = _load("selectable.csv")
CONFIGURABLE = _load("configurable.csv")
FREE = _load("free.csv")
WRENCH = _load("wrench.csv")
HOLES = {float(k): float(r["q"]) for k, r in _load("wrench_holes.csv").items()}
LIMITS = {k: float(r["value"]) for k, r in _load("limits.csv").items()}
PILOTS = {k: float(r["pilot"]) for k, r in _load("tap_holes.csv").items()}
CODE = re.compile(r"^(%s)(T[ABD])([0-9]{1,2}T?)-(P?[0-9][0-9.]*)(?:-(L?[0-9][0-9.]*)-(B[0-9][0-9.]*))?(?:-([A-Z]+))?$"
                  % "|".join(sorted(TYPES, key=len, reverse=True)), re.I)
NUMBER = re.compile(r"^([0-9]{1,3})(?:\.([0-9]*))?$")


@dataclass
class Pin:
    code: str
    part_type: str
    shape: str              # TA round, TB round (P selected), TD diamond
    d_code: str
    d: float                # D, the mounting shank
    p: float                # P, the head
    l: float                # L, shank end to shoulder
    b: float                # B, shoulder to the start of the spherical end
    m: str
    depth: float            # thread depth
    w: float                # the diamond's land width
    alteration: str         # "", RC or LAC
    q: float                # wrench hole
    pilot: float
    material: str
    surface: str
    page: str
    source: str = "S1"


def hundredths(text):
    """Hundredths of a millimeter of 4, 4.5 or 4.00, else None."""
    m = NUMBER.match(text)
    if not m or (m[2] or "")[2:].strip("0"):
        return None
    return int(m[1]) * 100 + int(((m[2] or "") + "00")[:2])


def two(value):
    return f"{value // 100}.{value % 100:02d}"


def short(value):
    return two(value).rstrip("0").rstrip(".")


def _refuse(code, why, page):
    raise ValueError(f"{code}: {why} (2019 US catalog p.{page})")


def _table_of(typ, shape):
    if shape == "TB":
        return SELECTABLE if typ in ("JPQS", "SJPQS") else None
    return CONFIGURABLE if TYPES[typ]["kind"] == "fixed" else FREE


def _series(code, typ, shape, d_code):
    table = _table_of(typ, shape)
    if table is None:
        _refuse(code, f"the P selectable shape TB is printed for JPQS and SJPQS only, not {typ}", "1580")
    if d_code not in table:
        page = "1581" if table is FREE else "1580"
        _refuse(code, f"D {d_code} is not listed for {typ}{shape}; listed: {', '.join(table)}", page)
    return table[d_code]


def _head(code, typ, shape, d_code, row, text):
    value = hundredths(text)
    if shape == "TB":
        listed = str(row["p"]).split("|")
        if value is None or short(value) not in listed:
            _refuse(code, f"P {text} is not listed for {typ}TB{d_code}; listed: {', '.join(listed)}", "1580")
        return value
    low, high = _h(row["p_min"]), _h(row["p_max"])
    if value is None or not low <= value <= high:
        _refuse(code, f"P {text} is not offered for D {d_code}: {two(low)} to {two(high)} in 0.01 steps",
                "1581" if TYPES[typ]["kind"] == "free" else "1580")
    return value


def _lengths(code, shape, d_code, row, l_text, b_text):
    diamond = shape == "TD"
    low = int(row["l_min_diamond" if diamond else "l_min"])
    high = int(row["l_max"])
    l_value = hundredths(l_text)
    of = "the diamond D " if diamond else "D "
    if l_value is None or l_value % 100 or not low <= l_value // 100 <= high:
        _refuse(code, f"L {l_text} is not offered for {of}{d_code}: {low} to {high} in 1 mm steps", "1581")
    b_low = _h(row["b_min"])
    b_high = _h(row["b_max_diamond" if diamond else "b_max"])
    b_value = hundredths(b_text)
    if b_value is None or b_value % 10 or not b_low <= b_value <= b_high:
        _refuse(code, f"B {b_text} is not offered for {of}{d_code}: {short(b_low)} to {short(b_high)} in 0.1 steps", "1581")
    return l_value, b_value


def _wrench(code, shape, d_code, p, b):
    key = d_code.rstrip("T")
    least_d = int(LIMITS["lac_diamond_d" if shape == "TD" else "lac_round_d"])
    if int(key) < least_d or key not in WRENCH:
        _refuse(code, f"LAC is printed for D {least_d} or more on this head shape", "1581")
    row = WRENCH[key]
    low = _h(row["p_min_diamond" if shape == "TD" else "p_min"])
    if not low <= p <= _h(row["p_max"]):
        _refuse(code, f"LAC needs P {two(low)} to {two(_h(row['p_max']))} for D {d_code}", "1581")
    if b < _h(row["b_min"]):
        _refuse(code, f"LAC needs B {short(_h(row['b_min']))} or more for D {d_code}", "1581")


def _alteration(code, typ, shape, d_code, p, b, alt):
    if not alt:
        return
    if alt not in ("RC", "LAC"):
        _refuse(code, f"alteration {alt} is not printed; printed: RC, LAC, not both", "1581")
    if shape == "TB":
        _refuse(code, "no alteration is available on the P selectable type", "1581")
    if alt == "RC":
        gap = _h(LIMITS["rc_gap"])
        if 100 * int(d_code.rstrip("T")) - p < gap:
            _refuse(code, f"RC needs D-P {short(gap)} or more", "1581")
    else:
        _wrench(code, shape, d_code, p, b)


def _spelled(free, p_text, l_text):
    """The free type takes P4.00-L10-B5.5 or 4.00-10-B5.5, the others a bare P. Returns (P text, L text, ok)."""
    if not free:
        return p_text, l_text, not l_text and not p_text.startswith("P")
    if l_text is None or p_text.startswith("P") != l_text.startswith("L"):
        return p_text, l_text, False
    return p_text.removeprefix("P"), l_text.removeprefix("L"), True


def parse(code: str, **opts) -> Pin:
    if opts:
        raise ValueError("MISUMI locating pins have no order options")
    if not (m := CODE.match(code.strip())):
        raise ValueError(NOT_A_CODE)
    typ, shape, d_code, alt = m[1].upper(), m[2].upper(), m[3].upper(), (m[7] or "").upper()
    free = TYPES[typ]["kind"] == "free"
    p_text, l_text, ok = _spelled(free and shape != "TB", m[4].upper(), m[5].upper() if m[5] else None)
    if not ok:
        raise ValueError(NOT_A_CODE)
    b_text = m[6][1:] if m[6] else None
    name = f"{typ}{shape}{d_code}"
    given = f"{name}-{p_text}" if not l_text else f"{name}-P{p_text}-L{l_text}-B{b_text}"
    given += f"-{alt}" if alt else ""
    row = _series(given, typ, shape, d_code)
    p = _head(given, typ, shape, d_code, row, p_text)
    if free:
        l, b = _lengths(given, shape, d_code, row, l_text, b_text)
        number = f"{name}-P{two(p)}-L{l // 100}-B{short(b)}"
    else:
        l, b = _h(row["l"]), _h(row["b"])
        number = f"{name}-{short(p) if shape == 'TB' else two(p)}"
    _alteration(given, typ, shape, d_code, p, b, alt)
    kind = TYPES[typ]
    q = next(HOLES[k] for k in sorted(HOLES, reverse=True) if p >= _h(k)) if alt == "LAC" else 0
    return Pin(code=number + (f"-{alt}" if alt else ""), part_type=typ, shape=shape, d_code=d_code, d=float(d_code.rstrip("T")),
               p=p / 100, l=l / 100, b=b / 100, m=str(row["m"]), depth=float(row["depth"]),
               w=float(row["w"]) if shape == "TD" else 0, alteration=alt, q=q, pilot=PILOTS[str(row["m"])],
               material=kind["material"], surface=kind["surface"], page="1581" if free else "1580")


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["JPQSTA6-4.00", "FPQSTA6-P4.00-L10-B5.5"]:
        print(parse(c))
