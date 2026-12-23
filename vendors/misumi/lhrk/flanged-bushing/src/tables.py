"""The reader tables of each design, written from data/ (tools/tables)."""
from .catalogue import DOUBLE, SINGLE, TYPES

COLUMNS = ['key', 'shape', 'style', 'sizes', 'printed', 'citation', 'material', 'surface']


def tables(design):
    single = design.startswith('single_')
    shape = design.split('_')[1].rstrip('24')
    if shape not in ('round', 'square', 'compact'):
        raise ValueError(design)
    rows = [t for t in TYPES.values() if t['shape'] == shape and (t['style'] == 'single') == single]
    if not rows:
        raise ValueError(design)
    return {'types.csv': [COLUMNS] + [[t[c] for c in COLUMNS] for t in rows]}
