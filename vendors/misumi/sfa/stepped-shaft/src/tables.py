"""Reader tables of each design, written from data/ (tools/tables)."""
from .shaft import GROUP, read

DESIGNS = {'one-end-stepped': 'ONE', 'both-ends-stepped': 'BOTH', 'stepped-tapped-end': 'END', 'ring-groove': 'RING'}


def pick(rows, columns):
    return [columns] + [[row[c] for c in columns] for row in rows]


def tables(design):
    group = DESIGNS[design]
    types = [r for r in read('types.csv') if GROUP.get(r['family'], 'RING') == group]
    out = {'types.csv': pick(types, ['key', 'family', 'tolerance', 'material', 'finish', 'modeled', 'page'])}
    if group == 'RING':
        out['grooves.csv'] = pick(read('grooves.csv'), ['key', 'l_min', 'l_max', 'end_n', 'groove_m', 'root_d', 'ring'])
        return out
    rows = [dict(r, key=r['key'][len(group):]) for r in read('sizes.csv') if r['key'].startswith(group)]
    out['sizes.csv'] = pick(rows, ['key', 'l_min', 'l_max', 'p_min_g6', 'p_min', 'p_max', 'f_factor_g6', 'f_factor',
                                   'm_options', 'n_options', 'n_g6_only', 'y_max'])
    return out
