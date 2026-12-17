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
THICK_SIZES = {r['key']: r for r in read('thick-sizes')}
THICK_TYPES = {r['key']: r for r in read('thick-types')}
THICK_AVAILABILITY = {r['key']: set(r['sizes'].split('|')) for r in read('thick-availability')}
SQUARE_SIZES = {r['key']: r for r in read('square-sizes')}
SQUARE_TYPES = {r['key']: r for r in read('square-types')}
SQUARE_AVAILABILITY = {r['key']: set(r['sizes'].split('|')) for r in read('square-availability')}
THICK_SQUARE_SIZES = {r["key"]: r for r in read("thick-square-sizes")}
THICK_SQUARE_TYPES = {r["key"]: r for r in read("thick-square-types")}
THICK_SQUARE_AVAILABILITY = {r["key"]: set(r["sizes"].split("|")) for r in read("thick-square-availability")}
KNOWN_TYPES = {r['key'] for r in read('known-types')}
REFUSED = {r['key']: r['standard'] for r in read('refused')}
@dataclass(frozen=True)
class Support:
    code: str
    part_type: str
    size: str
    accessory: str = "NONE"

    @property
    def type_spec(self): return (THICK_SQUARE_TYPES if self.part_type in THICK_SQUARE_TYPES else SQUARE_TYPES if self.square else THICK_TYPES if self.part_type in THICK_TYPES else TYPES)[self.part_type]
    @property
    def square(self): return self.part_type in SQUARE_TYPES or self.part_type in THICK_SQUARE_TYPES
    @property
    def thick(self): return self.part_type in THICK_TYPES or self.part_type in THICK_SQUARE_TYPES
    @property
    def screws(self):
        if self.accessory == "NONE":
            return None
        row = ACCESSORIES[self.size]
        if self.thick:
            length = 6 if self.size in ('40','50') else 5 if self.size in ('30','35') else 4 if self.size in ('20','25') else 3
            row = dict(thread_d=self.spec['thread_d'], length=length)
        black = self.type_spec["surface"] in ("Black oxide", "Black anodize")
        return dict(thread_d=int(row["thread_d"]), length=int(row["length"]),
                    count=4 if self.type_spec["long_sleeve"] == "true" else 2,
                    material="4137 Alloy Steel" if black else "Stainless Steel",
                    surface="Black Oxide" if black else "Unspecified")
    @property
    def mounting_d(self):
        return float(MOUNTING_TAPS[self.size]['thread_d'] if self.part_type.endswith('T') else self.spec['hole_d'])
    @property
    def spec(self): return (THICK_SQUARE_SIZES if self.part_type in THICK_SQUARE_TYPES else SQUARE_SIZES if self.square else THICK_SIZES if self.thick else SIZES)[self.size]
D1_GAP = 'd1-gap: p.296 prints a blank merged d1 cell for thick sizes 10, 12, and 13; mounting hole geometry cannot be modeled (S296; data/conflicts.csv)'

def parse(code, **opts):
    code = code.strip().upper()
    if code.startswith(('E-', 'C-')):
        hint = REFUSED.get(code)
        message = 'not sold on MISUMI US (2019 US catalog)'
        if hint: message += '; US standard code: '+hint
        raise ValueError(message)
    base, separator, alteration = code.partition('-')
    match = re.fullmatch(r'([A-Z]+)([0-9]+M?)', base)
    if not match: raise ValueError('ordering rule: type followed by catalog size; alterations not modeled')
    typ, size = match.groups()
    if separator and alteration != 'MB':
        page = '297' if typ in THICK_TYPES or typ in THICK_SQUARE_TYPES else '295'
        raise ValueError('ordering rule: only one MB accessory alteration is available (US p.'+page+')')
    if typ in THICK_SQUARE_TYPES:
        if size not in THICK_SQUARE_SIZES:
            raise ValueError('size not listed in 2019 US p.296')
        if size not in THICK_SQUARE_AVAILABILITY[typ]:
            raise ValueError('type/size not available in 2019 US p.296 Available Types table')
        if not THICK_SQUARE_SIZES[size]['hole_d']:
            raise ValueError(D1_GAP)
        return Support(code, typ, size, 'MB' if separator else 'NONE')
    if typ in SQUARE_TYPES:
        if size not in SQUARE_SIZES:
            raise ValueError('size not listed in 2019 US p.294')
        if size not in SQUARE_AVAILABILITY[typ]:
            raise ValueError('type/size not available in 2019 US p.294 Available Types table')
        return Support(code, typ, size, 'MB' if separator else 'NONE')
    if typ in THICK_TYPES:
        if size not in THICK_SIZES:
            raise ValueError('size not listed in 2019 US p.296')
        if size not in THICK_AVAILABILITY[typ]:
            raise ValueError('type/size not available in 2019 US p.296 Available Types table; aluminum only starred *2 sizes; long sleeve only *1 sizes')
        if not THICK_SIZES[size]['hole_d']:
            raise ValueError(D1_GAP)
        return Support(code, typ, size, 'MB' if separator else 'NONE')
    if typ not in TYPES:
        if typ in KNOWN_TYPES:
            raise ValueError('valid type, not modeled')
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
