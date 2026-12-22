"""Independent G6 fit and ordering rows, printed 2019 US p.447 (S447)."""
import csv
from pathlib import Path
import re

with (Path(__file__).resolve().parent.parent / 'data/g6-flange-sizes.csv').open(newline='') as stream:
    SIZES = {(row['type'], row['size']): row for row in csv.DictReader(stream)}


def catalogue(code):
    from .refusals import NotPrinted, refuse_economy
    normal = code.strip().upper()
    refuse_economy(normal)
    match = re.fullmatch(r'(MPTP|MPTNP)([0-9][0-9A-Z]*)-([1-9][0-9]*)', normal)
    if not match:
        raise NotPrinted('expected MPTP or MPTNP<size>-<L>; no alterations listed on 2019 US p.447')
    kind, size, length = match.groups()
    row = SIZES.get((kind, size))
    if row is None:
        raise ValueError(f'{match[1]}{match[2]}: size not listed on 2019 US p.447')
    if length not in row['lengths_mm'].split('|'):
        raise ValueError(f'{match[1]}{match[2]}: L must be one of {row["lengths_mm"]} mm (2019 US p.447)')
    return dict(row, length_mm=length)


def samples():
    return [kind+size+'-'+length for (kind, size), row in SIZES.items()
            for length in row['lengths_mm'].split('|')]
