"""Independent SHTZ ordering data from printed 2019 US p.450."""
import csv
from pathlib import Path
import re

with (Path(__file__).resolve().parent.parent / 'data/bronze-flange-sizes.csv').open(newline='') as stream:
    SIZES = {row['size']: row for row in csv.DictReader(stream)}


def catalogue(code):
    from .refusals import refuse_economy
    normal = code.strip().upper()
    refuse_economy(normal)
    match = re.fullmatch(r'SHTZ([1-9][0-9]*)-([1-9][0-9]*)', normal)
    if not match:
        raise ValueError('expected SHTZ<size>-<L>; no alterations listed on 2019 US p.450')
    size, length = match.groups()
    row = SIZES.get(size)
    if row is None:
        raise ValueError('SHTZ size not listed on 2019 US p.450')
    if length not in row['lengths_mm'].split('|'):
        raise ValueError('L must be one of ' + row['lengths_mm'] + ' mm (2019 US p.450)')
    return dict(row, length_mm=length)


def samples():
    return ['SHTZ' + size + '-' + length for size, row in SIZES.items()
            for length in row['lengths_mm'].split('|')]
