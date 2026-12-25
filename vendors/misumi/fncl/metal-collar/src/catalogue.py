"""MISUMI metal collars with configurable dimensions (FNCL, FAC types): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2326-2327 "Metal Collars, Standard / Precision Grade with Configurable Dimensions".
Codes: <type>-V<V>-D<D>-L<L>, with CC, WCC, CV, WCV, AC or WAC (chamfers and tapers) or VKC, DKC, HKC (tolerances). Public catalog page only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI metal collar"
PAGE = "(2019 US catalog p.2326-2327)"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
FORMS = _load("forms.csv")
FIELDS = {k: r["items"] for k, r in _load("fields.csv").items()}
RANGES = _load("ranges.csv")
LIMITS = {k: float(r["value"]) for k, r in _load("limits.csv").items()}
FITS = ("VKC", "DKC", "HKC", "VKC-DKC", "VKC-HKC")
SHAPES = ("WCC", "CC", "WCV", "CV", "WAC", "AC")
NOT_DRAWN = re.compile(r"^(?:MC|WMC|VMA?)[0-9.]+$|^SLC$")
BORE_CHANGE = re.compile(r"^CVE(?:0|[1-9][0-9]{0,3})(?:\.[0-9]{1,3})?$")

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
    length: float           # L
    cut: float              # how far along the axis a chamfer or a taper reaches; 0 without
    drop: float             # how much it changes the radius at the end face
    both: bool              # at both ends (WCC, WCV, WAC) or at the upper end only (CC, CV, AC)
    inside: bool            # on the bore (CV, WCV), not on the outside
    alteration: str
    material: str
    surface: str
    relief: bool            # the page adds a relief to the middle of the bore, drawn at the middle of its printed diameter
    page: str = "2326-2327"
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


def _row(d):
    for key in FIELDS["d_rows"].split("|"):
        if float(RANGES[key]["d_from"]) <= d <= float(RANGES[key]["d_to"]):
            return RANGES[key]


def _wall(rule, row, length):
    """The least D - V: `l` is the rule by L, `dl` that one and the one by D for aluminum alloy and brass."""
    by_length = 2 * LIMITS["wall_short" if length <= LIMITS["l_short"] else "wall_long"]
    return max(by_length, float(row["v_gap"])) if rule == "dl" else by_length


def _size_problem(typ, name, numbers):
    info = TYPES[typ]
    for what, text in zip("VDL", numbers):
        if found := spec_problem(name, what, text, FIELDS[what]):
            return found
    v, d, length = map(float, numbers)
    if d > float(info["d_max"]):
        return f"{name}: {typ} is offered up to D {info['d_max']} only {PAGE}"
    small, large = d <= LIMITS["d_small"] and info["grade"] == "standard", d >= LIMITS["d_large"] and info["long_large"] == "no"
    longest = LIMITS["l_small" if small else "l_long"]
    if length > longest and (small or large):
        return f"{name}: {typ} with D {shown(d)} is offered up to L {shown(longest)} only {PAGE}"
    widest = d - _wall(info["wall"], _row(d), length)
    if v > widest:
        return f"{name}: V {shown(v)} leaves too little wall {PAGE}; D {shown(d)} with this L takes V up to {shown(widest)}"
    longest = v * LIMITS["l_over_v"]
    if length > longest + 1e-6:
        return f"{name}: L must be at most V x 8, {shown(longest)} mm {PAGE}"
    return ""


def _fit_problem(typ, name, v, d, alt):
    bore = alt.startswith("VKC")
    if d < LIMITS["fit_d"] or (bore and v < LIMITS["fit_v"]):
        return f"{name}: VKC needs D {shown(LIMITS['fit_d'])} and V {shown(LIMITS['fit_v'])} or more, DKC and HKC need D {shown(LIMITS['fit_d'])} or more {PAGE}"
    if alt != "VKC" and TYPES[typ]["od_tolerance"] == "no":
        return f"{name}: DKC and HKC are not offered for {typ} {PAGE}"
    gap = float(_row(d)["fit_gap"])
    if d - v < gap:
        return f"{name}: {alt} needs D - V of {shown(gap)} mm or more for D {shown(d)} {PAGE}"
    return ""


def shape_of(alt):
    """(word, size as text, angle as text) of CC1.5, WCC2.5, CV1.5, WCV2.5, AC3.5-Q60 or WAC5-Q30; None when it is none of them."""
    parts = alt.split("-")
    for word in SHAPES:
        size, tapered = parts[0].removeprefix(word), word.endswith("AC")
        if size == parts[0] or not NUMBER.match(size) or len(parts) != (2 if tapered else 1):
            continue
        angle = parts[1].removeprefix("Q") if tapered else "45"
        if not tapered or (angle != parts[1] and NUMBER.match(angle)):
            return word, size, angle
    return None


def _chamfer_problem(name, word, d, wall, size):
    if word.endswith("CV") and d > LIMITS["bore_chamfer_d"]:
        return f"{name}: {word} is offered up to D {shown(LIMITS['bore_chamfer_d'])} only {PAGE}"
    if word.endswith("CV") and size <= LIMITS["bore_chamfer_over"]:
        return f"{name}: {word} must be more than {shown(LIMITS['bore_chamfer_over'])} mm {PAGE}"
    less = LIMITS["chamfer_wall_small" if d <= LIMITS["chamfer_small_d"] else "chamfer_wall_large"]
    under = wall - less
    if size > LIMITS["chamfer_max"] or size >= under - 1e-6:
        return f"{name}: {word} is at most {shown(LIMITS['chamfer_max'])} and stays under (D - V)/2 - {shown(less)}, {shown(under)} mm {PAGE}"
    return ""


def _shape_problem(name, v, d, length, shape):
    word, size, angle = shape
    cut, wall, ends = float(size), (d - v) / 2, 2 if word.startswith("W") else 1
    if cut <= 0 or not on_step(cut, .5):
        return f"{name}: {word} goes in 0.5 mm steps {PAGE}"
    if length - ends * cut < LIMITS["straight_min"] - 1e-6:
        return f"{name}: {word} {shown(cut)} leaves less than {shown(LIMITS['straight_min'])} mm of the length {PAGE}"
    if not word.endswith("AC"):
        return _chamfer_problem(name, word, d, wall, cut)
    if found := spec_problem(name, "Q", angle, FIELDS["Q"]):
        return found
    if wall < math.tan(math.radians(float(angle))) * cut + LIMITS["taper_wall"]:
        return f"{name}: {word} {shown(cut)} at Q {shown(angle)} is too deep {PAGE}; (D - V)/2, {shown(wall)} mm, must be tan Q x {word} + 0.5 or more"
    return ""


def _alteration_problem(typ, name, numbers, alt):
    if alt == "":
        return ""
    v, d, length = map(float, numbers)
    if alt in FITS:
        return _fit_problem(typ, name, v, d, alt)
    if shape := shape_of(alt):
        return _shape_problem(name, v, d, length, shape)
    if NOT_DRAWN.match(alt):
        return f"{name}: the alteration {alt} is printed {PAGE} but not drawn here; made: CC, WCC, CV, WCV, AC, WAC, VKC, DKC, HKC"
    if BORE_CHANGE.match(alt):
        return (f"{name}: the alteration {alt} is printed {PAGE} but not made here: the page prints two step sizes for it "
                "and says neither which V goes with it nor how large it may be")
    return f"{name}: {alt} is not one of the alterations made here: CC1.5, WCC2.5, CV1.5, WCV2.5, AC3.5-Q60, WAC5-Q30, VKC, DKC, HKC, VKC-DKC, VKC-HKC"


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does; None when it is not written as a code. generator.rhai gives the same words."""
    got = split_code(typ, rest)
    if got is None:
        return None
    (numbers, alt), name = got, prefix(typ) + rest
    return _size_problem(typ, name, numbers) or _alteration_problem(typ, name, numbers, alt)


