"""MISUMI DIN rails (DNR), C-shaped sensor rails (SERCC), strip brackets (EYST) and grounding blocks (ETB): ordering-code parser and
catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.2178 and 2179 (file 2019_US_2178).
Codes: <type>-<L> for the rails, the type alone for the strips, <type>-<M> for the grounding blocks. Public catalog pages only; no MISUMI CAD.
parametric/*/generator.rhai answers a code that is not offered in the same words.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
RAILS = _load("rails.csv")
RAIL_SLOTS = _load("rail-slots.csv")
RAIL_SCALED = _load("rail-scaled.csv")
SENSOR = _load("sensor-rail.csv")
SENSOR_SCALED = _load("sensor-scaled.csv")
SENSOR_LENGTHS = _load("sensor-lengths.csv")
STRIPS = _load("strips.csv")
BLOCKS = _load("blocks.csv")
THREADS = _load("threads.csv")
TAPS = _load("taps.csv")

# The templates of the designs. One separator between the type and what follows is optional in SolidCraft; the hyphen before L or M is not.
_TYPE = "(" + "|".join(sorted(TYPES, key=len, reverse=True)) + ")"
SIZED = re.compile(rf"^{_TYPE}-([A-Z0-9]{{1,8}})$")
ALONE = re.compile(rf"^{_TYPE}$")
OTHER = re.compile(rf"^{_TYPE}(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9._ \-]{{0,39}})$")


@dataclass
class Part:
    code: str
    part_type: str
    design: str
    size: str                   # L or M as written, "" for the strips
    length: float
    width: float
    height: float               # from the mounting face up
    dims: dict                  # the other printed values of the type
    scaled: dict                # what the drawing alone gives
    material: str
    surface: str
    page: str
    source: str


def _list(typ, column):
    return TYPES[typ][column].split("|")


def _page(typ):
    return f" (2019 US catalog p.{TYPES[typ]['page']})"


def _codes(typ):
    return ", ".join(f"{typ}-{value}" for value in _list(typ, "made"))


def _not_made(typ):
    return [value for value in _list(typ, "listed") if value not in _list(typ, "made")]


def _reject(typ, value):
    """Why a size is not made."""
    if value in _not_made(typ):
        return (f"{typ}-{value}: rails of L {', '.join(_not_made(typ))} mm are cut at random positions, so the page does not fix where "
                f"their slots lie{_page(typ)}; made: {_codes(typ)}")
    letter = TYPES[typ]["letter"]
    unit = " mm" if letter == "L" else ""
    return f"{typ}-{value}: {letter} {value}{unit} is not listed{_page(typ)}; listed: {', '.join(_list(typ, 'listed'))}"


def _misread(typ, rest):
    """The refusal of a code that is not written as the page prints it; it names the right code where there is one."""
    letter = TYPES[typ]["letter"]
    if letter == "none":
        design = TYPES[typ]["design"]
        if any(key == typ + rest and r["design"] == design and key != typ for key, r in TYPES.items()):
            return f"{typ}-{rest}: did you mean {typ}{rest}?"
        return f"{typ}-{rest}: the code is {typ} alone, without a size{_page(typ)}"
    value = rest.removeprefix(letter)
    if value in _list(typ, "made"):
        return f"{typ}{rest}: did you mean {typ}-{value}?"
    if value in _not_made(typ):
        return _reject(typ, value)
    return f"{typ}{rest}: not a MISUMI ordering code; write it as {typ}-{_list(typ, 'made')[0]}{_page(typ)}"


def parse(code: str, **opts) -> Part:
    if opts:
        raise ValueError("MISUMI rails, strip brackets and grounding blocks have no order options")
    text = code.strip().upper()
    if m := SIZED.match(text) or ALONE.match(text) or OTHER.match(text):
        kind = TYPES[m[1]]
        if kind["made"] == "none" and kind["letter"] != "none":
            raise ValueError(f"{m[1]}: the page shows this block from the front only and prints no thickness for it, so it is not made{_page(m[1])}; made: ETB6 and ETB12")
    if m := SIZED.match(text):
        typ, value = m[1], m[2]
        if TYPES[typ]["letter"] != "none":
            if not re.fullmatch(r"[0-9]+", value):
                raise ValueError(_misread(typ, value))
            if value not in _list(typ, "made"):
                raise ValueError(_reject(typ, value))
            return _part(typ, value)
    if m := ALONE.match(text):
        typ = m[1]
        if TYPES[typ]["letter"] != "none":
            raise ValueError(f"{typ}: {TYPES[typ]['letter']} is missing{_page(typ)}; write {_codes(typ)}")
        return _part(typ, "")
    if m := OTHER.match(text):
        raise ValueError(_misread(m[1], m[2]))
    raise ValueError(f"`{text}` is not a MISUMI rail, strip bracket or grounding block ordering code")


def _part(typ, size):
    kind, scaled = TYPES[typ], {}
    if typ in RAILS:
        dims = {**RAILS[typ], **RAIL_SLOTS[typ]}
        scaled = RAIL_SCALED[typ]
        length, height = dims["L"], dims["height"]
    elif typ in SENSOR:
        dims = {**SENSOR[typ], "slot_count": SENSOR_LENGTHS[size]["slot_count"]}
        scaled = SENSOR_SCALED[typ]
        length, height = int(size), dims["height"]
    elif typ in STRIPS:
        dims = STRIPS[typ]
        length, height = dims["length"], dims["thick"]
    else:
        dims = {**BLOCKS[typ], "d": THREADS[size]["d"], "designation": TAPS[size]["designation"], "tap": TAPS[size]["tap"]}
        length, height = dims["length"], dims["thick"]
    return Part(code=f"{typ}-{size}" if size else typ, part_type=typ, design=kind["design"], size=size, length=length, width=dims["width"],
                height=height, dims=dims, scaled=scaled, material=kind["material"], surface=kind["surface"], page=kind["page"], source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["DNR274-1000", "SERCC-200", "EYSTE", "ETB12-4"]:
        print(parse(c))
