"""MISUMI motor adapter centering tools for LX actuators (JIGLX): ordering-code parser and catalog dimensions.

Source (every number is in data/sizes.csv, each row citing sources.toml): MISUMI FA catalog 2019 US, pp.528, 532, 536 and 540, "Motor Adapter
Centering Tools". Code: JIGLX<series>-<D>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI JIGLX motor adapter centering tool"
MATERIAL = "5056 aluminum alloy, white anodized"

ROWS = {r["key"]: r for r in read_csv(DATA / "sizes.csv")}
SIZES = {key: {k: num(v) for k, v in r.items()} for key, r in ROWS.items()}
SERIES = list(dict.fromkeys(r["series"] for r in ROWS.values()))

# SolidCraft takes one separator between the type and the series, and ignores case; the hyphen before D is part of the code.
TYPE = re.compile(r"^JIGLX(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9]{1,3})-([0-9][0-9.]{0,4})$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Tool:
    code: str
    series: int             # the LX actuator series
    head: float             # D: fits the motor side of the adapter plate
    head_length: float      # T
    neck: float             # D1
    length: float           # L, overall
    bore: float             # d, open at the thick end
    pin: float              # d1 H7, open at the thin end
    pin_length: float       # l
    adapters: str
    material: str
    page: str
    source: str


def heads(series):
    return [key.split("-")[1] for key in SIZES if key.startswith(series + "-")]


def note(series):
    return f"(2019 US catalog p.{next(r['page'] for r in ROWS.values() if r['series'] == series)})"


def missing_head(series):
    return f"JIGLX{series}: the diameter D is missing {note(series)}; listed for JIGLX{series}: {', '.join(heads(series))}"


def problem(series, head):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = f"JIGLX{series}-{head}"
    if series not in SERIES:
        return f"{name}: JIGLX{series} is not listed (2019 US catalog pp.528-540); listed: {', '.join(SERIES)}"
    if head not in heads(series):
        return f"{name}: D {head} mm is not offered for JIGLX{series} {note(series)}; listed: {', '.join(heads(series))}"
    return ""


def parse(code: str, **opts) -> Tool:
    if opts:
        raise ValueError("MISUMI JIGLX centering tools have no order options")
    text = code.strip()
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    rest = m[1].upper()
    if rest in SERIES:
        raise ValueError(missing_head(rest))

    def read_code(whole):
        parts = REST.match(whole[5:]) if whole.startswith("JIGLX") else None
        if not parts:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        return _tool(*parts.groups())

    return hyphen.parse("JIGLX" + rest, read_code, NotPrinted)


def _tool(series, head):
    if message := problem(series, head):
        raise ValueError(message)
    row = SIZES[f"{series}-{head}"]
    return Tool(code=f"JIGLX{series}-{head}", series=row["series"], head=row["head_d"], head_length=row["head_t"], neck=row["neck_d"],
                length=row["length"], bore=row["bore_d"], pin=row["pin_d"], pin_length=row["pin_l"], adapters=row["adapters"], material=MATERIAL,
                page=str(row["page"]), source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["JIGLX20-20", "JIGLX30-38.1"]:
        print(parse(c))
