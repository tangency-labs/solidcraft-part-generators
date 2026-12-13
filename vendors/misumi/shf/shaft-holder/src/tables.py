"""Reproduce reader tables from cited catalog transcriptions."""
from .holder import read
def tables(design):
    if design not in ('shst-standard', 'shst-wide', 'shst-wide-double', 'shst-dowel', 'shwt-standard', 'shwt-wide', 'shwt-wide-double'):
        raise ValueError(design)
    out = {}
    for name in ('sizes', 'types', 'refused'):
        prefix = 'side_wide_' if design in ('shwt-wide', 'shwt-wide-double') else 'side_' if design == 'shwt-standard' else 'dowel_' if design == 'shst-dowel' else 'wide_'
        source = prefix+name if design != 'shst-standard' and name != 'refused' else name
        rows = read(source); cols = list(rows[0])
        out[name+'.csv'] = [cols]+[[r[c] for c in cols] for r in rows]
    return out
