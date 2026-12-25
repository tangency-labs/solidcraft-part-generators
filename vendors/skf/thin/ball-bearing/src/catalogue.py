"""SKF thin section deep groove ball bearings 618 and 619: ordering-code parser and catalog dimensions.

Every number is in data/*.csv, each row citing sources.toml. Source S1: SKF catalog "Rolling bearings", PUB BU/P1 17000/1 EN, October 2018,
product table 1.1 (printed pp.260-307). The designation stands on the left page of a spread, the ring sizes on the right page.
Public catalog pages only; no SKF CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
ROWS = read_csv(DATA / "bearings.csv")          # one per printed line; each is a configuration row of the design
SERIES = {r["key"]: r for r in read_csv(DATA / "series.csv")}
NOT_MADE = {r["key"]: r for r in read_csv(DATA / "not_made.csv")}      # printed in the same table and refused, with the reason
LETTERS = ("d", "D", "B", "d1", "d2", "D1", "D2", "r")
# The same spellings as the design's template: at most one separator between two parts.
CODE = re.compile(r"^(?P<series>618|619)(?:(?P<slash>/)|[ \-_.])?(?P<bore>[A-Z0-9]{1,12})(?:[ \-_./]?(?P<tail>[A-Z0-9]{1,12}))?(?:[ \-_./]?(?P<extra>[A-Z0-9]{1,12}))?$", re.I | re.A)


def _designations():
    """Every printed designation: {key: (as printed, its data row)}."""
    out = {}
    for row in ROWS:
        out[row["key"]] = (row["designation"], row)
    return out


BEARINGS = _designations()


def _sizes():
    """{size: its page, the designations made here and all the printed ones}."""
    out = {}
    for name, row in BEARINGS.values():
        size = out.setdefault(row["size"], {"page": row["page"], "made": [], "printed": []})
        size["made"].append(name)
        size["printed"].append(name)
    for row in NOT_MADE.values():
        if row["size"]:
            out.setdefault(row["size"], {"page": row["page"], "made": [], "printed": []})["printed"].append(row["designation"])
    return {key: {"page": size["page"], "made": ", ".join(size["made"]), "printed": ", ".join(size["printed"])} for key, size in out.items()}


SIZES = _sizes()


def made_in(series):
    """The sizes of one series made here, as one text; three or more consecutive numbers as a range (a table cell holds 512 characters)."""
    runs = []
    for size in dict.fromkeys(row["size"] for row in ROWS if row["series"] == series):
        head, _, number = size.rpartition("/")
        if runs and runs[-1][0] == head and int(number) == runs[-1][-1] + 1:
            runs[-1].append(int(number))
        else:
            runs.append([head, int(number)])
    out = []
    for head, *numbers in runs:
        names = [f"{head}/{n}" if head else str(n) for n in numbers]
        out += [f"{names[0]} to {names[-1]}"] if len(names) > 2 else names
    return ", ".join(out)


@dataclass
class Bearing:
    code: str                   # the designation as SKF prints it
    key: str
    row: str                    # the configuration row of the design
    values: dict                # printed letter -> millimeters; None where the table prints a dash
    capped: bool                # shields or seals on both sides
    page: str                   # designation, d, D and width
    dim_page: str               # ring sizes and corners
    source: str


def size_of(head: str) -> str:
    """The longest printed size that `head` starts with; "" when there is none. What follows a size is a suffix: a letter, or 2Z, 2RS ..."""
    for n in range(len(head), 2, -1):
        rest = head[n:]
        if head[:n] in SIZES and (not rest or not rest[0].isdigit() or rest[:2] in ("2R", "2Z")):
            return head[:n]
    return ""


def _no_size(head, series):
    return f"{head}: not a size made here of SKF series {SERIES[series]['label']} (catalog pp.{SERIES[series]['pages']}); made: {made_in(series)}"


def _no_designation(key, size):
    found = SIZES[size]
    text = f"{key} is no designation the SKF catalog prints; size {size} (p.{found['page']}) is printed as {found['printed']}"
    if not found["made"]:
        return text + "; none of them is made here"
    return text if found["made"] == found["printed"] else f"{text}; made here: {found['made']}"


def _not_made(key, size):
    row, made = NOT_MADE[key], SIZES[size]["made"]
    text = f"{row['designation']} (SKF catalog p.{row['page']}) is not made: {row['reason']}"
    return f"{text}; made in this size: {made}" if made else text


def parse(code: str, **opts) -> Bearing:
    if opts:
        raise ValueError("these bearings have no order options")
    m = CODE.match(code.strip())
    if not m:
        raise ValueError(f"{code!r} is not a code of the SKF thin section ball bearing series 618 or 619; expected e.g. 61804, 61804-2RS1, 61902-2Z or 618/500MA")
    series = m["series"]
    head = series + ("/" if m["slash"] else "") + m["bore"].upper()
    size = size_of(head)
    if not size:
        raise ValueError(_no_size(head, series))
    suffix = head[len(size):] + (m["tail"] or "").upper() + (m["extra"] or "").upper()
    key = f"{size}-{suffix}" if suffix else size
    if key not in BEARINGS:
        if key in NOT_MADE:
            raise ValueError(_not_made(key, size))
        raise ValueError(_no_designation(key, size))
    name, row = BEARINGS[key]
    return Bearing(code=name, key=key, row=row["key"].replace("/", "-"), values={letter: num(row[letter]) for letter in LETTERS},
                   capped=row["capped"] == "yes", page=row["page"], dim_page=row["dim_page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["61804-2RS1", "61902-2Z", "618/500MA"]:
        print(parse(c))
