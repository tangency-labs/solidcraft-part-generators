"""MISUMI large bore Oldham couplings MFJ, MFJWK, MFJC and MFJGWK: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.1110 and 1111.
Code: <type><D>-<d1>-<d2>, with LDC or RDC before a bore taken in steps, and -KLH<b> or -KRH<b> for a wider keyway.
Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI large bore Oldham couplings"
PAGE = "(2019 US catalog p.{})"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
SPACERS = _load("spacers.csv")
KEYWAYS = _load("keyways.csv")
KLH = _load("klh.csv")
SCALED = _load("scaled.csv")
NOT_MODELED = _load("not_modeled.csv")

_ALL = "|".join(sorted([*TYPES, *NOT_MODELED], key=len, reverse=True))
# SolidCraft takes one separator between the type and D, and ignores case.
CODE = re.compile(rf"^({_ALL})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9]{1,3})-([A-Z0-9.]{1,8})-([A-Z0-9.]{1,8})(?:-((?=[A-Z0-9.\-]{1,16}$)[A-Z0-9.]+(?:-[A-Z0-9.]+)*))?$")
BORE = re.compile(r"^(LDC|RDC)?([1-9][0-9]?)(?:\.([0-9]))?$")
ALT = re.compile(r"^(KLH|KRH|LK|RK)([0-9]{1,2})$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Coupling:
    code: str
    part_type: str
    family: str          # set, clamp or rigid
    keyed: bool
    D: int
    d1: float
    d2: float
    d3: float
    L: float
    l: float
    F: float
    M: int
    A: float             # clamp types only
    gap: float           # hub face to spacer face
    T: float             # spacer thickness
    D1: float            # spacer diameter
    W: float             # spacer slot width
    G: float             # spacer slot depth
    tw: float            # hub tongue width
    th: float            # hub tongue length
    slit: float = 0.0
    clear_d: float = 0.0
    cbore_d: float = 0.0
    seat: float = 0.0
    b1: float = 0.0
    t1: float = 0.0
    b2: float = 0.0
    t2: float = 0.0
    hub_material: str = ""
    spacer_material: str = ""
    page: str = "1110"
    source: str = "S1"


def number(value):
    return f"{value:g}"


def keyway(bore):
    """(b, t) of the printed keyway table for a bore of 14 to 38 mm."""
    for row in KEYWAYS.values():
        if bore <= float(row["d_max"]):
            return float(row["b"]), float(row["t"])
    raise ValueError(f"no keyway row for a {bore} mm bore")


def size_row(typ, size):
    return SIZES.get(TYPES[typ]["family"] + size)


def bore(name, typ, size, token, prefix):
    """(value, written) of a bore field, or the refusal."""
    row = size_row(typ, size)
    page = PAGE.format(row["page"])
    lo, hi, step = int(row["ldc_min"]), int(row["ldc_max"]), row["step"]
    m = BORE.match(token)
    if not m or m[1] not in (None, prefix):
        raise ValueError(f"{name}: {token} is not a bore; write a listed bore, or {prefix} and a size in {step} mm steps {page}")
    tenth = m[3] if m[3] != "0" else None
    text = m[2] + (f".{tenth}" if tenth else "")
    value = float(text)
    on_step = step == "0.1" or not tenth
    in_range = lo <= value <= hi
    if m[1]:
        if not (on_step and in_range):
            raise ValueError(f"{name}: {token}: {prefix} takes {lo} to {hi} mm in {step} mm steps for {typ}{size} {page}")
        return value, prefix + text
    listed = row["bores"].split("|")
    if text in listed:
        return value, text
    message = f"{name}: {prefix[0]} bore {text} mm is not a listed bore of {typ}{size} {page}; listed: {', '.join(listed)}"
    if on_step and in_range:
        message += f"; a bore in {step} mm steps from {lo} to {hi} is ordered as {prefix}{text}"
    raise ValueError(message)


def alterations(name, typ, size, alts, values, prefixed):
    """{"KLH": b, "KRH": b} of the alteration field, or the refusal."""
    page = PAGE.format(size_row(typ, size)["page"])
    out = {}
    for token in alts.split("-") if alts else []:
        m = ALT.match(token)
        if not m:
            raise ValueError(f"{name}: {token} is not a printed alteration; printed here: KLH and KRH {page}")
        kind, width = m[1], m[2]
        if kind in ("LK", "RK"):
            raise ValueError(f"{name}: {token}, a keyway added or moved, is not modeled {page}")
        if TYPES[typ]["keyed"] != "yes":
            raise ValueError(f"{name}: {token} changes the width of an existing keyway, for keyed bores only {page}")
        if prefixed:
            raise ValueError(f"{name}: {token} cannot be combined with LDC or RDC {page}")
        if kind in out or (kind == "KLH" and "KRH" in out):
            raise ValueError(f"{name}: write each of KLH and KRH once, KLH first {page}")
        side = "d1" if kind == "KLH" else "d2"
        value = values[side]
        if number(value) not in KLH:
            raise ValueError(f"{name}: {token} is printed for a 22 or 30 mm bore only; {side} is {number(value)} mm {page}")
        printed = KLH[number(value)]["b"]
        if width != printed:
            raise ValueError(f"{name}: the printed keyway width for a {number(value)} mm bore is {printed}; did you mean {kind}{printed}?")
        out[kind] = float(printed)
    return out


def coupling(typ, size, first, second, alts):
    kind = TYPES[typ]
    name = f"{typ}{size}-{first}-{second}" + (f"-{alts}" if alts else "")
    sizes = [r["D"] for r in SIZES.values() if r["family"] == kind["family"]]
    if size not in sizes:
        page = SIZES[kind["family"] + sizes[0]]["page"]
        raise ValueError(f"{name}: D {size} is not offered for {typ} {PAGE.format(page)}; offered: {', '.join(sizes)}")
    row = size_row(typ, size)
    d1, text1 = bore(name, typ, size, first, "LDC")
    d2, text2 = bore(name, typ, size, second, "RDC")
    prefixed = text1.startswith("L") or text2.startswith("R")
    if d1 > d2:
        message = f"{name}: d1 must not exceed d2 {PAGE.format(row['page'])}"
        if not alts and not prefixed:
            message += f"; did you mean {typ}{size}-{text2}-{text1}?"
        raise ValueError(message)
    wider = alterations(name, typ, size, alts, {"d1": d1, "d2": d2}, prefixed)
    family = kind["family"]
    D, L, l = int(row["D"]), float(row["L"]), float(row["l"])
    scaled = SCALED[family + size]
    tw, th = float(scaled["tongue_w"]), float(scaled["tongue_l"])
    if family == "rigid":
        gap, T, D1, W, G = 0.0, round(L - 2 * l, 3), float(D), tw, th
    else:
        spacer = SPACERS[size]
        T, D1, W, G = (float(spacer[k]) for k in ("T", "D1", "W", "G"))
        gap = round((L - 2 * l - T) / 2, 3)
    part = Coupling(code=f"{typ}{size}-{text1}-{text2}" + (f"-{alts}" if alts else ""), part_type=typ, family=family,
                    keyed=kind["keyed"] == "yes", D=D, d1=d1, d2=d2, d3=float(row["d3"]), L=L, l=l, F=float(row["F"]),
                    M=int(row["M"]), A=float(row["A"] or 0), gap=gap, T=T, D1=D1, W=W, G=G, tw=tw, th=th,
                    hub_material=kind["hub"], spacer_material=kind["spacer"], page=row["page"], source=row["source"])
    if family == "clamp":
        part.slit, part.clear_d = float(scaled["slit_w"]), float(scaled["clear_d"])
        part.cbore_d, part.seat = float(scaled["cbore_d"]), float(scaled["cbore_seat"])
    if part.keyed:
        part.b1, part.t1 = keyway(d1)
        part.b2, part.t2 = keyway(d2)
        if "KLH" in wider:
            part.b1, part.t1 = wider["KLH"], float(KLH[number(d1)]["t"])
        if "KRH" in wider:
            part.b2, part.t2 = wider["KRH"], float(KLH[number(d2)]["t"])
    return part


def read_code(code: str) -> Coupling:
    m = CODE.match(code.strip())
    if not m:
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    if typ in NOT_MODELED:
        raise ValueError(f"{typ}: not modeled; this generator reads MFJ, MFJWK, MFJC and MFJGWK "
                         f"{PAGE.format(NOT_MODELED[typ]['page'])}")
    parts = REST.match(rest)
    if not parts:
        raise NotPrinted(f"`{typ}{rest}` is not a {NAME} ordering code")
    return coupling(typ, *parts.groups(""))


def parse(code: str, **opts) -> Coupling:
    if opts:
        raise ValueError("MISUMI Oldham couplings have no order options")
    m = CODE.match(code.strip())
    return hyphen.parse(m[1] + m[2] if m else code, read_code, NotPrinted)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["MFJ44-15-20", "MFJC70-22-35", "MFJGWK45-15-20"]:
        print(parse(c))
