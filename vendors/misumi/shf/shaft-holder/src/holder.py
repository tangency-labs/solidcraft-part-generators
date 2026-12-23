"""Independent US catalog reader; no geometry construction."""
import csv
import re
from pathlib import Path
from dataclasses import dataclass
USAGE = 'Order SHST or SHWT type and D, then -H; alterations are not supported'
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
NOT_MODELED = {r['key']: r['page'] for r in read('not_modeled_types')}
REFUSED = {r['key']: r['standard'] for r in read('refused')}
# The pages whose types, not modeled here, another generator makes.
MADE_BY = {'306': 'misumi.shtb.set-screw-support'}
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
    code = code.strip()
    if not code.isascii():      # str.upper() would turn some other letters into ASCII ones
        raise ValueError(USAGE)
    code = code.upper()
    # SolidCraft's code templates skip one separator after the literal prefix, so the readers never see it.
    code = re.sub(r'^(SHST|SHWT)[ _/.-](?=[A-Z0-9])', r'\1', code)
    if code.startswith(('E-', 'C-')):
        extra = '; US standard code: '+REFUSED[code] if code in REFUSED else ''
        raise ValueError('not sold on MISUMI US (2019 US catalog)'+extra)
    typ = re.match(r'[^0-9-]*', code).group()
    if typ in NOT_MODELED:
        page = NOT_MODELED[typ]
        here = f' here; {MADE_BY[page]} makes it' if page in MADE_BY else ''
        raise ValueError(f'{code}: valid type, not modeled{here} (2019 US p.{page})')
    if not code.startswith(('SHST', 'SHWT')):
        raise ValueError(USAGE)
    table = '2019 US p.308 table' if code.startswith('SHWT') else '2019 US p.307 table'
    types, sizes = next(((t, s) for t, s in (
        (TYPES, SIZES), (WIDE_TYPES, WIDE_SIZES), (DOWEL_TYPES, DOWEL_SIZES),
        (SIDE_TYPES, SIDE_SIZES), (SIDE_WIDE_TYPES, SIDE_WIDE_SIZES)) if typ in t), (None, None))
    if types is None:
        raise ValueError(f'{typ} is not a type in the {table}')
    chunks = code[len(typ):].split('-')
    if len(chunks) != 2:
        raise ValueError(USAGE)
    size, h = chunks
    if not re.fullmatch('[1-9][0-9]*', size) or not re.fullmatch(r'[1-9][0-9]*(\.[0-9])?', h):
        raise ValueError('D and H must be plain numbers without signs, exponents or leading zeros; H has at most one decimal digit')
    if size not in sizes:
        raise ValueError(f'D must be a size in the {table} for {typ}')
    heights = sizes[size]['heights'].split('|')
    if types[typ]['mode'] == 'H':
        if not float(heights[0]) <= float(h) <= float(heights[-1]):
            raise ValueError('H outside the printed configurable range (0.1 mm increments)')
    elif h not in heights:      # as printed: a selectable height has no decimal digit
        raise ValueError(f'H must be a printed selectable height for {typ}{size} in the {table}')
    return Holder(code, typ, size, float(h))
