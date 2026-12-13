"""Reproducible package tables from cited data."""
from .support import read
def tables(design):
    if design not in ('sth-round', 'sth-thick-round', 'sth-square', 'sth-thick-square'): raise ValueError(design)
    result = {}
    for name in ('sizes', 'types', 'refused', 'known-types', 'availability', 'accessories', 'mounting-taps'):
        if design in ('sth-thick-round', 'sth-thick-square') and name == 'mounting-taps': continue
        if design in ('sth-thick-round', 'sth-thick-square') and name == 'accessories': continue
        if design in ('sth-thick-round', 'sth-thick-square') and name in ('sizes', 'types', 'availability'): name = 'thick-'+name
        if design == 'sth-square' and name in ('sizes', 'types', 'availability'): name = 'square-'+name
        if design == 'sth-thick-square' and name.startswith('thick-'): name = name.replace('thick-', 'thick-square-', 1)
        rows = read(name)
        cols = list(rows[0])
        result[name.replace('-', '_')+'.csv'] = [cols]+[[r[c] for c in cols] for r in rows]
    return result
