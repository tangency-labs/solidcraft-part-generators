"""MISUMI bushings for locating pins (JBA, JBAU, JBAF straight; JBH, JBHU, JBHF flanged): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): MISUMI FA catalog 2019 US, S1 p.1680 (stock straight) and p.1681
(configurable straight), S2 p.1682 (stock flanged) and p.1683 (configurable flanged).
Codes: <type><d>-<L> (stock) and <type><D>-P<P>-L<L>, on p.1683 with -RC and -TC<n> (configurable). P is counted in hundredths and L in tenths
of a millimeter, so no comparison depends on binary fractions. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI bushings for locating pins"


def _load(name):
    return {r["key"]: {k: "" if v == "" else num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
STOCK = _load("stock.csv")
MADE = _load("configurable.csv")
OUTSIDE = _load("outside-fits.csv")
BORE = _load("bore-fits.csv")
NOT_OFFERED = _load("not-offered.csv")        # JBHUF: printed only in an older edition of p.1683
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
DESIGNS = {"JBA": "jba-straight", "JBAU": "jba-straight", "JBAF": "jba-straight-configurable",
           "JBH": "jba-flanged", "JBHU": "jba-flanged", "JBHF": "jba-flanged-configurable"}
ALTERATIONS = {"JBAF": "RS", "JBHF": "RC, TC"}

_TYPES = "|".join(sorted([*TYPES, *NOT_OFFERED], key=len, reverse=True))
TYPE = re.compile(rf"^({_TYPES})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$")     # SolidCraft skips one separator after the type
STOCK_REST = re.compile(r"^([0-9]{1,2})-([0-9]{1,3})((?:-[A-Z0-9]{1,8}){0,3})$")
MADE_REST = re.compile(r"^([0-9]{1,2})-P([0-9.]{1,6})-L([0-9.]{1,6})((?:-[A-Z0-9]{1,8}){0,3})$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Bushing:
    code: str
    part_type: str
    group: str
    design: str
    key: str                   # the table row
    made: bool                 # configurable
    flanged: bool
    d: float                   # nominal bore: d or P
    D: int
    length: float
    H: float                   # 0 for a straight type
    T: float                   # printed T, or TC
    N: float                   # printed wall of a stock size; 0 for a configurable type, whose N is a range
    R: float                   # bore round at the entry end, as drawn
    round_chosen: bool         # the page prints only "R 2 or less" there
    far_round: bool            # RC: the same round at the plain end
    d_limits: tuple
    D_limits: tuple
    length_limits: tuple
    material: str
    surface: str
    hardness: str
    page: str
    source: str


def read_number(text, places):
    """`text` in units of 10^-places mm; None when it is not written like that."""
    m = re.fullmatch(rf"(0|[1-9][0-9]{{0,2}})(?:\.([0-9]{{1,{places}}}))?", text)
    return int(m[1]) * 10 ** places + int((m[2] or "").ljust(places, "0")) if m else None


def shown(value, places):
    return f"{value // 10 ** places}.{value % 10 ** places:0{places}d}"


def listed(cell):
    return [x for x in str(cell).split("|") if x]


def units(value, scale):
    return round(float(value) * scale)


def band(table, nominal, prefix):
    row = next(r for r in table.values() if r["from"] <= nominal <= r["to"])
    return float(row[prefix + "_lower"]), float(row[prefix + "_upper"])


def outside(typ, D):
    return band(OUTSIDE, D, TYPES[typ]["fit"])


def stock_problem(typ, d, length, alts):
    kind = TYPES[typ]
    page = f"(2019 US catalog p.{kind['page']})"
    name = f"{typ}{d}-{length}"
    if alts:
        return f"{name}-{'-'.join(alts)}: no alterations are printed for {typ} {page}"
    sizes = [str(r["d"]) for r in STOCK.values() if r["group"] == kind["group"]]
    if d not in sizes:
        return f"{name}: d {d} mm is not listed for {typ} {page}; listed: {', '.join(sizes)}"
    row = STOCK[f"{kind['group']}-{d}"]
    if length not in listed(row["lengths"]):
        return f"{name}: L {length} mm is not listed for {typ}{d} {page}; listed: {', '.join(listed(row['lengths']))}"
    if typ in listed(row["not_for"]):
        return f"{name}: d {d} mm is not offered in {typ} {page}; {kind['size_other']}{d}-{length} is offered"
    if kind["star_other"] and length in listed(row["starred"]):
        return f"{name}: L {length} mm is marked * for d {d} mm and not offered in {typ} {page}; {kind['star_other']}{d}-{length} is offered"
    return ""


def made_problem(typ, D, p_text, l_text, alts):
    if typ in NOT_OFFERED:
        return not_offered(typ, D, p_text, l_text, alts)
    kind = TYPES[typ]
    group = kind["group"]
    page = f"(2019 US catalog p.{kind['page']})"
    name = f"{typ}{D}-P{p_text}-L{l_text}" + "".join("-" + a for a in alts)
    sizes = [str(r["D"]) for r in MADE.values() if r["group"] == group]
    if D not in sizes:
        return f"{name}: D {D} mm is not listed for {typ} {page}; listed: {sizes[0]} to {sizes[-1]} in 1 mm steps"
    row = MADE[f"{group}-{D}"]
    p, length = read_number(p_text, 2), read_number(l_text, 1)
    if p is None:
        return f"{name}: P {p_text} is not a number in 0.01 mm steps, such as 4.00 {page}"
    if length is None:
        return f"{name}: L {l_text} is not a number in 0.1 mm steps, such as 8.5 {page}"
    low, high = units(row["p_min"], 100), units(row["p_max"], 100)
    if not low <= p <= high:
        return f"{name}: P {shown(p, 2)} mm is outside the printed {shown(low, 2)} to {shown(high, 2)} mm for D {D} mm {page}"
    low, high = units(row["l_min"], 10), units(row["l_max"], 10)
    if not low <= length <= high:
        return f"{name}: L {shown(length, 1)} mm is outside the printed {shown(low, 1)} to {shown(high, 1)} mm for D {D} mm {page}"
    if message := ratio_problem(name, page, row, p, length):
        return message
    if group == "JBAF":
        return straight_problem(typ, name, page, row, p, alts, f"{typ}{D}-P{shown(p, 2)}-L{shown(length, 1)}")
    return alteration_problem(typ, name, page, row, alts)


def not_offered(typ, D, p_text, l_text, alts):
    row = NOT_OFFERED[typ]
    rest = f"{D}-P{p_text}-L{l_text}" + "".join("-" + a for a in alts)
    text = f"{typ}{rest}: {typ} is printed only in an older edition of the page, not in the newest (2019 US catalog p.{row['page']})"
    if not made_problem(row["other"], D, p_text, l_text, alts):
        text += f"; {row['other']}{rest} is offered"
    return text


def ratio_problem(name, page, row, p, length):
    """L, on a flanged type L + T, is at most P x 2.5 or P x 3, in thousandths of a millimeter."""
    small = p <= units(DRAWING["ratio_small_to"], 100)
    ratio = DRAWING["ratio_small" if small else "ratio_large"]
    most = p * units(ratio, 10)
    flanged = row["T"] != ""
    long = 100 * length + (units(row["T"], 1000) if flanged else 0)
    if long <= most:
        return ""
    what = "L + T" if flanged else "L"
    bound = "P 3.59 or less" if small else "P 3.60 or more"
    return f"{name}: {what} is {shown(long, 3)} mm, over P x {ratio:.1f} = {shown(most, 3)} mm, the most printed for {bound} {page}"


def end_face_left(typ, D, p, round_r):
    """Width of the flat end face beside the bore round, twice, in 0.0001 mm: the outside at the middle of its limits less bore and round."""
    low, high = outside(typ, D)
    return 10000 * D + units((low + high) / 2, 10000) - 100 * p - units(DRAWING["p_upper"] / 2, 10000) - 2 * units(round_r, 10000)


def straight_problem(typ, name, page, row, p, alts, base):
    for alt in alts:
        if alt == "RS":
            return (f"{name}: RS adds adhesive grooves; the page prints their places but not their width and depth, so they are not "
                    f"modeled {page}; {base} is the bushing without them")
        return f"{name}: alteration {alt} is not printed for {typ}; printed: {ALTERATIONS['JBAF']} {page}"
    if not round_is_chosen(row, p) and end_face_left(typ, row["D"], p, row["R"]) <= 0:
        return (f"{name}: R {float(row['R']):.1f} mm leaves no end face at P {shown(p, 2)} mm with the {TYPES[typ]['fit']} outside diameter; "
                f"the page prints a smaller R only from P {shown(100 * row['D'] - 200 * DRAWING['round_limit_wall'], 2)} mm {page}")
    return ""


def round_is_chosen(row, p):
    """p.1681: where (D - P)/2 is 2 mm or less, R is 2 mm or less. That leaves the table's R open only where it is that 2 mm."""
    return (row["group"] == "JBAF" and float(row["R"]) >= DRAWING["round_limit"]
            and 100 * row["D"] - p <= 200 * DRAWING["round_limit_wall"])


