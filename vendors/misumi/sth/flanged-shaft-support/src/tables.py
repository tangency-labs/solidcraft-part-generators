"""Reproducible package tables from cited data."""
from .support import read
FAMILIES = {'sth-round': 'types', 'sth-square': 'square-types', 'sth-thick-round': 'thick-types', 'sth-thick-square': 'thick-square-types'}
def foreign_types(design):
    """The printed types a design does not draw: another design of the generator draws them, or none does."""
    cols = ['key', 'kind', 'source', 'page', 'status']
    rows = [dict(r, kind='sibling') for d, name in FAMILIES.items() if d != design for r in read(name)]
    rows += [dict(r, kind='not_modelled') for r in read('known-types')]
    return [cols]+[[r[c] for c in cols] for r in rows]
def tables(design):
    if design not in ('sth-round', 'sth-thick-round', 'sth-square', 'sth-thick-square'): raise ValueError(design)
    result = {}
    for name in ('sizes', 'types', 'availability', 'accessories', 'mounting-taps'):
        if design in ('sth-thick-round', 'sth-thick-square') and name == 'mounting-taps': continue
        if design in ('sth-thick-round', 'sth-thick-square') and name == 'accessories': continue
        if design in ('sth-thick-round', 'sth-thick-square') and name in ('sizes', 'types', 'availability'): name = 'thick-'+name
        if design == 'sth-square' and name in ('sizes', 'types', 'availability'): name = 'square-'+name
        if design == 'sth-thick-square' and name.startswith('thick-'): name = name.replace('thick-', 'thick-square-', 1)
        rows = read(name)
        cols = list(rows[0])
        result[name.replace('-', '_')+'.csv'] = [cols]+[[r[c] for c in cols] for r in rows]
    result['foreign.csv'] = foreign_types(design)
    if design == 'sth-round':        # this design answers the economy codes
        rows = read('refused')
        result['refused.csv'] = [list(rows[0])]+[list(r.values()) for r in rows]
    return result
