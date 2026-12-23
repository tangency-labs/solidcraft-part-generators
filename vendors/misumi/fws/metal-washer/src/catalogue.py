"""MISUMI configurable metal washers (FWS and FWAS families): code parser and dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.2310 and 2311, the edition with the
added specifications (file 2019_US_2310_001). Code: <type>-D<D>-V<V>-T<T>, then at most two alterations.
Public catalog pages only; no MISUMI CAD. Sizes are compared in tenths of a millimeter, as parametric/*/generator.rhai does.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI metal washer"
NOT_A_CODE = f"not a {NAME} ordering code; write it as FWS-D10-V5-T2: the type, then D, V and T (2019 US catalog p.2310)"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


def _tenths(value):
    return int(round(10 * float(value)))


TYPES = _load("types.csv")
DIAMETERS = _load("diameters.csv")
BORES = _load("bores.csv")
WALLS = _load("walls.csv")
GAPS = _load("tolerance_gaps.csv")
KEYWAY = _load("keyway.csv")
LIMITS = {k: r["value"] for k, r in _load("limits.csv").items()}
KINDS = ("WSC", "WCC", "WCV", "WVE", "VKC", "DKC", "HKC", "KC", "SC", "CC", "CV")
VALUED = ("SC", "WSC", "CC", "WCC", "CV", "WCV", "WVE")
TOLERANCE = ("VKC", "DKC", "HKC")
CODE = re.compile(r"^(%s)-D([0-9.]+)-V([0-9.]+)-T([0-9.]+)(?:-([A-Z0-9.]+))?(?:-([A-Z0-9.]+))?$" % "|".join(sorted(TYPES, key=len, reverse=True)), re.I)
SIZE = re.compile(r"^([0-9]{1,3})(?:\.([0-9])0*)?$")


@dataclass
class Washer:
    code: str
    part_type: str
    grade: str
    d: float                # D
    v: float                # V, 0 for no hole
    t: float                # T
    bore: float             # the hole drawn: V, or WVE; 0 for none
    alterations: list = field(default_factory=list)
    shape: str = ""         # the alteration that changes the shape: "", SC, WSC, KC, CC, WCC, CV, WCV
    value: float = 0        # its value (SC, WSC, chamfer)
    key_b: float = 0
    key_t: float = 0
    material: str = ""
    surface: str = ""
    page: str = ""
    source: str = "S1"


def size(text):
    """Tenths of a millimeter of a size written as 15, 15.5 or 50.0, else None."""
    m = SIZE.match(text)
    return int(m[1]) * 10 + int(m[2] or 0) if m else None


def shown(tenths):
    return f"{tenths // 10}.{tenths % 10}" if tenths % 10 else f"{tenths // 10}"


def written(text):
    value = size(text)
    return text if value is None else shown(value)


def _on_grid(value, row):
    low, high, step = _tenths(row["from"]), _tenths(row["to"]), _tenths(row["step"])
    return low <= value <= high and (value - low) % (step or 1) == 0


def band(d):
    return next((row for row in DIAMETERS.values() if d is not None and _on_grid(d, row)), None)


def wall(wall_class, d):
    """D-V the page asks for at least, in tenths."""
    return next(_tenths(r["less"]) for r in WALLS.values() if r["wall"] == wall_class and d <= _tenths(r["d_to"]))


def gap(d):
    return next(_tenths(r["gap"]) for k, r in GAPS.items() if d <= _tenths(k))


def key_row(v):
    return next(r for r in KEYWAY.values() if v <= _tenths(r["v_to"]))


def _limit(key):
    return _tenths(LIMITS[key])


def split(token):
    """(kind, value text) of an alteration token; kind "" when it is not printed."""
    for kind in KINDS:
        if token.startswith(kind):
            return kind, token[len(kind):]
    return "", token


def base_problem(typ, d, v, t, name, texts):
    kind = TYPES[typ]
    if band(d) is None:
        return f"{name}: D {texts[0]} is not offered: 4 to 20 in 0.5 steps, or 21 to 100 in 1 mm steps (2019 US catalog p.2310)"
    if d > _tenths(kind["d_max"]):
        if typ == "FWSAA":
            return f"{name}: FWSAA is offered only up to D 60 (the footnote prints it as FWASSA) (2019 US catalog p.2311)"
        return f"{name}: {typ} is offered only up to D {shown(_tenths(kind['d_max']))} (2019 US catalog p.2310-2311)"
    if v is None or not any(_on_grid(v, row) for row in BORES.values()):
        return f"{name}: V {texts[1]} is not offered: 0 (no hole), 2, 2.6, or 3 to 90 in 0.5 steps (2019 US catalog p.2310)"
    if kind["wall"] == "none" and v >= d:          # p.2311 prints no D/V condition for the precision grade
        return f"{name}: V {shown(v)} is not smaller than D {shown(d)} (2019 US catalog p.2311)"
    less = wall(kind["wall"], d) if kind["wall"] != "none" else 0
    if less and v and v > d - less:
        note = " in 2017 aluminum" if kind["wall"] == "al" else ""
        return f"{name}: V {shown(v)} leaves too little wall: D {shown(d)}{note} takes V up to {shown(d - less)} (2019 US catalog p.2310)"
    row = band(d)
    low, high = _tenths(row["t_min"]), _tenths(row["t_max"])
    if t is None or not low <= t <= high:
        return f"{name}: T {texts[2]} is not offered: D {shown(d)} takes T {shown(low)} to {shown(high)} in 0.1 steps (2019 US catalog p.2310)"
    if t < _tenths(kind["t_min"]):
        return f"{name}: T {shown(t)} is below {shown(_tenths(kind['t_min']))}, the least printed for {kind['material']} (2019 US catalog p.2310)"
    return ""


def _flat_problem(kind, value, d, v):
    if d <= _limit("flat_d_over"):
        return f"{kind} is not available for D 4 to 8"
    if value is None or value % 10:
        return f"{kind} goes in 1 mm steps"
    if kind == "SC":
        if 2 * value < v + 2 * _limit("sc_over_half_v"):
            return "SC must be V/2+2 or more"
        return f"SC {shown(value)} does not cut the outer diameter: it must be under D/2" if 2 * value >= d else ""
    if value < v + _limit("wsc_over_v"):
        return "WSC must be V+4 or more"
    return f"WSC {shown(value)} does not cut the outer diameter: it must be under D" if value >= d else ""


def _key_problem(d, v):
    if d > _limit("kc_d_max"):
        return "KC is not available for D 61 to 100"
    if v < _limit("kc_v_min"):
        return "KC needs V 8 or more"
    if v > max(_tenths(r["v_to"]) for r in KEYWAY.values()):
        return "KC is printed up to V 44"
    need = _tenths(key_row(v)["gap"])
    return f"KC needs D-V {shown(need)} or more for V {shown(v)}" if d - v < need else ""


def _tolerance_problem(typ, kind, d, v, t):
    if typ == "FWSSAB":
        return f"{kind} is not applicable for FWSSAB"
    if kind == "VKC" and (d < _limit("vkc_d_min") or v < _limit("vkc_v_min")):
        return "VKC needs D 6 or more and V 3 or more"
    if d < _limit("od_d_min"):
        return f"{kind} needs D 6 or more"
    if d - v < gap(d):
        return f"{kind} needs D-V {shown(gap(d))} or more for D {shown(d)}"
    if kind != "VKC" and d >= _limit("od_thick_d") and t < _limit("od_thick_t"):
        return f"{kind} needs T 1.5 or more when D is 43 or more"
    return ""


def _chamfer_problem(kind, value, d, v, t):
    if d > _limit("chamfer_d_max"):
        return f"{kind} is printed for D 20 or less"
    step = _limit("chamfer_step")
    if value is None or value < step or value % step:
        return f"{kind} goes in 0.5 mm steps"
    if kind.endswith("CV") and not v:
        return f"{kind} chamfers the hole, and V is 0"
    sides = 2 if kind.startswith("W") else 1
    if t - sides * value < _limit("chamfer_left"):
        return f"{kind}{shown(value)} leaves T-{shown(sides * value)} under 5"
    less = _limit("chamfer_small_wall") if d <= _limit("chamfer_small_d") else _limit("chamfer_large_wall")
    if 2 * value >= d - v - 2 * less:
        return f"{kind}{shown(value)} is too large: it must be under (D-V)/2-{shown(less)}"
    return ""


def _bore_problem(value, d, v):
    if not v:
        return "WVE changes the hole, and V is 0"
    if value is None:
        return "WVE goes in 0.1 mm steps"
    if value <= _limit("wve_over"):
        return "WVE must be over 13"
    return f"WVE {shown(value)} is not smaller than D {shown(d)}" if value >= d else ""          # the page prints only WVE>13


def one_problem(typ, token, d, v, t):
    kind, text = split(token)
    if not kind:
        return f"alteration {token} is not printed; printed: KC, SC, WSC, VKC, DKC, HKC, CC, WCC, CV, WCV, WVE"
    value = size(text)
    if kind not in VALUED:
        if text:
            return f"{kind} takes no value"
        return _key_problem(d, v) if kind == "KC" else _tolerance_problem(typ, kind, d, v, t)
    if not text:
        return f"{kind} needs a value, such as {kind}{'15.2' if kind == 'WVE' else '1' if kind[-1] in 'CV' and kind[0] in 'CW' and kind != 'WSC' else '10'}"
    if kind.endswith("SC"):
        return _flat_problem(kind, value, d, v)
    if kind == "WVE":
        return _bore_problem(value, d, v)
    return _chamfer_problem(kind, value, d, v, t)


def pair_problem(a, b):
    """The page forbids CC/WCC with CV/WCV and WVE with VKC. A tolerance change adds no shape, so it goes with anything else;
    two alterations that both change the shape are not modeled."""
    x, y = split(a)[0], split(b)[0]
    kinds = {x, y}
    if not x or not y:
        return ""                      # one_problem names the token that is not printed
    if x == y:
        return f"{x} is written twice"
    if kinds & {"CC", "WCC"} and kinds & {"CV", "WCV"}:
        return "CC/WCC and CV/WCV cannot be used together"
    if kinds == {"VKC", "WVE"}:
        return "WVE cannot be used with VKC"
    if kinds == {"DKC", "HKC"}:
        return "DKC and HKC both set the O.D. tolerance"
    return "" if kinds & set(TOLERANCE) else f"the combination of {a} and {b} is not modeled"


def hole_drawn(v, tokens):
    """The hole a tolerance change is checked against: WVE's where the code changes it."""
    for token in tokens:
        kind, text = split(token)
        if kind == "WVE" and (size(text) or 0) > 0:
            return size(text)
    return v


