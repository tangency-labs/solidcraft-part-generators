"""Ordering codes and published dimensions, read only from this generator's data/."""
from dataclasses import dataclass
from pathlib import Path
import re
from runtime.table import read_csv, num

SERIES = "fsrp"
TYPES = ['FSRP']
NAME = "flat chute plates"
PAGE = "1207"
GAPS = ['One-sided polish is on +Z; protective film and finish are not modeled or checked.']
DATA = Path(__file__).resolve().parent.parent / "data"
SIZES = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "sizes.csv")}
USAGE = "use FSRP0.8-300-200 with the printed size fields and separators"
INTEGER = re.compile(r"^(0|[1-9][0-9]*)$")


def whole(value):
    return bool(INTEGER.fullmatch(value))


def decode(tail):
    p = tail.split("-")
    if p[0].startswith(("A", "B", "V")):
        return "folded and welded types are not modeled; use flat FSRP only"
    if len(p) != 3:
        return USAGE
    return p[0], p[1], p[2]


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
    if not whole(width):
        return "B must be written as whole millimeters"
    b = int(width)
    limit = r["width_max"]
    if value <= r["short_until"]:
        limit = r["width_max_short"]
    if b < r["width_min"] or b > limit:
        return "B is outside the printed range for A on p." + PAGE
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
                float(width), r["height"], r.get("wall", 0), r.get("lip", 0), r.get("corner", 0), r)
