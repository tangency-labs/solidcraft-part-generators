"""MISUMI side mounting brackets for stand posts: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2250 (cast types CLTBD and CLTMD, cast
types with dowel holes CLPBD and CLPMD, slotted hole types CLN) and p.2251 (compact types CLC, block types without a flange CLH); S2, p.2409, the
coarse pitch of the threads. Code: <type><D>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI side mounting brackets for stands"
CAST, DOWEL, SLOTTED, COMPACT, BLOCK = DESIGNS = ("cltbd-cast", "cltbd-dowel", "cltbd-slotted", "cltbd-compact", "cltbd-block")


def _load(name, key="key"):
    return {str(r[key]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
NOT_PRINTED = _load("not-printed-types.csv")
REFUSED = _load("refused.csv")
SIZES = {CAST: _load("cast-sizes.csv", "D"), DOWEL: _load("cast-sizes.csv", "D"), SLOTTED: _load("slotted-sizes.csv", "D"),
         COMPACT: _load("compact-sizes.csv", "D"), BLOCK: _load("block-sizes.csv", "D")}
SCALED = {CAST: _load("cast-relief.csv", "D"), DOWEL: _load("dowel-relief.csv", "D"), BLOCK: _load("block-threads.csv", "D")}
THREADS = _load("threads.csv")
PINS = {k: r["pins"] for k, r in _load("dowel-pins.csv", "D").items()}
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
CASTING = [{k: num(v) for k, v in r.items()} for r in read_csv(DATA / "casting-tolerance.csv")]
DRAWN = {}
for _row in read_csv(DATA / "drawn-lengths.csv"):
    DRAWN.setdefault(_row["figure"], {})[_row["letter"]] = float(_row["points"])

# SolidCraft takes one separator between the type and D, and ignores case.
TYPE = re.compile(rf"^({'|'.join(sorted([*TYPES, *NOT_PRINTED], key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$")


@dataclass(frozen=True)
class Bracket:
    code: str
    part_type: str
    design: str
    size: str
    spec: dict              # the printed row of this D
    kind: dict              # the printed row of this type
    scaled: dict            # sizes scaled from the drawing, never checked

    @property
    def flanged(self): return self.design != BLOCK
    @property
    def cast(self): return self.design in (CAST, DOWEL)


def scale(figure, target, row):
    """(value, letter): a drawn length without a number, scaled by every printed length of its direction in the same figure; the smallest result,
    rounded down to 0.1 mm, and the letter that gives it. data/cast-relief.csv, dowel-relief.csv and block-threads.csv hold the results."""
    drawn = DRAWN[figure]
    results = {k: drawn[target] / length * row[k] for k, length in drawn.items() if k in row}
    letter = min(results, key=results.get)
    return math.floor(results[letter] * 10 + 1e-9) / 10, letter


def casting_tolerance(size):
    """The printed plus-minus of a cast size (class CT12), or None."""
    return next((r["plus_minus"] for r in CASTING if r["over"] <= size <= r["up_to"]), None)


def page(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def offered(typ):
    return str(TYPES[typ]["sizes"]).split("|")


def makers(design, size):
    """The types that offer this D: of the design itself, or of the cast types without dowel holes where the dowel types stop."""
    own = [k for k, t in TYPES.items() if t["design"] == design and size in offered(k)]
    return own or [k for k, t in TYPES.items() if t["design"] == CAST and size in offered(k)]


def problem(typ, size):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name, design = typ + size, TYPES[typ]["design"]
    if size in offered(typ):
        return ""
    if size not in SIZES[design]:
        return f"{name}: D {size} mm is not listed for {typ} {page(typ)}; listed: {', '.join(offered(typ))}"
    others = ", ".join(makers(design, size))
    if name in REFUSED:
        return f"{name}: {REFUSED[name]['reason']} {page(typ)}; offered in D {size}: {others}"
    return f"{name}: D {size} mm is not offered for {typ} {page(typ)}, only {', '.join(offered(typ))}; offered in D {size}: {others}"


def parse(code: str, **opts) -> Bracket:
    if opts:
        raise ValueError("MISUMI side mounting brackets for stands have no order options")
    text = code.strip().upper()
    m = TYPE.match(text) if code.isascii() else None
    if not m:
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    typ, rest = m.groups()
    unlisted = typ if typ in NOT_PRINTED else typ + rest[0] if typ + rest[0] in NOT_PRINTED else ""
    if unlisted:
        row = NOT_PRINTED[unlisted]
        raise ValueError(f"{unlisted} is not a printed type: {row['reason']}; nearest: {row['nearest']} (2019 US catalog p.{row['page']})")
    if not re.fullmatch("[0-9]+", rest):
        raise ValueError(f"{typ}{rest}: expected a code like {typ}{offered(typ)[0]}: the type and D, nothing else, as printed {page(typ)}")
    if message := problem(typ, rest):
        raise ValueError(message)
    design = TYPES[typ]["design"]
    return Bracket(code=typ + rest, part_type=typ, design=design, size=rest, spec=SIZES[design][rest], kind=TYPES[typ],
                   scaled=SCALED.get(design, {}).get(rest, {}))
