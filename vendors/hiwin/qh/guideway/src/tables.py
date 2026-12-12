"""Derived rail package table, kept separate from the independent checker."""
from .catalogue import RAILS


def tables(design):
    if design != 'qh-rail':
        raise ValueError('Unknown QH design: '+design)
    rows = list(RAILS.values())
    columns = list(rows[0])
    return {'rails.csv': [columns] + [[row[c] for c in columns] for row in rows]}
