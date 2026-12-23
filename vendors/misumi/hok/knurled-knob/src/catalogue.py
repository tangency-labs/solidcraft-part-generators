"""MISUMI knurled handwheels and knurled knobs: ordering-code parser and catalog dimensions, read from data/ on its own.

Source S1: MISUMI FA catalog 2019 US, p.3210 (handwheels HOK, HBK, HOKP and their types, with the HC, KC and SC alterations) and
p.3211 (knobs NOB, NKB, NOM, NKM, the thick NOBA, NKBA, NOMA, NKMA and their types, with the MC alteration). S2, p.2409: coarse pitches.
Codes: <type><D>[-<d>] or <type><D>-HC<n>, -KC<n> or -SC<n> for a handwheel; <type><M>-<L>[-<A>] for a knob with a stud; <type><M>[-<A>] or
NKMS<M>-MC for a tapped knob. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI knurled handwheel or knurled knob"
WHEEL_PAGE, KNOB_PAGE = "(2019 US catalog p.3210)", "(2019 US catalog p.3211)"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


KNOB_TYPES, WHEEL_TYPES = _load("knob-types.csv"), _load("handwheel-types.csv")
KNOBS, WHEELS, SLIT = _load("knobs.csv"), _load("handwheels.csv"), _load("slit.csv")
SCALED, DRAWING, MC = _load("scaled.csv"), _load("drawing.csv"), _load("mc.csv")
HC, HC_THREADS, SC, SC_CORNERS = _load("hc.csv"), _load("hc-threads.csv"), _load("sc.csv"), _load("sc-corners.csv")
KC_LISTS, KEYS = _load("kc.csv"), _load("keys.csv")
# (D, KC) -> M of the set screw; KC -> (b, t) of its keyway.
KC = {(str(r["D"]), int(v)): r["M"] for r in KC_LISTS.values() for v in str(r["KC"]).split("|")}
KEYWAYS = {int(v): (r["b"], r["t"]) for r in KEYS.values() for v in str(r["KC"]).split("|")}
DRILLS = {int(k): float(r["drill"]) for k, r in _load("threads.csv").items()}
TYPES = {**KNOB_TYPES, **WHEEL_TYPES}
# SolidCraft takes one separator between the type and the rest, and ignores case; the other hyphens are part of the code.
TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{{0,39}})$", re.I)
NUMBER = re.compile(r"[1-9][0-9]*$")
LOOSE = "~"                 # marks a reading that one more hyphen may turn into a real code


@dataclass
class Part:
    code: str
    part_type: str
    design: str
    size: dict                       # the printed row
    material: str
    surface: str
    page: str
    source: str
    stepped: bool = False
    length: int = 0                  # L of a stud
    side_m: int = 0                  # MC: thread of the set screw hole
    handle: bool = False
    handle_material: str = ""
    kind: str = ""                   # handwheels: tap, plain, HC, KC, SC or slit
    bore: float = 0
    taps: tuple = ()                 # (side, M) of every set screw thread
    square: int = 0
    key: tuple = ()                  # KC: keyway width b and depth t
    corner: float = 0
    slit: dict = field(default_factory=dict)
    slit_depth: float = 0
    slot_w: float = 0


def number(text):
    return NUMBER.match(text) is not None


def spelled(items):
    return ", ".join(str(i) for i in items)


def knob_size(group, m, a=None):
    """The printed rows of a thread size; with `a`, the one with that head thickness."""
    rows = [r for r in KNOBS.values() if r["group"] == group and str(r["M"]) == m]
    return rows if a is None else next((r for r in rows if f"{r['A']:g}" == a), None)


def sizes(group):
    return list(dict.fromkeys(str(r["M"]) for r in KNOBS.values() if r["group"] == group))


def also(typ, rest):
    """`; <code> is offered` when the page offers that code, else nothing."""
    return f"; {typ}{rest} is offered" if typ and problem(typ, rest) == "" else ""


def head_problem(name, group, m, a):
    listed = [f"{r['A']:g}" for r in knob_size(group, m)]
    return "" if a in listed else f"{name}: A {a} mm is not listed for M{m} {KNOB_PAGE}; listed: {spelled(listed)}"


def stud_problem(typ, parts):
    kind, m, name = KNOB_TYPES[typ], parts[0], typ + "-".join(parts)
    thick, every = kind["group"] == "thick", kind["L_form"] == "every mm"
    size = knob_size(kind["group"], m)[0]
    offered = f"{size['L_min']:g} to {size['L_max']:g}" if every else spelled(str(size["L_stock"]).split("|"))
    if len(parts) == 1:
        return f"{name}: the stud length L is missing {KNOB_PAGE}; printed for M{m}: {offered}"
    if len(parts) > 3 or not all(number(p) for p in parts[1:]):
        return LOOSE
    length = parts[1]
    if every and not size["L_min"] <= int(length) <= size["L_max"]:
        return f"{name}: L {length} mm is outside the printed range {offered} mm for M{m} {KNOB_PAGE}"
    if not every and length not in str(size["L_stock"]).split("|"):
        text = f"{name}: L {length} mm is not a stock length for M{m} {KNOB_PAGE}; listed: {offered}"
        return text + (also(typ + "F", "-".join(parts)) if kind["material"] == "303 stainless steel" else "")
    if thick and len(parts) == 2:
        listed = [f"{r['A']:g}" for r in knob_size("thick", m)]
        return f"{name}: the head thickness A is missing {KNOB_PAGE}; printed for M{m}: {spelled(listed)}"
    if thick:
        return head_problem(name, "thick", m, parts[2])
    if len(parts) == 3:
        return f"{name}: a thin knob takes no A, M{m} has A {size['A']:g} mm {KNOB_PAGE}" + also(thick_type(typ), "-".join(parts))
    return ""


def thick_type(typ):
    """NOB -> NOBA, NOBB -> NOBAB, NOOSF -> NOOSAF: the same knob with a thick head."""
    head, tail = (typ[:-1], typ[-1]) if typ[-1] == "F" or typ.endswith("BB") or typ.endswith("MB") else (typ, "")
    return head + "A" + tail


def tapped_problem(typ, parts):
    kind, m, name = KNOB_TYPES[typ], parts[0], typ + "-".join(parts)
    thick = kind["group"] == "thick"
    if parts[-1] == "MC" and len(parts) > 1:
        if typ != "NKMS":
            return f"{name}: MC is printed for NKMS only {KNOB_PAGE}" + also("NKMS", f"{m}-MC")
        if len(parts) > 2:
            return LOOSE
        return "" if m in MC else f"{name}: MC is printed for M{spelled(MC).replace(', ', ', M')} only {KNOB_PAGE}"
    if not all(number(p) for p in parts[1:]) or len(parts) > (3 if thick else 2):
        return LOOSE
    if thick and len(parts) == 1:
        listed = [f"{r['A']:g}" for r in knob_size("thick", m)]
        return f"{name}: the head thickness A is missing {KNOB_PAGE}; printed for M{m}: {spelled(listed)}"
    if len(parts) == (3 if thick else 2):
        return f"{name}: a tapped knob takes no length L {KNOB_PAGE}" + also(typ, "-".join([m] + parts[2:]))
    return head_problem(name, "thick", m, parts[1]) if thick else ""


def alteration(text):
    """("HC", "10") of HC10, else None."""
    return (text[:2], text[2:]) if text[:2] in ("HC", "KC", "SC") and number(text[2:]) else None


def altered_problem(typ, d, alt, name):
    kind, (letters, value) = WHEEL_TYPES[typ], alt
    if kind["design"] == "hok-slit-handwheel":
        return f"{name}: HC, KC and SC are not applicable to the types with slit {WHEEL_PAGE}"
    if letters == "KC":
        listed = [v for k, v in KC if k == d]
        if int(value) in listed:
            return ""
        return f"{name}: KC {value} mm is not listed for D {d} mm {WHEEL_PAGE}; listed: {spelled(listed)}"
    low, high = (HC if letters == "HC" else SC)[d][f"{letters}_min"], (HC if letters == "HC" else SC)[d][f"{letters}_max"]
    if not low <= int(value) <= high:
        return f"{name}: {letters} {value} mm is outside the printed range {low} to {high} mm for D {d} mm {WHEEL_PAGE}"
    return ""


def wheel_problem(typ, parts):
    kind, d, name = WHEEL_TYPES[typ], parts[0], typ + "-".join(parts)
    row = WHEELS[d]
    if len(parts) == 1:
        return ""
    if len(parts) == 2 and alteration(parts[1]):
        return altered_problem(typ, d, alteration(parts[1]), name)
    if not number(parts[1]) or len(parts) > 3 or len(parts) == 3 and not alteration(parts[2]):
        return LOOSE
    if len(parts) == 3:
        return f"{name}: an alteration takes the place of d {WHEEL_PAGE}" + also(typ, f"{d}-{parts[2]}")
    bore = parts[1]
    if kind["design"] == "hok-slit-handwheel":
        listed = [str(row["d_slit"])]
    else:
        listed = [str(row["d_star"]), str(row["d_std"])]
        if bore == listed[0] and kind["small_d"] != "yes":
            return f"{name}: d {bore} mm is printed for HOK and HOKN only {WHEEL_PAGE}; {typ}{d}-{listed[1]} is offered"
        if kind["small_d"] != "yes":
            listed = listed[1:]
    return "" if bore in listed else f"{name}: d {bore} mm is not listed for D {d} mm {WHEEL_PAGE}; listed: {spelled(listed)}"


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does; the readers (generator.rhai) give the same words."""
    if typ == "HBK" and rest[:1] == "S" and number(rest[1:2]):
        return f"HBK{rest}: a stainless steel handwheel with handle and without tap is not offered {WHEEL_PAGE}" + also("HBKNS", rest[1:])
    parts = rest.split("-")
    if not number(parts[0]):
        return LOOSE
    if typ in WHEEL_TYPES:
        listed = [k for k, r in WHEELS.items() if WHEEL_TYPES[typ]["design"] != "hok-slit-handwheel" or r["d_slit"]]
        if parts[0] not in listed:
            return f"{LOOSE}{typ}{rest}: D {parts[0]} mm is not listed for {typ} {WHEEL_PAGE}; listed: {spelled(listed)}"
        return wheel_problem(typ, parts)
    kind = KNOB_TYPES[typ]
    if parts[0] not in sizes(kind["group"]):
        return f"{LOOSE}{typ}{rest}: M{parts[0]} is not listed {KNOB_PAGE}; listed: {spelled(sizes(kind['group']))}"
    return stud_problem(typ, parts) if kind["L_form"] else tapped_problem(typ, parts)


