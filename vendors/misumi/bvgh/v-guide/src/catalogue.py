"""MISUMI 90 degree V-guide (wheels, bushings, tracks, carriage sets): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.724 (units and wheels) and p.725
(bushings, single-sided and double-sided tracks); S2, p.2378 (the heads of the cap screws that p.724 names).
Codes: BVGH1, BVGBS1-E, BVGTNL1-640 or BVGTNL1-MTC740, BVGUR25-90, BVGU25-840. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
CATALOG = "2019 US catalog p."
WHEEL, BUSHING, SINGLE, DOUBLE, SET_1, SET_2 = "bvgh-wheel", "bvgh-bushing", "bvgh-single-track", "bvgh-double-track", "bvgh-set-1", "bvgh-set-2"
NAMES = {                      # the same names as in parametric/*/generator.toml: SolidCraft prints them for a code it cannot read
    WHEEL: "MISUMI BVGH, BVGHS and BVGHT 90 degree V-guide wheels",
    BUSHING: "MISUMI BVGBS 90 degree V-guide bushings",
    SINGLE: "MISUMI BVGTNL and BVGTNSL 90 degree V-guide single-sided tracks",
    DOUBLE: "MISUMI BVGUR and BVGURS 90 degree V-guide double-sided tracks",
    SET_1: "MISUMI BVGU 90 degree V-guide units with one carriage",
    SET_2: "MISUMI BV2GU 90 degree V-guide units with two carriages",
}
SPECS = {"C": "fixed", "E": "eccentric"}


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} | {"key": r["key"]} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
WHEELS = _load("wheels.csv")
BUSHINGS = _load("bushings.csv")
SINGLE_TRACKS = _load("single-tracks.csv")
NOSES = _load("noses.csv")
DOUBLE_TRACKS = _load("double-tracks.csv")
SETS = _load("sets.csv")
SCREWS = _load("screws.csv")
ALTERATIONS = _load("alterations.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
RAILS = {SINGLE: SINGLE_TRACKS, DOUBLE: DOUBLE_TRACKS, SET_1: SETS, SET_2: SETS}

# SolidCraft takes one separator between the type and the No., and ignores case; the other hyphens are part of the code.
TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
WHEEL_REST = re.compile(r"^([0-9][0-9A-Z]{0,5})$")
BUSHING_REST = re.compile(r"^([0-9][0-9A-Z]{0,5})-([0-9A-Z]{1,6})$")
RAIL_REST = re.compile(r"^([0-9][0-9A-Z]{0,5})-([0-9A-Z.]{1,12})$")
WHOLE = re.compile(r"^[1-9][0-9]*$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Part:
    code: str
    design: str
    part_type: str
    no: str
    size: dict                     # the printed row of the size
    kind: dict                     # the row of the type
    length: int = 0                # L of a track or a set
    holes: int = 0                 # number of rail holes
    alteration: str = ""
    nose: float = 0.0              # height of the round track edge below the 90 degree point
    carriages: int = 0
    wheel: dict = field(default_factory=dict)          # of a set
    fixed: dict = field(default_factory=dict)
    adjusting: dict = field(default_factory=dict)
    screw: dict = field(default_factory=dict)

    @property
    def page(self):
        return self.kind["page"]


def page_of(typ):
    return f"({CATALOG}{TYPES[typ]['page']})"


def numbers(typ):
    """The printed No. of a type, in the order of the page."""
    design = TYPES[typ]["design"]
    if design == WHEEL:
        return [str(r["no"]) for r in WHEELS.values() if r["part_type"] == typ]
    if design == BUSHING:
        return list(dict.fromkeys(str(r["no"]) for r in BUSHINGS.values()))
    return list(RAILS[design])


def two_carriages_from(no):
    """The shortest printed L on which the wheel axes of two carriages all stand: the outer wheel axes are A + 5 + X2 apart.
    The 5 mm between the plates are an illustration; any gap from 0 to 15 mm gives the same lengths."""
    row, step = SETS[no], DRAWING["length_step"]
    length = row["l_min"]
    while length < row["A"] + DRAWING["carriage_gap"] + row["X2"]:
        length += step
    return length


def not_listed(typ, no, name):
    return f"{name}: No. {no} is not listed {page_of(typ)}; listed: {', '.join(numbers(typ))}"


def wheel_problem(typ, no):
    return "" if typ + no in WHEELS else not_listed(typ, no, typ + no)


def bushing_problem(typ, no, spec):
    name = f"{typ}{no}-{spec}"
    if no not in numbers(typ):
        return not_listed(typ, no, name)
    if spec not in SPECS:
        return f"{name}: specification {spec} is not printed {page_of(typ)}; printed: C (fixed) and E (eccentric)"
    return ""


def split_alteration(text):
    """MTC740 -> (MTC, 740); 740 -> ("", 740)."""
    return ("MTC", text[3:]) if text.startswith("MTC") else ("", text)


def rail_problem(typ, no, text):
    """Why the catalog does not offer the track or the set, or "" when it does. generator.rhai gives the same words."""
    design, page = TYPES[typ]["design"], page_of(typ)
    name = f"{typ}{no}-{text}"
    alt, length = split_alteration(text)
    if no not in RAILS[design]:
        return not_listed(typ, no, name)
    if alt and ALTERATIONS[alt]["part_type"] != typ:
        return f"{name}: MTC (electroless nickel plating) is printed for {ALTERATIONS[alt]['part_type']} only ({CATALOG}{ALTERATIONS[alt]['page']})"
    if not WHOLE.match(length):
        return f"{name}: {text} is not a length in whole millimeters, such as 640 {page}"
    row, value, step = RAILS[design][no], int(length), DRAWING["length_step"]
    if not row["l_min"] <= value <= row["l_max"]:
        return f"{name}: L {length} mm is outside the printed range {row['l_min']} to {row['l_max']} mm {page}"
    if over := (value - row["l_min"]) % step:
        below = value - over
        return (f"{name}: L {length} mm is not offered, only {step} mm steps from {row['l_min']} mm {page}; "
                f"nearest: {typ}{no}-{alt}{below} and {typ}{no}-{alt}{below + step}")
    if design == SET_2 and value < two_carriages_from(no):
        return (f"{name}: printed {page} but not made, because the wheels of two carriages do not all fit on a rail of L {length} mm; "
                f"L {two_carriages_from(no)} mm and longer are made")
    return ""


def hint(typ, rest):
    """The answer to a code that lacks a part or has the alteration in the wrong place, or ""."""
    design = TYPES[typ]["design"]
    if rest in numbers(typ):
        if design == BUSHING:
            return f"{typ}{rest}: add the specification: {typ}{rest}-C (fixed) or {typ}{rest}-E (eccentric) {page_of(typ)}"
        row = RAILS[design][rest]
        low = two_carriages_from(rest) if design == SET_2 else row["l_min"]
        return f"{typ}{rest}: add the length L, {typ}{rest}-{low} to {typ}{rest}-{row['l_max']} in {DRAWING['length_step']} mm steps {page_of(typ)}"
    parts = rest.split("-")
    if design == SINGLE and len(parts) == 3 and "MTC" in parts[1:]:
        right = f"{parts[0]}-MTC{parts[2] if parts[1] == 'MTC' else parts[1]}"
        if RAIL_REST.match(right) and not rail_problem(typ, *right.split("-")):
            return f"{typ}{rest}: did you mean {typ}{right}?"
    return ""


def parse(code: str, **opts) -> Part:
    if opts:
        raise ValueError("MISUMI 90 degree V-guide parts have no order options")
    text = code.strip().upper()
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text}` is not a {NAMES[WHEEL]} ordering code")
    typ, rest = m[1], m[2]
    if typ == "BVGUR" and re.fullmatch(r"S-[0-9A-Z.]{1,12}", rest):       # SolidCraft cannot tell BVGUR-S-640 from BVGURS-640: one message
        typ, rest = "BVGURS", rest[2:]
    design = TYPES[typ]["design"]
    generic = f"is not a {NAMES[design]} ordering code"
    if design == WHEEL:
        if not (m := WHEEL_REST.match(rest)):
            raise NotPrinted(f"`{typ}{rest}` {generic}")
        return _wheel(typ, m[1])

    def read_code(whole):
        """`whole` is the type and the rest; the type is known, so BVGURS25 never turns into BVGUR with the No. S25."""
        pattern = BUSHING_REST if design == BUSHING else RAIL_REST
        parts = pattern.match(whole[len(typ):]) if whole.startswith(typ) else None
        if not parts:
            raise NotPrinted(f"`{whole}` {generic}")
        return (_bushing if design == BUSHING else _rail)(typ, *parts.groups())

    try:
        return hyphen.parse(typ + rest, read_code, NotPrinted)
    except NotPrinted as error:
        if "did you mean" not in str(error) and (better := hint(typ, rest)):
            raise NotPrinted(better) from None
        raise


def _offered(message):
    if message:
        raise ValueError(message)


def _wheel(typ, no):
    _offered(wheel_problem(typ, no))
    return Part(code=typ + no, design=WHEEL, part_type=typ, no=no, size=WHEELS[typ + no], kind=TYPES[typ])


def _bushing(typ, no, spec):
    _offered(bushing_problem(typ, no, spec))
    return Part(code=f"{typ}{no}-{spec}", design=BUSHING, part_type=typ, no=no, size=BUSHINGS[f"{no}-{spec}"], kind=TYPES[typ])


def _rail(typ, no, text):
    _offered(rail_problem(typ, no, text))
    design = TYPES[typ]["design"]
    alt, length = split_alteration(text)
    row = RAILS[design][no]
    end, pitch = DRAWING["hole_end"], DRAWING["hole_pitch"]
    part = Part(code=f"{typ}{no}-{text}", design=design, part_type=typ, no=no, size=row, kind=TYPES[typ], length=int(length),
                holes=(int(length) - 2 * end) // pitch + 1, alteration=alt,
                nose=NOSES[no]["nose"] if design == SINGLE else (row["W1"] - row["W"]) / 2)
    if design in (SET_1, SET_2):
        part.carriages = 1 if design == SET_1 else 2
        part.wheel, part.screw = WHEELS[row["wheel"]], SCREWS[row["screw"]]
        part.fixed, part.adjusting = (BUSHINGS[str(row[k]).removeprefix("BVGBS")] for k in ("fixed_bushing", "adjusting_bushing"))
    return part


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["BVGH3", "BVGBS1-E", "BVGTNL1-MTC740", "BVGUR25-90", "BVGU25-840"]:
        print(parse(c))
