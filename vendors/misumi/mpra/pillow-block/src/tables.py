"""Reader tables of the designs, written from data/ (tools/tables): the types of each design and the printed row texts its reader names."""
from .catalogue import SIZES, TYPES

DESIGNS = {'mpra-round': 'round', 'mpra-square': 'square', 'mpra-compact': 'compact', 'mpra-tall': 'tall',
           'mpra-tall-compact': 'tall_compact', 'mpra-wide-compact': 'wide_compact'}


def signed(text):
    return '0' if float(text) == 0 else ('' if text.startswith('-') else '+') + text


def tolerance(row):
    upper, lower = (row.get(f'd_{end}') or row.get(f'dr_{end}') for end in ('upper', 'lower'))
    return f'{signed(upper)} / {signed(lower)} mm'


def holes(family, row):
    """The mounting holes in the words of the page's letters."""
    if family in ('round', 'square', 'compact'):
        count = 2 if family == 'compact' and not row['F'] else 4
        return f"{count} x {row['d1']} mm, counterbore {row['d2']} x {row['t']} mm"
    if family == 'wide_compact':
        return f"4 x {row['M']} from the top, {row['d']} mm through, counterbore {row['d1']} mm from below"
    return f"2 x {row['M1']} from the top; 2 x {row['M2']} across, counterbore {row['d1' if family == 'tall' else 'd']} x {row['t']} mm"


def tables(design):
    family = DESIGNS[design]
    sizes = SIZES[family]
    return {
        'types.csv': [['key', 'style', 'seal', 'material', 'surface', 'temperature', 'page', 'sizes']]
        + [[k, t['style'], t['seal'], t['material'], t['surface'], t['temperature'], t['page'], '|'.join(sizes)]
           for k, t in TYPES.items() if t['family'] == family],
        'sizes.csv': [['key', 'tolerance', 'holes', 'single', 'double']]
        + [[k, tolerance(r), holes(family, r), r.get('S') or r['S_single'], r.get('S_double', '')] for k, r in sizes.items()],
    }