def token_written(token):
    kind, text = split(token)
    return kind + written(text) if kind and text else token


def problem(typ, texts, tokens):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    d, v, t = (size(x) for x in texts)
    name = f"{typ}-D{written(texts[0])}-V{written(texts[1])}-T{written(texts[2])}" + "".join("-" + token_written(a) for a in tokens)
    if message := base_problem(typ, d, v, t, name, texts):
        return message
    if len(tokens) == 2 and (message := pair_problem(*tokens)):
        return f"{name}: {message} (2019 US catalog p.2311)"
    for token in tokens:
        if message := one_problem(typ, token, d, hole_drawn(v, tokens) if split(token)[0] in TOLERANCE else v, t):
            return f"{name}: {message} (2019 US catalog p.2311)"
    return ""


def parse(code: str, **opts) -> Washer:
    if opts:
        raise ValueError("MISUMI metal washers have no order options")
    if not (m := CODE.match(code.strip())):
        raise ValueError(NOT_A_CODE)
    typ, texts, tokens = m[1].upper(), (m[2], m[3], m[4]), [a.upper() for a in (m[5], m[6]) if a]
    if message := problem(typ, texts, tokens):
        raise ValueError(message)
    d, v, t = (size(x) for x in texts)
    kind = TYPES[typ]
    out = Washer(code="-".join([typ, "D" + shown(d), "V" + shown(v), "T" + shown(t), *map(token_written, tokens)]), part_type=typ,
                 grade=kind["grade"], d=d / 10, v=v / 10, t=t / 10, bore=v / 10, alterations=[token_written(a) for a in tokens],
                 material=kind["material"], surface=kind["surface"], page=f"{kind['page']:g}")
    for token in tokens:
        alteration, text = split(token)
        if alteration == "WVE":
            out.bore = size(text) / 10
        elif alteration not in TOLERANCE:
            out.shape, out.value = alteration, (size(text) or 0) / 10
        if alteration == "KC":
            out.key_b, out.key_t = key_row(v)["b"], key_row(v)["t"]
    return out


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["FWSSC-D71-V50.0-T10.0", "FWASB-D15.5-V5.5-T2.6"]:
        print(parse(c))
