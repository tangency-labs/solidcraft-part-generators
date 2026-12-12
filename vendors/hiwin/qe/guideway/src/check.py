"""Fail-closed catalogue ledger; unmeasured dimensions remain GAPs."""
import csv
from runtime.check import Rows
from .guideway import DATA

with (DATA/'dimensions.csv').open(newline='') as f:
    SPEC = list(csv.DictReader(f))

RAIL_DIMENSIONS = frozenset(('WR', 'HR', 'D', 'h', 'd', 'P', 'E', 'rail_kg_m'))
MASS_DIMENSIONS = frozenset(('block_kg', 'rail_kg_m'))


def spec_rows(part):
    """Select catalogue rows for the requested component, without design tables."""
    if part.kind != 'block':
        # Ordered cut length is an independent envelope requirement. The
        # catalogue range does not establish pitch-compatible end distances.
        yield dict(model='rail', dimension='rail_length', value=str(part.length),
                   source='S109', page='109')
    model = part.block or 'QEH'+part.size+'CA'
    for row in SPEC:
        if row['model'] != model:
            continue
        rail = row['dimension'] in RAIL_DIMENSIONS
        if part.kind == 'rail' and not rail:
            continue
        if part.kind == 'block' and rail:
            continue
        if row['dimension'] == 'L':
            # Standard and optional protection lengths have the same definition;
            # the parenthesised maximum includes screws and seal lips separately.
            protection = part.protection_spec
            for label in ('L', 'L_max'):
                yield dict(row, dimension=label, value=protection[label],
                           source=protection['source'], page=protection['page'])
        else:
            yield row


def evaluate(part, measurements):
    rows = Rows()
    for row in spec_rows(part):
        name = row['dimension']
        source = row['source']+' p.'+row['page']
        if name in MASS_DIMENSIONS:
            # No density or calculated mass exists: report a declaration, never
            # a numeric pass or a failed measurement disguised as a GAP.
            rows.rows.append(('GAP', name, row['value'], '-', '', source,
                              'DECLARED GAP: no cited material density.'))
        elif name in measurements:
            rows.num(name,float(row['value']),measurements[name],.005,source)
        else:
            rows.num(name,float(row['value']),None,.005,source,
                     'Independent model measurement unavailable.')
    return rows

def check(part, design, out):
    return evaluate(part,{})
