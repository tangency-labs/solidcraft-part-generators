"""HIWIN FSI miniature ground ball screws, complete with both machined ends: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, HIWIN "Ballscrews Technical Information", form S99TE22-2009, printed
pages 88-97 (one page with drawing and code table per model) and 39 (nomenclature).
Code: R<diameter>-<lead and turns>-FSI-<thread length L1>-<total length L3>-0.008; only the printed pairs of lengths exist. 1R is the same single
start screw. The axis is X, x = 0 is the end face on the side of the fine thread and the collar; the flange is on the left end of the nut.
Public catalog pages only; no HIWIN CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "HIWIN FSI miniature ball screws"
ACCURACY = "0.008"


def _load(name, text=()):
    return {r["key"]: {k: v if k in text else num(v) for k, v in r.items() if k != "key"} for r in read_csv(DATA / name)}


SIZES = _load("sizes.csv", ("turns",))
SCREWS = _load("screw.csv")
NUTS = _load("nut.csv")
THREADS = _load("threads.csv")
OFFERS = _load("offers.csv")
SPELLINGS = _load("spellings.csv")
MARKS = _load("marks.csv")
RULES = {k: r["value"] for k, r in _load("rules.csv").items()}

# As SolidCraft reads a code: letter case does not matter, one separator may stand after R and after FSI, the other hyphens are part of it.
SEPARATOR = r"(?:[ \-_/.](?=[A-Z0-9]))?"
MODELS = "|".join(re.escape(k) for k in sorted((*SIZES, *SPELLINGS), key=len, reverse=True))
CODE = re.compile(r"^(1R|R)" + SEPARATOR + "(" + MODELS + r")-FSI(?:" + SEPARATOR + r"([A-Z0-9][A-Z0-9.\-]*))?$", re.I | re.A)
SHARED = "14-4T3"                 # without lengths this model belongs to the nut table of p.67 (hiwin.fsi.ball-screw)


@dataclass
class BallScrew:
    code: str
    size: str              # the model as the page writes it, also the configuration row
    d: int                 # printed shaft diameter
    lead: float
    screw: dict            # data/screw.csv
    nut: dict              # data/nut.csv
    length: int            # L3, end face to end face
    thread_l: int          # L1
    l2: int                # L2, collar face to the right shoulder
    stroke: int
    nut_x: float           # left face of the nut
    page: int
    source: str


def at_page(number):
    return f"(HIWIN S99TE22-2009 p.{number})"


def code_of(start, size, tail=""):
    return f"{start}{size}-FSI" + (f"-{tail}" if tail else "")


def pairs(size):
    return [f"{r['l1']}-{r['l3']}" for r in OFFERS.values() if r["size"] == size]


def codes(size):
    """The printed codes of a model, as one text."""
    return ", ".join(f"R{size}-FSI-{pair}-{ACCURACY}" for pair in pairs(size))


def marked(start, size, tail):
    """The refusal of a printed option or note letter: it changes the part and is not modeled."""
    parts = tail.split("-")
    for i, part in enumerate(parts):
        if part in MARKS:
            rest = "-".join(parts[:i] + parts[i + 1:])
            text = f"{code_of(start, size, tail)}: {part}, {MARKS[part]['name']}, is printed {at_page(39)} but not modeled"
            return text + ("" if problem(start, size, rest) else f"; without it: {code_of(start, size, rest)}")
    return ""


def problem(start, size, tail):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = code_of(start, size, tail)
    if size in SPELLINGS:
        right = SPELLINGS[size]["model"]
        text = f"{name}: the catalog writes this model {right} {at_page(SIZES[right]['page'])}; "
        return text + (f"offered: {codes(right)}" if problem(start, right, tail) else f"did you mean {code_of(start, right, tail)}?")
    page = at_page(SIZES[size]["page"])
    if not tail:
        return f"{name}: this miniature screw is printed only complete, nut on shaft with both ends machined {page}; offered: {codes(size)}"
    if text := marked(start, size, tail):
        return text
    parts = tail.split("-")
    if len(parts) != 3:
        return f"{name}: after FSI the code has <thread length>-<total length>-{ACCURACY} {page}; offered: {codes(size)}"
    if parts[2] != ACCURACY:
        return f"{name}: accuracy {parts[2]} is not printed for this model, only {ACCURACY}, grade C3 {page}"
    if f"{size}-{parts[0]}-{parts[1]}" not in OFFERS:
        return f"{name}: lengths {parts[0]}-{parts[1]} are not printed for this model {page}; offered: {', '.join(pairs(size))}"
    return ""


def parse(code: str, **opts) -> BallScrew:
    if opts:
        raise ValueError("HIWIN ball screws have no order options")
    text = code.strip()
    m = CODE.match(text)
    if not m or (m[2].upper() == SHARED and not m[3]):
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    start, size, tail = m[1].upper(), m[2].upper(), (m[3] or "").upper()
    if message := problem(start, size, tail):
        raise ValueError(message)
    row, screw, nut = SIZES[size], SCREWS[size], NUTS[size]
    offer = OFFERS[size + "-" + tail.rsplit("-", 1)[0]]
    shoulder = offer["l3"] - screw["right_l"]
    return BallScrew(code=code_of(start, size, tail), size=size, d=row["d"], lead=row["lead"], screw=screw, nut=nut, length=offer["l3"],
                     thread_l=offer["l1"], l2=offer["l2"], stroke=offer["stroke"], nut_x=shoulder - (offer["l1"] + nut["nut_l"]) / 2,
                     page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["R8-2T3-FSI-110-168-0.008"]:
        print(parse(c))
