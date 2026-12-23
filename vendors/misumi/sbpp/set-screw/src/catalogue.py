"""MISUMI soft tip hex socket set screws (SBPP, SBCP, SBCT and stainless), the cap screw form (CBPP, CBCP and stainless) and the
crush pads (SEPN, SEPNS, PACK-SEPN, PACK-SEPNS): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2410.
Codes: <type><M>-<L> for the screws, <type><M> for the pads. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI soft tip set screws and crush pads"
PAGE = "(2019 US catalog p.2410)"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SET = _load("set.csv")
CAP = _load("cap.csv")
PADS = _load("pads.csv")
DEPTH = {k: num(r["socket_depth"]) for k, r in _load("depth.csv").items()}
DRAWING = {k: num(r["value"]) for k, r in _load("drawing.csv").items()}

_TYPE = "|".join(sorted(TYPES, key=len, reverse=True))
# SolidCraft takes one separator between the type and M, and ignores case.
CODE = re.compile(rf"^({_TYPE})(?:[ \-_/.](?=[A-Z0-9]))?([0-9A-Z.\-]*)$", re.I)
SCREW = re.compile(r"^([0-9]{1,2})-([0-9]{1,3})$")
PAD = re.compile(r"^([0-9]{1,2})$")
SPLIT = re.compile(r"^S-?([0-9]{1,5})$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Part:
    code: str
    part_type: str
    family: str                # set, cap or pad
    key: str                   # row of the design: M5, or SEPNS5
    M: int                     # thread size (for a pad: the screw size it fits)
    d: float                   # tip or pad diameter
    length: float              # L of a screw, t of a pad
    S: float = 0.0
    B: float = 0.0
    socket_depth: float = 0.0  # C (minimum) of a set screw; scaled from the drawing for a cap form
    A: float = 0.0
    E: float = 0.0
    e: float = 0.0
    chamfer: float = 0.0       # pads only
    chamfer_below: float = 0.0  # pads: the printed upper limit for SEPNS, 0 when C is a plain value
    material: str = ""
    surface: str = ""
    pad: str = ""
    package_qty: int = 1
    page: str = "2410"
    source: str = "S1"


def lengths(typ, size):
    """The L values the page offers this type in size M, as printed: the parenthesized ones for SBPP and SBCP only."""
    row = (SET if TYPES[typ]["family"] == "set" else CAP)[f"M{size}"]
    listed = row["lengths"].split("|")
    if TYPES[typ]["paren"] == "yes" and row.get("paren_lengths"):
        listed += row["paren_lengths"].split("|")
    return listed


def problem(typ, size, length):
    """Why the page does not offer the code, or "" when it does; length is "" for a pad. generator.rhai gives the same words."""
    kind = TYPES[typ]
    name = typ + size + (f"-{length}" if length else "")
    sizes = kind["sizes"].split("|")
    if size not in sizes:
        text = f"{name}: {typ} is not offered in M{size} {PAGE}; offered: " + ", ".join("M" + s for s in sizes)
        if typ.endswith("SEPNS") and size in TYPES[typ[:-1]]["sizes"].split("|"):
            text += f"; the standard thickness pad is {typ[:-1]}{size}"
        return text
    if kind["family"] == "pad":
        return ""
    listed = lengths(typ, size)
    if length in listed:
        return ""
    paren = SET[f"M{size}"]["paren_lengths"].split("|") if kind["family"] == "set" else []
    if length in paren:
        return (f"{name}: L {length} mm is printed in parentheses, for SBPP and SBCP only {PAGE}; "
                f"{typ}{size} lists up to {listed[-1]} mm")
    return f"{name}: L {length} mm is not a listed length for {typ}{size} {PAGE}; listed: {', '.join(listed)}"


def parse(code: str, **opts) -> Part:
    if opts:
        raise ValueError("MISUMI soft tip set screws have no order options")
    m = CODE.match(code.strip())
    if not m:
        return read_code(code)
    typ, rest = m[1].upper(), m[2].upper()
    if rest.startswith("S"):                           # the S of a stainless type written apart from it: CBPP-S-5
        split = SPLIT.match(rest)
        if not split or typ + "S" not in TYPES or TYPES[typ]["family"] == "pad":
            raise NotPrinted(f"`{typ}{rest}` is not a {NAME} ordering code")
        typ, rest = typ + "S", split[1]
    return hyphen.parse(typ + rest, read_code, NotPrinted)


def read_code(code: str) -> Part:
    m = CODE.match(code.strip())
    typ, rest = (m[1].upper(), m[2].upper()) if m else ("", "")
    shape = (PAD if typ and TYPES[typ]["family"] == "pad" else SCREW).match(rest) if typ else None
    if not shape:
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    size, length = shape[1], shape[2] if shape.re is SCREW else ""
    if message := problem(typ, size, length):
        raise ValueError(message)
    kind = TYPES[typ]
    family = kind["family"]
    common = dict(code=typ + size + (f"-{length}" if length else ""), part_type=typ, family=family, M=int(size),
                  material=kind["material"], surface=kind["surface"], pad=kind["pad"], package_qty=int(kind["package_qty"]))
    if family == "pad":
        key = typ.removeprefix("PACK-") + size
        row = PADS[key]
        thin = key.startswith("SEPNS")
        return Part(key=key, d=float(row["d"]), length=float(row["t"]),
                    chamfer=DRAWING["pad_chamfer_thin"] if thin else float(row["C"]),
                    chamfer_below=float(row["C"]) if thin else 0.0, **common)
    key = f"M{size}"
    if family == "set":
        row = SET[key]
        return Part(key=key, d=float(row["d"]), length=float(length), S=float(row["S"]), B=float(row["B"]),
                    socket_depth=float(row["C"]), **common)
    row = CAP[key]
    return Part(key=key, d=float(row["d"]), length=float(length), S=float(row["S"]), B=float(row["B"]), A=float(row["A"]),
                E=float(row["E"]), e=float(row["e"]), socket_depth=DEPTH[key], **common)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SBPP10-50", "CBPP3-10", "SEPN5"]:
        print(parse(c))
