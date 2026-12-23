"""MISUMI wide linear bushing blocks (LHBBW, LHBBS, LHBBL and their variants): ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.400 (types, drawings, size table,
part number example) and p.401 (the clamp-lever blocks, refused); S2, p.375, the outside diameter D and length L of the inserted bushings.
Code: <type><dr>[L|G|H], for example LHBBW12 or LHBBL20H. Public catalog pages only; no MISUMI CAD.

Letters, as p.400 draws them: the top face of the end view is the mounting face, h runs from it to the bore axis and H to the bottom of the
block; W/2 runs from the datum side face, opposite the grease fitting, to the bore axis. M is tapped from the top face to the depth ell, and
the hole goes on as d to the face H1 below the top. L1 is the outer hole spacing along the bore; long blocks have a third pair in the middle,
and their grease fitting sits P from it.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI wide linear bushing blocks"
PAGE = "(2019 US catalog p.400)"
TAP = {"M4": 3.3, "M5": 4.2, "M6": 5.0, "M8": 6.8, "M10": 8.5}     # tap drill, ISO coarse: nominal less pitch; not printed
GREASES = ("L", "G", "H")


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
BUSHINGS = _load("bushings.csv")
NOT_MODELED = _load("not_modeled.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}


def sizes_of(style):
    """The dr the catalog prints for a block style, as modeled: a row needs its length and its thread depth."""
    return [k for k, r in SIZES.items() if r[f"L_{style}"] and r["ell"]]


def offered_as(typ):
    """The dr of a type: those of its block style at which p.375 lists the type's bushing."""
    kind = TYPES[typ]
    return [k for k in sizes_of(kind["style"]) if kind["bushing"] in BUSHINGS[k]["listed_as"].split("|")]


def _either(names):
    return "|".join(sorted(names, key=len, reverse=True))


# SolidCraft takes one separator between the type and dr, and ignores case.
CODE = re.compile(rf"({_either(TYPES)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-_/ ]{{0,39}})", re.I | re.A)
CLAMP = re.compile(rf"({_either(NOT_MODELED)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{{0,39}})", re.I | re.A)
REST = re.compile(r"([1-9][0-9]*)([LGH]?)")


@dataclass
class Block:
    code: str
    part_type: str
    style: str             # double, medium or long
    dr: int
    grease: str            # "", L, G or H
    length: float          # L
    pitch: float           # L1
    h: float
    height: float          # H
    wing_h: float          # H1
    step_h: float          # H2
    width: float           # W
    pitch_w: float         # W1
    thread: str            # M
    tap_d: float
    drill_d: float         # d
    tap_l: float           # ell
    recess_w: float        # A
    recess_d: float        # B
    fitting_n: float       # N
    offset_p: float        # P, long blocks only; else 0
    chamfer: float         # C
    boss_w: float          # measured
    fitting_d: float       # appearance
    holes: int
    bushing: str
    bush_d: float
    bush_l: float
    temperature: str
    page: str
    source: str


def near(typ, rest):
    """The code a slightly different spelling stands for (LHBBW012, LHBBW-012, LHBBW12-L, LHBBWM12), or "". generator.rhai has the same."""
    rest = rest.removeprefix("M").lstrip("0")
    m = re.fullmatch(r"([0-9]+)(?:[\-.]?([LGH]))?", rest)
    if not m or m[1] not in offered_as(typ):
        return ""
    return typ + m[1] + (m[2] or "")


def parse(code: str, **opts) -> Block:
    if opts:
        raise ValueError("MISUMI linear bushing blocks have no order options")
    text = code.strip()
    wrong = f"`{text.upper()}` is not a {NAME} ordering code"
    if m := CLAMP.fullmatch(text):
        raise ValueError(f"{m[1].upper()}{m[2].upper()}: the clamp-lever blocks are not modeled, the page prints no size for their shaft "
                         "clamp collar (2019 US catalog p.401)")
    m = CODE.fullmatch(text)
    if not m:
        raise ValueError(wrong)
    typ, rest = m[1].upper(), m[2].upper()
    # One separator may stand before the grease letter. SolidCraft's template takes up to three letters or digits as dr.
    rest = re.sub(r"^([A-Z0-9]{1,3})[ \-_/.]([LGH])$", r"\1\2", rest)
    kind = TYPES[typ]
    style, offered = kind["style"], offered_as(typ)
    parts = REST.fullmatch(rest)
    if not parts or parts[1] not in offered:
        if meant := near(typ, rest):
            raise ValueError(f"{typ}{rest}: did you mean {meant}?")
        if parts and parts[1] in sizes_of(style):
            raise ValueError(f"{typ}{rest}: dr {parts[1]} is not offered as {typ}, p.375 lists no {kind['bushing']} bushing above dr "
                             f"{offered[-1]} (2019 US catalog p.375); LHBBW{rest} is offered")
        if parts and parts[1] in SIZES:
            if SIZES[parts[1]][f"L_{style}"]:
                raise ValueError(f"{typ}{rest}: dr {parts[1]} is not modeled, the page prints no thread depth for it {PAGE}")
            raise ValueError(f"{typ}{rest}: dr {parts[1]} is not offered as {typ} {PAGE}; listed: {', '.join(offered)}")
        if parts:
            raise ValueError(f"{typ}{rest}: dr {parts[1]} is not listed {PAGE}; listed: {', '.join(offered)}")
        raise ValueError(f"`{typ}{rest}` is not a {NAME} ordering code")
    dr, grease = parts[1], parts[2]
    row, bush = SIZES[dr], BUSHINGS[dr]
    value = lambda key: float(row[key])
    return Block(code=typ + rest, part_type=typ, style=style, dr=int(dr), grease=grease, length=value(f"L_{style}"), pitch=value(f"L1_{style}"),
                 h=value("h"), height=value("H"), wing_h=value("H1"), step_h=value("H2"), width=value("W"), pitch_w=value("W1"),
                 thread=row["M"], tap_d=TAP[row["M"]], drill_d=value("d"), tap_l=value("ell"), recess_w=value("A"), recess_d=value("B"),
                 fitting_n=value("N"), offset_p=value("P") if style == "long" else 0.0, chamfer=value("C"),
                 boss_w=DRAWING["boss_width_ratio"] * value("W"), fitting_d=DRAWING["fitting_d"], holes=int(kind["holes"]),
                 bushing=f"{kind['bushing']}{dr}", bush_d=float(bush["D"]), bush_l=float(bush["L"]), temperature=kind["temperature"],
                 page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["LHBBW12", "LHBBL20H"]:
        print(parse(c))
