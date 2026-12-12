"""Independent catalogue code reader; never reads design tables."""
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
    match = re.fullmatch(r'(SLMUW|SLMU|LMUW|LMU)([0-9]+)([LGH]?)', code)
    if not match:
        raise ValueError('valid type, not modelled; only standard LMU/LMUW/SLMU/SLMUW supported in this draft')
    typ, size, grease = match.groups()
    key = TYPES[typ]['shape'] + size
    if key not in SIZES or int(size) > int(TYPES[typ]['max_size']):
        raise ValueError('not sold on MISUMI US (2019 US catalogue): size not in type table')
    return Bushing(code, typ, key, grease or 'NONE')
