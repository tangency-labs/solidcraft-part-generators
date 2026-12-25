"""MISUMI metal washers with screw holes (WBAB types): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2319 "Metal Washers, With Screw Holes".
Codes: <type><D>-V<V>-Q<Q>-T<T>, with -FC<depth> for a blind hole V. Public catalog page only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI washer with screw holes"
PAGE = "(2019 US catalog p.2319)"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
FORMS = _load("forms.csv")
FIELDS = {k: r["items"] for k, r in _load("fields.csv").items()}
SIZES = _load("sizes.csv")
LIMITS = {k: float(r["value"]) for k, r in _load("limits.csv").items()}
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}

TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})[ \-_/.]?(.*)$", re.I)
NUMBER = re.compile(r"^(?:0|[1-9][0-9]{0,3})(?:\.[0-9]{1,3})?$")
WORD = re.compile(r"^[A-Z][A-Z0-9.]*$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Washer:
    code: str
    part_type: str
    d: float                # outside diameter
    v: float                # diameter of the center hole
    q: float                # pitch circle of the screw holes
    t: float                # thickness
    hole: float             # d, diameter of the screw holes
    screw: str
    centers: tuple          # (x, y) of each screw hole
    fc: float               # depth of a blind center hole; 0 when it goes through
    material: str
    surface: str
    page: str = "2319"
    source: str = "S1"


def shown(value):
    return f"{float(value):g}"


def on_step(value, step):
    q = value / step
    return abs(q - round(q)) < 1e-6


def words(spec):
    """`10:20:0.5|21:100:1` as a reader sees it: 10 to 20 in 0.5 mm steps, 21 to 100 in 1 mm steps."""
    out = []
    for item in spec.split("|"):
        ends = item.split(":")
        out.append(item if len(ends) == 1 else f"{ends[0]} to {ends[1]} in {ends[2]} mm steps")
    return ", ".join(out)


def in_spec(spec, value):
    for item in spec.split("|"):
        ends = [float(e) for e in item.split(":")]
        if len(ends) == 1 and value == ends[0]:
            return True
        if len(ends) == 3 and ends[0] <= value <= ends[1] and on_step(value, ends[2]):
            return True
    return False


def spec_problem(name, what, text, spec, place=""):
    if in_spec(spec, float(text)):
        return ""
    return f"{name}: {what} {text} is not listed{place} {PAGE}; listed: {words(spec)}"


def tags_of(typ):
    return FORMS[TYPES[typ]["form"]]["tags"].split("|")


def prefix(typ):
    """What stands in front of the numbers: `WZAB` for WZAB10-6, `FWZAC-` for FWZAC-D25-..."""
    return typ + ("-" if tags_of(typ)[0] else "")


def split_code(typ, rest):
    """(the numbers as text, alterations joined with a hyphen) of what follows the type; None when it is not written this way."""
    tags, parts = tags_of(typ), rest.split("-")
    if len(parts) < len(tags) or not all(WORD.match(p) for p in parts[len(tags):]):
        return None
    if not all(p.startswith(t) and NUMBER.match(p[len(t):]) for t, p in zip(tags, parts)):
        return None
    return [p[len(t):] for t, p in zip(tags, parts)], "-".join(parts[len(tags):])


def _size_problem(typ, name, numbers):
    if found := spec_problem(name, "D", numbers[0], FIELDS["D"]):
        return found
    d = shown(numbers[0])
    row = SIZES[d]
    if found := spec_problem(name, "V", numbers[1], row["v"], f" for D {d}") or spec_problem(name, "Q", numbers[2], row["q"], f" for D {d}"):
        return found
    if found := spec_problem(name, "T", numbers[3], FIELDS["T"]):
        return found
    least = float(numbers[1]) + float(row["hole"]) + LIMITS["gap"]
    if float(numbers[2]) < least:
        return f"{name}: Q must be V + d + 4 or more, {shown(least)} mm {PAGE}; d is {row['hole']} for D {d}"
    if float(numbers[3]) < float(TYPES[typ]["t_min"]):
        return f"{name}: T must be {TYPES[typ]['t_min']} mm or more for {typ} {PAGE}"
    return ""


def blind(alt):
    """The depth of FC3 as text, "" when it is another word."""
    size = alt.removeprefix("FC")
    return size if size != alt and NUMBER.match(size) else ""


def _alteration_problem(name, numbers, alt):
    if alt == "":
        return ""
    if alt == "FC":
        return f"{name}: FC is written with its depth, as in FC3 {PAGE}"
    if not blind(alt):
        return f"{name}: the alteration {alt} is not printed for this type {PAGE}; printed: FC"
    if float(numbers[1]) < LIMITS["fc_v_min"]:
        return f"{name}: FC needs V {shown(LIMITS['fc_v_min'])} or more {PAGE}"
    depth, deepest = float(blind(alt)), float(numbers[3]) - LIMITS["fc_floor"]
    if deepest < LIMITS["fc_min"]:
        return f"{name}: FC needs T {shown(LIMITS['fc_min'] + LIMITS['fc_floor'])} or more {PAGE}"
    if not (LIMITS["fc_min"] <= depth <= deepest and on_step(depth, 1)):
        return f"{name}: FC must be {shown(LIMITS['fc_min'])} to {shown(deepest)} mm in 1 mm steps for T {shown(numbers[3])} {PAGE}"
    return ""


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does; None when it is not written as a code. generator.rhai gives the same words."""
    got = split_code(typ, rest)
    if got is None:
        return None
    (numbers, alt), name = got, prefix(typ) + rest
    return _size_problem(typ, name, numbers) or _alteration_problem(name, numbers, alt)


def parse(code: str, **opts) -> Washer:
    if opts:
        raise ValueError("MISUMI washers with screw holes have no order options")
    if not (match := TYPE.match(code.strip())):
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, rest = match[1].upper(), match[2].upper()
    lead = prefix(typ)

    def read_code(whole):
        """`whole` is the type and the rest; the type is known and never changes."""
        message = problem(typ, whole[len(lead):]) if whole.startswith(lead) else None
        if message is None:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code; written as in {FORMS[TYPES[typ]['form']]['example']}")
        if message:
            raise ValueError(message)
        return _part(typ, *split_code(typ, whole[len(lead):]))

    return hyphen.parse(lead + rest, read_code, NotPrinted)


def canonical(typ, numbers, alt):
    return prefix(typ) + "-".join(t + shown(n) for t, n in zip(tags_of(typ), numbers)) + (f"-{alt}" if alt else "")


def _part(typ, numbers, alt):
    info, row, depth = TYPES[typ], SIZES[shown(numbers[0])], blind(alt)
    alt = "FC" + shown(depth) if depth else ""
    d, v, q, t = map(float, numbers)
    count = int(DRAWING["holes"])
    angles = [math.radians(DRAWING["first"] + i * 360 / count) for i in range(count)]
    return Washer(code=canonical(typ, numbers, alt), part_type=typ, d=d, v=v, q=q, t=t, hole=float(row["hole"]), screw=row["screw"],
                  centers=tuple((q / 2 * math.cos(a), q / 2 * math.sin(a)) for a in angles), fc=float(depth or 0), material=info["material"], surface=info["surface"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["WBAB30-V8-Q18-T3", "WBAS40-V10-Q25-T10-FC3"]:
        print(parse(c))
