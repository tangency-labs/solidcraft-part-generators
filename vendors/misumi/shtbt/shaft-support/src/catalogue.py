"""MISUMI T-shaped cast shaft supports (SHTB set screw, SHTCN wide with side slit, SHTDN wide split): code reading and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.304 and 305; S2, p.2409, the coarse
pitch of the threads. Code: <type><No.> (No. is D then H) for the set screw type, <type><D> for the wide types. Public catalog pages only.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI T-shaped cast shaft supports"
DESIGNS = ("shtbt-set-screw", "shtbt-wide-slit", "shtbt-wide-split")
SIZE_FILES = {"shtbt-set-screw": ("set-sizes.csv", "No"), "shtbt-wide-slit": ("wide-slit-sizes.csv", "D"),
              "shtbt-wide-split": ("wide-split-sizes.csv", "D")}


def _load(name, key="key"):
    return {str(r[key]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = {design: _load(*file) for design, file in SIZE_FILES.items()}
THREADS = _load("threads.csv")
DEPTHS = _load("scaled-depths.csv", "D")

# SolidCraft takes one separator between the type and what follows, and ignores case. An N belongs to the type (the wide types).
SHORT = sorted({k.removesuffix("N") for k in TYPES}, key=len, reverse=True)
TYPE = re.compile(rf"^({'|'.join(SHORT)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)


@dataclass(frozen=True)
class Support:
    code: str
    part_type: str
    design: str
    size: str               # No. (set screw) or D (wide): the configuration row
    spec: dict              # the printed row of this size
    kind: dict              # the row of this type

    @property
    def split(self): return self.design == "shtbt-wide-split"
    @property
    def slit(self): return self.design == "shtbt-wide-slit"
    @property
    def wide(self): return self.design != "shtbt-set-screw"
    @property
    def depths(self): return DEPTHS[str(self.spec["D"])]


def page(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def near(design, typ, rest):
    """The code that was meant, as the end of a refusal, or nothing."""
    sizes, plain = SIZES[design], rest.replace("-", "")
    if plain != rest and plain in sizes:
        found = [plain]
    elif design == "shtbt-set-screw":
        found = [k for k, r in sizes.items() if plain == str(r["D"]) or (k.startswith(str(r["D"])) and plain.startswith(str(r["D"]))
                                                                        and len(plain) == len(str(r["D"])) + 2)]
    else:
        found = [k for k, r in sizes.items() if plain == k + str(r["H"])]
    return "; order " + " or ".join(typ + k for k in found) if found else ""


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    kind = TYPES[typ]
    if kind["made"] != "yes":
        nearest = f"; nearest: {kind['nearest']}" if kind["nearest"] else ""
        return f"{typ}{rest}: {kind['reason']}{nearest} {page(typ)}"
    design = kind["design"]
    if rest in SIZES[design]:
        return ""
    what = "No." if design == "shtbt-set-screw" else "D"
    return f"{typ}{rest}: {what} {rest} is not listed for {typ} {page(typ)}; listed: {', '.join(SIZES[design])}" + near(design, typ, rest)


def parse(code: str, **opts) -> Support:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    m = TYPE.match(text) if text.isascii() else None
    if not m:
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    typ, rest = m.groups()
    if rest.startswith("N"):
        typ, rest = typ + "N", rest[1:]
    if typ not in TYPES or not rest:
        raise ValueError(f"`{typ}{rest}` is not a {NAME} ordering code")
    if message := problem(typ, rest):
        raise ValueError(message)
    kind = TYPES[typ]
    return Support(code=typ + rest, part_type=typ, design=kind["design"], size=rest, spec=SIZES[kind["design"]][rest], kind=kind)
