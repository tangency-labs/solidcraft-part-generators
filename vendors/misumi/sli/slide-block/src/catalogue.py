"""MISUMI slide blocks (SLI, SLD): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.732 "Slide Blocks", with its Machining
Conditions, Machining Limits and Part Number Alterations. Code: <type>-A<A>-B<B>-C<C>-T<T>-L<L>, with one alteration SS, SQ, JD or TM. Public
catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI slide block"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
RANGES = _load("ranges.csv")
LIMITS = _load("limits.csv")
ALTERATIONS = _load("alterations.csv")
TAPS = _load("taps.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}

TYPE = re.compile(rf"^({'|'.join(TYPES)})[ \-_/.]?A(?:[ \-_/.](?=[A-Z0-9]))?(.+)$", re.I)
NUMBER = r"(?:0|[1-9][0-9]{0,3})(?:\.[0-9]{1,3})?"
TOKEN = re.compile(rf"([A-Z]+)({NUMBER})?")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


def shown(value):
    return f"{float(value):g}"


def spelled(items):
    return ", ".join(items.split("|"))


@dataclass
class SlideBlock:
    code: str
    part_type: str
    a: float
    b: float
    c: float
    t: float                    # printed T; its limits are t + fit
    l: float
    alteration: str             # "", SS, SQ, JD or TM
    values: dict                # the numbers of the alteration by letter, M included
    page: str
    source: str


def split_code(rest):
    """120-B50-C20-T10-L100[-alteration] -> (sizes, letters of the alteration, its values as written); None when it is not written this way."""
    first, *others = rest.split("-")
    tokens = [TOKEN.fullmatch(t) for t in others]
    if not re.fullmatch(NUMBER, first) or len(tokens) < 4 or not all(tokens) or [t[1] for t in tokens[:4]] != ["B", "C", "T", "L"] or not all(
            t[2] for t in tokens[:4]):
        return None
    return {"A": first, **{t[1]: t[2] for t in tokens[:4]}}, [t[1] for t in tokens[4:]], {t[1]: t[2] or "" for t in tokens[4:]}


def _whole(value):
    return float(value) == int(float(value))


def _range_problem(name, size, page):
    for letter, value in size.items():
        row = RANGES[letter]
        if not _whole(value) or not float(row["min"]) <= float(value) <= float(row["max"]):
            return f"{name}: {letter} must be {row['min']} to {row['max']} mm in 1 mm steps {page}"
    a, b, c, t, l = (float(size[k]) for k in "ABCTL")
    if not DRAWING["step_min"] <= b - t <= DRAWING["step_max"]:
        return f"{name}: B - T must be {DRAWING['step_min']:g} to {DRAWING['step_max']:g} mm {page}"
    if a - 2 * c < DRAWING["top_min"]:
        return f"{name}: A - 2C must be {DRAWING['top_min']:g} mm or more {page}"
    if c > DRAWING["wide_c"] and l > DRAWING["wide_l"]:
        return f"{name}: L must be {DRAWING['wide_l']:g} mm or less when C is over {DRAWING['wide_c']:g} mm {page}"
    return ""


def _tight(key, v, size, m, b):
    """The Machining Limits: where the material between holes, or between a hole and an edge, is thinner than b. "" when it is nowhere."""
    a, high, c, t, l = (float(size[k]) for k in "ABCTL")
    edge, apart = m / 2 + b, m + b
    if key == "SS":
        places = [(v["SS"], edge, "below the hole"), (high - v["SS"], edge, "above the hole")]
    elif key == "SQ":
        upper = v["Y"] + v["G"]
        shoulder = max(v["SQ"] - c, 0) ** 2 + max(t - upper, 0) ** 2          # from the shoulder's corner or side, squared
        places = [(v["SQ"], edge, "between a hole and the side"), (a - 2 * v["SQ"], apart, "between the left and the right holes"),
                  (v["Y"], edge, "below the lower holes"), (v["G"], apart, "between the lower and the upper holes"),
                  (high - upper, edge, "above the upper holes"), (shoulder, edge * edge, "between an upper hole and the shoulder")]
    else:
        places = [(v["JD"], edge, "between the holes and the left edge of the top"),
                  (a - 2 * c - v["JD"], edge, "between the holes and the right edge of the top"), (v["Y"], edge, "between the front hole and the front end"),
                  (v["G"], apart, "between the two holes"), (l - v["Y"] - v["G"], edge, "between the rear hole and the rear end"),
                  (high - m * DRAWING["tap_factor"], b, "below the holes")]
    return next((what for got, least, what in places if got < least), "")


def _alteration_problem(typ, name, size, letters, values, page):
    if not letters:
        return ""
    key = letters[0]
    if key not in ALTERATIONS:
        return f"{name}: the alteration {key} is not printed for {typ} {page}; printed: {', '.join(ALTERATIONS)}"
    row = ALTERATIONS[key]
    if row["refused"]:
        return f"{name}: {key} is not modeled {page}: {row['refused']}"
    if letters != row["fields"].split("|") or not all(values.values()):
        return f"{name}: {key} is written {row['form']}, one alteration to a code {page}"
    for letter in letters:
        if letter != "M" and (not _whole(values[letter]) or float(values[letter]) < 1):
            return f"{name}: {letter} must be a whole number of millimeters, 1 or more {page}"
    numbers = {k: float(v) for k, v in values.items()}
    if key == "TM":
        if min(numbers.values()) < DRAWING["groove_min"]:
            return f"{name}: TM and F must be {DRAWING['groove_min']:g} mm or more {page}"
        most = float(size["A"]) / 2 - DRAWING["groove_rest"]
        return f"{name}: TM + F must be {most:g} mm or less for A {shown(size['A'])} {page}" if sum(numbers.values()) > most else ""
    if values["M"] not in LIMITS:
        return f"{name}: M {values['M']} is not listed {page}; listed: {', '.join(LIMITS)}"
    b = LIMITS[values["M"]]["b"]
    what = _tight(key, numbers, size, numbers["M"], float(b))
    return f"{name}: {key} leaves less than {b} mm {what} {page}" if what else ""


def problem(typ, rest):
    """Why the code is not made here, or "" when it is; None when it is not written as a code. generator.rhai gives the same words."""
    if not (got := split_code(rest)):
        return None
    size, letters, values = got
    page, name = f"(2019 US catalog p.{TYPES[typ]['page']})", f"{typ}-A{rest}"
    return _range_problem(name, size, page) or _alteration_problem(typ, name, size, letters, values, page)


def parse(code: str, **opts) -> SlideBlock:
    if opts:
        raise ValueError(f"{NAME}s have no order options")
    text = code.strip()
    if not (match := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = match[1].upper(), match[2].upper()
    lead = f"{typ}-A"

    def read_code(whole):
        """`whole` is the type, the letter A and the rest; the first two are known and never change."""
        message = problem(typ, whole[len(lead):]) if whole.startswith(lead) else None
        if message is None:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        if message:
            raise ValueError(message)
        return _part(typ, whole[len(lead):])

    return hyphen.parse(lead + rest, read_code, NotPrinted)


def _part(typ, rest):
    size, letters, values = split_code(rest)
    row = TYPES[typ]
    code = f"{typ}-" + "-".join(f"{k}{shown(v)}" for k, v in [*size.items(), *((k, values[k]) for k in letters)])
    return SlideBlock(code=code, part_type=typ, **{k.lower(): float(v) for k, v in size.items()}, alteration=letters[0] if letters else "",
                      values={k: float(v) for k, v in values.items()}, page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SLI-A120-B50-C20-T10-L100", "SLI-A120-B50-C20-T10-L100-SS15-M5"]:
        print(parse(c))
