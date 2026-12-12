"""Independent printed-dimension inventory; never read parametric tables.

Measurements use catalogue labels qualified by component, e.g. block.H.
Absent geometric measurements fail. Mass remains an explicit GAP until a
catalogue material and independent density source have been established.
"""
import csv
from pathlib import Path
from runtime.check import Rows, GAP

DATA = Path(__file__).resolve().parents[1] / 'data'
BLOCK_LABELS = ('H', 'H1', 'N', 'W', 'B', 'B1', 'C', 'L1', 'L', 'G',
                'K1', 'K2', 'T', 'T1', 'H2', 'H3', 'M', 'l', 'C1')
RAIL_LABELS = ('WR', 'HR', 'D', 'h', 'd', 'P', 'E')


def read_rows(filename, key):
    with (DATA / filename).open() as stream:
        return {r[key]: r for r in csv.DictReader(stream)}


BLOCKS = read_rows('blocks.csv', 'model')
BOTTOM = read_rows('bottom-rails.csv', 'size')


def requirements(part):
    """Yield (component.label, printed value, citation) for this ordering code."""
    row = BLOCKS[part.model] if part.model else next(
        r for name, r in BLOCKS.items() if name == f'CGH{part.size}CA')
    if part.kind != 'rail':
        for label in BLOCK_LABELS:
            if row.get(label):
                yield 'block.' + label, float(row[label]), row['source'] + ' p.' + row['page']
    if part.kind != 'block':
        rail = BOTTOM[str(part.size)] if part.mounting == 'T' else row
        labels = ('WR', 'HR', 'thread_d', 'thread_pitch', 'depth', 'P', 'E') if part.mounting == 'T' else RAIL_LABELS
        for label in labels:
            yield 'rail.' + label, float(rail[label]), rail['source'] + ' p.' + rail['page']
        yield 'rail.L', part.length, 'CG144 p.144 equation 2.1'


def evaluate(part, measurements):
    """Compare independent measurements; no fallback to the specification."""
    rows = Rows()
    for name, expected, source in requirements(part):
        rows.num(name, expected, measurements.get(name), 1e-6, source,
                 'Nominal equality with 1e-6 mm numerical allowance; no manufacturing tolerance claimed.')
    row = BLOCKS[part.model] if part.model else BLOCKS[f'CGH{part.size}CA']
    for label, unit, present in [('block_kg', 'kg', part.kind != 'rail'),
                                 ('rail_kg_m', 'kg/m', part.kind != 'block')]:
        if present:
            rows.rows.append((GAP, label + ' (' + unit + ')', row[label], '-', '',
                              row['source'] + ' p.' + row['page'],
                              'DECLARED GAP: no stated material density source; no mass match claimed.'))
    return rows
