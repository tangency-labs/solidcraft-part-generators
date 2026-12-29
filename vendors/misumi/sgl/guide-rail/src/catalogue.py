"""Ordering codes and published dimensions, read only from this generator's data/."""
from dataclasses import dataclass
from pathlib import Path
import re
from runtime.table import read_csv, num

SERIES = "sgl"
TYPES = ['SGL', 'SGLM']
NAME = "no-hole steel guide rails"
PAGE = "1292"
GAPS = ['Black finish or electroless nickel plating and surface roughness are not geometry.']
DATA = Path(__file__).resolve().parent.parent / "data"
SIZES = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "sizes.csv")}
USAGE = "use SGLN-22-3-300 with the printed size fields and separators"
INTEGER = re.compile(r"^(0|[1-9][0-9]*)$")


def whole(value):
    return bool(INTEGER.fullmatch(value))


def decode(tail):
    p = tail.split("-")
    if p[0].startswith("L"):
        return "SGLL is absent from both ordering tables; use SGL or SGLM"
    if p[0] != "N":
        return "hole patterns are not modeled; use N for the no-hole rail"
    if len(p) != 4:
        return USAGE
    return p[1] + "-" + p[2], p[3], ""


def problem(tail):
    decoded = decode(tail)
    if isinstance(decoded, str):
        return decoded
    key, length, width = decoded
    if key not in SIZES:
        return "size combination is not listed on p." + PAGE
    r = SIZES[key]
    if not whole(length):
        return "length must be written as whole millimeters"
    value = int(length)
    if value < r["length_min"] or value > r["length_max"] or value % r["length_step"] != 0:
        return "length is outside the printed range or increment on p." + PAGE
    return ""


def message(tail):
    wrong = problem(tail)
    if not wrong:
        return ""
    if wrong == USAGE:
        for i in range(1, len(tail)):
            candidate = tail[:i] + "-" + tail[i:]
            if not problem(candidate):
                return "missing separator; use " + candidate
    return wrong


@dataclass
class Part:
    code: str
    part_type: str
    key: str
    length: float
    width: float
    height: float
    wall: float
    lip: float
    corner: float
    row: dict


def parse(code, **opts):
    if opts:
        raise ValueError("no order options")
    text = code.strip().upper()
    typ = next((t for t in sorted(TYPES, key=len, reverse=True) if text.startswith(t)), None)
    if typ is None:
        raise ValueError(USAGE)
    tail = text[len(typ):]
    tail = tail.lstrip(" -_/.") if SERIES in ("cgl", "cgr") else tail.lstrip(" -_/")
    if wrong := message(tail):
        raise ValueError(wrong)
    key, length, width = decode(tail)
    r = SIZES[key]
    return Part(typ + ("-" if SERIES in ("cgl", "cgr") else "") + tail, typ, key, float(length),
                float(width) if width else r["width"], r["height"], r.get("wall", 0), r.get("lip", 0), r.get("corner", 0), r)
