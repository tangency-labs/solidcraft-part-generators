"""MISUMI extra low and ultra low head screws: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US p.2394 (extra low head, CBSS,
CBSM, CBSA, CBSR, CBSTS) and p.2395 (ultra low head, hexagon socket CBSTSR, CBSTNR, CBSTBR; hexalobular socket CBSSE, CBSKE, CBSTSE).
data/scaled.csv holds lengths measured from the drawings and data/appearance.csv shape choices; neither is ever verified. Public
catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"


def _rows(name):
    return [{k: num(v) for k, v in r.items()} for r in read_csv(DATA / (name + ".csv"))]


TYPES = {r["key"]: r for r in _rows("types")}
EXTRA_LOW = {r["key"]: r for r in _rows("extra_low")}
ULTRA_HEX = {str(r["size"]): r for r in _rows("ultra_hex")}
ULTRA_LOBE = {str(r["size"]): r for r in _rows("ultra_lobe")}
SCALED = {r["key"]: float(r["value"]) for r in _rows("scaled")}
APPEARANCE = {r["key"]: float(r["value"]) for r in _rows("appearance")}
CODE = re.compile(r"^(CBSTSE|CBSTSR|CBSTNR|CBSTBR|CBSTS|CBSSE|CBSKE|CBSS|CBSM|CBSA|CBSR)([0-9.]+)-([0-9]+)$", re.I)
JOINED = re.compile(r"^(CBSTSE|CBSTSR|CBSTNR|CBSTBR|CBSTS|CBSSE|CBSKE|CBSS|CBSM|CBSA|CBSR)([0-9.]{2,6})$", re.I)
STAINLESS_LOBE = "CBSTSE"


def size_rows(typ):
    """{size: (row, lengths)} of one type, in catalog order."""
    design = TYPES[typ]["design"]
    if design == "extra-low-screw":
        return {str(r["size"]): (r, str(r["lengths"]).split("|")) for r in EXTRA_LOW.values() if r["part_type"] == typ}
    if design == "ultra-low-hex-screw":
        return {s: (r, str(r["lengths"]).split("|")) for s, r in ULTRA_HEX.items()}
    column = "lengths_stainless" if typ == STAINLESS_LOBE else "lengths"
    return {s: (r, str(r[column]).split("|")) for s, r in ULTRA_LOBE.items() if r[column] is not None}


@dataclass
class Screw:
    code: str
    part_type: str
    design: str
    size: str
    length: int
    A: float
    head_h: float
    B: float | None          # hex across flats; None for the hexalobular recess
    depth: float             # socket or recess depth, at the printed limit
    depth_limit: str         # "maximum" or "minimum"
    r: float
    r_limit: str
    chamfer_w: float | None  # ultra low: radial width of the top face chamfer or dome (scaled)
    page: str
    source: str = "S1"


def _near(size):
    if size in ("2.5", "2.6"):
        return "2.6" if size == "2.5" else "2.5"
    return size[:-2] if size.endswith(".0") else ""


def _suggest(typ, rest):
    sizes = size_rows(typ)
    found = [typ + rest[:i] + "-" + rest[i:] for i in range(1, len(rest)) if rest[:i] in sizes and rest[i:] in sizes[rest[:i]][1]]
    if not found:
        return ValueError(f"`{typ}{rest}` is not a MISUMI low head screw ordering code")
    names = found[0] if len(found) == 1 else ", ".join(found[:-1]) + " or " + found[-1]
    return ValueError(f"{typ}{rest}: did you mean {names}?")


def read_code(code: str) -> Screw:
    text = code.strip()
    m = CODE.match(text)
    if not m:
        joined = JOINED.match(text)
        if joined:
            raise _suggest(joined[1].upper(), joined[2])
        raise ValueError(f"MISUMI low head screw: invalid code {code!r}; expected e.g. CBSA6-12, CBSTSR3-8 or CBSKE5-16")
    typ, size, length = m[1].upper(), m[2], str(int(m[3]))
    kind, sizes = TYPES[typ], size_rows(typ)
    page = str(kind["page"])
    if size not in sizes:
        listed = ", M".join(sizes)
        message = f"{typ}{size}: not offered; {typ} is listed in M{listed} (2019 US catalog p.{page})"
        other = _near(size)
        if other in sizes and length in sizes[other][1]:
            message += f"; did you mean {typ}{other}-{length}?"
        raise ValueError(message)
    row, lengths = sizes[size]
    if length not in lengths:
        raise ValueError(f"{typ}{size}-{length}: {length} mm is not a listed length (2019 US catalog p.{page}); "
                         f"listed: {', '.join(lengths)}")
    design = kind["design"]
    lobe = design == "ultra-low-lobe-screw"
    chamfer = None
    if design == "ultra-low-hex-screw":
        chamfer = SCALED["hex-" + size]
    elif lobe:
        chamfer = SCALED["dome-" + size] * 3 ** .5
    return Screw(code=f"{typ}{size}-{length}", part_type=typ, design=design, size=size, length=int(length), A=float(row["A"]),
                 head_h=float(row["head_h"] if design == "extra-low-screw" else row["E"]), B=None if lobe else float(row["B"]),
                 depth=float(row["t_min" if lobe else "t_max"]), depth_limit="minimum" if lobe else "maximum",
                 r=float(row["r_max" if lobe else "r_min"]), r_limit="maximum" if lobe else "minimum", chamfer_w=chamfer, page=page)


def parse(code: str) -> Screw:
    return read_code(code)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["CBSA6-12", "CBSTSR3-8", "CBSKE5-16"]:
        print(parse(c))
