"""MISUMI blind, post-assembly and free angle brackets for HFS5: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.2704 and 2705.
data/<shape>.csv holds printed values, data/<shape>-scaled.csv values scaled from the drawings, data/chosen.csv values the page
does not give at all. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI HBLBS5 family of blind, post-assembly and free angle brackets"
SHAPE = {"hblbs-blind": "blind", "hblbs-sheet": "sheet", "hblbs-post": "post", "hblbs-pivot": "pivot"}
DESIGN_NAME = {"hblbs-blind": "MISUMI blind brackets for HFS5", "hblbs-sheet": "MISUMI sheet metal blind bracket for HFS5",
               "hblbs-post": "MISUMI post-assembly insertion blind bracket for HFS5", "hblbs-pivot": "MISUMI free angle brackets for HFS5"}


def _load(name, key="key"):
    return {r[key]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
CHOSEN = {k: r["value"] for k, r in _load("chosen.csv", "name").items()}
TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:([ \-_/.])(?=[A-Z0-9]))?([A-Z0-9][A-Z0-9\-]*)?$", re.I)


@dataclass
class Bracket:
    code: str
    part_type: str
    design: str
    config: str
    values: dict
    material: str
    surface: str
    mass_g: float
    screw: str
    page: str
    source: str


def values(design, config):
    """The dimensions of one shape: printed, scaled and chosen values together."""
    shape = SHAPE[design]
    out = {}
    for name in [shape, shape + "-scaled"] + (["blind-thickness"] if shape == "blind" else []):
        row = _load(name + ".csv")[config]
        out.update({k: v for k, v in row.items() if k not in ("key", "source", "page", "status")})
    out.update(CHOSEN)
    return out


def problem(typ, alt):
    """Why the code is not made, or "" when it is. The generator.rhai files give the same words."""
    kind = TYPES[typ]
    name = typ + (f"-{alt}" if alt else "")
    page = f"(2019 US catalog p.{kind['page']})"
    if not kind["config"]:
        return (f"{name}: not made. The page's two views of {typ} put the anti-spin boss on opposite sides of the part, "
                f"so its side is not known {page}")
    if not alt:
        return ""
    if not kind["sets"]:
        return f"{name}: no alteration is printed for {typ} {page}"
    if alt in ("SET", "SET3"):
        meant = typ + ("-SET1" if alt == "SET" else "-SET2")
        return f"{name}: {alt} is printed for HBLTBBN20 only; did you mean {meant}? {page}"
    if alt not in str(kind["sets"]).split("|"):
        return f"{name}: alteration {alt} is not printed; printed: {', '.join(str(kind['sets']).split('|'))} {page}"
    return ""


def parse(code: str, **opts) -> Bracket:
    if opts:
        raise ValueError("MISUMI HBLBS5 family brackets have no order options")
    text = code.strip().upper()
    if not (m := TYPE.match(text)):
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    typ, separator, rest = m[1], m[2], m[3] or ""
    kind = TYPES[typ]
    if rest and not separator:
        if not problem(typ, rest):
            raise ValueError(f"{typ}{rest}: did you mean {typ}-{rest}?")
        raise ValueError(f"`{typ}{rest}` is not a {DESIGN_NAME[kind['design']]} ordering code")
    if message := problem(typ, rest):
        raise ValueError(message)
    return Bracket(code=typ + (f"-{rest}" if rest else ""), part_type=typ, design=kind["design"], config=kind["config"],
                   values=values(kind["design"], kind["config"]), material=kind["material"], surface=kind["surface"],
                   mass_g=kind["mass_g"], screw=kind["screw"], page=str(kind["page"]), source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HBLBS5", "HBLTBA20-SET1"]:
        print(parse(c))
