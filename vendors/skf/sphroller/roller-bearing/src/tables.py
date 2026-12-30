"""Reproducible reader tables derived only from cited data/."""
from .catalogue import ROWS, REFUSED, SIZES

DESIGNS = ('sphroller-roller-bearing',)


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    return {'bearings.csv': [['key', 'designation', 'page'], *([r['key'], r['designation'], r['page']] for r in ROWS)],
            'sizes.csv': [['key', 'offered'], *([k, v] for k, v in SIZES.items())],
            'refused.csv': [['key', 'reason'], *([k, r['reason']] for k, r in REFUSED.items())]}
