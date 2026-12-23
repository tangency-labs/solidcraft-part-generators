"""MISUMI lead screws with stepped ends (MTSRK, MTSLK, MTSWKA/B, MTSYKA/B and their finishes): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.826 (types, drawings, size tables)
and p.827 (part number examples, lengths offered for D 12 and 14, alterations).
Code: <type><D>-<L> and then one letter with its number for every step, in the order of data/layouts.csv, all in whole millimeters.
The screw lies along X as p.826 draws it: x = 0 at the left end face, x = L at the right one. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI MTS lead screw with stepped ends"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
LAYOUTS = _load("layouts.csv")
OTHER_TYPES = _load("other_types.csv")
ALTERATIONS = _load("alterations.csv")
RULES = {k: r["value"] for k, r in _load("rules.csv").items()}


def _either(names):
    return "|".join(sorted(names, key=len, reverse=True))


# SolidCraft takes one separator between the type and D, and ignores case; the other hyphens are part of the code.
REST = r"(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$"
TYPE = re.compile(rf"^({_either(TYPES)}){REST}", re.I)
OTHER = re.compile(rf"^({_either(OTHER_TYPES)}){REST}", re.I)
NUMBER = re.compile(r"[1-9][0-9]{0,3}")


@dataclass
class Screw:
    code: str
    part_type: str
    size: str              # D as written in the code
    layout: str            # K: one thread, A and B: the two forms of the right and left-hand types
    row: str               # the configuration row
    d: int
    pitch: int
    length: int            # overall, every step included
    steps: list            # (diameter letter, length letter, diameter, length) from the left end; the thread stands as ("D", "", D, length)
    center: int            # between the two threads: 80, 30 for the precision types, 0 with one thread
    threads: list          # (hand, first x, last x)
    necked: bool           # the center is drawn narrower than D (the 80 mm types only)
    neck_d: int
    corner_r: float
    material: str
    surface: str
    page: str
    source: str

    @property
    def thread_text(self):
        parts = [f"{hand} from x = {a} to {b} mm" for hand, a, b in self.threads]
        return f"D {self.d} mm, pitch {self.pitch} mm, " + ", ".join(parts)


def shaped(typ, rest):
    """The parts of the code after the type when it is written in the order of its layout, else None: [D, L, number of each letter]."""
    letters = LAYOUTS[TYPES[typ]["layout"]]["letters"].split("|")
    parts = rest.split("-")
    if len(parts) != len(letters) + 2:
        return None
    for i, letter in enumerate(letters):
        if not parts[i + 2].startswith(letter):
            return None
        parts[i + 2] = parts[i + 2][1:]
    return parts if all(NUMBER.fullmatch(p) for p in parts) else None


def spelled(items):
    return ", ".join(str(items).split("|"))


def thread_problem(typ, name, d, length, v):
    """What is wrong with the length left for the thread, or with X and Y."""
    kind, layout, size = TYPES[typ], LAYOUTS[TYPES[typ]["layout"]], SIZES[d]
    left, right = ("F", "G") if kind["layout"] == "B" else ("F",), ("S",) if kind["layout"] == "B" else ("T", "S")
    lengths = left + right
    rest = length - sum(v[k] for k in lengths)
    if not kind["center"]:
        if rest < 1:
            return f"{name}: L - {' - '.join(lengths)} = {rest} mm leaves no thread"
        return ""
    reach = size["half"] - kind["center"] // 2              # half of the longest bar less half of the center
    longest = reach - sum(v[k] for k in left)
    page = f"(2019 US catalog p.{size['page']})"
    if not RULES["x_min"] <= v["X"] <= longest:
        return f"{name}: X {v['X']} mm is outside {RULES['x_min']} to {longest} mm, {reach} - {' - '.join(left)} {page}"
    y = rest - kind["center"] - v["X"]
    formula = f"Y = L - {kind['center']} - {' - '.join(lengths)} - X = {y} mm"
    if y < 1:
        return f"{name}: {formula} leaves no right-hand thread"
    longest = reach - sum(v[k] for k in right)
    if y > longest:
        return f"{name}: {formula} is over {longest} mm, {reach} - {' - '.join(right)} {page}"
    return ""


def step_problem(typ, name, d, v):
    """What is wrong with the diameters and the lengths of the steps."""
    layout, size = LAYOUTS[TYPES[typ]["layout"]], SIZES[d]
    inner, page = layout["inner"], f"(2019 US catalog p.{size['page']})"
    for letter in ("R", inner):
        if str(v[letter]) not in size["steps"].split("|"):
            return f"{name}: {letter} {v[letter]} mm is not offered for D {d} mm {page}; offered: {spelled(size['steps'])}"
    low, high = (v[inner] + 1) // 2, v[inner] - 1
    if not low <= v["E"] <= high:
        return f"{name}: E {v['E']} mm is outside {low} to {high} mm, {inner}/2 to {inner} - 1 {page}"
    for pair in layout["lengths"].split("|"):
        letter, across = pair.split(":")
        small = TYPES[typ]["layout"] == "K" and v[across] < RULES["small_below"]
        factor = RULES["factor_small"] if small else RULES["factor"]
        longest = factor * v[across]
        if not RULES["step_min"] <= v[letter] <= longest:
            return f"{name}: {letter} {v[letter]} mm is outside {RULES['step_min']} to {longest} mm, {factor} x {across} {page}"
    return ""


def problem(typ, parts):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    kind = TYPES[typ]
    page = f"(2019 US catalog p.{kind['page']})"
    letters = LAYOUTS[kind["layout"]]["letters"].split("|")
    d = parts[0]
    name = typ + "-".join(parts[:2] + [k + p for k, p in zip(letters, parts[2:])])
    if d not in kind["sizes"].split("|"):
        text = f"{name}: D {d} mm is not offered as {typ} {page}; offered: {spelled(kind['sizes'])}"
        for other in kind["near"].split("|"):
            if other in TYPES and d in TYPES[other]["sizes"].split("|"):
                return f"{text}; D {d} mm is offered as {other}"
        return text
    low, high, length = SIZES[d]["l_min"], min(SIZES[d]["l_max"], kind["l_max"]), int(parts[1])
    if not low <= length <= high:
        return f"{name}: L {length} mm is outside {low} to {high} mm {page}"
    v = {k: int(p) for k, p in zip(letters, parts[2:])}
    return step_problem(typ, name, d, v) or thread_problem(typ, name, d, length, v)


def suggestions(typ, rest):
    """Every code the catalog offers after one hyphen is added."""
    out = []
    for i in range(1, len(rest)):
        candidate = rest[:i] + "-" + rest[i:]
        parts = shaped(typ, candidate)
        if parts and not problem(typ, parts):
            out.append(typ + candidate)
    return out


def misread(typ, rest):
    """The refusal of a code that is not written in the order of its layout."""
    if codes := suggestions(typ, rest):
        return hyphen.message(typ + rest, codes)
    layout = LAYOUTS[TYPES[typ]["layout"]]
    letters, parts = layout["letters"].split("|"), rest.split("-")
    base = "-".join(parts[:len(letters) + 2])
    if len(parts) > len(letters) + 2 and (read := shaped(typ, base)):
        if wrong := problem(typ, read):
            return wrong
        extra = parts[len(letters) + 2]
        if extra[:2] in ALTERATIONS:
            row = ALTERATIONS[extra[:2]]
            return (f"{typ}{rest}: alteration {extra[:2]}, {row['name']}, is printed (2019 US catalog p.{row['page']}) but not modeled; "
                    f"without it: {typ}{base}")
    if NUMBER.fullmatch(parts[0]):
        order = "-".join(["<D>", "<L>", *letters])
        return (f"{typ}{rest}: {typ} is written {typ}{order}, each letter with its number in whole millimeters, "
                f"such as {layout['example']} (2019 US catalog p.{layout['page']})")
    return f"`{typ}{rest}` is not a {NAME} ordering code"


def parse(code: str, **opts) -> Screw:
    if opts:
        raise ValueError("MISUMI lead screws have no order options")
    text = code.strip()
    if m := TYPE.match(text):
        typ, rest = m[1].upper(), m[2].upper()
        parts = shaped(typ, rest)
        if not parts:
            raise ValueError(misread(typ, rest))
        if message := problem(typ, parts):
            raise ValueError(message)
        return _screw(typ, rest, parts)
    if m := OTHER.match(text):
        row = OTHER_TYPES[m[1].upper()]
        raise ValueError(f"{m[1].upper()}: {row['answer']} (2019 US catalog p.{row['page']})")
    raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")


def _screw(typ, rest, parts):
    kind = TYPES[typ]
    size, layout = SIZES[parts[0]], LAYOUTS[kind["layout"]]
    v = {k: int(p) for k, p in zip(layout["letters"].split("|"), parts[2:])}
    length, d = int(parts[1]), size["D"]
    if kind["layout"] == "B":
        left, right = [("E", "F"), ("V", "G")], [("R", "S")]
    else:
        left, right = [("R", "F")], [("Q", "T"), ("E", "S")]
    first = sum(v[n] for _, n in left)
    last = length - sum(v[n] for _, n in right)
    step = lambda pairs: [(a, n, v[a], v[n]) for a, n in pairs]
    if kind["center"]:                                       # the left thread is left-hand in A and in B
        middle = first + v["X"]
        threads = [("left-hand", first, middle), ("right-hand", middle + kind["center"], last)]
    else:
        threads = [(kind["hand"] + "-hand", first, last)]
    necked = kind["center"] == 80
    return Screw(code=typ + rest, part_type=typ, size=parts[0], layout=kind["layout"], row=f"D{d}" + ("-W" if necked else ""), d=d,
                 pitch=size["P"], length=length, steps=step(left) + [("D", "", d, last - first)] + step(right), center=kind["center"],
                 threads=threads, necked=necked, neck_d=d - size["P"], corner_r=RULES["corner_r"], material=kind["material"],
                 surface=kind["surface"], page=str(kind["page"]), source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or [r["example"] for r in LAYOUTS.values()]:
        print(parse(c))
