"""MISUMI perpendicular post clamps (KSBC/MSBC/ASBC/SSBC, KSLC/MSLC/ASLC/SSLC and KLTTS/MLTTS/ALTTS/SLTTS): parser and catalog dimensions.

Source: S1, MISUMI FA catalog 2019 US, pp.2260-2261 (one spread). Every number is in data/*.csv. Code: <type><D>, plus -ALW on ASBC and ASLC.

Letters as the page draws them, equal and unequal types (front view A across, B up; bottom view A across, C through): the bore D and its
slit are at the left end, E from the left face to the bore axis, F (F1) from that axis to the axis of the second bore, G (G1) from there to
the right face. The second bore D (D1) runs along B. The 2 mm slit through D runs the whole B and C, so the cap (left of it) is separate.
Screws 2-d / 2-M, pitch S, clear the cap and are tapped Mx2 deep from the slit face. The 2 mm side slit runs from the second bore to the
right face; 2-d1 (front half) and 2-M1 (back half), pitch S1, cross it H (K) to the right of the second bore axis.
T-shaped types: the bore along B sits E from the left end; the bore along A enters from the right end, K deep to the side of the first. The
slit W splits the block into two halves T thick. N clears the front half and M is tapped in the back half: a pair H left of the first bore
(pitch S1), a pair F right of it and, from D 15, a second pair S3 nearer (pitch S2).
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI perpendicular post clamp"
TAP = {"M4": 3.3, "M5": 4.2, "M6": 5.0, "M8": 6.8}                # tap drill, ISO coarse: nominal less pitch; not printed
GAP2 = 2.0                                                        # the slit drawn "2" on both drawings of p.2260
CLEAR_ANODIZE = ("ASBC", "ASLC")


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
PERPENDICULAR = _load("perpendicular.csv")
TSHAPED = _load("t-shaped.csv")


def offered_as(typ):
    return TYPES[typ]["sizes"].split("|")


def _page(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


CODE = re.compile(rf"({'|'.join(TYPES)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-_/ ]{{0,39}})", re.I | re.A)
REST = re.compile(r"([0-9]{1,3})(?:[ \-_/.]?(ALW))?")


@dataclass
class Clamp:
    code: str
    part_type: str
    family: str          # equal, unequal or t
    size: str            # D as the data key
    alteration: str      # "" or ALW
    material: str
    surface: str
    screws: str
    page: str
    source: str
    d: float             # D
    a: float             # A (A1 for unequal)
    b: float             # B
    c: float             # C (C1 for unequal)
    e: float             # E
    f: float             # F (F1 for unequal)
    g: float             # G (G1 for unequal)
    gap: float           # the slit: 2, or W
    h: float             # H (K for unequal)
    d2: float = 0.0      # D1, the second bore of the perpendicular types (D for equal)
    s: float = 0.0       # S
    s1: float = 0.0      # S1
    s2: float = 0.0      # S2 (T-shaped)
    s3: float = 0.0      # S3 (T-shaped), 0 when the page prints a dash
    k: float = 0.0       # K (T-shaped)
    t: float = 0.0       # T (T-shaped)
    hole: float = 0.0    # d, or N
    hole1: float = 0.0   # d1
    thread: str = ""     # M
    thread1: str = ""    # M1


def near(typ, rest):
    """The code a slightly different spelling stands for (KSBC015, KSBC10.0, ASBC15ALW), or "". generator.rhai has the same."""
    text, alt = rest, ""
    if text.endswith("ALW"):
        text, alt = text[:-3].rstrip(" -_/."), "ALW"
        if typ not in CLEAR_ANODIZE:
            return ""
    text = text.removesuffix(".0").lstrip("0 -_/.")
    if not re.fullmatch(r"[0-9]+", text) or text not in offered_as(typ):
        return ""
    meant = typ + text + ("-ALW" if alt else "")
    return "" if meant == typ + rest else meant


def _pair(typ, rest):
    """A code that names both bores (KSLC15-10): the page's codes name D only."""
    m = re.fullmatch(r"([1-9][0-9]*)[ \-_/.xX]([1-9][0-9]*)", rest)
    if not m or TYPES[typ]["family"] != "unequal" or m[1] not in offered_as(typ):
        return
    second = PERPENDICULAR[m[1]]["D1"]
    said = f"{typ}{rest}: the code names D only, D1 of D {m[1]} is {second} {_page(typ)}"
    raise ValueError(said + (f"; did you mean {typ}{m[1]}?" if second == m[2] else ""))


