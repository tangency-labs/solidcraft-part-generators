"""Independent US catalog reader; no geometry construction."""
import csv
import re
from pathlib import Path
from dataclasses import dataclass
DATA = Path(__file__).resolve().parent.parent / 'data'
def read(name):
    with (DATA / (name+'.csv')).open(newline='') as f:
        return list(csv.DictReader(f))
SIZES = {r['key']: r for r in read('sizes')}
WIDE_SIZES = {r['key']: r for r in read('wide_sizes')}
DOWEL_SIZES = {r['key']: r for r in read('dowel_sizes')}
DOWEL_TYPES = {r['key']: r for r in read('dowel_types')}
TYPES = {r['key']: r for r in read('types')}
WIDE_TYPES = {r['key']: r for r in read('wide_types')}
SIDE_WIDE_SIZES = {r['key']: r for r in read('side_wide_sizes')}
SIDE_WIDE_TYPES = {r['key']: r for r in read('side_wide_types')}
SIDE_SIZES = {r['key']: r for r in read('side_sizes')}
SIDE_TYPES = {r['key']: r for r in read('side_types')}
REFUSED = {r['key']: r['standard'] for r in read('refused')}
CAST_TYPES = {r['key']: r for r in read('cast_types')}
CAST_STANDARD_SIZES = {r['key']: r for r in read('cast_standard_sizes')}
CAST_WIDE_SIZES = {r['key']: r for r in read('cast_wide_sizes')}


def cast_order(code):
    """Validate the printed p.303 ordering grammar without claiming geometry.

    The standard ordering number includes alternate center heights (e.g. 1220).
    It is a table key, never an inferred shaft diameter or a free height option.
    """
    code = code.strip().upper()
    match = re.fullmatch(r'(SHASSN|SHATN|SHAMN|SHAN|SHASS|SHAKD|SHAT|SHAM|SHA)([0-9]+)', code,
                         flags=re.ASCII)
    if not match:
        raise ValueError('Use a printed SHA type and ordering number from 2019 US p.303; '
                         'separate height, tapping, length and finish alterations are not listed')
    typ, number = match.groups()
    family = CAST_TYPES[typ]['family']
    sizes = CAST_WIDE_SIZES if family == 'wide' else CAST_STANDARD_SIZES
    if number not in sizes:
        raise ValueError('Ordering number must be listed in the 2019 US p.303 '+family+' table')
    row = sizes[number]
    if family == 'standard' and typ not in row['types'].split('|'):
        raise ValueError(typ+' is not available for ordering number '+number+' in 2019 US p.303')
    if typ in ('SHAT', 'SHAM', 'SHASS') and number == '6':
        raise ValueError('valid type, not modeled; unresolved 2019 US p.303 ordering conflict: '
                         'No.6 availability dots contradict the starred-size restriction')
    if typ == 'SHAKD':
        raise ValueError('valid type, not modeled; unresolved 2019 US p.303 ordering conflict: '
                         'main type SHAKD differs from availability header SHAD; no alias is inferred')
    return typ, row


@dataclass(frozen=True)
class Holder:
    code: str
    part_type: str
    size: str
    height: float
    @property
    def type_spec(self):
        """Material and finish from the independent catalog ordering tables."""
        for inventory in (TYPES, WIDE_TYPES, DOWEL_TYPES, SIDE_TYPES, SIDE_WIDE_TYPES):
            if self.part_type in inventory:
                return inventory[self.part_type]
        raise ValueError('Unknown shaft support type: ' + self.part_type)

    def selection_rows(self, rows):
        """Declare alloy/coating evidence gaps from independent data/ tables."""
        spec = self.type_spec
        page = '2019 US p.' + spec['page'] if spec['page'].isdigit() else spec['page']
        source = spec['source'] + ' ' + page + ' material/finish table'
        for key in ('material', 'finish'):
            rows.rows.append(('GAP', key, spec[key], '-', '', source,
                              'DECLARED GAP: catalog selection; physical ' + key + ' not verified'))

    @property
    def spec(self): return (SIDE_WIDE_SIZES if self.part_type in SIDE_WIDE_TYPES else SIDE_SIZES if self.part_type in SIDE_TYPES else WIDE_SIZES if self.part_type in WIDE_TYPES else DOWEL_SIZES if self.part_type in DOWEL_TYPES else SIZES)[self.size]
def parse(code, **opts):
    if opts:
        raise ValueError('Ordering options must be encoded in the catalog code; external alterations are not supported')
    code = code.strip().upper()
    if code.startswith(('E-', 'C-')):
        extra = '; US standard code: '+REFUSED[code] if code in REFUSED else ''
        raise ValueError('not sold on MISUMI US (2019 US catalogue)'+extra)
    if code.startswith('SHA'):
        if code.startswith('SHAD'):
            raise ValueError('valid type, not modeled; unresolved 2019 US p.303 SHAD/SHAKD spelling; no alias is inferred')
        cast_order(code)
        raise ValueError(code + ': valid type, not modeled')
    m = re.fullmatch(r'(SHWT[BMSA]N|SHWT[BMSA]H?|SHST[BMSAD]H?|SHST[BMSA]N|SHST[BMS]K)([0-9]+)-([0-9]+(?:\.[0-9])?)', code, flags=re.ASCII)
    if not m:
        if re.match(r'(SHWT|SHA|SHF|SHT|SHPT|SHST[BMS]K|SHST[BMSA]N)',code):
            raise ValueError(code + ': valid type, not modeled')
        raise ValueError('Use SHST type, D and H; alterations are not supported')
    typ, size, h = m.groups()
    sizes = SIDE_WIDE_SIZES if typ in SIDE_WIDE_TYPES else SIDE_SIZES if typ in SIDE_TYPES else WIDE_SIZES if typ in WIDE_TYPES else DOWEL_SIZES if typ in DOWEL_TYPES else SIZES
    if size not in sizes: raise ValueError('D must be a size in the 2019 US p.308 table' if typ in SIDE_TYPES or typ in SIDE_WIDE_TYPES else 'D must be a size in the 2019 US p.307 table')
    row = sizes[size]; height = float(h)
    heights = [float(v) for v in row['heights'].split('|')]
    if (SIDE_WIDE_TYPES if typ in SIDE_WIDE_TYPES else SIDE_TYPES if typ in SIDE_TYPES else WIDE_TYPES if typ in WIDE_TYPES else DOWEL_TYPES if typ in DOWEL_TYPES else TYPES)[typ]['mode'] == 'H':
        if not min(heights) <= height <= max(heights):
            raise ValueError('H outside the printed configurable range (0.1 mm increments)')
    elif height not in heights:
        raise ValueError('H must be a printed selectable height')
    return Holder(code, typ, size, height)
