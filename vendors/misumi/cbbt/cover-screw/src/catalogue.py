"""MISUMI cover screws (CBBT, FCBBS, FGUTM, FGUTS, FRNCS, GUTBG, GUTBT): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2400 (CBBT; FGUTM, FGUTS, FRNCS and
FCBBS with configurable lengths) and p.2401 (GUTBG, GUTBT). Public catalog pages only; no MISUMI CAD.
Codes: CBBT<M>-<L>; every other type <type><M>-<thread length>-<L>. L never includes the head. The thread is at the tip.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI cover screw"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
HEADS = _load("heads.csv")
RANGES = _load("ranges.csv")
SCALED = _load("scaled.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
LISTS: dict = {}                       # row key -> {thread length as printed: [L as printed]}
for _row in read_csv(DATA / "lengths.csv"):
    LISTS.setdefault(_row["family"] + _row["M"], {})[_row["thread_length"]] = _row["lengths"].split("|")

# SolidCraft takes one separator between the type and M, and ignores case; the other hyphens are part of the code.
TYPE = re.compile(rf"^({'|'.join(TYPES)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9]{1,2})-([0-9][0-9.]{0,5})(?:-([0-9][0-9.]{0,5}))?$")
WHOLE = re.compile(r"^(0|[1-9][0-9]*)$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class CoverScrew:
    code: str
    part_type: str
    family: str
    size: int
    key: str
    thread_length: float
    length: float
    A: float                           # head diameter (A, A1 or A2)
    E: float                           # head height (E, E1 or E2); FRNCS has the collar below it
    E_kind: str
    B: float | None                    # hexagon across flats
    C_min: float | None                # CBBT, FCBBS: smallest depth of the hexagon, to its flat floor
    t_max: float | None                # GUTBG: largest depth to the tip of the cone; GUTBT: to the flat floor
    d_limits: tuple
    seat_r: float                      # 0 when no round is printed (FRNCS), or when the thread reaches the head
    collar_d: float | None
    collar_h: float
    material: str
    surface: str
    strength_class: str
    page: str
    source: str

    @property
    def neck(self):
        """Length of the relieved shank between the head and the thread."""
        return self.length - self.thread_length


def _any(names, last=" or "):
    return last.join(filter(None, [", ".join(names[:-1]), names[-1]]))


def _page(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def _sizes(typ):
    return [str(r["M"]) for r in HEADS.values() if r["family"] == TYPES[typ]["family"]]


def _write(typ, size, thread, length):
    return f"{typ}{size}-{length}" if TYPES[typ]["style"] == "fixed" or not thread else f"{typ}{size}-{thread}-{length}"


def offered(typ, size, thread, length):
    """Whether the page offers the screw; the lengths are the texts of the code."""
    key = f"{TYPES[typ]['family']}{size}"
    if TYPES[typ]["style"] != "range":
        return length in LISTS.get(key, {}).get(thread, [])
    if key not in RANGES or not WHOLE.match(thread) or not WHOLE.match(length):
        return False
    r = RANGES[key]
    return (r["thread_min"] <= int(thread) <= r["thread_max"] and r["length_min"] <= int(length) <= r["length_max"]
            and int(thread) <= int(length))


def _meant(typ, size, thread, length):
    return f"; did you mean {_write(typ, size, thread, length)}?" if offered(typ, size, thread, length) else ""


def _others(typ, size, length):
    """The other screws of the size that the page lists with this L."""
    lists = LISTS[f"{TYPES[typ]['family']}{size}"]
    codes = [_write(typ, size, t, length) for t, lengths in lists.items() if length in lengths]
    return f"; L {length} mm is offered as {_any(codes)}" if codes else ""


def _fixed_problem(name, typ, size, thread, length):
    page = _page(typ)
    (fixed, lengths), = LISTS[f"{typ}{size}"].items()
    if thread:
        near = _meant(typ, size, fixed, length) if thread == fixed else _meant("FCBBS", size, thread, length)
        return f"{name}: {typ} takes no thread length; for M{size} it is always {fixed} mm {page}{near}"
    if length in lengths:
        return ""
    near = f"; L {length} mm is offered as {_write('FCBBS', size, fixed, length)}" if offered("FCBBS", size, fixed, length) else ""
    return f"{name}: L {length} mm is not listed for M{size} {page}; listed: {', '.join(lengths)}{near}"


def _list_problem(name, typ, size, thread, length):
    page, lists = _page(typ), LISTS[f"{typ}{size}"]
    if thread not in lists:
        return (f"{name}: thread length {thread} mm is not listed for M{size} {page}; listed: {', '.join(lists)}"
                + _meant(typ, size, length, thread))
    if length in lists[thread]:
        return ""
    return (f"{name}: L {length} mm is not listed for M{size} with thread length {thread} mm {page}; listed: {', '.join(lists[thread])}"
            + _others(typ, size, length))


def _range_problem(name, typ, size, thread, length):
    page, r = _page(typ), RANGES[f"{TYPES[typ]['family']}{size}"]
    if not WHOLE.match(thread) or not WHOLE.match(length):
        return (f"{name}: the thread length and L come in 1 mm steps {page}, such as "
                f"{_write(typ, size, r['thread_min'], r['length_max'])}")
    near = _meant(typ, size, length, thread)
    if not r["thread_min"] <= int(thread) <= r["thread_max"]:
        return f"{name}: thread length {thread} mm is outside the printed range {r['thread_min']} to {r['thread_max']} mm for M{size} {page}{near}"
    if not r["length_min"] <= int(length) <= r["length_max"]:
        return f"{name}: L {length} mm is outside the printed range {r['length_min']} to {r['length_max']} mm for M{size} {page}{near}"
    if int(thread) > int(length):
        return f"{name}: thread length {thread} mm is longer than L {length} mm; the page allows at most L {page}{near}"
    return ""


def problem(typ, size, thread, length):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = f"{typ}{size}-{thread}-{length}" if thread else f"{typ}{size}-{length}"
    if size not in _sizes(typ):
        return f"{name}: M{size} is not listed {_page(typ)}; listed: {', '.join('M' + s for s in _sizes(typ))}"
    return {"fixed": _fixed_problem, "list": _list_problem, "range": _range_problem}[TYPES[typ]["style"]](name, typ, size, thread, length)


def _missing(typ, size, length):
    """A code with one length only, of a type whose code has two."""
    if size not in _sizes(typ):
        return problem(typ, size, "", length)
    near = _others(typ, size, length) if TYPES[typ]["style"] == "list" else ""
    return f"{typ}{size}-{length}: the thread length is missing; the code is {typ}{size}-<thread length>-<L> {_page(typ)}{near}"


def parse(code: str, **opts) -> CoverScrew:
    if opts:
        raise ValueError("MISUMI cover screws have no order options")
    text = code.strip()
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()

    def read_code(whole):
        parts = REST.match(whole[len(typ):]) if whole.startswith(typ) else None
        if not parts:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        size, first, second = parts.groups("")
        if not second and TYPES[typ]["style"] != "fixed":
            raise NotPrinted(_missing(typ, size, first))
        return _screw(typ, size, first if second else "", second or first)

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _screw(typ, size, thread, length):
    if message := problem(typ, size, thread, length):
        raise ValueError(message)
    kind = TYPES[typ]
    key = f"{kind['family']}{size}"
    row = HEADS[key]
    if kind["style"] == "fixed":
        thread = next(iter(LISTS[key]))
    knurled = bool(row["collar_d"])
    value = lambda name: row[name] or None
    return CoverScrew(
        code=_write(typ, size, thread, length), part_type=typ, family=kind["family"], size=row["M"], key=key,
        thread_length=float(thread), length=float(length), A=row["A"], E=row["E"], E_kind=row["E_kind"], B=value("B"),
        C_min=value("C_min"), t_max=value("t_max"), d_limits=(row["d"] + DRAWING["d_lower"], row["d"] + DRAWING["d_upper"]),
        seat_r=0 if knurled or thread == length else DRAWING["seat_r"], collar_d=value("collar_d"),
        collar_h=DRAWING["collar_h"] if knurled else 0, material=kind["material"], surface=kind["surface"],
        strength_class=str(kind["strength_class"]), page=str(row["page"]), source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["CBBT5-20", "FRNCS6-8-20", "GUTBG5-3-16", "GUTBT8-10-20"]:
        print(parse(c))
