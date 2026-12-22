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
MODELED = TYPES.keys() | SQUARE_TYPES.keys() | THICK_TYPES.keys() | THICK_SQUARE_TYPES.keys()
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

FORMAT = 'ordering rule: type followed by catalog size; alterations not modeled'


def parse(code, **opts):
    """The part of a code written as the catalog prints it: type and size with nothing between them (STHR10, STHRL20 and
    STHR10-MB on US p.294; STHRBN10 and STHRBNL12-MB on p.296)."""
    code = code.strip().upper()
    if code.startswith(('E-', 'C-')):
        hint = REFUSED.get(code[:2] + re.sub(r'[-_/. ]', '', code[2:]))
        message = 'not sold on MISUMI US (2019 US catalog)'
        if hint: message += '; US standard code: '+hint
        raise ValueError(message)
    match = re.fullmatch(r'([A-Z]+)([-_/. ]?)([0-9]+M?)(?:-(.*))?', code)
    if not match: raise ValueError(FORMAT)
    typ, stray, size, alteration = match.groups()
    part = listed(typ, size, alteration)
    if stray:
        raise ValueError(code+': did you mean '+part.code+'?')
    return part


def listed(typ, size, alteration):
    """The catalog's rules for a type, a size and an alteration (None without a hyphen after the size)."""
    families = ((TYPES, SIZES, AVAILABILITY), (SQUARE_TYPES, SQUARE_SIZES, SQUARE_AVAILABILITY),
                (THICK_TYPES, THICK_SIZES, THICK_AVAILABILITY),
                (THICK_SQUARE_TYPES, THICK_SQUARE_SIZES, THICK_SQUARE_AVAILABILITY))
    family = next((f for f in families if typ in f[0]), None)
    if family is None:
        raise ValueError('valid type, not modeled' if typ in KNOWN_TYPES else 'unknown shaft-support type')
    types, sizes, availability = family
    thick = types is THICK_TYPES or types is THICK_SQUARE_TYPES
    page, alteration_page = ('296', '297') if thick else ('294', '295')
    if alteration not in (None, 'MB'):
        raise ValueError('ordering rule: only one MB accessory alteration is available (US p.'+alteration_page+')')
    if size not in sizes:
        raise ValueError('size not listed in 2019 US p.'+page)
    if typ in ('ATHR', 'BTHR', 'ATHS') and size in ('8M', '10M'):
        raise ValueError('6061 aluminum not available for 8M or 10M (US p.294)')
    if types[typ]['long_sleeve'] == 'true' and float(sizes[size]['long_length']) == 0:
        starred = '12, 16, 20, 25, 30, 35, 40, 50' if thick else '12, 16, 20, 25, 30'
        raise ValueError('long sleeve only for starred sizes '+starred+' (US p.'+page+')')
    if typ.endswith('T') and size not in MOUNTING_TAPS:
        raise ValueError('tapped mounting holes only for starred sizes 8M, 10M, 12, 15, 16, 20, 25, 30 (US p.294)')
    if size not in availability[typ]:
        message = 'type/size not available in 2019 US p.'+page+' Available Types table'
        if types is THICK_TYPES: message += '; aluminum only starred *2 sizes; long sleeve only *1 sizes'
        raise ValueError(message)
    if not sizes[size]['hole_d']:
        raise ValueError(D1_GAP)
    accessory = alteration or 'NONE'
    return Support(typ+size+('-MB' if alteration else ''), typ, size, accessory)
