"""MISUMI slot covers (HSCZ, HSCM, HSCA, HSCL, HSCB, HSCV, HSCJ and their set and cut types): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.2902 and 2903; S2, pp.2904 and 2905.
Codes: HSCZ<size>-<L>, HSCA<size>-<color>[-SET100], HSCAS<size>-<color>-SET5, HSCJ<size>-<color>-12, HSCJF<size>-<color>-<L>.
Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI slot cover"
PARTS = {"length": (2,), "color": (2, 3), "set": (3,), "fixed": (3,), "cut": (3,)}      # how many parts between hyphens a code of each form has
EXAMPLES = {"length": "100", "color": "", "set": "SET5", "fixed": "12", "cut": "500"}


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
COLORS = _load("colors.csv")
REFUSED = _load("not_modeled.csv")
NOT_MODELED = tuple(k for k, r in REFUSED.items() if r["kind"] == "type")
PRINTED, SCALED = _load("printed.csv"), _load("scaled.csv")
FIGURES = list(dict.fromkeys(r["figure"] for r in PRINTED.values()))
# One row per drawn section: every printed and every scaled size of that figure, by its name; the names of other sections stay empty.
SECTIONS = [{"key": f, **{r["name"]: "" for t in (PRINTED, SCALED) for r in t.values()},
             **{r["name"]: r["value"] for t in (PRINTED, SCALED) for r in t.values() if r["figure"] == f},
             "source": next(r["source"] for r in PRINTED.values() if r["figure"] == f),
             "page": next(r["page"] for r in PRINTED.values() if r["figure"] == f)} for f in FIGURES]

# SolidCraft takes one separator between the type and the size, and ignores case; the other hyphens are part of the code.
TYPE = re.compile(rf"^({'|'.join(sorted([*TYPES, *NOT_MODELED], key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
WHOLE = re.compile(r"[1-9][0-9]{0,8}")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Cover:
    code: str
    part_type: str
    size: str
    color: str
    tail: str
    figure: str            # Z6, M8, A5 ...: the drawing on the page
    length: float
    material: str
    surface: str
    pieces: int
    page: str
    source: str
    printed: dict = field(repr=False)
    scaled: dict = field(repr=False)


def example(typ, size):
    """A real code of the type in this size, in its first color."""
    kind = TYPES[typ]
    return "-".join(filter(None, [typ + size, kind["colors"].split("|")[0], EXAMPLES[kind["form"]]]))


def shaped(typ, parts):
    """Is the code written like a code of the type, whatever its values are?"""
    kind = TYPES[typ]
    if len(parts) not in PARTS[kind["form"]] or not re.fullmatch("[0-9]+", parts[0]):
        return False
    if not all(re.fullmatch(r"[A-Z0-9][A-Z0-9.]*", p) for p in parts):
        return False
    return kind["form"] == "length" or len(parts[1]) == 1


def size_problem(typ, name, size):
    kind = TYPES[typ]
    page = f"(2019 US catalog p.{kind['page']})"
    if size not in kind["sizes"].split("|"):
        near = f"; {typ}{kind['size_845']} is for the 8-45 series too" if size == "845" and kind["size_845"] else ""
        return f"{name}: size {size} is not listed for {typ} {page}; listed: {', '.join(kind['sizes'].split('|'))}{near}"
    if why := REFUSED.get(kind["figure"] + size):
        return f"{name}: {typ}{size} is not modeled: {why['why']} {page}"
    return ""


def length_problem(typ, name, size, color, text):
    """HSCZ, HSCM, HSCJF: a whole number of millimeters in the printed range; HSCJ: its one length in meters."""
    kind = TYPES[typ]
    page = f"(2019 US catalog p.{kind['page']})"
    other = TYPES.get(kind["sibling"])
    lead = f"{size}-{color}-" if color else f"{size}-"
    whole = int(text) if WHOLE.fullmatch(text) else 0
    if kind["form"] == "fixed":
        if text == kind["code_length"]:
            return ""
        near = f"; cut to {text} mm it is {kind['sibling']}{lead}{text}" if int(other["l_min"]) <= whole <= int(other["l_max"]) else ""
        return f"{name}: {typ} is printed in one length, {kind['code_length']} m {page}{near}"
    if not whole:
        return f"{name}: length {text} is not a whole number of millimeters {page}"
    if int(kind["l_min"]) <= whole <= int(kind["l_max"]):
        return ""
    near = f"; the {text} m length is {kind['sibling']}{lead}{text}" if other and text == other["code_length"] else ""
    return f"{name}: length {text} mm is outside the printed range {kind['l_min']} to {kind['l_max']} mm {page}{near}"


def set_problem(typ, name, size, color, text):
    kind = TYPES[typ]
    if text in ("", kind["set"]):
        return ""
    page = f"(2019 US catalog p.{kind['page']})"
    if not kind["set"]:
        return f"{name}: {text} is not printed for {typ} {page}; write {typ}{size}-{color}"
    other = TYPES[kind["sibling"]]
    near = f"; {text} is {kind['sibling']}{size}-{color}-{text}" if text == other["set"] and color in other["colors"].split("|") else ""
    return f"{name}: {text} is not printed for {typ}, only {kind['set']} {page}{near}"


def problem(typ, parts):
    """Why the catalog does not offer the code or why it is not modeled, or "" when it is made. generator.rhai gives the same words."""
    kind = TYPES[typ]
    name = typ + "-".join(parts)
    size = parts[0]
    if wrong := size_problem(typ, name, size):
        return wrong
    if kind["form"] == "length":
        return length_problem(typ, name, size, "", parts[1])
    color, tail = parts[1], "".join(parts[2:])
    if f"{typ}-{color}" not in COLORS:
        listed = ", ".join(f"{c} ({COLORS[f'{typ}-{c}']['name']})" for c in kind["colors"].split("|"))
        return f"{name}: color {color} is not printed for {typ} (2019 US catalog p.{kind['page']}); printed: {listed}"
    if kind["form"] in ("fixed", "cut"):
        return length_problem(typ, name, size, color, tail)
    return set_problem(typ, name, size, color, tail)


def unshaped(typ, rest):
    """The answer to a code that is not written like one of its type and that no added hyphen makes real."""
    size = rest.split("-")[0]
    if re.fullmatch("[0-9]+", size):
        return size_problem(typ, typ + rest, size) or f"{typ}{rest}: {typ} codes are written like {example(typ, size)} (2019 US catalog p.{TYPES[typ]['page']})"
    return f"`{typ}{rest}` is not a {NAME} ordering code"


def parse(code: str, **opts) -> Cover:
    if opts:
        raise ValueError("MISUMI slot covers have no order options")
    text = code.strip()
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    if typ in NOT_MODELED:
        raise ValueError(f"{typ}{rest}: {typ} is not modeled: {REFUSED[typ]['why']} (2019 US catalog p.{REFUSED[typ]['page']})")

    def read_code(whole):
        """`whole` is the type and the rest; the type is known, so HSCA-S5 never turns into HSCAS5."""
        tail = whole[len(typ):] if whole.startswith(typ) else ""
        parts = tail.split("-")
        if not shaped(typ, parts):
            raise NotPrinted(unshaped(typ, tail))
        return _cover(typ, parts)

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _cover(typ, parts):
    if message := problem(typ, parts):
        raise ValueError(message)
    kind, size = TYPES[typ], parts[0]
    color = "" if kind["form"] == "length" else parts[1]
    tail = parts[-1] if len(parts) > (1 if kind["form"] == "length" else 2) else ""
    figure = kind["figure"] + size
    material = COLORS[f"{typ}-{color}"]["material"] if color else kind["material"]
    names = lambda table: {r["name"]: float(num(r["value"])) for r in table.values() if r["figure"] == figure}
    return Cover(code=typ + "-".join(parts), part_type=typ, size=size, color=color, tail=tail, figure=figure,
                 length=float(kind["length_mm"] or tail), material=material, surface=kind["surface"],
                 pieces=int(tail[3:]) if tail.startswith("SET") else 1, page=kind["page"], source=kind["source"],
                 printed=names(PRINTED), scaled=names(SCALED))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HSCZ6-100", "HSCA5-B-SET100"]:
        print(parse(c))