def refusal(typ, rest, text):
    """The words for a refused code: the code it stands for when only one hyphen is missing, else the reason."""
    if not text.startswith(LOOSE):
        return text
    near = []
    for i in range(1, len(rest)):
        if "-" in (rest[i - 1], rest[i]):
            continue
        candidate = rest[:i] + "-" + rest[i:]
        if problem(typ, candidate) == "":
            near.append(typ + candidate)
    if near:
        return f"{typ}{rest}: did you mean {' or '.join(filter(None, [', '.join(near[:-1]), near[-1]]))}?"
    return text[len(LOOSE):] or f"`{typ}{rest}` is not a {NAME} ordering code"


def parse(code: str, **opts) -> Part:
    if opts:
        raise ValueError("MISUMI knurled handwheels and knobs have no order options")
    text = code.strip()
    found = TYPE.match(text)
    if not found:
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = found[1].upper(), found[2].upper()
    if why := problem(typ, rest):
        raise ValueError(refusal(typ, rest, why))
    kind, parts = TYPES[typ], rest.split("-")
    if typ in WHEEL_TYPES:
        return _wheel(typ, kind, parts)
    size = knob_size(kind["group"], parts[0], parts[-1] if kind["group"] == "thick" else None)
    part = Part(code=typ + rest, part_type=typ, design=kind["design"], size=size if isinstance(size, dict) else size[0],
                material=kind["material"], surface=kind["surface"], page=str(kind["page"]), source=kind["source"],
                stepped=kind["step"] == "stepped")
    if kind["L_form"]:
        part.length = int(parts[1])
    if parts[-1] == "MC":
        part.side_m = MC[parts[0]]["MC"]
    return part


