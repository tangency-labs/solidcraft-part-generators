"""Reproduce reader tables from the cited drawing rows and the appearance limits."""
import csv
from .catalogue import DATA


def _rows(name):
    with (DATA / (name + '.csv')).open() as f:
        return list(csv.DictReader(f))


def tables(design):
    if design != 'ldo-mgn-set':
        raise ValueError(design)
    rails = {r['size']: r for r in _rows('rails')}
    limits = {r['size']: r for r in _rows('limits')}
    out = {'rails.csv': [['size', 'P', 'Es', 'max_len']] +
           [[s, rails[s]['P'], limits[s]['Es'], limits[s]['max_len']] for s in rails],
           'blocks.csv': [['key', 'size', 'block', 'L']] +
           [[r['size'] + r['block'], r['size'], r['block'], r['L']] for r in _rows('blocks')]}
    return out
