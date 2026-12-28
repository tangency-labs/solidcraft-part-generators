"""Reader lookup tables generated exclusively from cited data rows."""
from .catalogue import ROWS, REFUSALS

def tables(design):
    sizes = {}
    for r in ROWS:
        sizes.setdefault(r['stem'], []).append(r['designation'])
    return {'bearings.csv': [['key', 'row', 'designation', 'page'],
                            *([r['key'], r['configuration'], r['designation'], r['page']] for r in ROWS)],
            'sizes.csv': [['key', 'printed'], *([s, ', '.join(names)] for s, names in sizes.items())],
            'refused.csv': [['key', 'reason'], *([k, r['reason']] for k, r in REFUSALS.items())]}
