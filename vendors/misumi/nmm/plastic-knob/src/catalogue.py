"""MISUMI plastic knobs (NMM, NMF, NWGMC, NWGM, NWGF, NTM, NTLF, NKPM, NKPF, NCRM, NCRF, NPEM, NPEF, NHM, NHMS, NHF):
ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.3220-3221 "Plastic Knobs".
Codes: <type><M>-<D> (mushroom and wing), <type><M>-<L> (threaded stud of a chosen length), <type><M> (tapped) and
<type><M>-<B|R> (star, knob color). Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI plastic knob"
COLORS = {"B": "black", "R": "red"}


def rows(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = rows("types.csv")
THREADS = rows("threads.csv")
APPEARANCE = {k: float(r["value"]) for k, r in rows("appearance.csv").items()}
BUTTERFLY = {k: float(r["value"]) for k, r in rows("butterfly_drawing.csv").items()}
NPEF_BOSS = {k: float(r["S"]) for k, r in rows("five_tapped_boss.csv").items()}
FAMILIES = {f: rows(f + ".csv") for f in ("mushroom", "butterfly", "wing", "three", "star", "cross", "five", "six")}


def _size(typ, key, row):
    """One printed row for one type, or None when the table prints a dash for it."""
    family, tapped = TYPES[typ]["family"], TYPES[typ]["tapped"] == "1"
    number = lambda name: float(row[name]) if row.get(name) else None
    m = int(key.split("-")[0])
    lengths = row.get("L_NHMS" if typ == "NHMS" else "L", "")
    if typ == "NHMS" and not lengths:
        return None
    size = dict(type=typ, key=key, name=typ + key, family=family, m=m, tapped=tapped, D=number("D"), d=number("d"), H=number("H"),
                S=number("S"), lf=number("Lf") if tapped else None, B=number("B"), D1=number("D1"),
                lengths=[] if tapped else lengths.split("|"), mass=row.get("mass_" + typ, row.get("mass", "")), page=row["page"])
    if "-" in key:
        size["D"] = float(key.split("-")[1])
    if family == "butterfly":
        size.update(D=BUTTERFLY["span"], d=BUTTERFLY["boss_d"], H=BUTTERFLY["head_h"], S=BUTTERFLY["boss_s"], B=BUTTERFLY["thick"])
    if typ == "NPEF":
        size.update(H=number("H1"), S=NPEF_BOSS[key])
    return size


SIZES = {s["name"]: s for typ, t in TYPES.items() for key, row in FAMILIES[t["family"]].items() if (s := _size(typ, key, row))}


def keys(typ):
    return [s["key"] for s in SIZES.values() if s["type"] == typ]


def _digits(text):
    return bool(text) and all(c in "0123456789" for c in text)


def _number(text):
    return float(text) if re.fullmatch(r"[0-9]+(\.[0-9]+)?", text) else None


def nearest(items, wanted):
    """The listed number nearest to `wanted`; the first of two equally near ones. "" when `wanted` is not a number."""
    value = _number(wanted)
    if value is None:
        return ""
    return min(items, key=lambda item: abs(float(item) - value))


def _d_form(typ, code, parts, page):
    printed = ", ".join(keys(typ))
    if len(parts) < 2:
        return f"{code}: {typ} codes are written {typ}<M>-<D> {page}; printed: {printed}"
    key = parts[0] + "-" + parts[1]
    if key not in keys(typ):
        same = [k.split("-")[1] for k in keys(typ) if k.split("-")[0] == parts[0]]
        near = nearest(same, parts[1]) if same else ""
        hint = f"; the nearest is {typ}{parts[0]}-{near}" if near else ""
        return f"{code}: {typ}{key} is not a printed size {page}; printed: {printed}{hint}"
    if len(parts) > 2:
        return f"{code}: the code ends after D {page}; order {typ}{key}"
    return ""


def _m_form(typ, code, parts, page):
    form, m = TYPES[typ]["form"], parts[0]
    if m not in keys(typ):
        other = "; the table prints a dash for NHMS M5, NHM5 is the type it offers at M5" if typ == "NHMS" and m == "5" else ""
        return f"{code}: M{m} is not offered for {typ} {page}; printed M: {', '.join(keys(typ))}{other}"
    if form == "plain":
        return f"{code}: {typ} is tapped and has no length {page}; order {typ}{m}" if len(parts) > 1 else ""
    if form == "color":
        if len(parts) < 2:
            return f"{code}: {typ}{m} needs a knob color {page}; order {typ}{m}-B (black) or {typ}{m}-R (red)"
        if parts[1] not in COLORS:
            return f"{code}: knob color {parts[1]} is not printed {page}; printed: B (black), R (red)"
        return f"{code}: the code ends after the color {page}; order {typ}{m}-{parts[1]}" if len(parts) > 2 else ""
    lengths = SIZES[typ + m]["lengths"]
    printed = ", ".join(lengths)
    if len(parts) < 2:
        return f"{code}: {typ}{m} needs a length L {page}; printed: {printed}"
    if parts[1] not in lengths:
        near = nearest(lengths, parts[1])
        hint = f"; the nearest is {typ}{m}-{near}" if near else ""
        return f"{code}: L {parts[1]} mm is not printed for {typ}{m} {page}; printed: {printed}{hint}"
    return f"{code}: the code ends after L {page}; order {typ}{m}-{parts[1]}" if len(parts) > 2 else ""


def problem(typ, parts):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    code = typ + "-".join(parts)
    page = f"(2019 US catalog p.{TYPES[typ]['page']})"
    if TYPES[typ]["form"] == "D":
        return _d_form(typ, code, parts, page)
    return _m_form(typ, code, parts, page)


def _readable(parts):
    return all(parts) and _digits(parts[0])


def suggestions(typ, rest):
    """Every offered code that one added hyphen makes of `rest`."""
    out = []
    for i in range(1, len(rest)):
        parts = (rest[:i] + "-" + rest[i:]).split("-")
        if _readable(parts) and not problem(typ, parts):
            out.append(typ + "-".join(parts))
    return out


def reading(typ, rest):
    """The parts of an offered code, or ValueError with the reason."""
    parts, form = rest.split("-"), TYPES[typ]["form"]
    bad = f"`{typ}{rest}` is not a {NAME} ordering code"
    if form != "plain" and len(parts) == 1:
        first = parts[0]
        known = first in keys(typ) and form != "D"
        if not known and (names := suggestions(typ, rest)):
            raise ValueError(f"{typ}{rest}: did you mean {' or '.join(names)}?")
    if not _readable(parts):
        raise ValueError(bad)
    if message := problem(typ, parts):
        raise ValueError(message)
    return parts


@dataclass
class Knob:
    code: str
    part_type: str
    family: str
    size: str               # the row name: type and M, and D for the mushroom and wing knobs
    m: int
    tapped: bool
    D: float                # head diameter; the wing span of the butterfly knob
    d: float                # boss or neck diameter at the mounting face
    H: float                # face of the head to the mounting face
    S: float | None         # mounting face to the back of the head
    L: float                # stud beyond the mounting face; 0 when tapped
    Lf: float               # tapped hole depth from the mounting face; 0 when threaded
    B: float | None         # wing or butterfly thickness
    D1: float | None        # printed diameter at the notch bottoms (six lobes)
    lobes: int
    bottom_d: float | None  # diameter at the notch bottoms (appearance unless D1 is printed)
    notch_r: float | None   # notch radius (appearance)
    tap_drill: float
    color: str
    material: str
    screw_material: str
    surface: str
    rohs: str
    mass: str
    page: str
    source: str = "S1"


def parse(code: str, **opts) -> Knob:
    if opts:
        raise ValueError("MISUMI plastic knobs have no order options")
    text = code.strip()
    names = "|".join(sorted(TYPES, key=len, reverse=True))
    if not (m := re.match(rf"^({names})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9.\-]+)$", text, re.I)):
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    parts = reading(typ, rest)
    kind, form = TYPES[typ], TYPES[typ]["form"]
    key = parts[0] + ("-" + parts[1] if form == "D" else "")
    size = SIZES[typ + key]
    tapped, family = size["tapped"], size["family"]
    length = 0.0 if tapped else float(parts[1] if form == "L" else size["lengths"][0])
    lobes = int(kind["lobes"])
    bottom = radius = None
    if lobes:
        bottom = size["D1"] or round(APPEARANCE[family + "_bottom"] * size["D"], 4)
        radius = APPEARANCE[family + "_notch"] * size["D"]
    return Knob(code="-".join([typ + parts[0], *parts[1:]]), part_type=typ, family=family, size=size["name"], m=size["m"],
                tapped=tapped, D=size["D"], d=size["d"], H=size["H"], S=size["S"], L=length, Lf=size["lf"] or 0.0, B=size["B"],
                D1=size["D1"], lobes=lobes, bottom_d=bottom, notch_r=radius, tap_drill=float(THREADS[str(size["m"])]["tap_drill"]),
                color=COLORS[parts[1]] if form == "color" else kind["color"], material=kind["knob_material"],
                screw_material=kind["screw_material"], surface=kind["surface"], rohs=kind["rohs"], mass=size["mass"],
                page=size["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["NMM5-17", "NHMS8-20", "NKPF8-R"]:
        print(parse(c))
