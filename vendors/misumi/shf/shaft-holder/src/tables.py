"""Reproduce reader tables from cited catalog transcriptions."""
from .holder import read
def offered(prefix):
    """Every printed type and size with this code prefix, for all its designs: each reader refuses a wrong code with
    the same reason, whichever design draws the type."""
    families = ((('standard', ''), ('wide', 'wide_'), ('dowel', 'dowel_')) if prefix == 'SHST'
                else (('standard', 'side_'), ('wide', 'side_wide_')))
    types = [['key', 'series', 'mode', 'page']]
    heights = [['key', 'heights']]
    for series, name in families:
        types += [[r['key'], series, r['mode'], '308' if prefix == 'SHWT' else '307'] for r in read(name+'types')]
        heights += [[series+'-'+r['key'], r['heights']] for r in read(name+'sizes')]
    types += [[r['key'], 'none', 'not_modeled', r['page']] for r in read('not_modeled_types') if r['key'].startswith(prefix)]
    return {'offered_types.csv': types, 'offered_heights.csv': heights}
def tables(design):
    if design not in ('shst-standard', 'shst-wide', 'shst-wide-double', 'shst-dowel', 'shwt-standard', 'shwt-wide', 'shwt-wide-double'):
        raise ValueError(design)
    out = offered(design[:4].upper())
    for name in ('sizes', 'types', 'refused'):
        prefix = 'side_wide_' if design in ('shwt-wide', 'shwt-wide-double') else 'side_' if design == 'shwt-standard' else 'dowel_' if design == 'shst-dowel' else 'wide_'
        source = prefix+name if design != 'shst-standard' and name != 'refused' else name
        rows = read(source); cols = list(rows[0])
        out[name+'.csv'] = [cols]+[[r[c] for c in cols] for r in rows]
    return out
