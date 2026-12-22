"""Independent US straight-bushing ordering tables; no geometry is built here."""
import csv
from pathlib import Path
import re

DATA = Path(__file__).resolve().parent.parent / 'data'
with (DATA / 'straight-sizes.csv').open(newline='') as stream:
    SIZES = {(r['type'], r['size']): r for r in csv.DictReader(stream)}


def catalogue(code):
    """Validate the discrete US lengths, preserving A wall-thickness variants.

    This independent parser is not registered with SolidCraft. A returned row
    establishes ordering-table membership only, not a complete dimensional spec.
    """
    from .refusals import NotPrinted, refuse_economy
    normal = code.strip().upper()
    refuse_economy(normal)
    match = re.fullmatch(r'(MPBZU?)([0-9][0-9A-Z]*)-([1-9][0-9]*)', normal)
    if not match:
        raise NotPrinted('expected MPBZ<size>-<L> or MPBZU<size>-<L>; no alterations listed in the US straight ordering tables')
    kind, size, length = match.groups()
    row = SIZES.get((kind, size))
    if row is None:
        raise ValueError(f'{kind}{size}: size not listed on 2019 US p.{"443" if kind == "MPBZU" else "442"}')
    if length not in row['lengths_mm'].split('|'):
        raise ValueError(f'{kind}{size}: L must be one of {row["lengths_mm"]} mm (2019 US p.{row["page"]})')
    return dict(row, length_mm=length)


def samples():
    """Every listed size and discrete length, without invented increments."""
    return [kind + size + '-' + length for (kind, size), row in SIZES.items()
            for length in row['lengths_mm'].split('|')]
