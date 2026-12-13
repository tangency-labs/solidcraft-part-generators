"""Generate reader tables from cited data."""
from .shaft import read

def tables(design):
    if design == 'end-stepped-shaft':
        names = ('types.csv', 'step-types.csv', 'step.csv', 'flats.csv', 'refusals.csv', 'unmodelled.csv')
    elif design == 'end-tapped-shaft':
        names = ('types.csv', 'tap.csv', 'flats.csv', 'refusals.csv', 'unmodelled.csv')
    elif design in ('straight-shaft', 'wrench-shaft', 'set-flat-shaft', 'two-set-flat-shaft'):
        names = ('sizes.csv', 'types.csv', 'refusals.csv', 'stock.csv', 'flats.csv', 'set-flats.csv', 'unmodelled.csv')
    else:
        raise ValueError(design)
    out = {}
    for name in names:
        rows = read(name)
        columns = list(rows[0])
        out[name.replace("-", "_")] = [columns] + [[r[c] for c in columns] for r in rows]
    return out
