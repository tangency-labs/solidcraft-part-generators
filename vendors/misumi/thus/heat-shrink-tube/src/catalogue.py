"""THUS unshrunk dimensions, read only from cited catalog data."""
from dataclasses import dataclass
from pathlib import Path
import re
from runtime.table import read_csv, num
DATA = Path(__file__).resolve().parent.parent / "data"
SIZES = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "sizes.csv")}
@dataclass
class Tube:
    code: str
    key: str
    row: dict
    part_type: str = "THUS"

def problem(key):
    if key in SIZES:
        return ""
    if key in ("1", "2"):
        return "THUS" + key + ": did you mean THUS" + key + ".0?"
    return "THUS" + key + ": nominal No. is not listed on 2019 US p.1980; listed: 0.8, 1.0, 1.5, 2.0"

def parse(code, **opts):
    text = code.strip().upper()
    match = re.fullmatch(r"THUS(?:[ _/-])?([A-Z0-9.]+)", text)
    if opts or not match:
        raise ValueError("`" + text + "` is not a MISUMI THUS unshrunk heat-shrink tubes ordering code")
    key = match[1]
    if why := problem(key):
        raise ValueError(why)
    return Tube("THUS" + key, key, SIZES[key])
