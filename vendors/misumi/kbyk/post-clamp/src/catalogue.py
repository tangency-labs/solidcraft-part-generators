"""MISUMI post clamps: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2270 (KBYK, KBYM, KBYS and their sets
with a post: types, drawing, sizes, available lengths) and p.2271 (BLQD to SLQD and BLQQD to SLQQD: types, drawings, sizes). S2, p.2409:
the coarse pitch of M5 and M6.
Codes: <type><D> for a clamp, <type><D>-<L> for a clamp with its post. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from pathlib import Path
from types import SimpleNamespace

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI post clamp"
PARALLEL_NAME = "MISUMI KBYK, KBYM and KBYS anti-rotation post clamps"
SQUARE_NAME = "MISUMI BLQD to SLQQD square-bore post clamps"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


PARALLEL_TYPES = _load("parallel_types.csv")
SQUARE_TYPES = _load("square_types.csv")
LENGTHS = {d: {k: str(v) for k, v in r.items()} for d, r in _load("lengths.csv").items()}
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
THREADS = _load("threads.csv")
COMPONENTS = _load("components.csv")
STAINLESS = "-304"             # the row of D 15 in 304 stainless steel, whose B differs (footnote of p.2270)


def _variants():
    """The printed rows, and one more for each D whose B differs in stainless steel, joined with the scaled values of the same key."""
    scaled, out = _load("parallel_scaled.csv"), {}
    for key, row in _load("parallel_sizes.csv").items():
        rows = [(key, row["B"])]
        if row["B_stainless"] not in ("", None):
            rows.append((key + STAINLESS, row["B_stainless"]))
        for name, b in rows:
            extra = {k: scaled[name][k] for k in ("bore_depth", "piece_l", "neck_d", "neck_h")}
            out[name] = {**row, "key": name, "B": b, **extra}
    return out


PARALLEL = _variants()
SQUARE = {k: {**r, "S": r["S"] if r["screws"] == 2 else 0, "W": w["W"]}
          for (k, r), w in zip(_load("square_sizes.csv").items(), _load("square_scaled.csv").values())}
PARALLEL_D = [k for k in PARALLEL if not k.endswith(STAINLESS)]

# SolidCraft takes one separator between the type and the rest, and ignores case; the other hyphens are part of the code.
TYPES = sorted([*PARALLEL_TYPES, *SQUARE_TYPES], key=len, reverse=True)
TYPE = re.compile(rf"^({'|'.join(TYPES)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
PARALLEL_REST = re.compile(r"^([0-9]{1,3})(?:-([0-9]{1,4}))?$")
SQUARE_REST = re.compile(r"^[0-9]{1,3}$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


def offered(typ, d):
    """The post lengths of a set, as printed in the table Available Types."""
    return LENGTHS[d][typ].split("|")


def parallel_problem(typ, d, length):
    """Why p.2270 does not offer the code, or "" when it does. The design's generator.rhai gives the same words."""
    page = f"(2019 US catalog p.{PARALLEL_TYPES[typ]['page']})"
    name = f"{typ}{d}" + (f"-{length}" if length else "")
    if d not in PARALLEL_D:
        return f"{name}: D {d} mm is not listed {page}; listed: {', '.join(PARALLEL_D)}"
    if PARALLEL_TYPES[typ]["post"] == "no":
        if not length:
            return ""
        sets = offered(typ + "S", d)
        meant = [length] if length in sets else sets
        verb = "is" if len(meant) == 1 else "are"
        noun = "set" if len(meant) == 1 else "sets"
        return f"{name}: {typ} is the clamp alone {page}; the {noun} with a post {verb} {', '.join(f'{typ}S{d}-{v}' for v in meant)}"
    lengths = ", ".join(offered(typ, d))
    if not length:
        return f"{name}: {typ} is a clamp with a post and needs its length L {page}; offered with D {d} mm: {lengths}"
    if length not in offered(typ, d):
        return f"{name}: L {length} mm is not offered with D {d} mm {page}; offered: {lengths}"
    return ""


def square_problem(typ, d):
    page = f"(2019 US catalog p.{SQUARE_TYPES[typ]['page']})"
    return "" if d in SQUARE else f"{typ}{d}: D {d} mm is not listed {page}; listed: {', '.join(SQUARE)}"


def _parallel(typ, d, length):
    if message := parallel_problem(typ, d, length):
        raise ValueError(message)
    kind = PARALLEL_TYPES[typ]
    key = d + STAINLESS if kind["material"].startswith("304") and d + STAINLESS in PARALLEL else d
    row = PARALLEL[key]
    return SimpleNamespace(code=f"{typ}{d}" + (f"-{length}" if length else ""), family="parallel", part_type=typ, key=key, kind=kind, spec=row,
                           post=kind["post"] == "yes", length=float(length) if length else None, thread_depth=DRAWING["thread_factor"] * row["M"],
                           flat=row["D1"] - row["D"] / 2, pilot=THREADS[str(row["M"])]["pilot"], source=row["source"], page=str(row["page"]))


def _square(typ, d):
    if message := square_problem(typ, d):
        raise ValueError(message)
    row, kind = SQUARE[d], SQUARE_TYPES[typ]
    return SimpleNamespace(code=typ + d, family="square", part_type=typ, key=d, kind=kind, spec=row, round=kind["right_bore"] == "round",
                           bore_limits=(row["D"] + row["D_lower"], row["D"] + row["D_upper"]),
                           round_limits=(row["D1"] + row["D1_lower"], row["D1"] + row["D1_upper"]), slit=DRAWING["slit_left"],
                           pilot=THREADS[str(row["M"])]["pilot"], source=row["source"], page=str(row["page"]))


def parse(code: str, **opts):
    if opts:
        raise ValueError("MISUMI post clamps have no order options")
    text = code.strip()
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    if typ in SQUARE_TYPES:
        if not SQUARE_REST.match(rest):
            raise NotPrinted(f"`{typ}{rest}` is not a {SQUARE_NAME} ordering code")
        return _square(typ, rest)
    longer = PARALLEL_REST.match(rest[1:]) if rest.startswith("S") and typ + "S" in PARALLEL_TYPES else None
    if longer and not parallel_problem(typ + "S", longer[1], longer[2] or ""):       # KBYK-S15-250: a hyphen inside the type
        raise NotPrinted(f"{typ} {rest}: did you mean {typ}{rest}?")

    def read_code(whole):
        """`whole` is the type and the rest; the type is known, so a hyphen is never put inside it."""
        parts = PARALLEL_REST.match(whole[len(typ):]) if whole.startswith(typ) else None
        if not parts:
            raise NotPrinted(f"`{whole}` is not a {PARALLEL_NAME} ordering code")
        return _parallel(typ, parts[1], parts[2] or "")

    return hyphen.parse(typ + rest, read_code, NotPrinted)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["KBYMS15-250", "SLQQD10"]:
        print(parse(c))
