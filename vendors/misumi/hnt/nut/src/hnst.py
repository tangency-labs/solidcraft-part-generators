"""Independent US catalog reader for the HNST stoppers (2019 US pp.2756 and 2796), never the design's tables."""
import re
from dataclasses import dataclass
from .series import DATA, REFUSAL, read, series_values as _series

SIZES = {r['key']: r for r in read(DATA/'hnst-sizes.csv')}
TYPES = {r['key']: r for r in read(DATA/'hnst-types.csv')}
OUTLINE = {(r['size'], r['name']): float(r['value']) for r in read(DATA/'hnst-outline.csv')}
KIND = 'hnst'
DESIGN = 'hnst-stopper'


def series_values(size):
    return _series(SIZES[size]['series_profile'])


@dataclass(frozen=True)
class Stopper:
    code: str
    part_type: str
    size: str
    m: int = 0
    kind: str = KIND
    design_name: str = DESIGN

    @property
    def spec(self):
        return SIZES[self.size]


def parse(code, **opts):
    code = code.strip().upper()
    match = re.fullmatch(r'(HNST[0-9]+)(?:-([0-9]+))?', code)
    if not match:
        raise ValueError('not an HNST ordering code')
    typ, m = match.groups()
    if typ == 'HNST5' and m is None:
        raise ValueError('HNST5: valid type, not modeled (2019 US p.2711)')
    # The pages print no thread for a stopper: any "-M" is refused, and only the sizes 5, 6 and 8 are printed.
    if typ not in TYPES or m is not None:
        raise ValueError(REFUSAL)
    return Stopper(code, typ, TYPES[typ]['size'])
