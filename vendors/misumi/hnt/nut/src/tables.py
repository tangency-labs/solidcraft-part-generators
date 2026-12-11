"""Derived package tables; slot geometry has one authoritative source."""
from .nut import DATA, read, series_values


def tables(design):
    if design == 'hnta-nut':
        from . import hnta
        out = {}
        for name in ('sizes', 'types', 'outline'):
            rows = hnta.read(hnta.DATA/('hnta-'+name+'.csv'))
            cols = list(rows[0])
            out[name+'.csv'] = [cols]+[[r[c] for c in cols] for r in rows]
        cols = ['key', 'mouth', 'lip', 'cavity', 'depth', 'core']
        out['series.csv'] = [cols]+[[s]+[hnta.series_values(s)[c] for c in cols[1:]] for s in SIZES_ORDER]
        return out
    if design != 'hnt-nut':
        raise ValueError(design)
    out = {}
    for name in ('sizes', 'types', 'outline'):
        rows = read(DATA/(name+'.csv'))
        cols = list(rows[0])
        out[name+'.csv'] = [cols]+[[r[c] for c in cols] for r in rows]
    cols = ['key', 'mouth', 'lip', 'cavity', 'depth', 'core']
    out['series.csv'] = [cols]+[[s]+[series_values(s)[c] for c in cols[1:]] for s in SIZES_ORDER]
    return out


SIZES_ORDER = ('6', '8')
