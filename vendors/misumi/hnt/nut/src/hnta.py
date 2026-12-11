"""Independent US catalogue reader, never the design's tables."""
import csv
import re
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data'
SERIES = DATA.parents[2] / 'hfs/extrusion/data/series-common.csv'
REFUSAL = 'not sold on MISUMI US (2019 US catalogue)'


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


SIZES = {r['key']: r for r in read(DATA/'hnta-sizes.csv')}
TYPES = {r['key']: r for r in read(DATA/'hnta-types.csv')}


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
    code = code.strip().upper()
    match = re.fullmatch(r'((?:PACK-)?HNTA(?:SN|SS|V|Z)?[0-9]+)(?:-([0-9]+))?', code)
    if not match:
        # Siblings are outside this generator's declaration, not catalogue refusals.
        raise ValueError('not an HNTA ordering code')
    typ, m = match.groups()
    if typ not in TYPES:
        raise ValueError(REFUSAL)
    row = TYPES[typ]
    if m is None:
        m = row['default_m']
    sold = SIZES[row['size']]['threads'].split('|')
    if typ.startswith(('HNTASS', 'HNTAV', 'HNTAZ')):
        sold = [row['size']]
    if m not in sold:
        raise ValueError(REFUSAL)
    return Nut(code, typ, row['size'], int(m))
