"""MISUMI internal retaining rings (RTWN, RTWS), hair pins (RNPN, JNPN, JNSPN) and cotter pins (NPN, NSPN): ordering-code parser and
catalog values.

Source S1: MISUMI FA catalog 2019 US, p.2460, "Retaining Rings: Internal C-Rings / Hair Pins / Cotter Pins". Every number is in
data/*.csv. Values scaled from the drawings are in data/scaled.csv (status derived) and are never dimension-checked; outlines the
page does not size are listed in data/appearance.csv. The threaded inserts HLTS and HLSS of p.2461 are not modeled.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
PAGE = "2019 US catalog p.2460"
CODE = re.compile(r"^(RTWN|RTWS|RNPN|JNSPN|JNPN|NSPN|NPN)[ _/-]?([0-9.]+)(?:-([0-9]+))?$", re.I)
NUMBER = re.compile(r"^(?:\d+(?:\.\d*)?|\.\d+)$")


def _load(name, key="key"):
    return {str(r[key]): {k: (r[k] if k in ("key", "L_list", "sizes_text") else num(r[k])) for k in r} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
TABLES = {"internal-ring": _load("rings.csv"), "hair-pin-rn": _load("rnpn.csv"), "hair-pin-jn": _load("jn.csv"),
          "cotter-pin": _load("cotter.csv")}
SCALED = {(r["key"], r["name"]): float(r["value"]) for r in read_csv(DATA / "scaled.csv")}
SCALED_PREFIX = {"internal-ring": "RTW", "hair-pin-rn": "RNPN", "hair-pin-jn": "JN"}


@dataclass
class Part:
    code: str
    design: str
    part_type: str
    size: str
    length: float
    dims: dict
    scaled: dict
    name: str
    material: str
    finish: str
    page: str = "2460"
    source: str = "S1"


def _nearest(listed, wanted):
    """The listed spellings next to a number: the same number written differently, or the closest below and above."""
    value = float(wanted)
    same = [s for s in listed if float(s) == value]
    if same:
        return same
    below = [s for s in listed if float(s) < value]
    above = [s for s in listed if float(s) > value]
    return below[-1:] + above[:1]


def _unlisted(typ, size):
    listed = list(TABLES[TYPES[typ]["design"]])
    text = f"{typ}{size}: No. {size} is not listed for {typ} ({PAGE}); listed: {TYPES[typ]['sizes_text']}"
    if NUMBER.match(size):
        text += "; did you mean " + " or ".join(typ + s for s in _nearest(listed, size)) + "?"
    return ValueError(text)


def _no_length(typ, size):
    """A cotter code without a length: a listed size needs one, and a size run into its length gets its hyphen back."""
    rows = TABLES["cotter-pin"]
    if size in rows:
        codes = " or ".join(f"{typ}{size}-{n}" for n in rows[size]["L_list"].split("|"))
        return ValueError(f"{typ}{size}: add the length L ({PAGE}): {codes}")
    for key, row in rows.items():
        for n in row["L_list"].split("|"):
            if size == key + n:
                return ValueError(f"{typ}{size}: did you mean {typ}{key}-{n}?")
    return _unlisted(typ, size)


def parse(code: str, **opts) -> Part:
    if opts:
        raise ValueError("MISUMI retaining rings and pins have no order options")
    m = CODE.match(code.strip())
    if not m:
        raise ValueError(f"`{code.strip()[:40]}` is not a MISUMI retaining ring or pin ordering code; "
                         "expected e.g. RTWN20, RNPN8, JNSPN6 or NPN2-15")
    typ, size, length = m[1].upper(), m[2], m[3]
    design = TYPES[typ]["design"]
    if design == "cotter-pin" and length is None:
        raise _no_length(typ, size)
    if design != "cotter-pin" and length is not None:
        raise ValueError(f"{typ}{size}-{length}: {typ} codes take no length; did you mean {typ}{size}?")
    row = TABLES[design].get(size)
    if row is None:
        raise _unlisted(typ, size)
    number = f"{typ}{size}"
    if length is not None:
        listed = row["L_list"].split("|")
        if length not in listed:
            raise ValueError(f"{typ}{size}-{length}: L {length} mm is not listed for No. {size} ({PAGE}); listed: {', '.join(listed)}; "
                             "did you mean " + " or ".join(f"{typ}{size}-{n}" for n in _nearest(listed, length)) + "?")
        number += f"-{length}"
    prefix = SCALED_PREFIX.get(design)
    scaled = {name: value for (key, name), value in SCALED.items() if prefix and key == prefix + size}
    kind = TYPES[typ]
    return Part(code=number, design=design, part_type=typ, size=size, length=float(length or 0), dims=row, scaled=scaled,
                name=kind["name"], material=kind["material"], finish=kind["finish"])
