"""Independent US catalogue reader for the SHNTE stopper-integrated nuts (2019 US pp.2757 and 2797), never the design's tables."""
import re
from dataclasses import dataclass
from .series import DATA, REFUSAL, read, series_values as _series

SIZES = {r['key']: r for r in read(DATA/'shnte-sizes.csv')}
TYPES = {r['key']: r for r in read(DATA/'shnte-types.csv')}
OUTLINE = {(r['size'], r['name']): float(r['value']) for r in read(DATA/'shnte-outline.csv')}
KIND = 'shnte'
DESIGN = 'shnte-nut'


def series_values(size):
    return _series(SIZES[size]['series_profile'])


@dataclass(frozen=True)
class Nut:
    code: str
    part_type: str
    size: str
    m: int
    kind: str = KIND
    design_name: str = DESIGN

    @property
    def spec(self):
        return SIZES[self.size]


def parse(code, **opts):
    code = code.strip().upper()
    match = re.fullmatch(r'((?:S)?HNTE[0-9]+)(?:-([0-9]+))?', code)
    if not match:
        raise ValueError('not an SHNTE ordering code')
    typ, m = match.groups()
    if typ not in TYPES or m is None:       # no default thread is printed for a bare code
        raise ValueError(REFUSAL)
    sold = SIZES[TYPES[typ]['size']]['threads'].split('|')
    if typ == 'HNTE8':
        sold = ['4', '5', '6', '8']
    if m not in sold:
        raise ValueError(REFUSAL)
    return Nut(code, typ, TYPES[typ]['size'], int(m))
