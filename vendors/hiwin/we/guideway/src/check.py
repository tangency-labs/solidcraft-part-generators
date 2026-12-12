"""Catalogue dimension inventory; unfinished geometry must remain a GAP.

This inventory intentionally supplies no measured values. A future SolidCraft
checker must replace each gap with an independent probe of the inserted model.
It must never substitute a design parameter for an actual measurement.
"""
from .catalogue import BLOCKS, BOTTOM, read

ASSEMBLY = ('H', 'H1', 'N')
BLOCK = ('W', 'B', 'B1', 'C', 'L1', 'L', 'K1', 'K2', 'G', 'Mxl', 'M',
         'T', 'T1', 'H2', 'H3')
RAIL = ('WR', 'WB', 'HR', 'D', 'h', 'd', 'P', 'E', 'S', 'bolt')


def specification_rows():
    """One inventory row for each applicable printed dimensional table cell."""
    rows = []
    for model, spec in list(BLOCKS.items()) + [(r['model'], r) for r in BOTTOM.values()]:
        for label in ASSEMBLY + BLOCK + RAIL:
            if label not in spec or spec[label] == '-':
                continue
            rows.append(dict(model=model, label=label, expected=spec[label],
                             source=spec['source'], page=spec['page'],
                             status='GAP', measured=None,
                             reason='Independent SolidCraft geometry probe not implemented'))
        for label in ('block_kg', 'rail_kg_m'):
            if label in spec:
                rows.append(dict(model=model, label=label, expected=spec[label],
                                 source=spec['source'], page=spec['page'],
                                 status='GAP', measured=None,
                                 reason='No sourced material density or independent built volume'))
    for table, labels in [('protection', ('SS', 'SS_max', 'ZZ', 'ZZ_max', 'DD', 'DD_max',
                                           'KK', 'KK_max', 'scraper_t2', 'cap_D', 'cap_H')),
                          ('seals', ('seal_t1',)),
                          ('lengths', ('standard_lengths', 'P', 'E', 'max_length', 'max_standard_length'))]:
        for spec in read(table):
            for label in labels:
                rows.append(dict(model='WE' + spec['size'], label=label,
                                 expected=spec[label], source=spec['source'], page=spec['page'],
                                 status='GAP', measured=None,
                                 reason='Independent SolidCraft geometry probe not implemented'))
    return rows
