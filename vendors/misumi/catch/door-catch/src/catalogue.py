"""MISUMI door catches MGCC, MGCCU and JMCG: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.3270. Code: <type><No.>, for example
MGCC3 or JMCG2B. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI MGCC, MGCCU and JMCG door catches"
FAMILIES = {"MGCC": "mgcc", "MGCCU": "mgccu", "JMCG": "jmcg"}


def _load(name):
    return {r["key"]: {k: num(v) if k not in ("key", "color") else v for k, v in r.items()} for r in read_csv(DATA / name)}


TABLES = {family: _load(family + ".csv") for family in FAMILIES.values()}
NEAR = {r["key"]: r["answer"] for r in read_csv(DATA / "near.csv")}
APPEARANCE = {r["key"]: float(r["value"]) for r in read_csv(DATA / "appearance.csv")}
# SolidCraft takes one separator between the type and the No., and ignores case.
CODE = re.compile(r"^(MGCCU|MGCC|JMCG)(?:[ \-_/.](?=[0-9]))?([0-9][0-9A-Z]{0,19})$", re.I | re.A)


def offered(typ):
    return [key[len(typ):] for key in TABLES[FAMILIES[typ]]]


@dataclass
class Catch:
    code: str
    family: str
    size: dict
    page: str = "3270"
    source: str = "S1"

    @property
    def design(self):
        return self.family + "-catch"

    @property
    def bodies(self):
        return ("Female side", "Male side") if self.family == "jmcg" else ("Catch body", "Catch plate")


def parse(code: str) -> Catch:
    text = code.strip()
    found = CODE.match(text)
    if not found:
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    typ, no = found.group(1).upper(), found.group(2).upper()
    code = typ + no
    if code in NEAR:
        raise ValueError(f"{code}: {NEAR[code]} (2019 US catalog p.3270)")
    family = FAMILIES[typ]
    if code not in TABLES[family]:
        raise ValueError(f"{code}: No. {no} is not offered for {typ} (2019 US catalog p.3270); offered: {', '.join(offered(typ))}")
    return Catch(code, family, TABLES[family][code])
