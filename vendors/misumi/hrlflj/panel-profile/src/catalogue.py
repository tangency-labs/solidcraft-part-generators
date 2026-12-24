"""MISUMI panel slide rails, rail connectors, sheet holders, slide spacer and sliding door extrusions: ordering codes and printed sizes.

Sources (data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US p.2910-2911 (HRLFLJ, HRLCN, HRLSP, HRLCS);
S2, the same catalog p.2981 (HFHRF5, HFHRF6, HFHRT6, HRLFL, HRLSP). Public catalog pages only; no MISUMI CAD.
Codes: <type>-<L>; HFHRF5-2020-<L>, HFHRF6-3030-<L>, HFHRT6-3030-<L> with -LTP, -RTP or -TPW; HRLSP alone (2000 mm).
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI panel rails and sheet holders"
TEXT = ("key", "type", "family", "name", "material", "surface", "series", "tap", "source", "page", "status")


def _value(column, cell):
    if column in TEXT:
        return cell
    return None if cell == "" else float(cell)


PROFILES = {r["key"]: {k: _value(k, v) for k, v in r.items()} for r in read_csv(DATA / "profiles.csv")}
SCALED: dict = {}                       # key -> {name: value}: unprinted sizes scaled from the drawings, never checked
for _r in read_csv(DATA / "scaled.csv"):
    SCALED.setdefault(_r["key"], {})[_r["name"]] = float(_r["value"])
ALTERATIONS = ("LTP", "RTP", "TPW")
SEP = r"[ \-_/.]"
SEPARATORS = " -_/."
TYPE = re.compile(rf"^({'|'.join(sorted(PROFILES, key=len, reverse=True))})(.*)$")
REST = re.compile(r"^[A-Z0-9][A-Z0-9.\-]*$")
LENGTH = re.compile(r"^([1-9][0-9]{0,5})(?:\.([0-9]))?$")


@dataclass
class Part:
    code: str
    key: str
    kind: int              # the number of the profile in data/profiles.csv
    family: str
    length: float
    tap_left: bool
    tap_right: bool
    size: dict             # the row of data/profiles.csv


def _number(value):
    return f"{value:g}"


def size_of(row):
    """"2020" or "3030" for the door extrusions, whose part number carries it; "" for the others."""
    return row["type"].partition("-")[2]


def example(row):
    return row["type"] if row["length_fixed"] else row["type"] + "-1000"


def problem(key, rest):
    """Why the catalog does not offer the code `key` + `rest`, or "" when it does. generator.rhai gives the same words."""
    row = PROFILES[key]
    page = f"(2019 US catalog p.{row['page']})"
    name = key + (f"-{rest}" if rest else "")
    if row["length_fixed"]:
        if rest == "":
            return ""
        if rest == "SET":
            return f"{name}: HRLSP-SET is a set of 30 pieces, not one part; insert HRLSP {page}"
        return f"{name}: HRLSP is sold {_number(row['length_fixed'])} mm long only; did you mean HRLSP {page}?"
    parts = rest.split("-") if rest else []
    size = size_of(row)
    if size:
        if not parts or parts[0] != size:
            tail = parts[1:] if parts and parts[0] in ("2020", "3030") else parts
            return f"{name}: the part number is {row['type']}; did you mean {row['type']}-{'-'.join(tail) or '1000'} {page}?"
        parts = parts[1:]
    if not parts:
        return f"{name}: a length L in mm is missing, such as {example(row)} {page}"
    length, alts = parts[0], parts[1:]
    match = LENGTH.match(length)
    half = row["length_step"] == 0.5
    if not match or (match[2] or "0") not in (("0", "5") if half else ("0",)):
        steps = "0.5" if half else "1"
        return f"{name}: L {length} is not a length in {steps} mm steps {page}"
    value = float(length)
    low, high = row["length_min"], row["length_max"]
    if not low <= value <= high:
        return f"{name}: L {length} mm is outside the printed range {_number(low)} to {_number(high)} mm {page}"
    if not alts:
        return ""
    joined = "-".join(alts)
    if not row["tap"]:
        return f"{name}: {joined} is not offered; end tapping is printed for HFHRF and HFHRT only (2019 US catalog p.2981)"
    if sorted(alts) == ["LTP", "RTP"]:
        return f"{name}: tapping on both ends is ordered as TPW (2019 US catalog p.2981)"
    if len(alts) != 1 or alts[0] not in ALTERATIONS:
        return f"{name}: alteration {joined} is not printed; printed: LTP, RTP, TPW (2019 US catalog p.2981)"
    return ""


def _part(key, rest):
    if message := problem(key, rest):
        raise ValueError(message)
    row = PROFILES[key]
    parts = rest.split("-") if rest else []
    if size_of(row):
        parts = parts[1:]
    length = float(parts[0]) if parts else row["length_fixed"]
    alt = parts[1] if len(parts) > 1 else ""
    code = row["type"]
    if not row["length_fixed"]:
        code += "-" + _number(length) + (f"-{alt}" if alt else "")
    return Part(code=code, key=key, kind=list(PROFILES).index(key) + 1, family=row["family"], length=length,
                tap_left=alt in ("LTP", "TPW"), tap_right=alt in ("RTP", "TPW"), size=row)


def parse(code: str, **opts) -> Part:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    unknown = f"`{text}` is not a {NAME} ordering code"
    if not (match := TYPE.match(text)):
        raise ValueError(unknown)
    key, tail = match[1], match[2]
    if not tail:
        return _part(key, "")
    if tail[0] == "-" and REST.match(tail[1:]):
        return _part(key, tail[1:])
    joined = tail[1:] if tail[0] in SEPARATORS else tail          # the hyphen after the type is missing
    if not REST.match(joined):
        raise ValueError(unknown)
    if not problem(key, joined):
        raise ValueError(f"{key}{joined}: did you mean {key}-{joined}?")
    raise ValueError(f"`{key}{joined}` is not a {NAME} ordering code")


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HRLFLJ2-1000", "HFHRF6-3030-1500-TPW"]:
        print(parse(c))
