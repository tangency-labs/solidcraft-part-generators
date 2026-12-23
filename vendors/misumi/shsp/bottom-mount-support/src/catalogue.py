"""MISUMI bottom mount shaft supports (SHSP split, SHSW side slit): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.320 (split, standard and wide type)
and p.321 (side slit type); S2, p.2409, the coarse pitch of the threads.
Code: <type><D>-<H>, or <type><D>-HC<height> with the altered mounting height. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI bottom mount shaft supports"
DESIGNS = ("split-standard", "split-wide", "side-slit")


def _load(name, key="key"):
    return {str(r[key]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
NOT_PRINTED = _load("not-printed-types.csv")
SIZES = {"split-standard": _load("standard-sizes.csv", "D"), "split-wide": _load("wide-sizes.csv", "D"), "side-slit": _load("side-sizes.csv", "D")}
THREADS = _load("threads.csv")
BASE_DEPTH = _load("drawing.csv")["base_depth_factor"]["value"]
RUNOUT = _load("drawing.csv")["runout_factor"]["value"]     # the tap drill below a thread, x M: drawn, not printed

# SolidCraft takes one separator between the type and D, and ignores case; the other hyphen is part of the code.
TYPE = re.compile(rf"^({'|'.join(sorted([*TYPES, *NOT_PRINTED], key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9]+)-(HC)?([0-9][0-9.]*)$")
HEIGHT = re.compile(r"^([1-9][0-9]*)(?:\.([0-9]))?$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass(frozen=True)
class Support:
    code: str
    part_type: str
    design: str
    size: str
    height: float           # H, or HC when altered
    altered: bool
    spec: dict              # the printed row of this D
    kind: dict              # the printed row of this type

    @property
    def thickness(self): return self.spec[self.kind["thickness_column"]]
    @property
    def split(self): return self.design != "side-slit"
    @property
    def base_depth(self): return BASE_DEPTH * self.spec["M1"]


def page(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def heights(typ, size):
    return str(SIZES[TYPES[typ]["design"]][size]["heights"]).split("|")


def tenths(text):
    """27.5 as 275; None when it is not a height in 0.1 mm steps."""
    m = HEIGHT.match(text)
    return 10 * int(m[1]) + int(m[2] or 0) if m else None


def near(typ, size, height):
    """The code that gives this height, as the end of a refusal, or nothing."""
    listed, value = heights(typ, size), tenths(height)
    if value is None:
        return ""
    text = str(value // 10) + (f".{value % 10}" if value % 10 else "")
    if text in listed:
        return f"; order {typ}{size}-{text}"
    if TYPES[typ]["hc"] == "yes" and 10 * int(listed[0]) < value < 10 * int(listed[-1]):
        return f"; order {typ}{size}-HC{text}"
    return ""


def problem(typ, size, altered, height):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = f"{typ}{size}-{'HC' if altered else ''}{height}"
    sizes = SIZES[TYPES[typ]["design"]]
    if size not in sizes:
        return f"{name}: D {size} mm is not listed for {typ} {page(typ)}; listed: {', '.join(sizes)}"
    listed = heights(typ, size)
    shown = ", ".join(listed)
    if altered and TYPES[typ]["hc"] != "yes":
        return f"{name}: the HC alteration is not available for the wide type {page(typ)}; listed H for D {size}: {shown}"
    if not altered:
        return "" if height in listed else f"{name}: H {height} mm is not listed for {typ}{size} {page(typ)}; listed: {shown}" + near(typ, size, height)
    value = tenths(height)
    if value is None:
        return f"{name}: HC {height} is not a height in 0.1 mm steps, such as 35 or 35.6 {page(typ)}"
    if not 10 * int(listed[0]) < value < 10 * int(listed[-1]):
        return f"{name}: HC must be more than {listed[0]} and less than {listed[-1]} mm for D {size} {page(typ)}" + near(typ, size, height)
    return ""


def parse(code: str, **opts) -> Support:
    if opts:
        raise ValueError("MISUMI bottom mount shaft supports have no order options")
    text = code.strip().upper()
    m = TYPE.match(text) if text.isascii() else None
    if not m:
        raise NotPrinted(f"`{text}` is not a {NAME} ordering code")
    typ, rest = m.groups()
    unlisted = typ if typ in NOT_PRINTED else typ + rest[0] if typ + rest[0] in NOT_PRINTED else ""
    if unlisted:
        row = NOT_PRINTED[unlisted]
        raise ValueError(f"{unlisted} is not a printed type: {row['reason']}; nearest: {row['nearest']} (2019 US catalog p.{row['page']})")
    if rest[0] == "N":      # SHSPB-N10-25: the wide type is written without a separator
        raise NotPrinted(f"`{typ.removesuffix('N')}N` with this text after it is not a {NAME} ordering code")

    def read_code(whole):
        parts = REST.match(whole[len(typ):])
        if not parts:
            size = next(iter(SIZES[TYPES[typ]["design"]]))
            sample = f"{typ}{size}-{heights(typ, size)[0]}"
            raise NotPrinted(f"{whole}: expected a code like {sample}: type, D, then - and H as printed {page(typ)}")
        return _support(typ, parts[1], bool(parts[2]), parts[3])

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _support(typ, size, altered, height):
    if message := problem(typ, size, altered, height):
        raise ValueError(message)
    kind = TYPES[typ]
    value = tenths(height)
    text = str(value // 10) + (f".{value % 10}" if value % 10 else "")
    return Support(code=f"{typ}{size}-{'HC' if altered else ''}{text}", part_type=typ, design=kind["design"], size=size, height=value / 10,
                   altered=altered, spec=SIZES[kind["design"]][size], kind=kind)
