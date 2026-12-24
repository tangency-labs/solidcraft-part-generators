"""MISUMI spacers, thin and hollow collars, slotted hole washers and shaped washers: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.2320 (metal washers of
selectable shape KWS, slotted hole washers WL) and 2321 (thin-walled collars TASC, hollow collars SGP and STPG, spacers SMKB).
Codes: SMKB<No>-<L>, TASC<V>-<t>-<L>, <SGP|STPG type><No>-<L>[-LKC], <WL type><No>, KWS<type>-<shape>-D<D>-V<V>[-X<X>]-T<T>[-HH].
Sizes are compared in tenths of a millimeter. generator.rhai gives the same words. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI spacers, collars and washers"


def _load(name, text=()):
    return {r["key"]: {k: v if k == "key" or k in text else num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SMKB = _load("smkb.csv", ("lengths",))
TASC = _load("tasc.csv")
HOLLOW = _load("hollow.csv")
FLAT = _load("flat.csv")
PILOT = _load("pilot.csv")
SHAPES = _load("shapes.csv", ("feature", "rule"))
RANGES = _load("ranges.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}

P2320, P2321 = "(2019 US catalog p.2320)", "(2019 US catalog p.2321)"
TENTHS = re.compile(r"^(0|[1-9][0-9]{0,3})(?:\.([0-9]))?$")
PREFIXES = sorted(TYPES, key=len, reverse=True)
CODE = re.compile(rf"^({'|'.join(PREFIXES)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9.\-]*)$", re.I)


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Part:
    code: str
    family: str            # smkb, tasc, hollow, flat, pilot, kws
    design: str
    part_type: str
    key: str               # the configuration row of the design
    rest: str              # what follows the type in the code
    material: str
    surface: str
    page: str
    source: str
    dims: dict = field(default_factory=dict)
    alteration: str = ""
    shape: str = ""


def tenths(text):
    """Tenths of a size written as 15 or 15.5, else -1."""
    m = TENTHS.match(text)
    return 10 * int(m[1]) + int(m[2] or 0) if m else -1


def shown(value):
    return str(value // 10) + (f".{value % 10}" if value % 10 else "")


def one_decimal(value):
    return f"{value // 10}.{value % 10}"


def on_grid(value, key):
    r = RANGES[key]
    return r["lo"] <= value <= r["hi"] and (value - r["lo"]) % r["step"] == 0


def neighbors(value, key, write):
    """The printed values just below and above `value`, or the nearest end of the range."""
    r = RANGES[key]
    if value < r["lo"]:
        return write(r["lo"])
    if value > r["hi"]:
        return write(r["hi"])
    low = value - (value - r["lo"]) % r["step"]
    return f"{write(low)} or {write(low + r['step'])}"


def _not_a_code(text):
    return NotPrinted(f"`{text}` is not a {NAME} ordering code")


def _part(typ, family, design, key, rest, dims, **more):
    kind = TYPES[typ]
    return Part(code=typ + rest, family=family, design=design, part_type=typ, key=key, rest=rest, material=kind["material"],
                surface=kind["surface"], page=str(kind["page"]), source=kind["source"], dims=dims, **more)


def _smkb(typ, parts, text):
    if len(parts) != 2:
        raise _not_a_code(text)
    size, length = parts
    if size not in SMKB:
        raise ValueError(f"{text}: SMKB No. {size} is not listed {P2321}; listed: {', '.join(SMKB)}")
    row = SMKB[size]
    offered = row["lengths"].split("|")
    value = tenths(length)
    if value < 0 or shown(value) not in offered:
        raise ValueError(f"{text}: L {length} mm is not offered for SMKB{size} {P2321}; offered: {', '.join(offered)}")
    dims = {"outer": row["D"], "bore": row["d"], "length": value / 10, "outer_nominal": row["D"], "bore_nominal": row["d"]}
    return _part(typ, "smkb", "smkb-tube", f"SMKB-{size}", f"{size}-{shown(value)}", dims)


def _tasc(typ, parts, text):
    if len(parts) != 3:
        raise _not_a_code(text)
    v, t, length = parts
    if v not in TASC:
        raise ValueError(f"{text}: TASC V {v} is not listed {P2321}; listed: {', '.join(TASC)}")
    if t not in ("0.5", "1"):
        raise ValueError(f"{text}: TASC t {t} is not listed {P2321}; listed: 0.5, 1")
    value = tenths(length)
    if value < 0 or not on_grid(value, "tasc_L"):
        raise ValueError(f"{text}: L {length} mm is not a TASC length: 3.0 to 20.0 mm in 0.5 mm steps {P2321}")
    outer = TASC[v]["d05" if t == "0.5" else "d1"]
    outer_limits = (outer + DRAWING["tasc_D_lower"], outer + DRAWING["tasc_D_upper"])
    bore_limits = (float(v) + DRAWING["tasc_V_lower"], float(v) + DRAWING["tasc_V_upper"])
    dims = {"outer": round(sum(outer_limits) / 2, 4), "bore": round(sum(bore_limits) / 2, 4), "length": value / 10,
            "outer_nominal": outer, "bore_nominal": float(v), "wall": float(t),
            "outer_limits": outer_limits, "bore_limits": bore_limits, "length_tol": 0.05 if value <= 100 else 0.1}
    return _part(typ, "tasc", "smkb-tube", f"TASC-{v}-{t}", f"{v}-{t}-{one_decimal(value)}", dims)


def _hollow(typ, parts, text):
    if len(parts) not in (2, 3):
        raise _not_a_code(text)
    size, length = parts[:2]
    alt = parts[2] if len(parts) == 3 else ""
    if size not in HOLLOW:
        raise ValueError(f"{text}: {typ} No. {size} is not listed {P2321}; listed: {', '.join(HOLLOW)}")
    row = HOLLOW[size]
    value = tenths(length)
    low, high = int(row["l_min"]), int(row["l_max"])
    if value < 0 or not (10 * low <= value <= 10 * high) or value % 5:
        raise ValueError(f"{text}: L {length} mm is not a length of {typ}{size}: {low}.0 to {high}.0 mm in 0.5 mm steps {P2321}")
    if alt and alt != "LKC":
        raise ValueError(f"{text}: alteration {alt} is not printed; printed: LKC {P2321}")
    column = TYPES[typ]["column"]
    dims = {"outer": row["D"], "bore": row["d_" + column], "length": value / 10, "chamfer": DRAWING["hollow_chamfer"],
            "length_tol": DRAWING["lkc_L_tol" if alt else "hollow_L_tol"]}
    rest = f"{size}-{one_decimal(value)}" + ("-LKC" if alt else "")
    return _part(typ, "hollow", "smkb-hollow-collar", f"{size}-{column}", rest, dims, alteration=alt)


def _slotted(typ, parts, text):
    family = TYPES[typ]["family"]
    rows = FLAT if family == "flat" else PILOT
    if len(parts) != 1 or not parts[0]:
        raise _not_a_code(text)
    size = parts[0]
    if size not in rows:
        message = f"{text}: {typ} No. {size} is not listed {P2320}; listed: {', '.join(rows)}"
        if family == "pilot" and size in FLAT:
            message += f"; the washer without a pilot is WL{typ[-1]}{size}"
        raise ValueError(message)
    row = rows[size]
    outer_limits = (row["D"] + DRAWING["wl_D_lower"], row["D"] + DRAWING["wl_D_upper"])
    width_limits = (row["W"] + DRAWING["wl_W_lower"], row["W"] + DRAWING["wl_W_upper"])
    dims = {"outer": round(sum(outer_limits) / 2, 4), "outer_limits": outer_limits, "width": round(sum(width_limits) / 2, 4),
            "width_limits": width_limits, "centers": row["K"], "thickness": row["T"], "chamfer": DRAWING["wl_chamfer"],
            "screw": row["screw"], "pilot": 0.0, "pilot_h": 0.0}
    if family == "pilot":
        limits = (row["D1"] + DRAWING["wl_D1_lower"], row["D1"] + DRAWING["wl_D1_upper"])
        dims.update(pilot=round(sum(limits) / 2, 4), pilot_limits=limits, pilot_h=DRAWING["wl_pilot_h"])
    return _part(typ, family, "smkb-slot-washer" if family == "flat" else "smkb-pilot-washer", f"{family}-{size}", size, dims)


def shape_problem(shape, d, v, x):
    """The printed rule of the shape that D, V and X (tenths) break, or ""."""
    if shape == "A" and d - v < 60:
        return f"shape A needs (D-V)/2 of at least 3, so V at most {shown(d - 60)} mm for D {shown(d)}"
    if shape == "B":
        if 2 * x < v + 40:
            return f"shape B needs X at least V/2+2 = {shown((v + 40) // 2)} mm"
        if 2 * x > d - 20:
            return f"shape B needs X at most D/2-1 = {half(d - 20)} mm"
    if shape == "C":
        if x < v + 40:
            return f"shape C needs X at least V+4 = {shown(v + 40)} mm"
        if x > d - 20:
            return f"shape C needs X at most D-2 = {shown(d - 20)} mm"
    if shape in "DE" and 2 * v > d - 80:
        return f"shape {shape} needs V at most D/2-4 = {half(d - 80)} mm"
    if shape == "D":
        if x < v + 20:
            return f"shape D needs X at least V+2 = {shown(v + 20)} mm"
        if x > d - v - 30:
            return f"shape D needs X at most D-V-3 = {shown(d - v - 30)} mm"
    if shape == "E" and 2 * x > d - v - 30:
        return f"shape E needs X at most (D-V)/2-1.5 = {half(d - v - 30)} mm"
    return ""


def half(value):
    """Half of a length in tenths, written in millimeters."""
    return shown(value // 2) if value % 2 == 0 else f"{value // 20}.{(value % 20) * 5:02d}"


KWS_FORM = {"A": "D<D>-V<V>-T<T>", "B": "D<D>-V<V>-X<X>-T<T>", "C": "D<D>-V<V>-X<X>-T<T>", "D": "D<D>-V<V>-X<X>-T<T>",
            "E": "D<D>-V<V>-X<X>-T<T>"}


def _kws(typ, parts, text):
    if not parts or not parts[0]:
        raise _not_a_code(text)
    shape = parts[0]
    if shape not in SHAPES:
        raise ValueError(f"{text}: shape {shape} is not listed {P2320}; listed: {', '.join(SHAPES)}")
    tail = parts[1:]
    hard = bool(tail) and tail[-1] == "HH"
    if hard:
        tail = tail[:-1]
    letters = ["D", "V", "T"] if shape == "A" else ["D", "V", "X", "T"]
    if shape == "A" and [p[:1] for p in tail] == ["D", "V", "X", "T"]:
        without = "-".join([typ, shape, tail[0], tail[1], tail[3]] + (["HH"] if hard else []))
        raise ValueError(f"{text}: shape A has no X {P2320}; order {without}")
    if [p[:1] for p in tail] != letters:
        raise ValueError(f"{text}: shape {shape} is written {typ}-{shape}-{KWS_FORM[shape]} {P2320}")
    values = {p[0]: tenths(p[1:]) for p in tail}
    for letter in letters:
        if values[letter] < 0:
            raise ValueError(f"{text}: {letter} is not a number in 0.1 mm steps at most {P2320}")
    d, v, t, x = values["D"], values["V"], values["T"], values.get("X", 0)
    d_key = "kws_D_low" if d < RANGES["kws_D_high"]["lo"] else "kws_D_high"
    if not on_grid(d, d_key):
        near = "20.5 or 21" if 205 < d < 210 else neighbors(d, d_key, shown)
        raise ValueError(f"{text}: D {shown(d)} is not offered: 10.0 to 20.5 in 0.5 mm steps, or 21 to 50 in 1 mm steps; "
                         f"order {near} {P2320}")
    if not on_grid(v, "kws_V"):
        raise ValueError(f"{text}: V {shown(v)} is not offered: 3 to 30 in 1 mm steps; order {neighbors(v, 'kws_V', shown)} {P2320}")
    if "X" in values and not on_grid(x, "kws_X"):
        raise ValueError(f"{text}: X {shown(x)} is outside the printed 4.0 to 48.0 mm {P2320}")
    if not on_grid(t, "kws_T"):
        raise ValueError(f"{text}: T {shown(t)} is outside the printed 3.0 to 10.0 mm {P2320}")
    if hard and typ not in ("KWSB", "KWSC"):
        raise ValueError(f"{text}: HH is offered for KWSB and KWSC only {P2320}")
    if hard and shape != "A":
        raise ValueError(f"{text}: HH hardens the washer of shape A only {P2320}")
    if broken := shape_problem(shape, d, v, x):
        raise ValueError(f"{text}: {broken} {P2320}")
    rest = f"-{shape}-D{one_decimal(d) if d <= 205 else d // 10}-V{v // 10}"
    if "X" in values:
        rest += f"-X{one_decimal(x)}"
    rest += f"-T{one_decimal(t)}" + ("-HH" if hard else "")
    D, V, X = d / 10, v / 10, x / 10
    outer, hole = D, V
    if shape in "BDE":
        outer = round(D + (DRAWING["kws_D_upper"] + DRAWING["kws_D_lower"]) / 2, 4)
    if shape in "BC":
        hole = round(V + (DRAWING["kws_V_upper"] + DRAWING["kws_V_lower"]) / 2, 4)
    dims = {"outer": outer, "hole": hole, "x": X, "thickness": t / 10, "D": D, "V": V, "hard": hard}
    return _part(typ, "kws", f"smkb-kws-{shape.lower()}", shape, rest, dims, alteration="HH" if hard else "", shape=shape)


FAMILIES = {"smkb": _smkb, "tasc": _tasc, "hollow": _hollow, "flat": _slotted, "pilot": _slotted, "kws": _kws}


def _read(code):
    text = code.strip().upper()
    m = CODE.match(text)
    if not m:
        raise _not_a_code(text)
    typ, rest = m[1], m[2]
    family = TYPES[typ]["family"]
    rest = rest.removeprefix("-")
    return FAMILIES[family](typ, rest.split("-"), typ + ("-" if family == "kws" and rest else "") + rest)


def parse(code: str, **opts) -> Part:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    return hyphen.parse(code, _read, NotPrinted)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SMKB2.6-10", "TASC1-0.5-3.0", "SGP6A-45.0", "WLHS4", "KWSB-B-D12.0-V5-X5.0-T3.0"]:
        print(parse(c))
