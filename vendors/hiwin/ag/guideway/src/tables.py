"""Derive insertion lookup tables from the cited catalogue transcription."""
from .catalogue import read


def tables(design):
    if design != 'ag-guideway':
        raise ValueError('unknown AG design: ' + design)
    result = {}
    for name in ('dimensions', 'lengths'):
        rows = read(name + '.csv')
        header = list(rows[0])
        result[name + '.csv'] = [header] + [[row[key] for key in header] for row in rows]
    return result
