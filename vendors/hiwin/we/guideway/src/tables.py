"""Design table projection; no SolidCraft or optional PDF dependencies."""
from .catalogue import read


def tables(design):
    if design != 'we-guideway':
        raise ValueError(design)
    result = {}
    for name in ('square', 'flange', 'bottom', 'lengths', 'protection', 'seals'):
        rows = read(name)
        columns = list(rows[0])
        result[name + '.csv'] = [columns] + [[row[c] for c in columns] for row in rows]
    return result
