"""Generate reader tables from cited data."""
from .shaft import read

def tables(design):
    if design != 'straight-shaft':
        raise ValueError(design)
    out = {}
    for name in ('sizes.csv', 'types.csv', 'refusals.csv', 'stock.csv'):
        rows = read(name)
        columns = list(rows[0])
        out[name] = [columns] + [[r[c] for c in columns] for r in rows]
    return out
