"""MISUMI hexagonal posts: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2208 (small hexagonal posts) and
p.2209 (hexagonal posts, both ends tapped). Codes: <type><B>-<L>, with -M<M>-N<N> (or MD, ND) on the types with configurable threads and
-LKC or -LVC on the types with configurable L. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI hexagonal post"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
NOT_PRINTED = _load("not-printed.csv")       # read only to be refused
SIZES = {"small": _load("small.csv"), "selectable": _load("selectable.csv"), "length": _load("length.csv"), "threads": _load("threads.csv")}
SIZES["stud"] = SIZES["small"]
SHORT_STUD = _load("short-stud.csv")         # L 5 and 6 of the types with a stud
TAP = _load("tap.csv")
TOLERANCE = _load("tolerance.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}
ALTERATIONS = ("LKC", "LVC")

TYPE = re.compile(rf"^({'|'.join(sorted([*TYPES, *NOT_PRINTED], key=len, reverse=True))})[ \-_/.]?(.*)$", re.I)
NUMBER = r"(?:0|[1-9][0-9]{0,3})(?:\.[0-9]{1,3})?"
THREAD = r"[0-9]{1,2}(?:\.[0-9])?"
SIZE_CODE = re.compile(rf"^({NUMBER})-({NUMBER})(?:-M(D?)({THREAD}))?(?:-N(D?)({THREAD}))?((?:-(?![MN]D?[0-9])[A-Z][A-Z0-9.]*)*)$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Post:
    code: str
    part_type: str
    form: str                          # small, stud, selectable, length, threads
    design: str
    b: float                           # across the flats
    c: float                           # across the corners, a printed reference
    length: float                      # hexagon only
    stud: float                        # stud, tip to hexagon; 0 on the tapped types
    m: str                             # left end
    n: str                             # right end
    m_depth: float                     # printed thread depth of the left hole; 0 on the stud types
    n_depth: float
    material: str
    surface: str
    page: str
    source: str = "S1"

    @property
    def meets(self):
        """The two printed thread depths fill the whole length."""
        return self.m_depth > 0 and self.m_depth + self.n_depth >= self.length - 1e-6


def shown(value):
    return f"{value:g}"


def on_step(value, step):
    q = value / step
    return abs(q - round(q)) < 1e-6


def spelled(items):
    return ", ".join(items.split("|"))


def order(typ):
    return f"{typ}<B>-<L>-M<M>-N<N>" if TYPES[typ]["form"] == "threads" else f"{typ}<B>-<L>"


def _size_problem(typ, name, size, page):
    info = TYPES[typ]
    if size not in SIZES[info["form"]]:
        return f"{name}: B {size} mm is not listed {page}; listed: {', '.join(SIZES[info['form']])}"
    if info["only_b"] and size != info["only_b"]:
        return f"{name}: B 4 and 5 are offered only as SLCB and SLCG {page}; {typ} has B {info['only_b']} only"
    if info["not_b"] and size == info["not_b"]:
        return f"{name}: B {size} is not available in aluminum alloy {page}"
    return ""


def _thread_letters(typ, name, size, m, n, page):
    """M and N belong to the types with configurable threads, both of them, and to no other type."""
    info = TYPES[typ]
    if info["form"] == "threads":
        if m is not None and n is not None:
            return ""
        return f"{name}: M and N are both needed; the code is {order(typ)} {page}; with a fixed thread it is {info['configurable_type']}"
    if m is None and n is None:
        return ""
    text = f"{name}: {typ} takes no M or N, its thread is M{SIZES[info['form']][size]['M']} for B {size} {page}"
    return text + (f"; with chosen threads it is {info['threads_type']}" if info["threads_type"] else "")


def _alteration_problem(typ, name, extra, page):
    if not extra:
        return ""
    form = TYPES[typ]["form"]
    if form in ("small", "stud"):
        return f"{name}: no alteration is printed for {typ} {page}"
    if "-" in extra:
        return f"{name}: the page shows a code with one alteration only, not {extra} {page}"
    if extra not in ALTERATIONS:
        return f"{name}: the alteration {extra} is not printed for {typ} {page}; printed: LKC, LVC"
    if form == "selectable":
        return f"{name}: {extra} is not available for the types with selectable L {page}; with configurable L it is {TYPES[typ]['configurable_type']}"
    return ""


def _length_problem(typ, name, size, length, extra, page):
    info = TYPES[typ]
    row = SIZES[info["form"]][size]
    value = float(length)
    if "lengths" in row:
        if shown(value) in row["lengths"].split("|"):
            return ""
        text = f"{name}: L {length} mm is not listed for B {size} {page}; listed: {spelled(row['lengths'])}"
        other = info["configurable_type"]
        if other and problem(other, f"{size}-{shown(value)}") == "":
            text += f"; it is offered as {other}{size}-{shown(value)}"
        return text
    lo, hi = float(row["l_min"]), float(row["l_max"])
    step = DRAWING["lkc_step"] if extra == "LKC" else DRAWING["l_step"]
    if not (lo <= value <= hi and on_step(value, step)):
        return f"{name}: L must be {shown(lo)} to {shown(hi)} mm in 0.5 mm steps, or 0.1 mm steps with LKC, for B {size} {page}"
    if extra == "LVC" and value > DRAWING["lvc_l_max"]:
        return f"{name}: LVC is offered only for L up to {shown(DRAWING['lvc_l_max'])} mm {page}"
    return ""


def _threads_problem(name, size, length, md, m, nd, n, page):
    listed = SIZES["threads"][size]["threads"]
    for letter, text in (("M", m), ("N", n)):
        if text not in listed.split("|"):
            return f"{name}: {letter} {text} is not listed for B {size} {page}; listed: {spelled(listed)}"
    altered = bool(md or nd)
    if altered and size == "5":
        return f"{name}: MD and ND are not available for B 5 {page}"
    fm, fn = (DRAWING["altered_factor" if d else "tap_factor"] for d in (md, nd))     # MD and ND each deepen their own end
    least = float(m) * fm + float(n) * fn
    if float(length) < least - 1e-6:
        with_md = ", with MD or ND," if altered else ""
        return f"{name}: L must be at least M x {shown(fm)} + N x {shown(fn)} = {shown(least)} mm{with_md} {page}"
    return ""


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does. The designs' generator.rhai gives the same words. `rest` is what
    follows the type; None means it is not written as the page writes a code."""
    if typ in NOT_PRINTED:
        row = NOT_PRINTED[typ]
        return f"{typ}: the page has no type of this name (2019 US catalog p.{row['page']}); {row['reason']}"
    got = SIZE_CODE.match(rest)
    if not got:
        return None
    size, length, md, m, nd, n, extra = got.groups()
    extra = extra[1:]
    page = f"(2019 US catalog p.{TYPES[typ]['page']})"
    name = f"{typ}{rest}"
    found = (_size_problem(typ, name, size, page) or _thread_letters(typ, name, size, m, n, page)
             or _alteration_problem(typ, name, extra, page) or _length_problem(typ, name, size, length, extra, page))
    if found or TYPES[typ]["form"] != "threads":
        return found
    return _threads_problem(name, size, length, md, m, nd, n, page)


