"""Catalog-only parsing and feature locations; never read recipe tables."""
from dataclasses import dataclass
from pathlib import Path
import re
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
PREFIX = "BBA"
PAGE = "2020"
NAME = "MISUMI BBA setup plates"

def load(name):
    return [{k:num(v) for k,v in r.items()} for r in read_csv(DATA / name)]

SIZES = {str(r['key']):r for r in load('sizes.csv')}
HOLES = load('holes.csv')
EDGES = {str(r['key']):r for r in load('edges.csv')}
CONFLICTS = {(str(r['profile']),str(r['row'])):r['why'] for r in load('conflicts.csv')}
TAPS = {str(r['key']):r for r in load('taps.csv')}

@dataclass
class Plate:
    code: str
    key: str
    row: dict
    holes: list
    part_type: str = PREFIX

def problem(key):
    if key in ("4-200-200", "6-200-200"):
        return PREFIX + key + ": p.2020 prints 100 between the mounting holes, but F = 25 and the drawing with corner holes give 150"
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
    if why := problem(key):
        raise ValueError(why)
    return Plate(PREFIX+key,key,SIZES[key],[h for h in HOLES if str(h['size'])==key])
