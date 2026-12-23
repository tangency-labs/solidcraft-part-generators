"""MISUMI roller chain sprockets 25B and 35B (SP25B, SSP25B, SP35B, BSP35B, SSP35B): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1512 (25B) and p.1513 (35B):
types, drawings, the size tables, the keyway and set screw table and the notes; S2, p.2409, the coarse pitch of M4 to M8.
Code: <type><teeth>-<S or N>-<bore>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI roller chain sprockets 25B and 35B"


def _load(name):
    return {str(r["key"]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
SERIES = _load("series.csv")
BORES = _load("bores.csv")
EXCEPTIONS = _load("bore_exceptions.csv")
THREADS = _load("threads.csv")
CONFLICTS = _load("conflicts.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}


def ranges(numbers):
    """16-26, 28, 30: the printed tooth counts in short form."""
    out, run = [], []
    for n in numbers + [None]:
        if run and n == run[-1] + 1:
            run.append(n)
            continue
        if run:
            out += [f"{run[0]}-{run[-1]}"] if len(run) > 2 else [str(x) for x in run]
        run = [n]
    return ", ".join(out)


LISTED = {typ: ranges([int(r["teeth"]) for r in SIZES.values() if r["type"] == typ]) for typ in TYPES}

# SolidCraft takes one separator between the type and the number of teeth, and ignores case; the other hyphens are part of the code.
TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([1-9][0-9]{0,2})-([A-Z])-([1-9][0-9]{0,2}K?)$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Sprocket:
    code: str
    key: str
    part_type: str
    series: str
    teeth: int
    spec: str              # S: plain pilot bore; N: keyway and two tapped holes
    bore_code: str
    bore: float            # D
    pitch_d: float         # Dp
    outside_d: float       # Do
    tooth_w: float         # 2.8 or 4.3
    hub_d: float           # H
    groove_d: float        # GD; 0 without the hub groove
    groove_w: float        # 4.4; 0 without the hub groove
    length: float          # L
    tap_off: float         # script l
    key_b: float           # b2; 0 for S
    key_t: float           # t2; 0 for S
    screw: int             # M; 0 for S
    material: str
    surface: str
    page: str
    source: str


def printed(value):
    """The cell as a text: 9, 27.5, 10|10K; "" when it is empty."""
    if value is None:
        return ""
    return f"{value:g}" if isinstance(value, float) else str(value)


def problem(typ, teeth, spec, bore):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    page = f"(2019 US catalog p.{TYPES[typ]['page']})"
    key = typ + teeth
    name = f"{key}-{spec}-{bore}"
    if spec not in ("S", "N"):
        return f"{name}: bore specification {spec} is not printed {page}; write S (pilot bore) or N (keyway and two tapped holes)"
    if key not in SIZES:
        return f"{name}: {typ} with {teeth} teeth is not listed {page}; listed: {LISTED[typ]}"
    row = SIZES[key]
    offered = printed(row["n_bores"]).split("|")
    pilot = printed(row["s_bore"])
    if key in CONFLICTS:
        clash = CONFLICTS[key]
        text = (f"{name}: the page prints two pitch diameters Dp for {teeth} teeth, {printed(clash['printed'])} for {typ} and "
                f"{printed(clash['other'])} for B{typ}, so {key} is not made {page}")
        return text + (f"; B{name} (black oxide) is" if spec == "N" and bore in offered else "")
    if spec == "S":
        if pilot == "":
            near = typ[1:] + teeth
            text = f"{name}: {typ} is not offered with the pilot bore S {page}"
            return text + ("" if near in CONFLICTS else f"; {near}-S-{printed(SIZES[near]['s_bore'])} (no black oxide) is")
        if bore == pilot:
            return ""
        text = f"{name}: the pilot bore S of {key} is {pilot} mm {page}; write {key}-S-{pilot}"
        return text + (f", or {key}-N-{bore} for the bore with keyway" if bore in offered else "")
    if bore in offered:
        return ""
    text = f"{name}: bore {bore} is not offered as N for {key} {page}; printed: {', '.join(offered)}"
    return text + (f"; the pilot bore is {key}-S-{pilot}" if bore == pilot else "")


def parse(code: str, **opts) -> Sprocket:
    if opts:
        raise ValueError("MISUMI sprockets have no order options")
    text = code.strip().upper()
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text}` is not a {NAME} ordering code")
    typ, rest = m[1], m[2]

    def read_code(whole):
        """`whole` is the type and the rest; the type is known."""
        parts = REST.match(whole[len(typ):]) if whole.startswith(typ) else None
        if not parts:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        return _sprocket(typ, *parts.groups())

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _sprocket(typ, teeth, spec, bore):
    if message := problem(typ, teeth, spec, bore):
        raise ValueError(message)
    kind, row = TYPES[typ], SIZES[typ + teeth]
    series = SERIES[kind["series"]]
    keyed = BORES[f"{kind['series']}-{bore}"] if spec == "N" else None
    odd = EXCEPTIONS.get(f"{kind['series']}-{teeth}-{bore}")
    grooved = row["GD"] not in ("", None)
    return Sprocket(code=f"{typ}{teeth}-{spec}-{bore}", key=row["key"], part_type=typ, series=kind["series"], teeth=int(teeth), spec=spec,
                    bore_code=bore, bore=float(keyed["D"] if keyed else row["s_bore"]), pitch_d=float(row["Dp"]), outside_d=float(row["Do"]),
                    tooth_w=float(series["tooth_w"]), hub_d=float(row["H"]), groove_d=float(row["GD"]) if grooved else 0.0,
                    groove_w=float(series["groove_w"]) if grooved else 0.0, length=float(row["L"]), tap_off=float(row["l"]),
                    key_b=float(keyed["b2"]) if keyed else 0.0, key_t=float(keyed["t2"]) if keyed else 0.0,
                    screw=int((odd or keyed)["M"]) if keyed else 0, material=kind["material"], surface=kind["surface"], page=str(row["page"]),
                    source=row["source"])


def all_codes():
    """Every code this generator makes."""
    out = []
    for key, row in SIZES.items():
        if key in CONFLICTS:
            continue
        if printed(row["s_bore"]):
            out.append(f"{key}-S-{printed(row['s_bore'])}")
        out += [f"{key}-N-{bore}" for bore in printed(row["n_bores"]).split("|")]
    return out


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SP25B16-N-10", "SSP35B17-S-11"]:
        print(parse(c))
