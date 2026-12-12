"""Independent model measurements; omitted labels remain GAPs."""
from runtime.check import Rows, run_measure
from .guideway import BLOCKS

def evaluate(part, measurement):
    rows = Rows()
    spec = BLOCKS[part.model]
    source = 'S183, G99TE24-2410 (2024), printed p.183'
    bodies = measurement.get('bodies', [])
    bbox = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
    low, high = bbox.get('min'), bbox.get('max')
    measured = {}
    if low and high:
        measured = dict(zip(('L', 'W', 'body_height'), [b-a for a,b in zip(low, high)]))
    for key in ('H','H1','N','W','B','B1','K2','G','nominal_M','tap_depth','T','H2','H3','C','L1','L','K1'):
        if key in ('L', 'W'):
            rows.num(key, float(spec[key]), measured.get(key), .005, source)
        else:
            rows.gap(key, float(spec[key]), None, source, 'Not independently measured; incomplete envelope design')
    rows.gap('block mass kg', float(spec['block_kg']), None, source, 'No catalogue density established; internal rolling system omitted')
    return rows

def check(part, design, out):
    result = run_measure(design, [{'command': 'inspect.measure', 'params': {}}], out, 'crg-block')
    return evaluate(part, result[0])
