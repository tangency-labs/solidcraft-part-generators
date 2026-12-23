"""MISUMI chain tensioners on p.1530: the link bar tensioners TNSRL and TNSNL and the slide plates SDPT.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1530 "Tensioners / Slide
Plates for Tension". Codes: TNSRL<D>-Y<Y>-F<F>-L<L> (all in whole mm) and SDPT<D>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI chain tensioner"


def _load(name, text=()):
    return {r["key"]: {k: v if k in text else num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv", ("key",))
LINK = _load("link_sizes.csv", ("key",))
SLIDE = _load("slide_sizes.csv", ("key",))
LINK_SCALED = _load("link_scaled.csv", ("key",))
SLIDE_SCALED = _load("slide_scaled.csv", ("key",))
DRAWING = {k: r["value"] for k, r in _load("drawing.csv", ("key",)).items()}
LINK_TYPES = [k for k, t in TYPES.items() if t["design"] == "link-bar"]
SET_NOS = ("35", "40", "50", "60", "80")          # THBS on p.1531, read and refused

TYPE = re.compile(r"^(TNSRL|TNSNL|SDPT|THBS)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9.\-]*)$", re.I)
LINK_CODE = re.compile(r"^([0-9.]+)-Y([0-9.]+)-F([0-9.]+)-L([0-9.]+)$")
PACKED = re.compile(r"^([0-9]+)Y([0-9]+)F([0-9]+)L([0-9]+)$")
BARE = re.compile(r"^([0-9]+)-([0-9]+)-([0-9]+)-([0-9]+)$")
SLIDE_CODE = re.compile(r"^[0-9.]+$")
WHOLE = re.compile(r"^[1-9][0-9]{0,3}$")
PAGE = "(2019 US catalog p.1530)"


@dataclass
class LinkBar:
    code: str
    part_type: str
    key: str
    D: int
    V: int
    d: float
    H: int
    W: int
    P: int
    M: int
    B: int
    T: int
    E: int
    G: int
    N: float
    Y: int
    F: int
    L: int
    ell: float          # printed overall length of the bar
    end: float          # first hole center to the end of the bar: H/2+3, or H/2+5 for D 20
    collar_t: float
    spigot_l: float
    tail: float         # M x 2 behind the collar face
    slit_w: float
    tap_d: float
    groove_w: float     # scaled
    land_w: float       # scaled
    screw: str
    material: str
    surface: str
    accessories: str
    page: str = "1530"
    source: str = "S1"


@dataclass
class SlidePlate:
    code: str
    part_type: str
    key: str
    D: int
    A: int
    B: int
    H: int
    F: int
    E: int
    G: float
    T: int
    C: int
    J: float
    hole_x: float
    R: float            # scaled
    edge_r: float
    material: str
    surface: str
    page: str = "1530"
    source: str = "S1"


def _ranges(d):
    row = LINK[d]
    return (("Y", DRAWING["y_min"], DRAWING["y_max"], ""), ("F", row["F_min"], row["F_max"], f" for D {d} mm"),
            ("L", DRAWING["l_min"], DRAWING["l_max"], ""))


def link_problem(typ, d, y, f, l):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = f"{typ}{d}-Y{y}-F{f}-L{l}"
    if d not in LINK:
        return f"{name}: D {d} mm is not listed {PAGE}; listed: {', '.join(LINK)}"
    for (letter, low, high, where), text in zip(_ranges(d), (y, f, l)):
        if not WHOLE.match(text):
            return f"{name}: {letter} {text} is not a whole number of mm {PAGE}"
        if not low <= int(text) <= high:
            return f"{name}: {letter} {text} mm is outside the printed range {low} to {high} mm{where} {PAGE}"
    return ""


def slide_problem(d):
    if d not in SLIDE:
        return f"SDPT{d}: D {d} mm is not listed {PAGE}; listed: {', '.join(SLIDE)}"
    return ""


def _link(typ, d, y, f, l):
    if message := link_problem(typ, d, y, f, l):
        raise ValueError(message)
    row, scaled, kind = LINK[d], LINK_SCALED[d], TYPES[typ]
    D = row["D"]
    y, f, l = int(y), int(f), int(l)
    end = row["H"] / 2 + row["end_add"]
    return LinkBar(code=f"{typ}{d}-Y{y}-F{f}-L{l}", part_type=typ, key=row["key"], D=D, V=row["V"], d=row["d"], H=row["H"],
                   W=row["W"], P=row["P"], M=row["M"], B=row["B"], T=row["T"], E=row["E"], G=row["G"], N=row["N"], Y=y, F=f, L=l,
                   ell=l + row["ell_add"], end=end, collar_t=DRAWING["collar_t"], spigot_l=DRAWING["spigot_l"],
                   tail=DRAWING["tail_factor"] * row["M"], slit_w=DRAWING["slit_w"], tap_d=int(row["screw"].split()[0][1:]),
                   groove_w=scaled["groove_w"], land_w=scaled["land_w"], screw=row["screw"], material=kind["material"],
                   surface=kind["surface"], accessories=kind["accessories"])


def _slide(d):
    if message := slide_problem(d):
        raise ValueError(message)
    row, kind = SLIDE[d], TYPES["SDPT"]
    return SlidePlate(code=f"SDPT{d}", part_type="SDPT", key=row["key"], R=SLIDE_SCALED[d]["R"], edge_r=DRAWING["slide_edge_r"],
                      material=kind["material"], surface=kind["surface"],
                      **{k: row[k] for k in ("D", "A", "B", "H", "F", "E", "G", "T", "C", "J", "hole_x")})


def parse(code: str, **opts):
    if opts:
        raise ValueError(f"{NAME}s have no order options")
    text = code.strip().upper()
    if not (m := TYPE.match(text)):
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    if typ == "THBS":
        raise ValueError(f"THBS{rest}: the chain tensioner idler set THBS (2019 US catalog p.1531) is not modeled: "
                         "the page does not size the diameters or thread of its eccentric pin")
    if typ == "SDPT":
        if SLIDE_CODE.match(rest):
            return _slide(rest)
        raise ValueError(f"`{typ}{rest}` is not a {NAME} slide plate ordering code; write it like SDPT8")
    if parts := LINK_CODE.match(rest):
        return _link(typ, *parts.groups())
    parts = PACKED.match(rest.replace("-", "")) or BARE.match(rest)
    if parts and not link_problem(typ, *parts.groups()):
        d, y, f, l = parts.groups()
        raise ValueError(f"{typ}{rest}: did you mean {typ}{d}-Y{y}-F{f}-L{l}?")
    raise ValueError(f"`{typ}{rest}` is not a {NAME} link bar ordering code; write it like TNSRL15-Y12-F10-L50")
