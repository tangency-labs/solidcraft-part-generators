"""Reproduce reader tables from cited catalogue transcriptions."""
from .holder import read
def tables(design):
    if design != 'shst-standard': raise ValueError(design)
    out = {}
    for name in ('sizes','types','refused'):
        rows = read(name); cols = list(rows[0])
        out[name+'.csv'] = [cols]+[[r[c] for c in cols] for r in rows]
    return out
