"""MISUMI rolled ball screws with compact nut (BSSC and BSSCK, 8 x 2 and 10 x 4): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.770 (types, drawings, size table)
and p.771 (part number example, alterations). Code: <type><No.>-<L>, and -F<F>-P<P> after it on BSSCK. The No. is the shaft diameter and
the lead, two digits each. The screw lies along X as p.770 draws it: x = 0 at the support side end face (left, with the ring groove),
x = L at the fixed side end face; the oil inlet of the nut points to +Z. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI BSSC and BSSCK compact-nut ball screws"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items() if k != "key"} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
ENDS = _load("ends.csv")
SCREWS = _load("screw.csv")
NUTS = _load("nut.csv")
COLLARS = _load("collar.csv")
LIMITS = _load("limits.csv")
SCALED = _load("scaled.csv")
THREADS = _load("threads.csv")
ALTERATIONS = _load("alterations.csv")
RULES = {k: r["value"] for k, r in _load("rules.csv").items()}

# SolidCraft takes one separator between the type and the No., and ignores case; the other hyphens are part of the code.
TYPE = re.compile(r"^(BSSCK|BSSC)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
NUMBER = re.compile(r"[1-9][0-9]{0,3}(?:\.[0-9])?")
SIZE = re.compile(r"[0-9]{1,4}")
WHOLE = re.compile(r"[0-9]+")
LETTERS = re.compile(r"[A-Z]*")


@dataclass
class BallScrew:
    code: str
    part_type: str
    size: str              # shaft diameter and lead as written in the code, also the configuration row
    d: int                 # crest of the ball thread
    lead: int
    length: int            # L, both machined ends included
    f: float
    p: float
    travel: float          # Y, from the printed formula
    screw: dict            # the machined ends, data/screw.csv
    nut: dict              # data/nut.csv
    collar: dict           # data/collar.csv
    oil_x: float           # barrel side of the flange to the oil inlet: scaled
    root_d: float
    material: str
    page: str
    source: str


def shown(value):
    return f"{value:g}"


def spelled(items):
    return ", ".join(str(items).split("|"))


def shaped(typ, rest):
    """[No., L] or [No., L, F, P] when the code is written in its printed order, else None."""
    parts = rest.split("-")
    if TYPES[typ]["configurable"] == "yes":
        if len(parts) != 4 or parts[2][:1] != "F" or parts[3][:1] != "P":
            return None
        parts = [parts[0], parts[1], parts[2][1:], parts[3][1:]]
    elif len(parts) != 2:
        return None
    return parts if SIZE.fullmatch(parts[0]) and all(NUMBER.fullmatch(p) for p in parts[1:]) else None


def code_of(typ, parts):
    return f"{typ}{parts[0]}-{parts[1]}" + (f"-F{parts[2]}-P{parts[3]}" if len(parts) == 4 else "")


def standard(size, length):
    """The BSSC code of the same size and length, with its fixed F and P."""
    row = ENDS["BSSC" + size]
    return f"BSSC{size}-{length} has F {shown(row['f_min'])} and P {shown(row['p_list'])}"


def ends_problem(name, typ, parts):
    """What is wrong with F and P."""
    size, length, f, p = parts
    row = ENDS[typ + size]
    page = f"(2019 US catalog p.{row['page']})"
    listed = str(row["p_list"]).split("|")
    factor = RULES["f_per_p"]
    most = factor * float(listed[-1])
    if row["f_min"] > most:
        return (f"{name}: for {typ}{size} the page prints F {row['f_min']} to {row['f_max']} mm and also F at most {factor} x P, "
                f"{shown(most)} mm, so no F meets both {page}; {standard(size, length)}")
    if p not in listed:
        return f"{name}: P {p} mm is not offered for {typ}{size} {page}; offered: {spelled(row['p_list'])}"
    if not WHOLE.fullmatch(f):
        return f"{name}: F {f} is not a whole number of millimeters {page}; {standard(size, length)}"
    high = min(row["f_max"], int(factor * float(p)))
    if not row["f_min"] <= int(f) <= high:
        return f"{name}: F {f} mm is outside {row['f_min']} to {high} mm for P {p} {page}"
    return ""


def problem(typ, parts):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = code_of(typ, parts)
    page = f"(2019 US catalog p.{TYPES[typ]['page']})"
    size, length = parts[:2]
    if size not in SIZES:
        text = f"{name}: No. {size} is not offered {page}; offered: {', '.join(SIZES)}"
        if "0" + size in SIZES:
            fixed = ["0" + size, *parts[1:]]
            if not problem(typ, fixed):
                text += f"; with four digits it is {code_of(typ, fixed)}"
        return text
    row = SIZES[size]
    if not WHOLE.fullmatch(length):
        return f"{name}: L {length} is not a whole number of millimeters {page}"
    if not row["l_min"] <= int(length) <= row["l_max"]:
        return f"{name}: L {length} mm is outside {row['l_min']} to {row['l_max']} mm {page}"
    return ends_problem(name, typ, parts) if len(parts) == 4 else ""


def suggestions(typ, rest):
    """Every code the catalog offers after one hyphen is added."""
    out = []
    for i in range(1, len(rest)):
        candidate = rest[:i] + "-" + rest[i:]
        parts = shaped(typ, candidate)
        if parts and not problem(typ, parts):
            out.append(typ + candidate)
    return out


def configured(rest):
    """The refusal of F and P after a BSSC code."""
    parts = shaped("BSSCK", rest)
    if not parts:
        return ""
    if wrong := problem("BSSC", parts[:2]):
        return wrong
    text = f"BSSC{rest}: F and P are fixed for BSSC (2019 US catalog p.{TYPES['BSSC']['page']}); {standard(*parts[:2])}"
    return text + (f"; with this F and P: BSSCK{rest}" if not problem("BSSCK", parts) else "")


def altered(typ, rest):
    """The refusal of an alteration after a complete code: printed, not modeled."""
    count = 4 if TYPES[typ]["configurable"] == "yes" else 2
    parts = rest.split("-")
    if len(parts) <= count:
        return ""
    base = "-".join(parts[:count])
    read = shaped(typ, base)
    if not read:
        return ""
    if wrong := problem(typ, read):
        return wrong
    mark = LETTERS.match(parts[count])[0]
    if mark not in ALTERATIONS:
        return ""
    row = ALTERATIONS[mark]
    return (f"{typ}{rest}: alteration {mark}, {row['name']}, is printed (2019 US catalog p.{row['page']}) but not modeled; "
            f"without it: {typ}{base}")


def misread(typ, rest):
    """The refusal of a code that is not written in the printed order."""
    if codes := suggestions(typ, rest):
        return hyphen.message(typ + rest, codes)
    if typ == "BSSC" and (text := configured(rest)):
        return text
    if text := altered(typ, rest):
        return text
    if SIZE.fullmatch(rest.split("-")[0]):
        kind = TYPES[typ]
        order = "<No.>-<L>-F<F>-P<P>" if kind["configurable"] == "yes" else "<No.>-<L>"
        return f"{typ}{rest}: {typ} is written {typ}{order}, such as {kind['example']} (2019 US catalog p.{kind['example_page']})"
    return f"`{typ}{rest}` is not a {NAME} ordering code"


def parse(code: str, **opts) -> BallScrew:
    if opts:
        raise ValueError("MISUMI ball screws have no order options")
    text = code.strip()
    if not (m := TYPE.match(text)):
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    parts = shaped(typ, rest)
    if not parts:
        raise ValueError(misread(typ, rest))
    if message := problem(typ, parts):
        raise ValueError(message)
    return _screw(typ, rest, parts)


def _screw(typ, rest, parts):
    size, length = parts[0], int(parts[1])
    kind, row, ends = TYPES[typ], SIZES[size], ENDS[typ + size]
    f, p = (float(parts[2]), float(parts[3])) if len(parts) == 4 else (float(ends["f_min"]), float(ends["p_list"]))
    return BallScrew(code=typ + rest, part_type=typ, size=size, d=row["d"], lead=row["lead"], length=length, f=f, p=p,
                     travel=length - (ends["y_less"] + f), screw=SCREWS[size], nut=NUTS[size], collar=COLLARS[size],
                     oil_x=SCALED[size]["oil_x"], root_d=row["root_d"], material=kind["screw_material"], page=str(kind["page"]),
                     source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or [r["example"] for r in TYPES.values()]:
        print(parse(c))