def _wheel(typ, kind, parts):
    d = parts[0]
    row = WHEELS[d]
    slit = kind["design"] == "hok-slit-handwheel"
    if len(parts) == 1:
        parts = [d, str(row["d_slit"] if slit else row["d_std"])]
    part = Part(code=typ + "-".join(parts), part_type=typ, design=kind["design"], size=row, material=kind["material"],
                surface=kind["surface"], page=str(kind["page"]), source=kind["source"], handle=kind["handle"] == "with",
                handle_material=kind["handle_material"])
    alt = alteration(parts[1])
    if slit:
        part.kind, part.bore, part.slit = "slit", int(parts[1]), SLIT[d]
        # The depth is not printed. The scaled value fits the drawing for the size it is drawn to (D 40) only.
        part.slit_depth = SCALED.get(d, {}).get("slit_depth", 0)
        part.slot_w = DRAWING["slot_w"]["value"]
    elif not alt:
        part.kind, part.bore = "tap" if kind["tapped"] == "yes" else "plain", int(parts[1])
        part.taps = (("top", row["M"]),) if part.kind == "tap" else ()
    elif alt[0] == "HC":
        size = next(r["M"] for r in HC_THREADS.values() if r["HC_min"] <= int(alt[1]) <= r["HC_max"])
        part.kind, part.bore, part.taps = "HC", int(alt[1]), (("top", size), ("side", size))
    elif alt[0] == "KC":
        part.kind, part.bore = "KC", int(alt[1])
        part.key, part.taps = KEYWAYS[part.bore], (("top", KC[d, part.bore]),)
    else:
        part.kind, part.square = "SC", int(alt[1])
        part.taps = (("top", row["M"]),) if kind["tapped"] == "yes" else ()
        part.corner = next(r["C"] for r in SC_CORNERS.values() if r["SC_min"] <= part.square <= r["SC_max"])
    return part


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HOK40-6", "NOBA4-6-7"]:
        print(parse(c))
