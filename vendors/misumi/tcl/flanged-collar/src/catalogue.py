"""MISUMI flanged metal collars (TCLB, FTCLB types): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2330-2331 "Metal Collars, Flanged".
Codes: <type><V>-<D>-<L> and <type>-V<V>-D<D>-H<H>-T<T>-L<L>, the last with one of TCB to TCE, TSA to TSE, VKC, CC<size>. Public catalog page only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI flanged collar"
PAGE = "(2019 US catalog p.2330-2331)"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
FORMS = _load("forms.csv")
FIELDS = {k: r["items"] for k, r in _load("fields.csv").items()}
SIZES = _load("sizes.csv")
RANGES = _load("ranges.csv")
ALTERATIONS = _load("alterations.csv")
LIMITS = {k: float(r["value"]) for k, r in _load("limits.csv").items()}
NOT_DRAWN = re.compile(r"^(?:MC|WMC|VMA?)[0-9.]+$|^SLC$")

TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})[ \-_/.]?(.*)$", re.I)
NUMBER = re.compile(r"^(?:0|[1-9][0-9]{0,3})(?:\.[0-9]{1,3})?$")
WORD = re.compile(r"^[A-Z][A-Z0-9.]*$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Collar:
    code: str
    part_type: str
    v: float                # bore
    d: float                # outside diameter
    h: float                # diameter of the flange
    t: float                # thickness of the flange
    length: float           # L, over everything
    chamfer: float          # CC, on the end away from the flange; 0 without
    alteration: str
    material: str
    surface: str
    hardness: str
    page: str = "2330-2331"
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


def _standard_problem(name, numbers):
    v = shown(numbers[0])
    return (spec_problem(name, "V", numbers[0], FIELDS["std-V"]) or spec_problem(name, "D", numbers[1], SIZES[v]["d"], f" for V {v}")
            or spec_problem(name, "L", numbers[2], SIZES[v]["l"], f" for V {v}"))


def _row(d):
    for key in FIELDS["d_rows"].split("|"):
        if float(RANGES[key]["d_from"]) <= d <= float(RANGES[key]["d_to"]):
            return RANGES[key]


def _wall(rule, row, length):
    """The least D - V: `d` is the rule by D, `l` the one by L, `dl` both."""
    by_length = 2 * LIMITS["wall_short" if length <= LIMITS["l_short"] else "wall_long"]
    by_diameter = float(row["v_gap"])
    return {"l": by_length, "d": by_diameter, "dl": max(by_length, by_diameter)}[rule]


def _configured_problem(typ, name, numbers):
    info = TYPES[typ]
    if found := spec_problem(name, "V", numbers[0], FIELDS["conf-V"]) or spec_problem(name, "D", numbers[1], FIELDS["conf-D"]):
        return found
    v, d, h, t, length = map(float, numbers)
    row, place = _row(d), f" for D {shown(d)}"
    if found := spec_problem(name, "H", numbers[2], row["h"], place):
        return found
    if found := (spec_problem(name, "T", numbers[3], row["t_precision"], place) if info["grade"] == "precision" else spec_problem(name, "T", numbers[3], FIELDS["conf-T"])):
        return found
    if found := spec_problem(name, "L", numbers[4], FIELDS["conf-L"]):
        return found
    margin = float(info["t_margin"])
    if t < margin or t > length - margin + 1e-6:
        return f"{name}: T must be {shown(margin)} mm or more and at most L - {shown(margin)} {PAGE}"
    if h < d + LIMITS["h_over_d"]:
        return f"{name}: H must be D + 2 or more, {shown(d + LIMITS['h_over_d'])} mm {PAGE}"
    widest = d - _wall(info["wall"], row, length)
    if v > widest:
        return f"{name}: V {shown(v)} leaves too little wall {PAGE}; D {shown(d)} with this L takes V up to {shown(widest)}"
    longest = v * LIMITS["l_over_v"]
    if length > longest + 1e-6:
        return f"{name}: L must be at most V x 8, {shown(longest)} mm {PAGE}"
    return ""


def chamfer(alt):
    """The size of CC1.5 as text, "" when it is another word."""
    size = alt.removeprefix("CC")
    return size if size != alt and NUMBER.match(size) else ""


def _bore_problem(name, v, d, length):
    if d < LIMITS["h7_d"] or v < LIMITS["h7_v"]:
        return f"{name}: VKC needs D {shown(LIMITS['h7_d'])} and V {shown(LIMITS['h7_v'])} or more {PAGE}"
    if length > v * LIMITS["h7_l"] + 1e-6:
        return f"{name}: VKC needs L of at most V x 5, {shown(v * LIMITS['h7_l'])} mm {PAGE}"
    gap = float(_row(d)["v_gap_h7"])
    if d - v < gap:
        return f"{name}: VKC needs D - V of {shown(gap)} mm or more for D {shown(d)} {PAGE}"
    return ""


def _alteration_problem(typ, name, numbers, alt):
    if alt == "":
        return ""
    info = TYPES[typ]
    if info["alterations"] == "std":
        return f"{name}: the standard types take no alteration {PAGE}"
    if info["alterations"] != "yes":
        return f"{name}: alterations are not offered for {info['alterations']} collars such as {typ} {PAGE}"
    if "-" in alt:
        return f"{name}: one alteration per code, not {alt}"
    if NOT_DRAWN.match(alt):
        return f"{name}: the alteration {alt} is printed {PAGE} but not drawn here; drawn: CC; without a change of shape: TCB to TCE, TSA to TSE, VKC"
    v, d, h, t, length = map(float, numbers)
    if alt == "VKC":
        return _bore_problem(name, v, d, length)
    if alt in ALTERATIONS:
        grade = ALTERATIONS[alt]["grade"]
        return "" if grade == info["grade"] else f"{name}: {alt} is for the {grade} grade {PAGE}"
    if not chamfer(alt):
        return f"{name}: the alteration {alt} is not printed {PAGE}"
    size, under = float(chamfer(alt)), (d - v) / 2 - LIMITS["cc_wall"]
    if size <= 0 or not on_step(size, .5) or size >= under:
        return f"{name}: CC goes in 0.5 mm steps and stays under (D - V)/2 - {shown(LIMITS['cc_wall'])}, {shown(under)} mm {PAGE}"
    if size >= length - t:
        return f"{name}: CC {shown(size)} does not fit on the {shown(round(length - t, 3))} mm beyond the flange"
    return ""


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does; None when it is not written as a code. generator.rhai gives the same words."""
    got = split_code(typ, rest)
    if got is None:
        return None
    (numbers, alt), name = got, prefix(typ) + rest
    found = _standard_problem(name, numbers) if TYPES[typ]["form"] == "std" else _configured_problem(typ, name, numbers)
    return found or _alteration_problem(typ, name, numbers, alt)


def parse(code: str, **opts) -> Collar:
    if opts:
        raise ValueError("MISUMI flanged collars have no order options")
    if not (match := TYPE.match(code.strip())):
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, rest = match[1].upper(), match[2].upper()
    if typ[:-1] in TYPES and (not rest or rest[0] in " -_/."):       # FTCLAB--... or FTCLAB alone: SolidCraft then reads the shorter type FTCLA
        typ, rest = typ[:-1], code.strip().upper()[len(typ) - 1:]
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
    info, values, size = TYPES[typ], [float(n) for n in numbers], chamfer(alt)
    alt = "CC" + shown(size) if size else alt
    if info["form"] == "std":
        v, d, length = values
        h, t = d + LIMITS["flange_over"], LIMITS["flange_t"]
    else:
        v, d, h, t, length = values
    return Collar(code=canonical(typ, numbers, alt), part_type=typ, v=v, d=d, h=h, t=t, length=length, chamfer=float(size or 0), alteration=alt,
                  material=info["material"], surface=info["surface"], hardness=info["hardness"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["TCLB10-20-60", "FTCLB-V10.5-D20-H30-T4-L23.8", "FTCLB-V10.5-D20-H30-T4-L23.8-CC1.5"]:
        print(parse(c))
