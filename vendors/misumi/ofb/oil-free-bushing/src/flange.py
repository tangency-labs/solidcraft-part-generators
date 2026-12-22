"""Independent F7 flange ordering and fit data from the 2019 US page 447.

No geometry is built here. Empty shape fields mean not applicable to that flange topology.
These tables do not establish a complete geometry specification.
"""
import csv
from pathlib import Path
import re

with (Path(__file__).resolve().parent.parent / 'data/flange-sizes.csv').open(newline='') as stream:
    SIZES = {(row['type'], row['size']): row for row in csv.DictReader(stream)}

with (Path(__file__).resolve().parent.parent / 'data/thrust-flange-sizes.csv').open(newline='') as stream:
    SIZES.update({(row['type'], row['size']): row for row in csv.DictReader(stream)})


def catalogue(code):
    """Return an independently cited ordering row; reject unlisted alterations."""
    from .refusals import NotPrinted, refuse_economy
    normal = code.strip().upper()
    if normal.startswith(('MPTP', 'MPTNP')):
        from .g6_flange import catalogue as g6_catalogue
        return g6_catalogue(normal)
    if normal.startswith(('SHTZ', 'SHTNZ')):
        from .bronze_flange import catalogue as bronze_catalogue
        return bronze_catalogue(normal)
    refuse_economy(normal)
    match = re.fullmatch(r'(MPTZ|MPTSZ|MPTNZ|MPKZ)([0-9][0-9A-Z]*)-([1-9][0-9]*)', normal)
    if not match:
        raise NotPrinted('expected MPTZ, MPTSZ or MPTNZ<size>-<L>; no alterations listed on 2019 US p.447')
    kind, size, length = match.groups()
    page = '446' if kind == 'MPKZ' else '447'
    row = SIZES.get((kind, size))
    if row is None:
        raise ValueError(f'{kind}{size}: size not listed on 2019 US p.{page}')
    if length not in row['lengths_mm'].split('|'):
        raise ValueError(f'{kind}{size}: L must be one of {row["lengths_mm"]} mm (2019 US p.{page})')
    return dict(row, length_mm=length)


def samples():
    """Enumerate every allowed discrete length of each listed size and fit."""
    return [kind + size + '-' + length for (kind, size), row in SIZES.items()
            for length in row['lengths_mm'].split('|')]
