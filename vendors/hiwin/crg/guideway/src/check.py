"""Independent model measurements; omitted labels remain GAPs."""
from runtime.check import GAP, Rows, run_measure
from .guideway import BLOCKS

def declared_gap(rows, name, expected, source, reason):
    # An unimplemented probe has no measurement. Keep it visible without
    # passing a fabricated measurement to Rows.gap (which rejects None).
    rows.rows.append((GAP, name, f'{expected:.4g}', '-', '', source,
                      'DECLARED GAP: ' + reason))


def evaluate(part, measurement):
    rows = Rows()
    spec = BLOCKS[part.model]
    source = f"{spec['source']}, G99TE24-2410 (2024), printed p.{spec['page']}"
    bodies = measurement.get('bodies', [])
    bbox = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
    low, high = bbox.get('min'), bbox.get('max')
    rows.true("single measured body", len(bodies) == 1 and bool(low) and bool(high), source)
    measured = {}
    if low and high:
        measured = dict(zip(('L', 'W', 'body_height'), [b-a for a,b in zip(low, high)]))
        measured.update(H=high[2], H1=low[2])
    for key in ('H','H1','N','W','B','B1','K2','G','nominal_M','tap_depth','T','H2','H3','C','L1','L','K1','C1','T1'):
        if not spec.get(key):
            continue
        if key in ('L', 'W', 'H', 'H1'):
            rows.num(key, float(spec[key]), measured.get(key), .005, source)
        else:
            declared_gap(rows, key, float(spec[key]), source, 'Not independently measured; incomplete envelope design')
    declared_gap(rows, 'block mass kg', float(spec['block_kg']), source, 'No catalogue density established; internal rolling system omitted')
    return rows

def check(part, design, out):
    result = run_measure(design, [{'command': 'inspect.measure', 'params': {}}], out, 'crg-block')
    return evaluate(part, result[0])
