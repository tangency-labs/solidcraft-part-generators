"""Independent SHTZ ordering data from printed 2019 US p.450."""
from runtime.fieldtemplate import Refusal

import csv
from pathlib import Path
import re

with (Path(__file__).resolve().parent.parent / 'data/bronze-flange-sizes.csv').open(newline='') as stream:
    SIZES = {row['size']: row for row in csv.DictReader(stream)}

with (Path(__file__).resolve().parent.parent / 'data/compact-flange-sizes.csv').open(newline='') as stream:
    COMPACT = {row['size']: row for row in csv.DictReader(stream)}


CONFLICT_CODES = {"SHTNZ8-25", "SHTNZ25-60", "SHTNZ30-70"}
CONFLICT_MESSAGE = 'SHTNZ length not modeled: 2019 US p.450 main table contradicts the availability grid for SHTNZ8-25, SHTNZ25-60 and SHTNZ30-70'

def catalogue(code):
    from .refusals import refuse_economy
    normal = code.strip().upper()
    refuse_economy(normal)
    if normal in CONFLICT_CODES:
        raise Refusal("not_modelled", CONFLICT_MESSAGE)
    match = re.fullmatch(r'(SHTZ|SHTNZ)([1-9][0-9]*)-([1-9][0-9]*)', normal)
    if not match:
        raise ValueError('expected SHTZ<size>-<L>; no alterations listed on 2019 US p.450')
    kind, size, length = match.groups()
    row = (COMPACT if kind == 'SHTNZ' else SIZES).get(size)
    if row is None:
        raise ValueError('SHTZ size not listed on 2019 US p.450')
    if length not in row['lengths_mm'].split('|'):
        raise ValueError('L must be one of ' + row['lengths_mm'] + ' mm (2019 US p.450)')
    return dict(row, length_mm=length)


def samples():
    return ['SHTZ' + size + '-' + length for size, row in SIZES.items()
            for length in row['lengths_mm'].split('|')] + [
        'SHTNZ' + size + '-' + length for size, row in COMPACT.items()
        for length in row['lengths_mm'].split('|')
        if 'SHTNZ' + size + '-' + length not in CONFLICT_CODES]
