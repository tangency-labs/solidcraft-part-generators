"""Catalogue dimension inventory; unfinished geometry must remain a GAP.

This inventory intentionally supplies no measured values. A future SolidCraft
checker must replace each gap with an independent probe of the inserted model.
It must never substitute a design parameter for an actual measurement.
"""
from .catalogue import BLOCKS, BOTTOM

ASSEMBLY = ('H', 'H1', 'N')
BLOCK = ('W', 'B', 'B1', 'C', 'L1', 'L', 'K1', 'K2', 'G', 'Mxl', 'M',
         'T', 'T1', 'H2', 'H3')
RAIL = ('WR', 'WB', 'HR', 'D', 'h', 'd', 'P', 'E', 'S')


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
    return rows
