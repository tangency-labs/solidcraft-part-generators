"""Reproducible tables from cited catalogue data."""
from .bushing import read
def tables(design):
    if design != 'straight':
        raise ValueError(design)
    result = {}
    for name in ('sizes', 'types'):
        rows = read(name)
        cols = list(rows[0])
        result[name+'.csv'] = [cols] + [[r[c] for c in cols] for r in rows]
    return result
