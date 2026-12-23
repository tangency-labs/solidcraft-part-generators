"""MISUMI hollow linear shafts (SPJ, SPJT, SPTR and their S, P and R types): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.276 (types, drawings, the D
tolerance, the size table) and p.277 (part number example, alterations). The tap drill is the nominal thread size less the coarse
pitch (S2409, S2431); the page prints none.
Code: <type><D>-<L>[-M<thread>][-SC<n>][-DKC][-LKC]. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI hollow linear shafts"
PAGE = "(2019 US catalog p.276)"
ALT_PAGE = "(2019 US catalog p.277)"
NOT_MODELED = ("WVC", "WSC", "VC", "RH", "LH")     # printed on p.277 and not drawn


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES, SIZES, THREADS = _load("types.csv"), _load("sizes.csv"), _load("threads.csv")
RULES = {k: float(r["value"]) for k, r in _load("rules.csv").items()}

CODE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[0-9]))?([0-9]+)-([0-9.]+)"
                  r"(?:-M([0-9A-Z.]+))?(?:-SC([0-9.]+))?(?:-([A-Z0-9.\-]+))?$", re.I)
WHOLE = re.compile(r"^(0|[1-9][0-9]*)$")
TENTHS = re.compile(r"^(0|[1-9][0-9]*)(\.[0-9])?$")


@dataclass
class Shaft:
    code: str
    part_type: str
    shape: str             # plain, tapped or flats
    D: int
    length: float
    d: float
    thread: int            # nominal size of the tap at x = 0, 0 for none
    drill: float           # its tap drill, 0 for none
    tap_length: float      # M x 2
    sc: float | None       # M end face to the flats
    W: float
    l1: float
    chamfer: float         # "C or less"
    g6: tuple
    dkc: bool
    lkc: bool
    material: str
    surface: str
    source: str
    page: str


def _spelled(items):
    return ", ".join(items)


def family(typ, suffix):
    """The type of another shape in the same material and surface: SSPJ, SSPJT, SSPTR."""
    return typ[:typ.index("SP")] + suffix


def _size_problem(name, typ, kind, size):
    if size not in SIZES:
        return f"{name}: D {size} is not listed {PAGE}; listed: {_spelled(SIZES)}"
    if kind["stainless"] == "1" and not SIZES[size]["d_ss"]:
        starred = _spelled(k for k, r in SIZES.items() if r["d_ss"])
        return f"{name}: {typ} is offered only in the sizes marked * {PAGE}: D {starred}"
    if kind["black_chrome"] == "1" and int(size) > RULES["black_chrome_d_max"]:
        return f"{name}: {typ} is offered only for D 30 or less {PAGE}"
    return ""


def _length_problem(name, typ, kind, size, length, alts):
    fine = "LKC" in alts.split("-")
    if not (TENTHS if fine else WHOLE).match(length):
        step = "0.1" if fine else "1"
        return f"{name}: L {length} is not a length in {step} mm steps {PAGE}; 0.1 mm steps need -LKC"
    row, value = SIZES[size], float(length)
    low, high = row["l_min"], row["l_max_ss"] if kind["stainless"] == "1" else row["l_max"]
    if not float(low) <= value <= float(high):
        return f"{name}: L {length} mm is outside the printed range {low} to {high} mm for D {size} in {typ} {PAGE}"
    if kind["black_chrome"] == "1" and value > RULES["black_chrome_l_max"]:
        return f"{name}: {typ} is offered only for L 500 or less {PAGE}"
    return ""


def threads_of(kind, size):
    return SIZES[size]["m_ss" if kind["stainless"] == "1" else "m"].split("|")


def _thread_problem(name, typ, kind, size, length, thread):
    if kind["shape"] == "plain":
        if thread:
            return f"{name}: {typ} has no tapped end; the one end tapped type is {family(typ, 'SPJT')} {PAGE}"
        return ""
    listed = threads_of(kind, size)
    printed = _spelled("M" + t for t in listed)
    if not thread:
        return f"{name}: {typ} needs a thread; printed for D {size}: {printed} {PAGE}"
    if thread not in listed:
        return f"{name}: M{thread} is not printed for D {size} in {typ}; printed: {printed} {PAGE}"
    if thread.startswith("T"):
        return f"{name}: M{thread} is a tapered pipe tap, and the page prints no depth for it, so it is not made {PAGE}"
    deep = int(RULES["tap_factor"]) * int(thread)
    if deep > float(length):
        return f"{name}: the tap is M x 2 = {deep} mm deep, longer than L {length} mm {PAGE}"
    return ""


def _flats_problem(name, typ, kind, size, length, thread, sc):
    if kind["shape"] != "flats":
        if sc:
            return f"{name}: wrench flats (SC) belong to {family(typ, 'SPTR')}, not to {typ} {PAGE}"
        return ""
    if not sc:
        return f"{name}: {typ} needs the position of the flats, -SC<n> {PAGE}"
    if not WHOLE.match(sc):
        return f"{name}: SC is a whole number of millimeters {PAGE}"
    l1 = SIZES[size]["l1"]
    if int(sc) + int(l1) > float(length):
        return f"{name}: SC + l1 = {sc} + {l1} mm is longer than L {length} mm {PAGE}"
    least = int(RULES["tap_factor"]) * int(thread)
    if int(size) <= RULES["sc_thread_d_max"] and int(sc) < least:
        return f"{name}: for D 25 or less SC is at least M x 2 = {least} mm {PAGE}"
    return ""


def _alteration_problem(name, kind, alts):
    seen = []
    for token in alts.split("-") if alts else []:
        for letters in NOT_MODELED:
            if token.startswith(letters):
                return f"{name}: the alteration {letters} is printed but not modeled {ALT_PAGE}"
        if token not in ("DKC", "LKC"):
            return f"{name}: {token} is not an alteration that is read here; read: DKC, LKC, after M and SC {ALT_PAGE}"
        if token in seen:
            return f"{name}: {token} is written twice"
        seen.append(token)
    if "DKC" in seen and (kind["stainless"] == "1" or kind["black_chrome"] == "1"):
        return f"{name}: DKC is not applicable to stainless steel and low temperature black chrome plated shafts {ALT_PAGE}"
    return ""


def written(typ, size, length, thread, sc, alts):
    """The code as typed, in upper case."""
    text = f"{typ}{size}-{length}"
    text += f"-M{thread}" if thread else ""
    text += f"-SC{sc}" if sc else ""
    return text + (f"-{alts}" if alts else "")


def problem(typ, size, length, thread, sc, alts):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name, kind = written(typ, size, length, thread, sc, alts), TYPES[typ]
    return (_size_problem(name, typ, kind, size)
            or _alteration_problem(name, kind, alts)
            or _length_problem(name, typ, kind, size, length, alts)
            or _thread_problem(name, typ, kind, size, length, thread)
            or _flats_problem(name, typ, kind, size, length, thread, sc))


def parse(code: str, **opts) -> Shaft:
    if opts:
        raise ValueError("MISUMI hollow linear shafts have no order options")
    if not (m := CODE.match(code.strip())):
        raise ValueError(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, size, length, thread, sc, alts = (g.upper() if g else "" for g in m.groups())
    if message := problem(typ, size, length, thread, sc, alts):
        raise ValueError(message)
    kind, row = TYPES[typ], SIZES[size]
    tokens = alts.split("-")
    value = float(length)
    number = int(thread) if thread else 0
    ordered = "-".join(a for a in ("DKC", "LKC") if a in tokens)
    return Shaft(code=written(typ, size, f"{value:g}", thread, sc, ordered), part_type=typ, shape=kind["shape"], D=int(size),
                 length=value, d=float(row["d_ss" if kind["stainless"] == "1" else "d"]), thread=number,
                 drill=float(THREADS[thread]["drill"]) if number else 0.0, tap_length=RULES["tap_factor"] * number,
                 sc=float(sc) if sc else None, W=float(row["w"]), l1=float(row["l1"]), chamfer=float(row["c_max"]),
                 g6=(float(row["g6_lower"]), float(row["g6_upper"])), dkc="DKC" in tokens, lkc="LKC" in tokens,
                 material=kind["material"], surface=kind["surface"], source=row["source"], page=row["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SPJ20-350", "SPTR30-730-M20-SC8"]:
        print(parse(c))
