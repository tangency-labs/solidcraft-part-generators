"""MISUMI gas springs HFGSS and FRGSS and the brackets HFBRA and HFBRB: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2560. Codes: HFGSS-<tip>-<stroke>-N<force>,
FRGSS-<tip>-<stroke>-<force>, HFBRA, HFBRB. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI HFGSS and FRGSS gas springs and HFGSS brackets"
TIPS = {"HFGSS": "ABC", "FRGSS": "AB"}
TEXT = ("key", "forces", "source", "page", "status")


def _load(name):
    return {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


STROKES = {series: _load(series.lower() + ".csv") for series in TIPS}
SPRING = _load("spring.csv")
TIP = {f"{series}-{tip}": _load(f"tip-{series.lower()}-{tip.lower()}.csv")[f"{series}-{tip}"] for series, tips in TIPS.items() for tip in tips}
BRACKETS = {name: _load(name.lower() + ".csv")[name] for name in ("HFBRA", "HFBRB")}
APPEARANCE = {r["key"]: float(r["value"]) for r in read_csv(DATA / "appearance.csv")}
CODE = re.compile(r"^(HFGSS|FRGSS)-([A-C])-([0-9]{1,4})-(N?)([0-9]{1,5})$", re.I | re.A)


def forces(stroke):
    return [int(f) for f in STROKES["FRGSS"][str(stroke)]["forces"].split()]


@dataclass
class Part:
    code: str
    design: str
    series: str                    # HFGSS, FRGSS, HFBRA or HFBRB
    size: dict
    tip: str = ""
    stroke: int = 0
    force: int = 0
    page: str = "2560"
    source: str = "S1"

    @property
    def bodies(self):
        if not self.tip:
            return ("Bracket",)
        return ("Rod", "Cylinder", "Rod end tip", "Cylinder end tip")


def parse(code: str) -> Part:
    text = code.strip()
    if text.upper() in BRACKETS:
        name = text.upper()
        return Part(name, name.lower(), name, dict(BRACKETS[name]))
    found = CODE.match(text)
    if not found or found.group(2).upper() not in TIPS[found.group(1).upper()]:
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    series, tip = found.group(1).upper(), found.group(2).upper()
    stroke, mark, force = int(found.group(3)), found.group(4).upper(), int(found.group(5))
    code = f"{series}-{tip}-{stroke}-{mark}{force}"
    if str(stroke) not in STROKES[series]:
        raise ValueError(f"{code}: stroke {stroke} is not offered for {series} (2019 US catalog p.2560); offered: "
                         f"{', '.join(STROKES[series])}")
    if series == "HFGSS":
        if not mark:
            raise ValueError(f"{code}: the HFGSS force is written with N; write HFGSS-{tip}-{stroke}-N{force} (2019 US catalog p.2560)")
        if force < 20 or force > 400 or force % 10:
            raise ValueError(f"{code}: the HFGSS gas reaction force is 20 to 400 N in 10 N steps (2019 US catalog p.2560)")
    else:
        if mark:
            raise ValueError(f"{code}: the FRGSS force is written without N; write FRGSS-{tip}-{stroke}-{force} (2019 US catalog p.2560)")
        if force not in forces(stroke):
            raise ValueError(f"{code}: {force} N is not offered for FRGSS stroke {stroke} (2019 US catalog p.2560); offered: "
                             f"{STROKES[series][str(stroke)]['forces']}")
    size = {**SPRING[series], **TIP[f"{series}-{tip}"], **STROKES[series][str(stroke)]}
    if series == "HFGSS":
        size["body_l"] = size["lmax"] - stroke                              # "(L-Stroke)" on the drawing
    return Part(code, f"{series}-{tip}".lower(), series, size, tip, stroke, force)