def parse(code: str, **opts) -> Clamp:
    if opts:
        raise ValueError("MISUMI perpendicular post clamps have no order options")
    text = code.strip()
    m = CODE.fullmatch(text)
    if not m:
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    parts = REST.fullmatch(rest)
    if TYPES[typ]["family"] == "t" and re.search(r"[^A-Z0-9.\-]", rest):     # no ALW field on these: only the catch-all reads them
        parts = None
    if not parts or parts[1].startswith("0"):
        # SolidCraft's catch-all field takes letters, digits, "." and "-" only: nothing else reaches the reader's own words.
        if re.search(r"[^A-Z0-9.\-]", rest):
            raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
        if meant := near(typ, rest):
            raise ValueError(f"{typ}{rest}: did you mean {meant}?")
        _pair(typ, rest)
        raise ValueError(f"`{typ}{rest}` is not a {NAME} ordering code")
    size, alt = parts[1], parts[2] or ""
    number = typ + size + ("-ALW" if alt else "")
    kind = TYPES[typ]
    offered = offered_as(typ)
    if size not in offered:
        table = TSHAPED if kind["family"] == "t" else PERPENDICULAR
        why = f"is not offered as {typ}" if size in table else "is not listed"
        raise ValueError(f"{number}: D {size} {why} {_page(typ)}; offered: {', '.join(offered)}")
    if alt and typ not in CLEAR_ANODIZE:
        raise ValueError(f"{number}: ALW (clear anodize) applies to ASBC and ASLC only (2019 US catalog p.2260); order {typ}{size}")
    return (_t if kind["family"] == "t" else _perpendicular)(number, typ, size, alt, kind)


def _common(number, typ, size, alt, kind, screws, row):
    return dict(code=number, part_type=typ, family=kind["family"], size=size, alteration=alt, material=kind["material"],
                surface="clear anodize" if alt else kind["surface"], screws=screws, page=row["page"], source=row["source"], d=float(size))


def _perpendicular(number, typ, size, alt, kind):
    row = PERPENDICULAR[size]
    one = "1" if kind["family"] == "unequal" else ""
    value = lambda name: float(row[name])
    make = "SCB (stainless) " if alt or kind["screws"] == "SCB" else "CB "
    screws = make + row["screws"]
    if one:
        screws = make + row["screws"].split(" / ")[0] + f"; {row['M1']}, 2 pcs. on the D1 side, shorter than listed, length not printed"
    return Clamp(**_common(number, typ, size, alt, kind, screws, row), a=value("A" + one), b=value("B"), c=value("C" + one),
                 e=value("E"), f=value("F" + one), g=value("G" + one), gap=GAP2, h=value("K" if one else "H"),
                 d2=value("D1") if one else float(size), s=value("S"), s1=value("S1"), hole=value("d"), hole1=value("d1"),
                 thread=row["M"], thread1=row["M1"])


def _t(number, typ, size, alt, kind):
    row = TSHAPED[size]
    value = lambda name: float(row[name])
    make = "SCB" if kind["screws"] == "SCB" else "CB"
    screws = f"{make}5-{row['screw_length']}, {row['screw_count']} pcs."
    return Clamp(**_common(number, typ, size, alt, kind, screws, row), a=value("A"), b=value("B"), c=value("C"), e=value("E"),
                 f=value("F"), g=value("G"), gap=value("W"), h=value("H"), k=value("K"), t=value("T"), s1=value("S1"), s2=value("S2"),
                 s3=float(row["S3"] or 0), hole=value("N"), thread=row["M"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["KSBC15", "MSLC30", "KLTTS15"]:
        print(parse(c))
