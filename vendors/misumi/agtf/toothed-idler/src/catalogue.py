"""MISUMI toothed idlers for 2GT, 3GT and 5GT belts (AGTF, BGTF, AGTFW, BGTFW): ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.1424-1425 "Flanged Idlers with
Teeth" (types and drawings on p.1424, the two 2GT / 3GT / 5GT tables and the alterations on p.1425).
Code: <type><teeth><belt> for a center bearing, <type><teeth>-<belt>-<d> for a bearing on both sides. Public catalog pages only; no MISUMI CAD.
The words of every refusal are the ones parametric/toothed-idler/generator.rhai gives.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI toothed idler"
AS_TEXT = {"key", "table", "belt", "bearing"}


def _load(name):
    return {r["key"]: {k: v if k in AS_TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
APPEARANCE = {k: r["value"] for k, r in _load("appearance.csv").items()}

# SolidCraft takes one separator between the type and the teeth, and ignores case.
TYPE = re.compile(r"^(AGTFW|BGTFW|AGTF|BGTF)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
HEAD = re.compile(r"^([0-9]{1,2})(GT|YU)([0-9]{4})$")
ALTERATION = re.compile(r"^(NFC|LFC|RFC|FC[0-9]{1,3}(\.[0-9])?)$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Idler:
    code: str
    part_type: str
    key: str
    double: bool               # a bearing on both sides
    teeth: int
    belt: str                  # applicable belt as printed, e.g. GT2060
    d: float                   # shaft diameter, the bore of the bearing
    pd: float
    od: float
    F: float
    E: float
    A: float
    W: float
    S: float | None            # center bearing only
    Dh: float | None           # bearings on both sides only
    n: int                     # number of bearings
    bearing: str
    D: float
    B: float
    material: str
    flange_material: str
    bearing_material: str
    surface: str
    page: str
    source: str
    flange_t: float            # appearance
    shoulder_step: float       # appearance


def offered(typ, key):
    return key in SIZES and key[0] == _letter(typ) and (TYPES[typ]["column"] == "aluminum" or SIZES[key]["steel"] == "yes")


def _letter(typ):
    return "W" if TYPES[typ]["table"] == "both" else "C"


def printed(typ, key):
    """The code of one size, written as the page writes it."""
    row = SIZES[key]
    if _letter(typ) == "W":
        return f"{typ}{int(row['teeth'])}-{row['belt']}-{int(row['d'])}"
    return f"{typ}{int(row['teeth'])}{row['belt']}"


def listed(typ, pitch):
    """The codes a type offers for 2GT, 3GT or 5GT belts, by teeth then belt width."""
    keys = [k for k in SIZES if offered(typ, k) and SIZES[k]["belt"][2] == pitch]
    return [printed(typ, k) for k in sorted(keys, key=lambda k: (SIZES[k]["teeth"], SIZES[k]["belt"]))]


def parse(code: str, **opts) -> Idler:
    if opts:
        raise ValueError(f"{NAME}s have no order options")
    text = code.strip()
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()

    def read_code(whole):
        if not whole.startswith(typ):
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        return _read(typ, whole[len(typ):])

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _read(typ, rest):
    name = typ + rest
    wrong = NotPrinted(f"`{name}` is not a {NAME} ordering code")
    parts = rest.split("-")
    head, tail, spread = parts[0], parts[1:], False
    if head.isdigit() and len(head) <= 2 and tail:
        head, tail, spread = head + tail[0], tail[1:], True
    if not (m := HEAD.match(head)):
        raise wrong
    teeth, family, belt = m.groups()
    shaft = tail.pop(0) if tail and re.match(r"^[0-9]{1,2}$", tail[0]) else None
    if not all(ALTERATION.match(a) for a in tail):
        raise wrong
    if family == "YU":
        raise ValueError(f"{name}: 8YU belts are not modeled, only 2GT, 3GT and 5GT (2019 US catalog p.1425)")
    double = TYPES[typ]["table"] == "both"
    size = f"{teeth}GT{belt}"
    key = _letter(typ) + size
    if key not in SIZES:
        other = typ[:-1] if double else typ + "W"
        there = _letter(other) + size
        if offered(other, there):
            where = "a center bearing" if double else "a bearing on both sides"
            raise ValueError(f"{name}: {teeth} teeth GT{belt} is listed only with {where} (2019 US catalog p.1425); "
                             f"did you mean {printed(other, there)}?")
        codes = listed(typ, belt[0])
        found = f"listed for {typ} with {belt[0]}GT belts: {', '.join(codes)}" if codes else f"no {belt[0]}GT size is offered as {typ}"
        raise ValueError(f"{name}: {teeth} teeth GT{belt} is not listed (2019 US catalog p.1425); {found}")
    if not offered(typ, key):
        aluminum = "A" + typ[1:]
        raise ValueError(f"{name}: this size is not offered as {typ}, only as {aluminum} (2019 US catalog p.1425); "
                         f"did you mean {printed(aluminum, key)}?")
    good = printed(typ, key)
    if tail:
        raise ValueError(f"{name}: the alterations FC, NFC, LFC and RFC (2019 US catalog p.1425) are not modeled; "
                         f"without one the code is {good}")
    row = SIZES[key]
    if not double and shaft is not None:
        raise ValueError(f"{name}: a center bearing code has no shaft diameter (2019 US catalog p.1425); did you mean {good}?")
    if double and shaft is None:
        raise ValueError(f"{name}: the shaft diameter is part of the code (2019 US catalog p.1425); did you mean {good}?")
    if double and shaft != str(int(row["d"])):
        raise ValueError(f"{name}: the shaft diameter of this size is {int(row['d'])} mm (2019 US catalog p.1425); did you mean {good}?")
    if spread != double:
        raise ValueError(f"{name}: did you mean {good}?")
    kind = TYPES[typ]
    return Idler(code=good, part_type=typ, key=key, double=double, teeth=int(teeth), belt=row["belt"], d=row["d"], pd=row["pd"],
                 od=row["od"], F=row["F"], E=row["E"], A=row["A"], W=row["W"], S=row["S"], Dh=row["Dh"], n=int(row["n"]),
                 bearing=row["bearing"] + "ZZ", D=row["D"], B=row["B"], material=kind["material"],
                 flange_material=kind["flange_material"], bearing_material=kind["bearing_material"], surface=kind["surface"],
                 page=str(row["page"]), source=row["source"], flange_t=APPEARANCE["flange_t"],
                 shoulder_step=APPEARANCE["shoulder_step"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["AGTFW30-GT2060-5", "AGTF40GT2060"]:
        print(parse(c))
