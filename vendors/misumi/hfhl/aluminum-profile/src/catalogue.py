"""MISUMI aluminum angles, channels, flat bars and rectangular tubes cut to length: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): MISUMI FA catalog 2019 US, "Aluminum Extrusions", S1 pp.2884 and 2885.
Codes: {type}{size}-{T}-{L}, with through holes {type}{size}-{T}-{L}-N{N}-{holes}, each hole a plane (X, Y, Z, Q), a letter A to E and a distance.
Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
LETTERS = "ABCDE"


def _load(name):
    return {r["key"]: {k: v if k in ("planes", "sizes", "walls", "screws") else num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
PROFILES = _load("profiles.csv")
HOLES = _load("holes.csv")
# SolidCraft takes one separator between the type and the rest.
CODE = re.compile(rf"^({'|'.join(TYPES)})[ \-_/.]?([A-Z0-9][A-Z0-9.\-]{{0,109}})$")
REST = re.compile(r"([^-]*)-([^-]*)-([1-9][0-9]{0,3})(?:-N([1-9][0-9]{0,3})((?:-[A-Z][A-Z][1-9][0-9]{0,3})+))?")
HOLE = re.compile(r"-([A-Z])([A-Z])([0-9]+)")


@dataclass
class Profile:
    code: str
    part_type: str
    design: str
    length: int
    screw: int                  # N, 0 without holes
    hole_d: float
    holes: tuple                # (plane, letter, distance from the end x = 0)
    side_a: float               # A; the thickness T of a flat bar
    side_b: float               # B; the width A of a flat bar
    wall_t: float
    corner_r: float
    planes: tuple
    material: str
    surface: str
    page: str
    source: str


def spelled(items):
    return items.replace("|", ", ")


def size_problem(typ, size, wall, length):
    kind, key = TYPES[typ], typ + size
    if key not in SIZES:
        return f"size {size} is not listed, listed: {spelled(kind['sizes'])}"
    walls = SIZES[key]["walls"]
    if wall not in walls.split("|"):
        return f"T {wall} is not listed for {key}, listed: {spelled(walls)}"
    low, high = kind["l_min"], kind["l_max"]
    return "" if low <= length <= high else f"L {length} is outside {low} to {high} mm"


def screw_problem(typ, size, screw):
    if not screw:
        return ""
    every, own = TYPES[typ]["screws"], SIZES[typ + size]["screws"]
    if f"N{screw}" not in every.split("|"):
        return f"N{screw} is not listed, listed: {spelled(every)}"
    return "" if f"N{screw}" in own.split("|") else f"N{screw} is not offered for {typ}{size}, offered: {spelled(own)}"


def order_problem(typ, last, hole):
    planes = TYPES[typ]["planes"].split("|")
    if hole[0] not in planes:
        return f"plane {hole[0]} is not printed for {typ}, printed: {', '.join(planes)}"
    if hole[1] not in LETTERS:
        return "one plane takes up to five holes, A to E"
    before = planes.index(last[0]) if last else -1
    plane = planes.index(hole[0])
    wanted = LETTERS.index(last[1]) + 1 if plane == before else 0
    if plane >= before and LETTERS.index(hole[1]) == wanted:
        return ""
    return f"the holes are written plane by plane ({', '.join(planes)}) and in the order A, B, C, D, E"


def holes_problem(typ, holes, screw, length):
    last = None
    for hole in holes:
        if found := order_problem(typ, last, hole):
            return found
        name, place = hole[0] + hole[1], hole[2]
        if 2 * min(place, length - place) < 10 + screw:                     # 5 + N/2 from both ends
            return f"{name} {place} is closer to an end than 5 + N/2 = {(10 + screw) / 2:g} mm"
        if last and last[0] == hole[0]:
            other = last[0] + last[1]
            if place <= last[2]:
                return f"{name} must be larger than {other}, as drawn"
            if place - last[2] <= HOLES[f"N{screw}"]["d"]:
                return f"the holes {other} and {name} would run into each other"
        last = hole
    return ""


def parse(code: str, **opts) -> Profile:
    if opts:
        raise ValueError("MISUMI aluminum profiles have no order options")
    text = code.strip().upper()
    if not (m := CODE.match(text)):
        raise ValueError(f"`{text}` is not an ordering code of the MISUMI aluminum angles, channels, flat bars and rectangular tubes")
    typ, rest = m[1], m[2]
    kind = TYPES[typ]
    page = f"(2019 US catalog p.{kind['page']})"
    if not (parts := REST.fullmatch(rest)):
        raise ValueError(f"{typ}{rest}: the code is {kind['order']}, for example {kind['example']} {page}")
    size, wall, length, screw = parts[1], parts[2], int(parts[3]), int(parts[4] or 0)
    holes = tuple((plane, letter, int(place)) for plane, letter, place in HOLE.findall(parts[5] or ""))
    if found := size_problem(typ, size, wall, length) or screw_problem(typ, size, screw) or holes_problem(typ, holes, screw, length):
        raise ValueError(f"{typ}{rest}: {found} {page}")
    row = PROFILES[f"{typ}{size}-{wall}"]
    return Profile(code=typ + rest, part_type=typ, design=kind["design"], length=length, screw=screw, hole_d=HOLES[f"N{screw}"]["d"] if screw else 0,
                   holes=holes, side_a=row["side_a"], side_b=row["side_b"], wall_t=row["wall_t"], corner_r=row["corner_r"],
                   planes=tuple(kind["planes"].split("|")), material=kind["material"], surface=kind["surface"], page=str(kind["page"]), source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HFHL3030-3-800", "HFHQ2040-2-90-N8-YA60-ZA20-QA45"]:
        print(parse(c))
