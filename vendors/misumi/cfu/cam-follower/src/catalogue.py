"""MISUMI standard cam followers, d 5 to 10 (CFUR, CFU, CFFR, CFR and their stainless and low dust forms): code parser and dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1070 "Cam Followers, Standard"
(crown and flat) and p.1071 (part number example and the substitution table for d 12 and above).
Code: <type><d>-<D>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI cam follower"
PAGE = "(2019 US catalog p.1070)"
NEW_PAGE = "(2019 US catalog p.1071)"
NEW_FROM = 12                               # d 12 and above was changed to new part types


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
SCALED = _load("scaled.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
UNPRINTED = {"CFUC": "CFURC", "CFRC": "CFFRC"}      # the low dust form is printed with a seal only


def _either(names):
    return "|".join(sorted(names, key=len, reverse=True))


# SolidCraft takes one separator between an offered type and what follows it.
TYPE = re.compile(rf"^({_either(TYPES)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9]{1,3})-([0-9]{1,3})$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Follower:
    code: str
    part_type: str
    key: str
    shape: str              # crowned or flat
    seal: bool
    d: float
    outer: float
    pitch: float
    width: float            # B, the outer ring
    overall: float          # B1, over both side plates
    length: float           # L, head face to thread end
    hole_d: float           # d1
    thread_length: float    # l
    round_r: float          # r
    seat_min: float         # f
    plate_d: float          # scaled
    hole_h: float           # scaled
    crown_r: float          # 0 for a flat outer ring
    thread: str
    outer_lower: float
    d_lower: float
    width_lower: float
    material: str
    nut: str
    use: str
    page: str
    source: str


def problem(typ, d, outer):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = f"{typ}{d}-{outer}"
    if typ in UNPRINTED:
        near = UNPRINTED[typ]
        text = f"{name}: the low dust type is printed with a seal only {PAGE}"
        return text + (f"; did you mean {near}{d}-{outer}?" if f"{d}-{outer}" in SIZES else "")
    bores = list(dict.fromkeys(f"{r['d']:g}" for r in SIZES.values()))
    if d not in bores:
        if not d.startswith("0") and int(d) >= NEW_FROM:
            return f"{name}: d {NEW_FROM} and above was changed to a new part type, {TYPES[typ]['replacement']}, which is not modeled {NEW_PAGE}"
        return f"{name}: d {d} mm is not listed {PAGE}; listed: {', '.join(bores)}"
    if f"{d}-{outer}" not in SIZES:
        listed = ", ".join(f"{r['D']:g}" for r in SIZES.values() if f"{r['d']:g}" == d)
        return f"{name}: D {outer} mm is not listed for d {d} mm {PAGE}; listed: {listed}"
    return ""


def _longest(typ, rest):
    """CFUC5-13 is read as CFU and "C5-13": the letters belong to the type."""
    for _ in range(2):
        more = typ + rest[:1]
        if not rest or more not in TYPES and more not in UNPRINTED:
            break
        typ, rest = more, rest[1:]
    return typ, rest


def _suggest(typ, rest):
    """The code lacks a hyphen: every real code with one more; always refuses. The same steps as generator.rhai."""
    typ, rest = _longest(typ, rest)
    if len(rest) > 1 and rest[0] in "-." and rest[1] not in "-.":
        rest = rest[1:]
    if typ in UNPRINTED and (pair := REST.match(rest)):
        raise ValueError(problem(typ, *pair.groups()))
    names = []
    for i in range(1, len(rest)):
        pair = REST.match(rest[:i] + "-" + rest[i:])
        if pair and not problem(typ, *pair.groups()):
            names.append(f"{typ}{pair[1]}-{pair[2]}")
    if not names:
        raise NotPrinted(f"`{typ}{rest}` is not a {NAME} ordering code")
    head = ", ".join(names[:-1])
    raise NotPrinted(f"{typ}{rest}: did you mean {head + ' or ' if head else ''}{names[-1]}?")


def parse(code: str, **opts) -> Follower:
    if opts:
        raise ValueError("MISUMI cam followers have no order options")
    text = code.strip()
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    if pair := REST.match(rest):
        return _follower(typ, *pair.groups())
    _suggest(typ, rest)


def _follower(typ, d, outer):
    if message := problem(typ, d, outer):
        raise ValueError(message)
    kind, key = TYPES[typ], f"{d}-{outer}"
    row, scaled = SIZES[key], SCALED[key]
    flat = kind["shape"] == "flat"
    crown = 0 if flat else DRAWING["crown_r_large" if row["d"] >= DRAWING["crown_large_from"] else "crown_r_small"]
    if flat:
        outer_lower = DRAWING["D_flat_lower_large" if row["D"] >= DRAWING["D_flat_large_from"] else "D_flat_lower_small"]
    else:
        outer_lower = DRAWING["D_crown_lower"]
    thread = f"M{row['d']:g}" + ("x1.25" if row["d"] == 10 else "")
    return Follower(code=f"{typ}{key}", part_type=typ, key=key, shape=kind["shape"], seal=kind["seal"] == "yes", d=row["d"], outer=row["D"],
                    pitch=row["pitch"], width=row["B"], overall=row["B1"], length=row["L"], hole_d=row["d1"], thread_length=row["l"],
                    round_r=row["r"], seat_min=row["f"], plate_d=scaled["plate_d"], hole_h=scaled["hole_h"], crown_r=crown, thread=thread,
                    outer_lower=outer_lower, d_lower=DRAWING["d_lower_large" if row["d"] >= DRAWING["d_large_from"] else "d_lower_small"],
                    width_lower=DRAWING["B_lower"], material=kind["material"], nut=kind["nut"], use=kind["use"], page=str(row["page"]),
                    source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["CFUR10-22", "CFFR5-13"]:
        print(parse(c))
