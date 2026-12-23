"""MISUMI circular posts, thread length and diameter configurable (NETH, NETL, NETP and their material and wrench-flat forms):
ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2220 (one end threaded and one
end tapped, both ends threaded) and p.2221 (both ends threaded with both thread lengths configurable). Code:
<type><D>-<L>-F<F>[-G<G>][-SC<SC>]-M<M>-N<N>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI circular post"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")             # p.2220: H and L types
PSIZES = _load("psizes.csv")           # p.2221: P types
TAP = _load("tap.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}
NOT_OFFERED = ("NETP", "ETKP")         # p.2221: these two exist only with wrench flats

TYPE = re.compile(rf"^({'|'.join(sorted([*TYPES, *NOT_OFFERED], key=len, reverse=True))})[ \-_/.]?(.*)$", re.I)
NUMBER = r"(?:0|[1-9][0-9]{0,3})(?:\.[0-9]{1,3})?"
SIZE_CODE = re.compile(rf"^({NUMBER})-({NUMBER})-F({NUMBER})(?:-G({NUMBER}))?(?:-SC({NUMBER}))?"
                       r"-M([0-9]{1,2}(?:\.[0-9])?)-N([0-9]{1,2}(?:\.[0-9])?)((?:-[A-Z][A-Z0-9.]*)*)$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Post:
    code: str
    part_type: str
    kind: str                          # H: stud and tapped hole; L, P: a stud on both ends
    design: str
    d: float
    length: float                      # body only
    f: float                           # left stud, tip to body face
    tip: float                         # right stud (L: N x 1.5, P: G); 0 on H
    flats: bool
    sc: float
    flat_length: float
    w: float
    a: float                           # plain part of the left stud next to the body
    m: str
    n: str
    drill: float                       # tapped end only
    drill_depth: float
    point_height: float
    material: str
    surface: str
    page: str
    source: str = "S1"


def shown(value):
    return f"{value:g}"


def order(kind, flats):
    return "D-L-F" + ("-G" if kind == "P" else "") + ("-SC" if flats else "") + "-M-N"


def on_step(value, step):
    q = value / step
    return abs(q - round(q)) < 1e-6


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does. The designs' generator.rhai gives the same words. `rest` is
    what follows the type; None means it is not written as the page writes a code."""
    if typ in NOT_OFFERED:
        return (f"{typ}: both thread lengths are configurable without wrench flats only as PETP and SETP (2019 US catalog p.2221); "
                f"with wrench flats this material is {typ}S")
    got = SIZE_CODE.match(rest)
    if not got:
        return None
    size, length, f, g, sc, m, n, extra = got.groups()
    kind, flats = TYPES[typ]["kind"], TYPES[typ]["flats"] == "yes"
    page = f"(2019 US catalog p.{TYPES[typ]['page']})"
    name = f"{typ}{rest}"
    if extra:
        return f"{name}: the alteration {extra[1:]} is not modeled {page}"
    table = PSIZES if kind == "P" else SIZES
    if size not in table:
        return f"{name}: D {size} mm is not listed {page}; listed: {', '.join(table)}"
    row = table[size]
    if float(size) >= 35 and TYPES[typ]["large"] == "no":
        return f"{name}: D 35 and larger is offered only for the five-letter types starting with N, E or P {page}"
    if flats and sc is None:
        return f"{name}: SC is missing; {typ} is ordered {order(kind, flats)} {page}"
    if not flats and sc is not None:
        return f"{name}: {typ} has no wrench flats and takes no SC; the type with flats is {typ}S {page}"
    if kind == "P" and g is None:
        return f"{name}: G is missing; {typ} is ordered {order(kind, flats)} {page}"
    if kind != "P" and g is not None:
        return f"{name}: {typ} takes no G; it is ordered {order(kind, flats)} {page}"
    step = float(row["l_step"])
    lo, hi = float(row["l_min"]), float(row["l_max"])
    value = float(length)
    if not (lo <= value <= hi and on_step(value, step)):
        return f"{name}: L must be {shown(lo)} to {shown(hi)} mm in {shown(step)} mm steps for D {size} {page}"
    for letter, text, low, high in (("F", f, "f_min", "f_max"), ("G", g, "g_min", "g_max")):
        if text is None:
            continue
        lo, hi = float(row[low]), float(row[high])
        if not (lo <= float(text) <= hi and on_step(float(text), 0.5)):
            return f"{name}: {letter} must be {shown(lo)} to {shown(hi)} mm in 0.5 mm steps for D {size} {page}"
    if sc is not None:
        hi = float(row["sc_max"])
        if not (float(sc) <= hi and on_step(float(sc), 0.5)):
            return f"{name}: SC must be 0 to {shown(hi)} mm in 0.5 mm steps for D {size} {page}"
        if float(sc) + float(row["l1"]) > value + 1e-6:
            return f"{name}: SC must not be more than L - {row['l1']} {page}"
    for letter, text, column in (("M", m, "m"), ("N", n, "m" if kind == "P" else "n")):
        listed = row[column].split("|")
        if text not in listed:
            return f"{name}: {letter}{text} is not listed for D {size} {page}; listed: {', '.join(listed)}"
    if kind != "P":
        nominal = float(n)
        if value < nominal * 3 + 2 - 1e-6:
            return f"{name}: L must be at least N x 3 + 2 = {shown(nominal * 3 + 2)} {page}"
        if sc is not None and value - float(sc) <= nominal * 3 + 1e-6 and float(row["w"]) - nominal < 2 - 1e-6:
            return f"{name}: when L - SC is N x 3 or less, W - N must be 2 or more; W is {row['w']} {page}"
    return ""


def parse(code: str, **opts) -> Post:
    if opts:
        raise ValueError(f"{NAME}s have no order options")
    if not (match := TYPE.match(code.strip())):
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, rest = match[1].upper(), match[2].upper()

    def read_code(whole):
        """`whole` is the type and the rest; the type is known, so NETP-S12 never turns into NETPS12."""
        message = problem(typ, whole[len(typ):]) if whole.startswith(typ) else None
        if message is None:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        if message:
            raise ValueError(message)
        return _post(typ, whole[len(typ):])

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _post(typ, rest):
    size, length, f, g, sc, m, n, _ = SIZE_CODE.match(rest).groups()
    info = TYPES[typ]
    kind, flats = info["kind"], info["flats"] == "yes"
    row = (PSIZES if kind == "P" else SIZES)[size]
    tip = 0.0
    if kind == "L":
        tip = float(n) * DRAWING["stud_factor"]
    elif kind == "P":
        tip = float(g)
    code = f"{typ}{size}-{shown(float(length))}-F{shown(float(f))}"
    if kind == "P":
        code += f"-G{shown(float(g))}"
    if flats:
        code += f"-SC{shown(float(sc))}"
    code += f"-M{m}-N{n}"
    tap = TAP[n] if kind == "H" else None
    return Post(code=code, part_type=typ, kind=kind, design="tapped-post" if kind == "H" else "stud-post", d=float(size),
                length=float(length), f=float(f), tip=tip, flats=flats, sc=float(sc or 0), flat_length=float(row["l1"]),
                w=float(row["w"]), a=float(row["a"]), m=m, n=n, drill=float(tap["drill"]) if tap else 0.0,
                drill_depth=float(tap["drill_depth"]) if tap else 0.0, point_height=float(tap["point_height"]) if tap else 0.0,
                material=info["material"], surface=info["surface"], page=info["page"], source=info["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["NETH12-100-F30-M8-N6", "NETPS12-300-F40-G20-SC150-M8-N8"]:
        print(parse(c))
