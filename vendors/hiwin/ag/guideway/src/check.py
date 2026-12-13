"""Independent specification ledger for the catalog dimensions and assembly."""
from .catalogue import SIZES


def declared_gap(rows, name, expected, source, reason):
    """An unmeasured foundation requirement is a declaration, never a result.

    Rows.gap treats absent model measurements as FAIL, so record the explicit
    GAP status here. Do not invent a zero mass or a measured value.
    """
    from runtime.check import GAP
    spec = "-" if expected is None else f"{expected:.4g}"
    rows.rows.append((GAP, name, spec, "-", "", source, "DECLARED GAP: " + reason))

def specifications(model):
    row = SIZES[model]
    return [(key, float(value), 'S210 p.210') for key, value in row.items()
            if key not in ('model', 'source', 'page', 'status') and value != '-']

def evaluate(model, measured):
    """Only an absent inspection declares measurement GAPs; incomplete ones fail."""
    absent = measured is None
    measured = {} if absent else measured
    from runtime.check import Rows
    rows = Rows()
    for key, expected, source in specifications(model):
        actual = measured.get(key)
        if actual is None and absent:
            declared_gap(rows, key, expected, source, 'Built-model probe unavailable')
        else:
            rows.num(key, expected, actual, .005, source)
    declared_gap(rows, 'block mass', None, 'S210 p.210', 'No mass or material density published in supplied chapter')
    declared_gap(rows, 'rail mass per metre', None, 'S210 p.210', 'No mass or material density published in supplied chapter')
    return rows

def check(part, design, out):
    # Keep the complete assembly ledger visible to CI, including each rail's
    # length, pitch and end distances, and every requested block. The recipe
    # has no complete inspection adapter yet: absent probes must fail, rather
    # than silently reducing an assembly to one row per catalog label.
    from .assembly import evaluate as evaluate_assembly
    return evaluate_assembly(part, {})
