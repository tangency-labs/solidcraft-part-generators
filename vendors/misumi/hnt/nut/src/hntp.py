"""Independent 2019 US post-assembly spring nut availability and dimensions (HNTP, HNTPV, HNTPZ, SHNTP and packs)."""
import re
from dataclasses import dataclass
from .series import DATA, REFUSAL, read, series_values as _series

SIZES = {r['key']: r for r in read(DATA/'hntp-sizes.csv')}
TYPES = {r['key']: r for r in read(DATA/'hntp-types.csv')}
KIND = 'hntp'
DESIGN = 'hntp-nut'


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
    match = re.fullmatch(r'((?:PACK-)?(?:HNTP[VZ]?|SHNTP)[568][0-9]*)(?:-([0-9]+))?', code)
    if not match:
        raise ValueError('not an HNTP ordering code')
    typ, m = match.groups()
    if typ not in TYPES or m is None:       # no default thread is printed for a bare code
        raise ValueError(REFUSAL)
    if m not in TYPES[typ]['threads'].split('|'):
        raise ValueError(REFUSAL)
    return Nut(code, typ, TYPES[typ]['size'], int(m))
