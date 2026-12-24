"""MISUMI clamp plates (PCWN, PCW, PCWJ), their shims (CPWC) and grub screw sets with a swivel pad (SGBS, SGBSN, SGTS, SGTP, SGTPP, SGKS,
SGKG, SGKA): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.1720 and 1721.
Codes: <type><A>-<T>-<L> for plates and shims, <type><M>-<L> for the sets. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI clamp plates, shims and swivel pad screws"
CITATION = ("key", "source", "page", "status", "lengths")


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
# design -> (size table, prefix of its rows in scaled.csv)
FAMILIES = {"pcwn-clamp-plate": ("plates", ""), "pcwn-shim": ("shims", ""), "pcwn-ball-screw": ("ball", "ball-"),
            "pcwn-thrust-screw": ("thrust", "thrust-"), "pcwn-wide-thrust-screw": ("thrust", "thrust-"),
            "pcwn-stainless-screw": ("stainless", "stainless-"), "pcwn-rubber-screw": ("rubber", "rubber-"),
            "pcwn-flanged-screw": ("flanged", "flanged-")}
SIZES = {design: _load(table + ".csv") for design, (table, _) in FAMILIES.items()}
SCALED = _load("scaled.csv")
THICKNESS = _load("thickness.csv")
MASSES = _load("masses.csv")
DRAWING = {k: r["value"] if "|" in r["value"] else num(r["value"]) for k, r in _load("drawing.csv").items()}
PLATES = ("pcwn-clamp-plate", "pcwn-shim")

_TYPE = "|".join(sorted(TYPES, key=len, reverse=True))
# SolidCraft takes one separator between the type and the size, and ignores case; the other hyphens are part of the code.
CODE = re.compile(rf"^({_TYPE})(?:[ \-_/.](?=[A-Z0-9]))?([0-9A-Z][0-9A-Z.\-]*)$", re.I)
TWO = re.compile(r"^([0-9]{1,3})-([0-9]{1,4})$")
THREE = re.compile(r"^([0-9]{1,3})-(?=[0-9.]{1,4}-)([0-9]+(?:\.[0-9]+)?)-([0-9]{1,4})$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it."""


@dataclass
class Part:
    code: str
    part_type: str
    design: str
    size: str                                   # row of the design: A of a plate or shim, thread size M of a set
    length: float                               # printed L
    T: float = 0.0                              # plates and shims
    row: dict = field(default_factory=dict)     # the printed letters of the size
    scaled: dict = field(default_factory=dict)  # values the page does not print
    material: str = ""
    surface: str = ""
    pad_material: str = ""
    mass_g: str = ""                            # printed mass, or ""
    page: str = ""
    source: str = "S1"


def thicknesses(typ):
    design = TYPES[typ]["design"]
    return DRAWING["plate_T"].split("|") if design == "pcwn-clamp-plate" else list(THICKNESS) if design == "pcwn-shim" else []


def lengths(typ, size):
    return SIZES[TYPES[typ]["design"]][size]["lengths"].split("|")


def problem(typ, parts):
    """Why the page does not offer the code, or "" when it does. generator.rhai gives the same words."""
    kind = TYPES[typ]
    plate = kind["design"] in PLATES
    page = f"(2019 US catalog p.{kind['page']})"
    name = typ + "-".join(parts)
    size, length = parts[0], parts[-1]
    sizes = kind["sizes"].split("|")
    if size not in sizes:
        if plate:
            return f"{name}: A {size} mm is not listed for {typ} {page}; listed: {', '.join(sizes)}"
        text = f"{name}: {typ} is not offered in M{size} {page}; offered: {', '.join('M' + s for s in sizes)}"
        if kind["design"] == "pcwn-wide-thrust-screw" and size in TYPES["SGTS"]["sizes"].split("|") and length in lengths("SGTS", size):
            text += f"; the standard type is SGTS{size}-{length}"
        return text
    if plate and parts[1] not in thicknesses(typ):
        return f"{name}: T {parts[1]} mm is not listed for {typ} {page}; listed: {', '.join(thicknesses(typ))}"
    listed = lengths(typ, size)
    if length not in listed:
        return f"{name}: L {length} mm is not a listed length for {typ}{size} {page}; listed: {', '.join(listed)}"
    return ""


def fields(typ, rest):
    """The fields after the type, or () when they are not written as printed."""
    found = (THREE if TYPES[typ]["design"] in PLATES else TWO).match(rest)
    return found.groups() if found else ()


def is_code(typ, rest):
    parts = fields(typ, rest)
    return bool(parts) and not problem(typ, parts)


def other_type(typ, rest):
    """PCW-N50-20-100: the last letter of the type is written apart from it."""
    for item, kind in TYPES.items():
        if item == typ or not item.startswith(typ) or kind["design"] != TYPES[typ]["design"] or not rest.startswith(item[len(typ):]):
            continue
        after = rest[len(item) - len(typ):].removeprefix("-")
        if is_code(item, after):
            return item + after
    return ""


def regroup(typ, rest):
    """The longest type the code starts with, and the rest without the one separator SolidCraft ignores."""
    whole = typ + rest
    for item in sorted(TYPES, key=len, reverse=True):
        if whole.startswith(item):
            return item, re.sub(r"^-(?=[A-Z0-9])", "", whole[len(item):])
    return typ, rest


def parse(code: str, **opts) -> Part:
    if opts:
        raise ValueError("MISUMI clamp plates, shims and swivel pad screws have no order options")
    found = CODE.match(code.strip())
    if not found:
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, rest = found[1].upper(), found[2].upper()
    parts = fields(typ, rest)
    if not parts:
        if other := other_type(typ, rest):
            raise NotPrinted(f"{typ}-{rest}: did you mean {other}?")
        typ, rest = regroup(typ, rest)
        meant = [typ + rest[:i] + "-" + rest[i:] for i in range(1, len(rest)) if is_code(typ, rest[:i] + "-" + rest[i:])]
        raise NotPrinted(hyphen.message(typ + rest, meant) if meant else f"`{typ}{rest}` is not a {NAME} ordering code")
    if message := problem(typ, parts):
        raise ValueError(message)
    kind = TYPES[typ]
    design, size = kind["design"], parts[0]
    row = SIZES[design][size]
    scaled = SCALED.get(FAMILIES[design][1] + size, {})
    number = typ + "-".join(parts)
    values = lambda r: {k: num(v) for k, v in r.items() if k not in CITATION and v != ""}
    return Part(code=number, part_type=typ, design=design, size=size, length=float(parts[-1]), T=float(parts[1]) if len(parts) == 3 else 0.0,
                row=values(row), scaled=values(scaled), material=THICKNESS[parts[1]]["material"] if design == "pcwn-shim" else kind["material"],
                surface=kind["surface"], pad_material=kind["pad_material"], mass_g=MASSES.get(number, {}).get("mass_g", ""), page=str(kind["page"]))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["PCWN50-20-100", "CPWC50-2-75", "SGBS10-50", "SGKA12-100"]:
        print(parse(c))
