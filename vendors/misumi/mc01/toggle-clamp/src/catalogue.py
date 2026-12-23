"""MISUMI toggle clamps MC01, MC01H and MC04: ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1780-1781 (horizontal handle,
flange base, standard and high arm); S2, p.1790-1791 (vertical handle: long arm on a straight base, and flange base). Code: <type>-<No.>,
for example MC01-S3, MC01H-4 or MC04-2LS. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI MC01, MC01H and MC04 toggle clamps"
PAGES = "2019 US catalog p.1780-1781 and p.1790-1791"
TEXT = ("key", "holes", "tip", "thread", "material", "source", "status", "scaled", "reference", "style")


def _load(name):
    return {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


FLANGE = _load("flange.csv")
STRAIGHT = _load("straight.csv")
NEAR = {r["key"]: r["answer"] for r in read_csv(DATA / "near.csv")}
# SolidCraft ignores case and takes one separator between the parts of a code.
CODE = re.compile(r"^(MC01H|MC01|MC04)(?:[ \-_/.](?=[0-9A-Z]))?([0-9A-Z]{1,6})$", re.I | re.A)


def offered(typ):
    return [key for table in (FLANGE, STRAIGHT) for key in table if key.startswith(typ + "-")]


@dataclass
class Clamp:
    code: str
    size: dict
    straight: bool

    @property
    def design(self):
        return "mc01-straight-clamp" if self.straight else "mc01-flange-clamp"

    @property
    def page(self):
        return self.size["page"]

    @property
    def source(self):
        return self.size["source"]


def parse(code: str) -> Clamp:
    text = code.strip()
    found = CODE.match(text)
    if not found:
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    typ, no = found.group(1).upper(), found.group(2).upper()
    code = f"{typ}-{no}"
    if code in FLANGE:
        return Clamp(code, FLANGE[code], False)
    if code in STRAIGHT:
        return Clamp(code, STRAIGHT[code], True)
    if code in NEAR:
        raise ValueError(f"{code}: {NEAR[code]} ({PAGES})")
    raise ValueError(f"{code}: not offered ({PAGES}); offered for {typ}: {', '.join(offered(typ))}")
