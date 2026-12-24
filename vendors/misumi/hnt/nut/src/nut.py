"""Independent US catalog reader, never the design's tables."""
import csv
import re
from dataclasses import dataclass
from pathlib import Path
from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / 'data'
SERIES = DATA.parents[2] / 'hfs/extrusion/data/series-common.csv'
REFUSAL = 'not sold on MISUMI US (2019 US catalog)'


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


SIZES = {r['key']: r for r in read(DATA/'sizes.csv')}
TYPES = {r['key']: r for r in read(DATA/'types.csv')}


def series_values(size):
    profile = SIZES[size]['series_profile']
    return {r['fills']: float(r['value']) for r in read(SERIES)
            if profile in r['applies'].split('|') and r['fills'] in
            ('mouth', 'lip', 'cavity', 'depth', 'core')}


@dataclass(frozen=True)
class Nut:
    code: str
    part_type: str
    size: str
    m: int

    @property
    def spec(self):
        return SIZES[self.size]


def parse(code, **opts):
    return hyphen.parse(code, read_code)


def read_code(code):
    code = code.strip().upper()
    from .hnt6 import FAMILY, parse as parse_hnt6
    if re.match(FAMILY, code):
        return parse_hnt6(code)
    # Version 0.3.0 designs, each with its own geometry: exactly one reader (and one checker module) takes each code.
    if re.match(r'(?:PACK-)?(?:HNTU|SHNTU)', code):
        from .hntu import parse as parse_hntu
        return parse_hntu(code)
    if re.match(r'(?:PACK-)?S?HNTP', code):
        from .hntp import parse as parse_hntp
        return parse_hntp(code)
    if re.match(r'(?:PACK-)?HNTASN8', code):
        from .hntasn import parse as parse_hntasn
        return parse_hntasn(code)
    if code.startswith('HNST'):
        from .hnst import parse as parse_hnst
        return parse_hnst(code)
    if code.startswith(('PACK-HNTE', 'PACK-SHNTE')):
        raise ValueError(REFUSAL)
    if code.startswith(('SHNTE', 'HNTE')):
        from .shnte import parse as parse_shnte
        return parse_shnte(code)
    if code.startswith('SHNST'):
        # Drawn as one isometric sheet clip with three overall sizes and no section: not modelled (LANE-NOTES, README).
        raise ValueError('SHNST is not modeled: the 2019 US pages give no sectional drawing of the sheet clip')
    match = re.fullmatch(r'((?:HNTTV|(?:PACK-)?HNTTSN)([568]))(?:-[0-9]+)?', code)
    if match:
        page = {'5': '2710', '6': '2756', '8': '2796'}[match[2]]
        raise ValueError(f'{match[1]}: valid type, not modeled (2019 US p.{page})')
    if re.match(r'(?:PACK-)?HNTA', code):
        from .hnta import parse as parse_hnta
        return parse_hnta(code)
    match = re.fullmatch(r'((?:PACK-)?HNTT(?:SS|Z)?[0-9]+)(?:-([0-9]+))?', code)
    if not match:
        # Siblings are outside this generator's declaration, not catalogue refusals.
        raise ValueError('not an HNTT ordering code')
    typ, m = match.groups()
    if typ not in TYPES:
        raise ValueError(REFUSAL)
    row = TYPES[typ]
    if m is None:
        m = row['default_m']
    sold = SIZES[row['size']]['threads'].split('|')
    if typ.startswith(('HNTTSS', 'HNTTZ')):
        sold = [row['size']]
    if m not in sold:
        raise ValueError(REFUSAL)
    return Nut(code, typ, row['size'], int(m))