def parse(code: str, **opts) -> Collar:
    if opts:
        raise ValueError("MISUMI metal collars have no order options")
    if not (match := TYPE.match(code.strip())):
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, rest = match[1].upper(), match[2].upper()
    shorter = next((typ[:-n] for n in (1, 2) if typ[:-n] in TYPES), "")
    if shorter and (not rest or rest[0] in " -_/."):       # FNCLBB--... or FNCLBB alone: SolidCraft then reads the shorter type FNCLB
        typ, rest = shorter, code.strip().upper()[len(shorter):]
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
    info, (v, d, length), shape = TYPES[typ], map(float, numbers), shape_of(alt)
    word, size, angle = shape or ("", "0", "45")
    if shape:
        alt = word + shown(size) + (f"-Q{shown(angle)}" if word.endswith("AC") else "")
    return Collar(code=canonical(typ, numbers, alt), part_type=typ, v=v, d=d, length=length, cut=float(size), drop=float(size) * math.tan(math.radians(float(angle))),
                  both=word.startswith("W"), inside=word.endswith("CV"), alteration=alt, material=info["material"], surface=info["surface"],
                  relief=alt.startswith("VKC") and v >= LIMITS["relief_v"] and length >= v * LIMITS["relief_l"] - 1e-6)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["FNCLB-V10.5-D19.5-L50.5", "FNCLC-V10-D30-L40-WCC2.5", "FAMSC-V10-D30-L40-AC3.5-Q60"]:
        print(parse(c))