def alteration_problem(typ, name, page, row, alts):
    seen = []
    for alt in alts:
        kind = "TC" if re.fullmatch(r"TC[0-9]{1,2}", alt) else alt
        if kind not in ("RC", "TC") or alt == "TC":
            return f"{name}: alteration {alt} is not printed for {typ}; printed: {ALTERATIONS['JBHF']} with a number, such as TC4 {page}"
        if kind in seen:
            return f"{name}: alteration {kind} is given twice {page}"
        seen.append(kind)
        message = rc_problem(name, page, row) if kind == "RC" else tc_problem(name, page, row, alt[2:])
        if message:
            return message
    return ""


def rc_problem(name, page, row):
    if row["D"] < DRAWING["rc_d_min"]:
        return f"{name}: RC: the page prints the radius of the second round for D {DRAWING['rc_d_min']} mm or more only {page}"
    # the printed wall of 1.5 mm or more holds for every listed D and P: tests/test_misumi_jba.py
    return ""


def tc_problem(name, page, row, text):
    if row["D"] < DRAWING["tc_d_min"]:
        return f"{name}: TC is printed for D {DRAWING['tc_d_min']} mm or more only {page}"
    if text not in [str(n) for n in range(DRAWING["tc_min"], int(row["T"]) + 1)]:
        return f"{name}: TC{text} is outside the printed {DRAWING['tc_min']} to T = {row['T']} mm, in 1 mm steps {page}"
    return ""


