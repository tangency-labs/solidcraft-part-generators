"""Generate reader tables from cited data."""
from .shaft import read

def tables(design):
    if design not in ('straight-shaft', 'wrench-shaft', 'set-flat-shaft', 'two-set-flat-shaft'):
        raise ValueError(design)
    out = {}
    for name in ('sizes.csv', 'types.csv', 'refusals.csv', 'stock.csv', 'flats.csv', 'set-flats.csv', 'unmodelled.csv'):
        rows = read(name)
        columns = list(rows[0])
        out[name] = [columns] + [[r[c] for c in columns] for r in rows]
    return out
