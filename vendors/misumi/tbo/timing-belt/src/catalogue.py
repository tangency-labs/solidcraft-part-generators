"""MISUMI open end belts TBOG, TBO, HTBOG, HTBO, PTBOG, TTBO and long joint-machined belts LTBJ, LTBN, LTBR: ordering-code parser
and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1444 (long belts) and p.1445
(open end belts). Code: <type>-<belt type><width code>-<teeth>, for example TBO-H100-1100 or LTBJ-AT5150-800. The overall length is
the teeth times the pitch. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI open end or long timing belt"
PAGES = {"open": "1445", "long": "1444"}


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
PROFILES = _load("profiles.csv")
WIDTHS = _load("widths.csv")

_ALL = "|".join(sorted(TYPES, key=len, reverse=True))
# SolidCraft takes one separator between two fields, and ignores case.
START = re.compile(rf"^({_ALL})[ \-_/.]?(.*)$", re.I)
REST = re.compile(r"^(XL|L|H|S3M|S5M|S8M|P5M|P8M|T5|T10|AT5|AT10)([0-9]{3})-([1-9][0-9]{0,4})$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Belt:
    code: str
    maker: str
    series: str             # open or long
    belt: str
    width_code: str
    width: float
    teeth: int
    pitch: float
    length: float
    H: float
    material: str
    page: str
    source: str = "S1"


def widths_of(belt, column):
    """The width codes of a belt type in one column of the tables (rubber, polyurethane or long), as printed."""
    return [r["code"] for r in WIDTHS.values() if r["belt"] == belt and r[column] == "yes"]


def listed_widths(belt, series):
    columns = ("long",) if series == "long" else ("rubber", "polyurethane")
    return [r["code"] for r in WIDTHS.values() if r["belt"] == belt and any(r[c] == "yes" for c in columns)]


def reason(maker, belt, width, teeth):
    """Why the catalog does not offer the belt, or "" when it does. The design's generator.rhai gives the same words."""
    kind = TYPES[maker]
    series, column = kind["series"], kind["column"]
    name = f"{maker}-{belt}{width}-{teeth}"
    page = f"(2019 US catalog p.{PAGES[series]})"
    belts = kind["belts"].split("|")
    if belt not in belts:
        message = f"{name}: {maker} is not offered for {belt} {page}; offered: {', '.join(belts)}"
        if maker == "LTBR" and belt == "H":
            message += ". The part number example LTBR-H200-300 on that page disagrees with the table, which prints no dot for it"
        return message
    listed = listed_widths(belt, series)
    if width not in listed:
        return f"{name}: {belt} has no width {width} {page}; listed: {', '.join(listed)}"
    if width not in widths_of(belt, column):
        message = (f"{name}: the page prints no {column} tension for {belt}{width}, only a dash, and nothing else on it shows that "
                   f"width in {column}, so it is not offered {page}")
        if column == "rubber" and belt == "H":
            message += "; it prints a rubber unit mass for H, but no rubber width"
        return message
    row = PROFILES[f"{series}-{belt}"]
    if not int(row["teeth_min"]) <= int(teeth) <= int(row["teeth_max"]):
        return f"{name}: {belt} takes {row['teeth_min']} to {row['teeth_max']} teeth {page}"
    return ""


def problem(maker, rest):
    """reason(), with the type of the same material that does offer the belt. None when the text is not written as a code."""
    got = REST.match(rest)
    if not got:
        return None
    belt, width, teeth = got.groups()
    message = reason(maker, belt, width, teeth)
    if message and belt not in TYPES[maker]["belts"].split("|"):
        for other in filter(None, TYPES[maker]["siblings"].split("|")):
            if not reason(other, belt, width, teeth):
                return f"{message}; did you mean {other}-{rest}?"
    return message


def parse(code: str, **opts) -> Belt:
    if opts:
        raise ValueError("MISUMI open end and long timing belts have no order options")
    if not (match := START.match(code.strip())):
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    maker, rest = match[1].upper(), match[2].upper()
    written = code.strip().upper()
    # the hyphen after the type: a code written without it is answered with the code it stands for
    spaced = written[len(maker):][:1] == "-"
    message = problem(maker, rest) if spaced else None
    if message is None:
        whole = written if spaced else maker + rest
        codes = []
        for at in range(len(maker), len(whole)):
            candidate = whole[:at] + "-" + whole[at:]
            tail = candidate[len(maker) + 1:]
            if "-" not in (whole[at - 1], whole[at]) and candidate.startswith(maker + "-") and problem(maker, tail) == "":
                codes.append(candidate)
        if codes:
            raise NotPrinted(hyphen.message(whole, codes))
        raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
    if message:
        raise ValueError(message)
    belt, width, teeth = REST.match(rest).groups()
    kind = TYPES[maker]
    row = PROFILES[f"{kind['series']}-{belt}"]
    H = row["H_pu"] if kind["column"] == "polyurethane" and row["H_pu"] else row["H"]
    return Belt(code=f"{maker}-{rest}", maker=maker, series=kind["series"], belt=belt, width_code=width,
                width=float(WIDTHS[belt + width]["width_mm"]), teeth=int(teeth), pitch=float(row["pitch"]),
                length=round(int(teeth) * float(row["pitch"]), 3), H=float(H), material=kind["material"], page=PAGES[kind["series"]])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["TBO-H100-1100", "LTBJ-AT5150-800"]:
        print(parse(c))
