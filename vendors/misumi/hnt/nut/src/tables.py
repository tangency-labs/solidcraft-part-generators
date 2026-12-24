"""Derived package tables; slot geometry has one authoritative source."""
from .nut import DATA, read


def _csv(rows):
    cols = list(rows[0])
    return [cols]+[[r[c] for c in cols] for r in rows]


def _series(module, sizes):
    cols = ['key', 'mouth', 'lip', 'cavity', 'depth', 'core']
    return [cols]+[[s]+[module.series_values(s)[c] for c in cols[1:]] for s in sizes]


def tables(design):
    if design in ('hntu-nut', 'shntu8-nut'):
        from . import hntu
        keys = ('s8',) if design == 'shntu8-nut' else ('6', '8')
        return {'sizes.csv': _csv([r for r in read(DATA/'hntu-sizes.csv') if r['key'] in keys]),
                'types.csv': _csv([r for r in read(DATA/'hntu-types.csv') if r['size'] in keys]),
                'outline.csv': _csv(read(DATA/'hntu-outline.csv')),
                'series.csv': _series(hntu, keys)}
    if design in ('hnt6-post-nut', 'hnt6-lock-nut'):
        from . import hnt6
        lock = design == 'hnt6-lock-nut'
        sizes = read(DATA/('hnt6-lock-sizes.csv' if lock else 'hnt6-post-sizes.csv'))
        keys = tuple(r['key'] for r in sizes)
        return {'sizes.csv': _csv(sizes), 'types.csv': _csv([r for r in read(DATA/'hnt6-types.csv') if r['size'] in keys]),
                'outline.csv': _csv([r for r in read(DATA/'hnt6-outline.csv') if r['size'] in keys]),
                'series.csv': _series(hnt6, keys)}
    if design == 'hntp-nut':
        from . import hntp
        return {'sizes.csv': _csv(read(DATA/'hntp-sizes.csv')), 'types.csv': _csv(read(DATA/'hntp-types.csv')),
                'outline.csv': _csv(read(DATA/'hntp-outline.csv')), 'series.csv': _series(hntp, tuple(hntp.SIZES))}
    if design == 'hnta-nut':
        from . import hnta
        out = {}
        for name in ('sizes', 'types', 'outline'):
            out[name+'.csv'] = _csv(hnta.read(hnta.DATA/('hnta-'+name+'.csv')))
        out['series.csv'] = _series(hnta, NUT_SIZES_ORDER)
        return out
    if design == 'hnst-stopper':
        from . import hnst
        return {'sizes.csv': _csv(read(DATA/'hnst-sizes.csv')), 'types.csv': _csv(read(DATA/'hnst-types.csv')),
                'outline.csv': _csv(read(DATA/'hnst-outline.csv')), 'series.csv': _series(hnst, SIZES_ORDER)}
    if design == 'shnte-nut':
        from . import shnte
        return {'sizes.csv': _csv(read(DATA/'shnte-sizes.csv')), 'types.csv': _csv(read(DATA/'shnte-types.csv')),
                'outline.csv': _csv(read(DATA/'shnte-outline.csv')), 'series.csv': _series(shnte, SIZES_ORDER)}
    if design == 'hntasn8-nut':
        from . import hntasn
        # One drawing serves every HNTA type: HNTASN8 reads HNTA8's drawn-only values from data/hnta-outline.csv, never a copy.
        outline = [r for r in read(DATA/'hnta-outline.csv') if r['size'] == '8']
        return {'sizes.csv': _csv(read(DATA/'hntasn-sizes.csv')), 'types.csv': _csv(read(DATA/'hntasn-types.csv')),
                'outline.csv': _csv(outline), 'series.csv': _series(hntasn, ('8',))}
    if design != 'hnt-nut':
        raise ValueError(design)
    from . import nut
    out = {}
    for name in ('sizes', 'types', 'outline'):
        out[name+'.csv'] = _csv(read(DATA/(name+'.csv')))
    out['series.csv'] = _series(nut, NUT_SIZES_ORDER)
    return out


SIZES_ORDER = ('6', '8')
# HNTT and HNTA also sell the 5 series (2020 extrusion); appended so the 6 and 8 rows keep their place.
NUT_SIZES_ORDER = ('6', '8', '5')
