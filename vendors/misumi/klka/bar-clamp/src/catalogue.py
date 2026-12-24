"""MISUMI bar clamps for posts (arm types KLKA, MKA, ALKA, SLKA; bar types BCLB, BCLM, BCLA, BCLS): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2274; S2, p.2409, the coarse pitch.
Code: <type><D>-<P> for an arm type and <type><D>-<L> for a bar type, both lengths from the printed list. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI bar clamps for posts"
PAGE = "(2019 US catalog p.2274)"
DESIGNS = {"arm": "P", "bar": "L"}      # the printed letter of the listed length


def _load(name, key="key"):
    return {str(r[key]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = {design: _load(f"{design}-sizes.csv", "D") for design in DESIGNS}
GROOVES = _load("arm-groove.csv", "D")
THREADS = _load("threads.csv")

# SolidCraft takes one separator between the type and D, and ignores case; the other hyphen is part of the code.
TYPE = re.compile(rf"^({'|'.join(TYPES)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9]+)-([0-9][0-9.]*)$")
WHOLE = re.compile(r"^0*([1-9][0-9]*)(?:\.0*)?$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass(frozen=True)
class Clamp:
    code: str
    part_type: str
    design: str
    size: str
    length: float           # P of an arm, L of a bar
    spec: dict              # the printed row of this D
    kind: dict              # the printed row of this type


def offered(typ):
    return str(TYPES[typ]["sizes"]).split("|")


def lengths(design, size):
    return str(SIZES[design][size][DESIGNS[design] + "_list"]).split("|")


def problem(typ, size, length):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    design, name = TYPES[typ]["design"], f"{typ}{size}-{length}"
    if size not in SIZES[design]:
        return f"{name}: D {size} mm is not listed for {typ} {PAGE}; listed: {', '.join(offered(typ))}"
    listed = lengths(design, size)
    if size not in offered(typ):
        others = [t for t, k in TYPES.items() if k["design"] == design and size in offered(t)]
        ends = f"-{length}" if length in listed else ""
        return (f"{name}: D {size} mm is not offered as {typ} {PAGE}; offered in another material or finish: "
                + ", ".join(f"{t}{size}{ends}" for t in others))
    if length in listed:
        return ""
    m = WHOLE.match(length)
    near = f"; order {typ}{size}-{m[1]}" if m and m[1] in listed else ""
    return f"{name}: {DESIGNS[design]} {length} mm is not listed for {typ}{size} {PAGE}; listed: {', '.join(listed)}{near}"


def parse(code: str, **opts) -> Clamp:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    m = TYPE.match(text) if text.isascii() else None
    if not m:
        raise NotPrinted(f"`{text}` is not a {NAME} ordering code")
    typ, rest = m.groups()

    def read_code(whole):
        parts = REST.match(whole[len(typ):])
        if not parts:
            design, size = TYPES[typ]["design"], offered(typ)[0]
            raise NotPrinted(f"{whole}: expected a code like {typ}{size}-{lengths(design, size)[0]}: type, D, then - and "
                             f"{DESIGNS[design]} as printed {PAGE}")
        return _clamp(typ, *parts.groups())

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _clamp(typ, size, length):
    if message := problem(typ, size, length):
        raise ValueError(message)
    kind = TYPES[typ]
    return Clamp(code=f"{typ}{size}-{length}", part_type=typ, design=kind["design"], size=size, length=float(length),
                 spec=SIZES[kind["design"]][size], kind=kind)
