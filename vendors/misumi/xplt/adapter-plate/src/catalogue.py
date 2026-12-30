"""Catalog-only parsing and feature locations; never read recipe tables."""
from dataclasses import dataclass
from pathlib import Path
import re
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
PREFIX = "XPLT"
PAGE = "2022"
NAME = "MISUMI XPLT stage adapter plates"

def load(name):
    return [{k:num(v) for k,v in r.items()} for r in read_csv(DATA / name)]

SIZES = {str(r['key']):r for r in load('sizes.csv')}
HOLES = load('holes.csv')
TAPS = {str(r['key']):r for r in load('taps.csv')}

@dataclass
class Plate:
    code: str
    key: str
    row: dict
    holes: list
    part_type: str = PREFIX

def problem(key):
    if key in SIZES:
        return ""
    for candidate in SIZES:
        if candidate.replace('-','') == key.replace('-',''):
            return PREFIX + key + ": did you mean " + PREFIX + candidate + "?"
    return PREFIX + key + ": size is not listed on 2019 US p." + PAGE + "; listed: " + ', '.join(SIZES)

def parse(code, **opts):
    text = code.strip().upper()
    m = re.fullmatch(PREFIX + r"(?:[ _/.\-])?([A-Z0-9.\-]+)", text)
    if opts or not m:
        raise ValueError("`" + text + "` is not a " + NAME + " ordering code")
    key = m[1]
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:-[A-Z0-9]+)?", key):
        raise ValueError("`" + text + "` is not a " + NAME + " ordering code")
    if why := problem(key):
        raise ValueError(why)
    return Plate(PREFIX+key,key,SIZES[key],[h for h in HOLES if str(h['size'])==key])
