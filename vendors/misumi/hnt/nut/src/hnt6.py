"""Independent 2019 US p.2760-2761 availability and dimensions of the other 6 series post-assembly nuts: leaf spring
(HNTAP6, SHNTAP6), short (HNTAJ6 and its pack) and lock nuts (HNTR6, HNTRSN6, HNTRZ6, HNTRP6)."""
import re
from dataclasses import dataclass
from .series import DATA, REFUSAL, read, series_values as _series

SIZES = {r['key']: r for name in ('post', 'lock') for r in read(DATA/f'hnt6-{name}-sizes.csv')}
TYPES = {r['key']: r for r in read(DATA/'hnt6-types.csv')}
LOCK = ('tr', 'trp')
KIND = 'hnt6'
# The codes this module reads; every other code keeps the reader it had.
FAMILY = r'(?:PACK-?)?(?:S?HNTAP6|HNTAJ6|HNTR(?:SN|Z|P)?6)'


def series_values(size):
    return _series(SIZES[size]['series_profile'])


@dataclass(frozen=True)
class Nut:
    code: str
    part_type: str
    size: str
    m: int
    kind: str = KIND

    @property
    def spec(self):
        return SIZES[self.size]

    @property
    def design_name(self):
        return 'hnt6-lock-nut' if self.size in LOCK else 'hnt6-post-nut'


def sold(typ, m):
    return typ in TYPES and m in TYPES[typ]['threads'].split('|')


def parse(code, **opts):
    code = code.strip().upper()
    match = re.fullmatch(r'((?:PACK-?)?(?:S?HNTAP6|HNTAJ6|HNTR(?:SN|Z|P)?6))([0-9]*)(?:-([0-9]+))?', code)
    if not match:
        raise ValueError('not an ordering code of the 6 series leaf spring, short or lock nuts')
    typ, tail, m = match.groups()
    if typ.startswith('PACKHNT'):                       # PACKHNTAJ6-6
        fixed = 'PACK-' + typ[4:]
        if not tail and m and sold(fixed, m):
            raise ValueError(f'{code}: did you mean {fixed}-{m}?')
        raise ValueError(REFUSAL)
    if tail:                                            # HNTAP66
        if m is None and sold(typ, tail):
            raise ValueError(f'{code}: did you mean {typ}-{tail}?')
        raise ValueError(REFUSAL)
    if m is None or not sold(typ, m):                   # no default thread is printed for a bare code
        raise ValueError(REFUSAL)
    return Nut(code, typ, TYPES[typ]['size'], int(m))
