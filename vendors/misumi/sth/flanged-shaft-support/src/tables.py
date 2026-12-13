"""Reproducible package tables from cited data."""
from .support import read
def tables(design):
    if design not in ('sth-round', 'sth-thick-round', 'sth-square'): raise ValueError(design)
    result = {}
    for name in ('sizes', 'types', 'refused', 'known-types', 'availability', 'accessories', 'mounting-taps'):
        if design == 'sth-thick-round' and name == 'mounting-taps': continue
        if design == 'sth-thick-round' and name == 'accessories': continue
        if design == 'sth-thick-round' and name in ('sizes', 'types', 'availability'): name = 'thick-'+name
        if design == 'sth-square' and name in ('sizes', 'types', 'availability'): name = 'square-'+name
        rows = read(name)
        cols = list(rows[0])
        result[name+'.csv'] = [cols]+[[r[c] for c in cols] for r in rows]
    return result
