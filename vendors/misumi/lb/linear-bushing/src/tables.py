"""Reproducible tables from cited catalog data."""
from .bushing import read
def tables(design):
    if design in ('round-flange', 'square-flange'):
        rows = read('flange_single_sizes')
        cols = list(rows[0])
        return {'flange_single_sizes.csv': [cols] + [[r[c] for c in cols] for r in rows]}
    if design == 'compact':
        rows = read('compact_sizes')
        cols = list(rows[0])
        return {'compact_sizes.csv': [cols] + [[r[c] for c in cols] for r in rows]}
    if design == 'short':
        rows = read('short_sizes')
        cols = list(rows[0])
        return {'short_sizes.csv': [cols] + [[r[c] for c in cols] for r in rows]}
    if design != 'straight':
        raise ValueError(design)
    result = {}
    for name in ('sizes', 'types'):
        rows = read(name)
        cols = list(rows[0])
        result[name+'.csv'] = [cols] + [[r[c] for c in cols] for r in rows]
    return result
