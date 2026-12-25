"""MISUMI metal collars (KNCL, NCL, ASC, FNCL, FAS and their forms): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.2324 and 2325 "Metal Collars"
(file 2019_US_2324_002). Codes: <type><V>-<D>-<L> for the types of p.2324, <type>-V<V>-D<D>-L<L>[-VKC] for the hardened types of p.2325.
Public catalog pages only; no MISUMI CAD. Sizes are compared in tenths of a millimeter, as parametric/*/generator.rhai does.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI metal collar"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


def _tenths(value):
    return int(round(10 * float(value)))


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
LENGTHS = [str(r["L"]) for r in _load("lengths.csv").values()]
DIAMETERS = _load("diameters.csv")
BORES = _load("bores.csv")
WALLS = _load("walls.csv")
CHAMFERS = _load("chamfers.csv")
VKC = _load("vkc.csv")
LIMITS = {k: r["value"] for k, r in _load("limits.csv").items()}
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}

# The four templates of the design in their order. One separator between a part of the code and the next is optional in SolidCraft.
_SEP = r"(?:[ \-_/.](?=[A-Z0-9]))?"
_TEXT = r"([A-Z0-9][A-Z0-9.]{0,7})"
_REST = r"([A-Z0-9][A-Z0-9._ \-]{0,39})"
_ALT = r"(?:-([A-Z0-9]{1,8}))?"


def _types(form):
    return "(" + "|".join(sorted((k for k, r in TYPES.items() if r["form"] == form), key=len, reverse=True)) + ")"


HARD = re.compile(rf"^{_types('lettered')}-V{_SEP}{_TEXT}-D{_SEP}{_TEXT}-L{_SEP}{_TEXT}{_ALT}$")
HARD_ANY = re.compile(rf"^{_types('lettered')}{_SEP}{_REST}$")
PLAIN = re.compile(rf"^{_types('plain')}{_SEP}{_TEXT}-{_TEXT}-{_TEXT}{_ALT}$")
PLAIN_ANY = re.compile(rf"^{_types('plain')}{_SEP}{_REST}$")
SIZE = re.compile(r"^(0|[1-9][0-9]{0,2})(?:\.([0-9])0*)?$")
SHAPED = re.compile(r"^[0-9.]+$")


@dataclass
class Collar:
    code: str
    part_type: str
    grade: str
    v: float
    d: float
    length: float
    alteration: str
    v_limits: tuple | None      # None with VKC: the page prints H7 without its limits
    d_limits: tuple
    length_limits: tuple
    chamfer: tuple              # the printed range of the outer edge chamfer
    material: str
    surface: str
    hardness: str
    page: str
    source: str


def size(text):
    """Tenths of a millimeter of a size written as 15, 15.5 or 15.0, else None."""
    m = SIZE.match(text)
    return int(m[1]) * 10 + int(m[2] or 0) if m else None


def shown(tenths):
    return f"{tenths // 10}.{tenths % 10}" if tenths % 10 else f"{tenths // 10}"


def written(text):
    value = size(text)
    return text if value is None else shown(value)


def _page(typ):
    return f" (2019 US catalog p.{TYPES[typ]['page']})"


def _on_grid(value, rows):
    for row in rows.values():
        low, high, step = (_tenths(row[c]) for c in ("from", "to", "step"))
        if low <= value <= high and (value - low) % (step or 1) == 0:
            return True
    return False


def wall_gap(rule, value):
    """The least D-V, in tenths, of the first printed band of `rule` that reaches `value`."""
    return next(_tenths(r["gap"]) for r in WALLS.values() if r["rule"] == rule and value <= _tenths(r["to"]))


def spell(typ, texts, alt):
    """The ordering code as the page of this type prints it."""
    v, d, l = map(written, texts)
    code = f"{typ}-V{v}-D{d}-L{l}" if TYPES[typ]["form"] == "lettered" else f"{typ}{v}-{d}-{l}"
    return code + (f"-{alt}" if alt else "")


def _range_problem(typ, text, low, high, note=""):
    value = size(text)
    if value is None:
        return f"L {text} is not a length in 0.1 mm steps, such as 25 or 25.5{_page(typ)}"
    if low <= value <= high:
        return ""
    return f"L {shown(value)} mm is outside the printed range {shown(low)} to {shown(high)} mm{note}{_page(typ)}"


def _fixed_problem(typ, which, texts):
    v, d, l = map(written, texts)
    rows = [r for r in SIZES.values() if which == "configurable" or r["selectable"] == "yes"]
    bores = list(dict.fromkeys(str(r["V"]) for r in rows))
    if v not in bores:
        return f"V {v} mm is not listed{_page(typ)}; listed: {', '.join(bores)}"
    outers = [str(r["D"]) for r in rows if str(r["V"]) == v]
    if d not in outers:
        return f"D {d} mm is not listed for V {v} mm{_page(typ)}; listed: {', '.join(outers)}"
    if which == "selectable":
        if l in LENGTHS:
            return ""
        also = TYPES[typ]["also"]
        note = f"; {also} takes L in 0.1 mm steps" if also != "none" else ""
        return f"L {l} mm is not listed{_page(typ)}; listed: {', '.join(LENGTHS)}{note}"
    row = SIZES[f"{v}-{d}"]
    return _range_problem(typ, texts[2], _tenths(row["l_min"]), _tenths(row["l_max"]), f" for V {v} mm")


def _wall_problem(typ, v, d, l):
    if TYPES[typ]["wall"] == "o1" and d - v < (gap := wall_gap("o1", d)):
        return f"V {shown(v)} mm leaves too little wall: D {shown(d)} mm in O1 tool steel takes V up to {shown(d - gap)} mm{_page(typ)}"
    gap = wall_gap("length", l)
    if d - v >= gap:
        return ""
    short = next(_tenths(r["to"]) for r in WALLS.values() if r["rule"] == "length")
    band = "above" if l > short else "up to"
    return f"the wall (D-V)/2 must be {shown(gap // 2)} mm or more for L {band} {shown(short)} mm{_page(typ)}"


def _free_problem(typ, texts):
    v, d = size(texts[0]), size(texts[1])
    if v is None or not _on_grid(v, BORES):
        return f"V {written(texts[0])} mm is not offered: 2, 2.6, or 3 to 90 in 0.5 mm steps{_page(typ)}"
    if d is None or not _on_grid(d, DIAMETERS):
        return f"D {written(texts[1])} mm is not offered: 4 to 20 in 0.5 mm steps, or 21 to 100 in 1 mm steps{_page(typ)}"
    most = _tenths(TYPES[typ]["d_max"])
    if d > most:
        return f"{typ} is offered only up to D {shown(most)} mm{_page(typ)}"
    return (_range_problem(typ, texts[2], _tenths(LIMITS["l_min"]), _tenths(LIMITS["l_max"]))
            or _wall_problem(typ, v, d, size(texts[2])))


def _vkc_problem(v, d, l):
    limit = {k: _tenths(value) for k, value in LIMITS.items()}
    if not limit["vkc_d_min"] <= d <= limit["vkc_d_max"]:
        return f"VKC needs D {shown(limit['vkc_d_min'])} to {shown(limit['vkc_d_max'])} mm"
    if v < limit["vkc_v_min"]:
        return f"VKC needs V {shown(limit['vkc_v_min'])} mm or more"
    if l > limit["vkc_l_max"]:
        return f"VKC needs L {shown(limit['vkc_l_max'])} mm or less"
    most = v * LIMITS["vkc_ratio_small" if v < limit["vkc_v_small"] else "vkc_ratio"]
    if l > most:
        return f"VKC needs L {shown(most)} mm or less for V {shown(v)} mm"
    gap = next(_tenths(r["gap"]) for r in VKC.values() if d <= _tenths(r["d_to"]))
    return f"VKC needs D-V {shown(gap)} mm or more for D {shown(d)} mm" if d - v < gap else ""


def _alt_problem(typ, texts, alt):
    source = " (2019 US catalog p.2325)"
    if alt != "VKC":
        return f"alteration {alt} is not printed; printed: VKC{source}"
    if TYPES[typ]["form"] != "lettered":
        return f"VKC is printed for the hardened types only{source}"
    message = _vkc_problem(*map(size, texts))
    return message + source if message else ""


def problem(typ, texts, alt):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    which = TYPES[typ]["table"]
    message = _free_problem(typ, texts) if which == "free" else _fixed_problem(typ, which, texts)
    if not message and alt:
        message = _alt_problem(typ, texts, alt)
    return f"{spell(typ, texts, alt)}: {message}" if message else ""


def _loose(rest):
    """(texts, alteration) of 6-12-25.5 or V6-D12-L25.5, else None."""
    parts = rest.split("-")
    if len(parts) not in (3, 4):
        return None
    texts = [part.removeprefix(letter) for part, letter in zip(parts, "VDL")]
    alt = parts[3] if len(parts) == 4 else ""
    if not all(map(SHAPED.match, texts)) or len(parts) == 4 and not re.fullmatch(r"[A-Z0-9]+", alt):
        return None
    return texts, alt


def _misread(typ, rest):
    """The refusal of a code that is not written as the page prints it; it names the right code where there is one."""
    if read := _loose(rest):
        return problem(typ, *read) or hyphen.message(typ + rest, [spell(typ, *read)])
    codes = []
    for i in range(1, len(rest)):
        read = _loose(rest[:i] + "-" + rest[i:])
        if read and not problem(typ, *read):
            codes.append(spell(typ, *read))
    if codes:
        return hyphen.message(typ + rest, codes)
    example = "NCLCH-V6-D12-L25.5" if TYPES[typ]["form"] == "lettered" else "NCLB3-5-10.5"
    return f"not a {NAME} ordering code; write it as {example}{_page(typ)}"


def parse(code: str, **opts) -> Collar:
    if opts:
        raise ValueError("MISUMI metal collars have no order options")
    text = code.strip().upper()
    for whole, loose in ((HARD, HARD_ANY), (PLAIN, PLAIN_ANY)):
        if m := whole.match(text):
            typ, texts, alt = m[1], [m[2], m[3], m[4]], m[5] or ""
            if not all(map(SHAPED.match, texts)):
                v, d, l = texts
                rest = f"V{v}-D{d}-L{l}" if whole is HARD else f"{v}-{d}-{l}"
                raise ValueError(_misread(typ, rest + (f"-{alt}" if alt else "")))
            if message := problem(typ, texts, alt):
                raise ValueError(message)
            return _collar(typ, texts, alt)
        if m := loose.match(text):
            raise ValueError(_misread(m[1], m[2]))
    raise ValueError(f"`{text}` is not a {NAME} ordering code")


def _collar(typ, texts, alt):
    kind = TYPES[typ]
    v, d, length = (size(t) / 10 for t in texts)
    band = next(r for r in CHAMFERS.values() if d <= r["d_to"])
    return Collar(code=spell(typ, texts, alt), part_type=typ, grade=kind["grade"], v=v, d=d, length=length, alteration=alt,
                  v_limits=None if alt else (v + DRAWING["V_lower"], v + DRAWING["V_upper"]),
                  d_limits=(d + DRAWING["D_lower"], d + DRAWING["D_upper"]),
                  length_limits=(length + kind["l_lower"], length + kind["l_upper"]), chamfer=(band["c_min"], band["c_max"]),
                  material=kind["material"], surface=kind["surface"], hardness=kind["hardness"], page=str(kind["page"]), source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["KNCLB3-5-10", "NCLCH-V6-D12-L25.5"]:
        print(parse(c))
