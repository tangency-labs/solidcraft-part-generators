"""Independent US catalogue reader for HNTASN8 and PACK-HNTASN8 (2019 US p.2799, T = 6.0), never the design's tables.

HNTASN6 stays in src/hnta.py: its printed geometry is the HNTA6 row. HNTASN8 has its own thickness, so its own design."""
import re
from dataclasses import dataclass
from .series import DATA, REFUSAL, read, series_values as _series

SIZES = {r['key']: r for r in read(DATA/'hntasn-sizes.csv')}
TYPES = {r['key']: r for r in read(DATA/'hntasn-types.csv')}
KIND = 'hntasn'
DESIGN = 'hntasn8-nut'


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
    match = re.fullmatch(r'((?:PACK-)?HNTASN[0-9]+)(?:-([0-9]+))?', code)
    if not match:
        raise ValueError('not an HNTASN ordering code')
    typ, m = match.groups()
    if typ not in TYPES or m is None:       # no default thread is printed for a bare code
        raise ValueError(REFUSAL)
    if m not in SIZES[TYPES[typ]['size']]['threads'].split('|'):
        raise ValueError(REFUSAL)
    return Nut(code, typ, TYPES[typ]['size'], int(m))
