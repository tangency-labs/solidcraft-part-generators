"""Reproducible package tables from cited data."""
from .support import read
def tables(design):
    if design != 'sth-round': raise ValueError(design)
    result = {}
    for name in ('sizes', 'types', 'refused', 'known-types', 'availability', 'accessories', 'mounting-taps'):
        rows = read(name)
        cols = list(rows[0])
        result[name+'.csv'] = [cols]+[[r[c] for c in cols] for r in rows]
    return result
