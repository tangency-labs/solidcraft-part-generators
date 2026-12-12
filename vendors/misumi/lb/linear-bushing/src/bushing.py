"""Independent catalog code reader; never reads design tables."""
import csv
import re
from pathlib import Path
from dataclasses import dataclass
DATA = Path(__file__).resolve().parent.parent / 'data'
def read(name):
    with (DATA / (name+'.csv')).open() as stream:
        return list(csv.DictReader(stream))
SIZES = {r['key']: r for r in read('sizes')}
TYPES = {r['key']: r for r in read('types')}
# Printed type names on US 2019 pages 374–378; geometry is still pending.
UNMODELLED = frozenset(('LMUT', 'SLMUT', 'LMK', 'LMKW', 'LMUD', 'LMUDM',
                       'LHFRD', 'LHFSD', 'LHFCD', 'LHIRD', 'LHISD', 'LHICD',
                       'LHMRD', 'LHMSD', 'LHMCD', 'LMU-N', 'LMUW-N',
                       'LMUF-N', 'LMUF', 'LMUWF', 'LMUR', 'LMUWR',
                       'LMUM', 'LMUWM', 'LMUMF', 'LMUWMF', 'SLMUS', 'SLMUWS'))
@dataclass(frozen=True)
class Bushing:
    code: str
    part_type: str
    size: str
    grease: str
    design_name: str = 'straight'
    @property
    def spec(self):
        return SIZES[self.size]
def parse(code, **opts):
    code = code.strip().upper()
    if code.startswith(('E-', 'C-')):
        raise ValueError('not sold on MISUMI US (2019 US catalogue)')
    match = re.fullmatch(r'(SLMUW|SLMU|LMUW|LMU)([1-9][0-9]*)([LGH]?)', code)
    if not match:
        pending = re.fullmatch(r'([A-Z-]+)([1-9][0-9]*)([LGH]?)', code)
        if pending and pending[1] in UNMODELLED:
            raise ValueError('valid type, not modelled')
        if re.match(r'(?:SLMUW|SLMU|LMUW|LMU)[0-9]', code):
            raise ValueError('ordering rule: unpadded shaft size followed only by optional L, G or H grease; length, tapping and finish alterations are not supported')
        raise ValueError('invalid US linear-bushing type or ordering code')
    typ, size, grease = match.groups()
    key = TYPES[typ]['shape'] + size
    if key not in SIZES or int(size) > int(TYPES[typ]['max_size']):
        raise ValueError('not sold on MISUMI US (2019 US catalogue): size not in type table')
    return Bushing(code, typ, key, grease or 'NONE')
