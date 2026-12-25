"""HIWIN FSW ball screws, ground single nut with round flange and return tubes inside the nut diameter: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, HIWIN "Ballscrews Technical Information", form S99TE22-2009, printed
pages 58-60 (nut table and drawing), 39 (nomenclature), 15 (accuracy) and 36 (longest shafts).
Code: R<diameter>-<lead and turns>-FSW for the nut alone, and -<thread length>-<total length>-<accuracy> after it for the nut on its shaft;
1R is the same single start screw. The axis is X, x = 0 is the flange face or, with a shaft, the left end of the shaft; the barrel runs to +X and the oil hole points to +Z.
Public catalog pages only; no HIWIN CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "HIWIN FSW ball screws"
EXAMPLE = "R32-10B2-FSW-800-1000-0.018"
TABLE_PAGES = "58-60"


def _load(name, text=()):
    return {r["key"]: {k: v if k in text else num(v) for k, v in r.items() if k != "key"} for r in read_csv(DATA / name)}


SIZES = _load("sizes.csv", ("turns", "oil",))
LENGTHS = _load("lengths.csv")
ACCURACY = _load("accuracy.csv")
MARKS = _load("marks.csv")
RULES = {k: r["value"] for k, r in _load("rules.csv").items()}
SCALED = _load("scaled.csv")
OIL = _load("oil.csv", ("designation",))
REFUSED = _load("refused.csv")
ROLLED = _load("rolled.csv")          # models whose rolled nut differs from the ground one

# As SolidCraft reads a code: letter case does not matter, one separator may stand after R and after FSW, the other hyphens are part of it.
SEPARATOR = r"(?:[ \-_/.](?=[A-Z0-9]))?"
CODE = re.compile(r"^(1R|R)" + SEPARATOR + r"(12|14|15|16|20|25|28|32|36|40|45|50|55|60|63|70|80|100)-([A-Z0-9][A-Z0-9.]*)-FSW(?:" + SEPARATOR
                  + r"([A-Z0-9][A-Z0-9.\-]*))?$", re.I | re.A)
WHOLE = re.compile(r"[1-9][0-9]{0,4}")


@dataclass
class BallScrew:
    code: str
    size: str              # diameter, lead and turns as in the table, also the configuration row
    d: int                 # printed nominal diameter, drawn as the outer diameter of the shaft
    lead: float
    turns: str
    nut: dict              # data/sizes.csv
    scaled: dict           # data/scaled.csv
    oil: dict              # data/oil.csv
    length: int            # total length of the shaft, 0 for the nut alone
    thread_l: int          # stated on the part, not drawn
    accuracy: str
    grade: str
    nut_x: float           # left face of the nut
    page: int
    source: str


def at_page(number):
    return f"(HIWIN S99TE22-2009 p.{number})"


def diameter(size):
    return size.split("-")[0]


def offered(d):
    return [k for k in SIZES if diameter(k) == d and k not in REFUSED]


def code_of(start, size, tail=""):
    return f"{start}{size}-FSW" + (f"-{tail}" if tail else "")


def marked(start, size, tail):
    """The refusal of a printed option or note letter: it changes the part and is not modeled."""
    parts = tail.split("-")
    for i, part in enumerate(parts):
        if part in MARKS:
            rest = "-".join(parts[:i] + parts[i + 1:])
            text = f"{code_of(start, size, tail)}: {part}, {MARKS[part]['name']}, is printed {at_page(39)} but not modeled"
            return text + ("" if problem(start, size, rest) else f"; without it: {code_of(start, size, rest)}")
    return ""


def two_nuts(name, size):
    """The refusal of the nut alone when the ground and the rolled screw have different nuts."""
    if size not in ROLLED:
        return ""
    return (f"{name}: two different nuts are printed for model {size}, for ground screws {at_page(SIZES[size]['page'])} and for rolled screws (p.158); "
            "with lengths and a ground accuracy, 0.0035 to 0.018, the code names the ground nut")


def lengths_problem(name, size, parts):
    """What is wrong with <thread length>-<total length>-<accuracy>."""
    d = diameter(size)
    for value, what in zip(parts, ("thread length", "total length")):
        if not WHOLE.fullmatch(value):
            return f"{name}: {what} {value} is not a whole number of millimeters from 1 to 99999 {at_page(39)}"
    thread, total, accuracy = int(parts[0]), int(parts[1]), parts[2]
    if accuracy not in ACCURACY:
        return f"{name}: accuracy {accuracy} is not offered {at_page(15)}; offered: {', '.join(ACCURACY)}"
    if d not in LENGTHS:
        return f"{name}: no longest shaft is printed for diameter {d} {at_page(36)}, so only the nut alone is made: R{size}-FSW"
    if thread > total:
        return f"{name}: thread length {thread} mm is longer than total length {total} mm {at_page(39)}"
    nut = SIZES[size]["nut_l"]
    if thread < nut:
        return f"{name}: thread length {thread} mm is shorter than the nut, {nut} mm {at_page(SIZES[size]['page'])}"
    grade = ACCURACY[accuracy]["grade"]
    most = LENGTHS[d][grade.lower()]
    if total > most:
        return f"{name}: total length {total} mm is above {most} mm, the longest shaft of diameter {d} at {accuracy}, grade {grade} {at_page(36)}"
    if accuracy == "0.023" and size in ROLLED:
        return (f"{name}: 0.023 is printed for ground and for rolled screws {at_page(15)}, and model {size} has another nut as a rolled screw "
                f"(p.158); a ground accuracy, 0.0035 to 0.018, names the nut of p.{SIZES[size]['page']}")
    return ""


def problem(start, size, tail):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = code_of(start, size, tail)
    if size in REFUSED:
        return f"{name}: {REFUSED[size]['reason']}"
    if size not in SIZES:
        d = diameter(size)
        return f"{name}: model {size} is not in the FSW table {at_page(TABLE_PAGES)}; offered for diameter {d}: {', '.join(offered(d)) or 'none'}"
    if not tail:
        return two_nuts(name, size)
    if text := marked(start, size, tail):
        return text
    parts = tail.split("-")
    if len(parts) != 3:
        return (f"{name}: after FSW the code has <thread length>-<total length>-<accuracy>, such as {EXAMPLE}, "
                f"or nothing for the nut alone {at_page(39)}")
    return lengths_problem(name, size, parts)


def parse(code: str, **opts) -> BallScrew:
    if opts:
        raise ValueError("HIWIN ball screws have no order options")
    text = code.strip()
    if not (m := CODE.match(text)):
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    start, size, tail = m[1].upper(), f"{m[2]}-{m[3]}".upper(), (m[4] or "").upper()
    if message := problem(start, size, tail):
        raise ValueError(message)
    row = SIZES[size]
    thread, total, accuracy = tail.split("-") if tail else ("0", "0", "")
    return BallScrew(code=code_of(start, size, tail), size=size, d=row["d"], lead=row["lead"], turns=row["turns"], nut=row,
                     scaled=SCALED[size], oil=OIL[row["oil"]],
                     length=int(total), thread_l=int(thread), accuracy=accuracy, grade=ACCURACY[accuracy]["grade"] if tail else "",
                     nut_x=(int(total) - row["nut_l"]) / 2 if tail else 0.0, page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or [EXAMPLE]:
        print(parse(c))
