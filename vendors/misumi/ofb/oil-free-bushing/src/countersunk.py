"""Independent MPSZ ordering inventory, printed 2019 US p.446.

This inventory does not enable insertion. MPSZ remains explicitly refused until
its countersunk recipe and independent face checks are available. The printed
d1 is the larger mouth and d2 the clearance, unlike the MPKZ column labels.
"""
import csv
from pathlib import Path
import re

with (Path(__file__).resolve().parent.parent / 'data/countersunk-thrust-sizes.csv').open(newline='') as stream:
    SIZES = {row['size']: row for row in csv.DictReader(stream)}


def catalogue(code):
    """Validate the printed size/length rule without claiming model coverage."""
    match = re.fullmatch(r'MPSZ([1-9][0-9]*)-([1-9][0-9]*)', code.strip().upper())
    if not match:
        raise ValueError('expected MPSZ<size>-<L>; no alterations listed on 2019 US p.446')
    size, length = match.groups()
    row = SIZES.get(size)
    if row is None:
        raise ValueError('MPSZ size not listed on 2019 US p.446')
    if length not in row['lengths_mm'].split('|'):
        raise ValueError('MPSZ L must be a listed discrete length on 2019 US p.446')
    return dict(row, length_mm=length)


def samples():
    return ['MPSZ' + size + '-' + length for size, row in SIZES.items()
            for length in row['lengths_mm'].split('|')]
