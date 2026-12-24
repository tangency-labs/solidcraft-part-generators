"""MISUMI work guides (straight WGH, L-shaped WGL, height adjusting WGDL, pedestal WGD): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.1724 and 1725.
Code: <type>-<A>-<H>-<T>, for example WGHJ-40-10-20. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI work guide"
DESIGNS = {"straight": "wgh-straight", "l-shaped": "wgh-l-shaped", "height-adjusting": "wgh-height-adjusting", "pedestal": "wgh-pedestal"}
BLOCKS = ("straight", "l-shaped")           # rows by T, each with its list of A; the two others have one row per A


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = {design: _load(f"{design}.csv") for design in DESIGNS}
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}
NOT_MADE = {k: r["message"] for k, r in _load("not-made.csv").items()}

_NAMES = "|".join(sorted(TYPES, key=lambda t: (-len(t), t)))
TYPE = re.compile(rf"^({_NAMES})(.*)$")
# SolidCraft skips one separator after the type, so `WGHJ 40-10-20` reads there like `WGHJ40-10-20`.
SEPARATOR = re.compile(rf"^({_NAMES})[ _/.](?=[A-Z0-9])")
UNMADE = re.compile(rf"^({'|'.join(sorted(NOT_MADE, key=lambda t: (-len(t), t)))})[ \-_/.]?[A-Z0-9][A-Z0-9.\-]*$")
_NUMBER = r"([1-9][0-9]{0,2}(?:\.[0-9]{1,2})?)"
SHAPE = re.compile(rf"^-{_NUMBER}-{_NUMBER}-{_NUMBER}$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Guide:
    code: str
    part_type: str
    design: str                 # straight, l-shaped, height-adjusting or pedestal
    key: str                    # the configuration row
    A: float
    H: float
    T: float
    X: float
    d1: float
    d2: float
    l: float                    # counterbore depth
    slope_from: float           # mounting face to the start of the slope: h, b or B-5
    top: float                  # mounting face to the top face: H, or B of the two types whose H is the shelf or foot
    Y: float = 0.0              # not on the height adjusting type
    F: float = 0.0              # height adjusting type only
    W: float = 0.0              # height adjusting and pedestal type
    material: str = ""
    hardness: str = ""
    surface: str = ""
    page: str = "1724"
    source: str = "S1"


def row_key(typ, a, t):
    """The table row a code belongs to: compact or standard and T, or A."""
    kind = TYPES[typ]
    return f"{kind['class']}-{t}" if kind["design"] in BLOCKS else a


def listed(typ):
    """What the first column of the type's table lists: every T of a straight or L-shaped type, every A of the others."""
    rows = SIZES[TYPES[typ]["design"]].values()
    if TYPES[typ]["design"] in BLOCKS:
        return [r["T"] for r in rows if r["class"] == TYPES[typ]["class"]]
    return [r["A"] for r in rows]


def within(row, letter, text):
    return "." not in text and int(row[f"{letter}_min"]) <= int(text) <= int(row[f"{letter}_max"])


def offered(typ, a, h, t):
    design = TYPES[typ]["design"]
    row = SIZES[design].get(row_key(typ, a, t))
    if row is None:
        return False
    return within(row, "H", h) and (a in row["A"].split("|") if design in BLOCKS else within(row, "T", t))


def near(typ, a, h, t):
    """The compact or standard type of the same material, when it has this very size."""
    other = TYPES[typ]["partner"]
    return f"; the page offers {other}-{a}-{h}-{t}" if other and offered(other, a, h, t) else ""


def _steps(row, letter):
    return f"offered: {row[f'{letter}_min']} to {row[f'{letter}_max']} mm in 1 mm steps"


def problem(typ, a, h, t):
    """Why the page does not offer the code, or "" when it does. The generator.rhai readers give the same words."""
    if offered(typ, a, h, t):
        return ""
    kind, code = TYPES[typ], f"{typ}-{a}-{h}-{t}"
    page = f"(2019 US catalog p.{kind['page']})"
    row = SIZES[kind["design"]].get(row_key(typ, a, t))
    first = "; listed: " + ", ".join(listed(typ))
    if kind["design"] in BLOCKS:
        beside = near(typ, a, h, t)
        if row is None:
            return f"{code}: T {t} mm is not listed for {typ} {page}{first}{beside}"
        if a not in row["A"].split("|"):
            example = ""
            if kind["design"] == "l-shaped" and kind["class"] == "compact" and a == "15":
                example = "; A 15 stands only in the page's part number example WGLMC-15-8-10"
            return f"{code}: A {a} mm is not listed for {typ} with T {t} {page}; listed: {', '.join(row['A'].split('|'))}{example}{beside}"
        return f"{code}: H {h} mm is not offered for {typ} with T {t} {page}; {_steps(row, 'H')}{beside}"
    if row is None:
        return f"{code}: A {a} mm is not listed for {typ} {page}{first}"
    letter, value = ("T", t) if within(row, "H", h) else ("H", h)
    return f"{code}: {letter} {value} mm is not offered for {typ} with A {a} {page}; {_steps(row, letter)}"


def _read(whole):
    m = TYPE.match(whole)
    parts = SHAPE.match(m[2]) if m else None
    if not parts:
        raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
    typ, (a, h, t) = m[1], parts.groups()
    if message := problem(typ, a, h, t):
        raise ValueError(message)
    kind = TYPES[typ]
    design, key = kind["design"], row_key(typ, a, t)
    row = SIZES[design][key]
    number = {k: float(row[k]) for k in ("X", "Y", "F", "W", "d1", "d2", "l") if k in row}
    if design in BLOCKS:
        top, slope_from = float(h), float(h) - float(row["rise"])
    else:
        top = float(row["B"])
        slope_from = float(row["b"]) if design == "height-adjusting" else top - DRAWING["pedestal_rise"]
    return Guide(code=f"{typ}-{a}-{h}-{t}", part_type=typ, design=design, key=key, A=float(a), H=float(h), T=float(t), top=top,
                 slope_from=slope_from, material=kind["material"], hardness=kind["hardness"], surface=kind["surface"], page=kind["page"],
                 source=kind["source"], **number)


def parse(code: str, **opts) -> Guide:
    if opts:
        raise ValueError("MISUMI work guides have no order options")
    text = code.strip().upper()
    if m := UNMADE.match(text):
        raise ValueError(f"{m[1]}: {NOT_MADE[m[1]]}")
    return hyphen.parse(SEPARATOR.sub(r"\1", text), _read, NotPrinted)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["WGHJ-40-10-20", "WGLJ-40-20-20", "WGDLJ-20-10-3", "WGDM-30-10-10"]:
        print(parse(c))
