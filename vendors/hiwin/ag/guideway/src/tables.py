"""Derive insertion lookup tables from the cited catalog transcription."""
from .catalogue import DESIGNS, read


def tables(design):
    if design not in DESIGNS:
        raise ValueError('unknown AG design: ' + design)
    rows = read('lengths.csv')
    header = list(rows[0])
    return {'lengths.csv': [header] + [[row[key] for key in header] for row in rows]}
