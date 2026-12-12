"""Independent specification ledger: absent measurements are GAPs, never passes."""
from .catalogue import SIZES

def specifications(model):
    row = SIZES[model]
    return [(key, float(value), 'S210 p.210') for key, value in row.items()
            if key not in ('model', 'source', 'page') and value != '-']

def evaluate(model, measured):
    from runtime.check import Rows
    rows = Rows()
    for key, expected, source in specifications(model):
        actual = measured.get(key)
        if actual is None:
            rows.gap(key, expected, None, source, 'Built-model probe unavailable')
        else:
            rows.num(key, expected, actual, .005, source)
    rows.gap('block mass', 0, None, 'S210 p.210', 'No mass or material density published in supplied chapter')
    rows.gap('rail mass per metre', 0, None, 'S210 p.210', 'No mass or material density published in supplied chapter')
    return rows

def check(part, design, out):
    return evaluate(part.model, {})