def parse(code: str, **opts) -> Post:
    if opts:
        raise ValueError(f"{NAME}s have no order options")
    if not (match := TYPE.match(code.strip())):
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, rest = match[1].upper(), match[2].upper()

    def read_code(whole):
        """`whole` is the type and the rest; the type is known and never changes."""
        message = problem(typ, whole[len(typ):]) if whole.startswith(typ) else None
        if message is None:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        if message:
            raise ValueError(message)
        return _post(typ, whole[len(typ):])

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _post(typ, rest):
    size, length, md, m, nd, n, extra = SIZE_CODE.match(rest).groups()
    info = TYPES[typ]
    form, value = info["form"], float(length)
    row = SIZES[form][size]
    code = f"{typ}{size}-{shown(value)}"
    stud = 0.0
    if form == "threads":
        code += f"-M{md}{m}-N{nd}{n}"
        m_depth, n_depth = (float(t) * DRAWING["altered_factor" if d else "tap_factor"] for d, t in ((md, m), (nd, n)))
    else:
        m = n = row["M"]
        m_depth = n_depth = float(row["depth"]) if "depth" in row else float(m) * DRAWING["tap_factor"]
    if form == "stud":
        if shown(value) in SHORT_STUD:
            n_depth = float(SHORT_STUD[shown(value)]["depth"])
        stud, m_depth = n_depth, 0.0
    return Post(code=code + extra, part_type=typ, form=form, design="slcb-stud-post" if form == "stud" else "slcb-tapped-post",
                b=float(size), c=float(row["C"]), length=value, stud=stud, m=m, n=n, m_depth=m_depth, n_depth=n_depth,
                material=info["material"], surface=info["surface"], page=info["page"], source=info["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["BSLCB5.5-12", "SLCG5-20", "LSBF10-200-M4-N6"]:
        print(parse(c))
