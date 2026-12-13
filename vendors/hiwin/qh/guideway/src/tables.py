"""Design tables for the Rhai reader, made from data/ (never read by the checker).

A column printed for only one block family gets its own table, so every number
the reader reads is present in every row of its table.
"""
from .catalogue import read

FILES = {'rails.csv': 'rails.csv', 'lengths.csv': 'accessory-lengths.csv', 'seals.csv': 'seals.csv',
         'lubrication.csv': 'lubrication.csv', 'drawn.csv': 'drawn.csv'}
FAMILY = {'square.csv': 'thread_depth', 'flange.csv': 'T1', 'relief.csv': 'T2'}
BLOCK = ('key', 'size', 'H', 'H1', 'W', 'B', 'B1', 'C', 'L1', 'L', 'K1', 'K2', 'G', 'nominal_hole',
         'T', 'H2', 'H3', 'source', 'page', 'status')


def table(rows, columns):
    return [list(columns)] + [[row[c] for c in columns] for row in rows]


def tables(design):
    if design != 'qh-guideway':
        raise ValueError('Unknown QH design: '+design)
    blocks = list(read('blocks.csv').values())
    result = {'blocks.csv': table(blocks, BLOCK)}
    for name, column in FAMILY.items():
        rows = [row for row in blocks if row[column] != 'NONE']
        result[name] = table(rows, ('key', column, 'source', 'page', 'status'))
    for name, source in FILES.items():
        rows = list(read(source).values())
        result[name] = table(rows, [c for c in rows[0] if c != 'note'])
    return result