def parse(code: str, **opts) -> Bushing:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text}` is not a {NAME} ordering code")
    typ, rest = m.groups()
    if fields := split(typ, rest):
        return bushing(typ, *fields)
    names = [typ + more for more in one_more_hyphen(rest) if (f := split(typ, more)) and not problem(typ, *f)]
    if names:
        raise NotPrinted(f"{typ}{rest}: did you mean {' or '.join(filter(None, [', '.join(names[:-1]), names[-1]]))}?")
    raise NotPrinted(f"`{typ}{rest}` is not a {NAME} ordering code")


def one_more_hyphen(rest):
    return [rest[:i] + "-" + rest[i:] for i in range(1, len(rest))]


def is_made(typ):
    return typ in NOT_OFFERED or TYPES[typ]["bore_fit"] == "P"


def split(typ, rest):
    m = (MADE_REST if is_made(typ) else STOCK_REST).match(rest)
    return (*m.groups()[:-1], [a for a in m.groups()[-1].split("-") if a]) if m else None


def problem(typ, *fields):
    """Why the catalog does not offer the code, or "" when it does. The generator.rhai of the design gives the same words."""
    return (made_problem if is_made(typ) else stock_problem)(typ, *fields)


def bushing(typ, *fields):
    if message := problem(typ, *fields):
        raise ValueError(message)
    kind = TYPES[typ]
    group, made = kind["group"], is_made(typ)
    common = dict(part_type=typ, group=group, design=DESIGNS[group], made=made, material=kind["material"], surface=kind["surface"],
                  hardness=kind["hardness"], page=str(kind["page"]), source=kind["source"])
    alts = fields[-1]
    if made:
        row = MADE[f"{group}-{fields[0]}"]
        p, tenths = read_number(fields[1], 2), read_number(fields[2], 1)
        bore, length = p / 100, tenths / 10
        chosen = round_is_chosen(row, p)
        tc = next((a for a in alts if a.startswith("TC")), "")
        rc = "RC" in alts
        text = f"{typ}{fields[0]}-P{shown(p, 2)}-L{shown(tenths, 1)}" + ("-RC" if rc else "") + (f"-{tc}" if tc else "")
        thick = float(tc[2:]) if tc else float(row["T"] or 0)
        d_dev = (0.0, DRAWING["p_upper"])
        shorter = DRAWING["made_length_lower"]
    else:
        row = STOCK[f"{group}-{fields[0]}"]
        bore, length = float(row["d"]), float(fields[1])
        chosen = rc = False
        text = f"{typ}{fields[0]}-{fields[1]}"
        thick = float(row["T"] or 0)
        d_dev = band(BORE, row["d"], kind["bore_fit"])
        shorter = DRAWING["stock_length_lower"]
    D_dev = outside(typ, row["D"])
    return Bushing(code=text, key=row["key"], flanged=row["H"] != "", d=bore, D=row["D"], length=length, H=float(row["H"] or 0), T=thick,
                   N=0.0 if made else float(row["N"]),
                   R=float(DRAWING["round_drawn"] if chosen else row["R"]), round_chosen=chosen, far_round=rc,
                   d_limits=(bore + d_dev[0], bore + d_dev[1]), D_limits=(row["D"] + D_dev[0], row["D"] + D_dev[1]),
                   length_limits=(length + shorter, length), **common)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["JBAC12-10", "JBAF10-P4.00-L8.5", "JBH5-8", "JBHFM12-P8.00-L12.0-RC"]:
        print(parse(c))
