"""Independent catalog code reader; never reads design tables."""
import tomllib
import csv
import re
from pathlib import Path
from dataclasses import dataclass
DATA = Path(__file__).resolve().parent.parent / 'data'
def read(name):
    with (DATA / (name+'.csv')).open() as stream:
        return list(csv.DictReader(stream))
SIZES = {r['key']: r for r in read('sizes')}
COMPACT_SIZES = {r['key']: r for r in read('compact_sizes')}
SHORT_SIZES = {r['key']: r for r in read('short_sizes')}
FLANGE_SIZES = {r['key']: r for r in read('flange_single_sizes')}
TYPES = {r['key']: r for r in read('types')}
from .pending import UNMODELED_SPREADS
UNMODELLED = frozenset(UNMODELED_SPREADS) - {'LMUT', 'SLMUT', 'LMK', 'LMKW', 'LHFR', 'SLHFR', 'LHFS', 'SLHFS'}
# The unmodeled types of this inventory that misumi.lhrk.flanged-bushing reads (2019 US catalog pp.380-381).
FLANGED = frozenset(
    'LHRK LHRKM LHSK LHSKM LHCK LHCKM LHZRW LHFRW-N LHFRW LHFRWF LHFRWR LHFRWM SLHFRW SLHFRWS LHZSW LHFSW-N LHFSW LHFSWF LHFSWR LHFSWM LHFSWMF SLHFSW SLHFSWS LHZCW LHFCW-N LHFCW LHFCWF LHFCWR LHFCWM LHFCWMF SLHFCW SLHFCWS'.split())
@dataclass(frozen=True)
class Bushing:
    code: str
    part_type: str
    size: str
    grease: str
    design_name: str = 'straight'
    @property
    def spec(self):
        if self.design_name in ('round_flange', 'square_flange'):
            return FLANGE_SIZES[self.size]
        if self.design_name == 'compact':
            return COMPACT_SIZES[self.size]
        return (SHORT_SIZES if self.design_name == 'short' else SIZES)[self.size]
# The C- (Economy) names of this series' own types, listed once in the design that reads them.
_C_FIELDS = tomllib.loads((Path(__file__).resolve().parent.parent / 'parametric/straight/generator.toml').read_text())['parameters']
C_TYPES = tuple(v for key in ('c_type', 'c_more') for v in _C_FIELDS[key]['values'])

def parse(code, **opts):
    code = code.strip().upper()
    if code.startswith('E-') or code.startswith(C_TYPES):
        raise ValueError('not sold on MISUMI US (2019 US catalog)')
    # Split syntax from the cited type/size inventory. Adding a catalog type
    # must not require a second, independently maintained regex alternative.
    match = re.fullmatch(r'([A-Z-]+)([1-9][0-9]*)([LGH]?)', code)
    if not match:
        if re.match(r'[A-Z-]+[0-9]', code):
            raise ValueError('ordering rule: unpadded shaft size followed only by optional L, G or H grease; length, tapping and finish alterations are not supported')
        raise ValueError('invalid US linear-bushing type or ordering code')
    typ, size, grease = match.groups()
    if typ in ('LMUT', 'SLMUT'):
        key = 'short' + size
        if key not in SHORT_SIZES:
            raise ValueError('ordering rule: short shaft sizes are 6, 8, 10, 12, 13, 16 and 20 mm')
        return Bushing(code, typ, key, grease or 'NONE', 'short')
    if typ in ('LMK', 'LMKW'):
        key = ('compact_single' if typ == 'LMK' else 'compact_double') + size
        if key not in COMPACT_SIZES:
            raise ValueError('ordering rule: compact shaft sizes are 6, 8, 10, 12 and 16 mm')
        return Bushing(code, typ, key, grease or 'NONE', 'compact')
    if typ in ('LHFR', 'SLHFR', 'LHFS', 'SLHFS'):
        key = 'flange_single' + size
        if key not in FLANGE_SIZES:
            raise ValueError('ordering rule: shaft size must appear in the page 379 single flange table')
        return Bushing(code, typ, key, grease or 'NONE', 'square_flange' if typ.endswith('S') else 'round_flange')
    if typ in UNMODELLED:
        maker = ' (misumi.lhrk.flanged-bushing makes it)' if typ in FLANGED else ''
        raise ValueError('valid type, not modeled' + maker)
    if typ not in TYPES:
        raise ValueError('invalid US linear-bushing type or ordering code')
    key = TYPES[typ]['shape'] + size
    if typ == 'LMUWR' and int(size) < 5:
        raise ValueError('ordering rule: page 374 black chrome double shaft sizes are 5–30 mm')
    if key not in SIZES or int(size) > int(TYPES[typ]['max_size']):
        raise ValueError('not sold on MISUMI US (2019 US catalog): size not in type table')
    return Bushing(code, typ, key, grease or 'NONE')
