"""Independent US catalogue reader; no geometry construction."""
import csv
import re
from pathlib import Path
from dataclasses import dataclass
DATA = Path(__file__).resolve().parent.parent / 'data'
def read(name):
    with (DATA / (name+'.csv')).open(newline='') as f:
        return list(csv.DictReader(f))
SIZES = {r['key']: r for r in read('sizes')}
TYPES = {r['key']: r for r in read('types')}
REFUSED = {r['key']: r['standard'] for r in read('refused')}
@dataclass(frozen=True)
class Holder:
    code: str
    part_type: str
    size: str
    height: float
    @property
    def spec(self): return SIZES[self.size]
def parse(code, **opts):
    code = code.strip().upper()
    if code.startswith(('E-', 'C-')):
        extra = '; US standard code: '+REFUSED[code] if code in REFUSED else ''
        raise ValueError('not sold on MISUMI US (2019 US catalogue)'+extra)
    m = re.fullmatch(r'(SHST[BMSAD]H?)([0-9]+)-([0-9]+(?:\.[0-9])?)', code)
    if not m:
        if re.match(r'(SHWT|SHA|SHF|SHT|SHPT|SHST[BMS]K|SHST[BMSA]N)',code):
            raise ValueError('valid type, not modelled')
        raise ValueError('Use SHST type, D and H; alterations are not supported')
    typ, size, h = m.groups()
    if size not in SIZES: raise ValueError('D must be a size in the 2019 US p.307 table')
    row = SIZES[size]; height = float(h)
    heights = [float(v) for v in row['heights'].split('|')]
    if TYPES[typ]['mode'] == 'H':
        if not min(heights) <= height <= max(heights):
            raise ValueError('H outside the printed configurable range (0.1 mm increments)')
    elif height not in heights:
        raise ValueError('H must be a printed selectable height')
    return Holder(code, typ, size, height)
