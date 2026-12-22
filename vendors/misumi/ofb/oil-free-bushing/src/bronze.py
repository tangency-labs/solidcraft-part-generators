"""Independent shoulder and bronze fits from 2019 US pp.446/449.

No geometry is built here. Empty flange fields mean not applicable to a
straight bushing, rather than a zero-thickness shoulder.
"""
import csv
from pathlib import Path
import re

with (Path(__file__).resolve().parent.parent / 'data/bronze-sizes.csv').open(newline='') as stream:
    SIZES = {(row['type'], row['size']): row for row in csv.DictReader(stream)}

with (Path(__file__).resolve().parent.parent / 'data/copper-shoulder-sizes.csv').open(newline='') as stream:
    COPPER_SIZES = {(row['type'], row['size']): row for row in csv.DictReader(stream)}


def catalogue(code):
    """Return an independently cited ordering row; reject unlisted alterations."""
    from .refusals import NotPrinted, refuse_economy
    normal = code.strip().upper()
    refuse_economy(normal)
    match = re.fullmatch(r'(SHBZ|SHBR|SHFZ|MPGZ)([0-9][0-9A-Z]*)-([1-9][0-9]*)', normal)
    page = '446' if normal.startswith('MPGZ') else '449'
    if not match:
        raise NotPrinted('expected SHBZ, SHBR, SHFZ or MPGZ<size>-<L>; no alterations listed on 2019 US p.' + page)
    kind, size, length = match.groups()
    row = (COPPER_SIZES if kind == 'MPGZ' else SIZES).get((kind, size))
    if row is None:
        raise ValueError(f'{kind}{size}: size not listed on 2019 US p.' + page)
    if length not in row['lengths_mm'].split('|'):
        raise ValueError(f'{kind}{size}: L must be one of {row["lengths_mm"]} mm (2019 US p.{page})')
    return dict(row, length_mm=length)


def samples():
    """Enumerate every allowed discrete length of each listed size and fit."""
    return [kind + size + '-' + length for (kind, size), row in SIZES.items()
            for length in row['lengths_mm'].split('|')]
