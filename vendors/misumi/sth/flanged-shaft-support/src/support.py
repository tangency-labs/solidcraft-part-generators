"""Independent US ordering rules; never reads design tables."""
from pathlib import Path
from dataclasses import dataclass
import csv
import re
DATA = Path(__file__).resolve().parent.parent / 'data'
def read(name):
    with (DATA / (name+'.csv')).open(newline='') as f:
        return list(csv.DictReader(f))
SIZES = {r['key']: r for r in read('sizes')}
TYPES = {r['key']: r for r in read('types')}
AVAILABILITY = {r['key']: set(r['sizes'].split('|')) for r in read('availability')}
ACCESSORIES = {r['key']: r for r in read('accessories')}
MOUNTING_TAPS = {r['key']: r for r in read('mounting-taps')}
KNOWN_TYPES = {r['key'] for r in read('known-types')}
REFUSED = {r['key']: r['standard'] for r in read('refused')}
@dataclass(frozen=True)
class Support:
    code: str
    part_type: str
    size: str
    accessory: str = "NONE"

    @property
    def screws(self):
        if self.accessory == "NONE":
            return None
        row = ACCESSORIES[self.size]
        black = TYPES[self.part_type]["surface"] in ("Black oxide", "Black anodize")
        return dict(thread_d=int(row["thread_d"]), length=int(row["length"]),
                    count=4 if TYPES[self.part_type]["long_sleeve"] == "true" else 2,
                    material="4137 Alloy Steel" if black else "Stainless Steel",
                    surface="Black Oxide" if black else "Unspecified")
    @property
    def mounting_d(self):
        return float(MOUNTING_TAPS[self.size]['thread_d'] if self.part_type.endswith('T') else self.spec['hole_d'])
    @property
    def spec(self): return SIZES[self.size]
def parse(code, **opts):
    code = code.strip().upper()
    if code.startswith(('E-', 'C-')):
        hint = REFUSED.get(code)
        message = 'not sold on MISUMI US (2019 US catalogue)'
        if hint: message += '; US standard code: '+hint
        raise ValueError(message)
    base, separator, alteration = code.partition('-')
    if separator and alteration != 'MB':
        raise ValueError('ordering rule: only one MB accessory alteration is available (US p.295)')
    match = re.fullmatch(r'([A-Z]+)([0-9]+M?)', base)
    if not match: raise ValueError('ordering rule: type followed by catalog size; alterations not modelled')
    typ, size = match.groups()
    if typ not in TYPES:
        if typ in KNOWN_TYPES:
            raise ValueError('valid type, not modelled')
        raise ValueError('unknown shaft-support type')
    if size not in SIZES: raise ValueError('size not listed in 2019 US p.294')
    if typ in ('ATHR', 'BTHR') and size in ('8M', '10M'):
        raise ValueError('6061 aluminum not available for 8M or 10M (US p.294)')
    if TYPES[typ]['long_sleeve'] == 'true' and float(SIZES[size]['long_length']) == 0:
        raise ValueError('long sleeve only for starred sizes 12, 16, 20, 25, 30 (US p.294)')
    if typ.endswith('T') and size not in MOUNTING_TAPS:
        raise ValueError('tapped mounting holes only for starred sizes 8M, 10M, 12, 15, 16, 20, 25, 30 (US p.294)')
    if size not in AVAILABILITY[typ]:
        raise ValueError('type/size not available in 2019 US p.294 Available Types table')
    return Support(code, typ, size, 'MB' if separator else 'NONE')
