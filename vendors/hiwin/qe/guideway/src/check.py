"""Fail-closed catalogue ledger; unmeasured dimensions remain GAPs."""
import csv
from runtime.check import Rows, run_measure, hole_cylinders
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

def rail_measurements(part, measurement, faces):
    """Probe a rail in XYZ = width, length, height; never use design tables.

    Keep the worst residual for repeated dimensions: averaging would hide a
    misplaced hole. Cylinder origins are projected by hole_cylinders so split
    walls and reversed surface axes do not create extra holes.
    """
    bodies = measurement.get('bodies', [])
    if len(bodies) != 1 or not bodies[0].get('closed'):
        return {}
    bounds = bodies[0].get('bbox', {})
    lo, hi = bounds.get('min'), bounds.get('max')
    if lo is None or hi is None:
        return {}
    result = dict(WR=hi[0]-lo[0], rail_length=hi[1]-lo[1], HR=hi[2]-lo[2])
    cylinders = hole_cylinders(faces)
    # A rail has only vertical mounting bores. Unexpected cylinders must not
    # disappear through a filter and leave an apparently correct subset.
    if not cylinders or any(abs(c['axis'][2]) < .999999 for c in cylinders):
        return result
    stations = []
    for cylinder in sorted(cylinders, key=lambda c: c['origin'][1]):
        x, y, _ = cylinder['origin']
        if abs(x-(lo[0]+hi[0])/2) > .005:
            return result
        if not stations or abs(y-stations[-1][0]) > .005:
            stations.append((y, []))
        stations[-1][1].append(2*cylinder['radius'])
    if any(len(diameters) != 2 for _, diameters in stations):
        return result
    expected = {r['dimension']: float(r['value']) for r in spec_rows(part)
                if r['dimension'] in ('d', 'D', 'P', 'E')}

    def worst(label, values):
        return max(values, key=lambda v: abs(v-expected[label]))

    result['d'] = worst('d', [min(ds) for _, ds in stations])
    result['D'] = worst('D', [max(ds) for _, ds in stations])
    result['E'] = worst('E', [stations[0][0]-lo[1], hi[1]-stations[-1][0]])
    if len(stations) > 1:
        result['P'] = worst('P', [b[0]-a[0] for a, b in zip(stations, stations[1:])])
    # Cylinder origins do not encode finite wall depth. h needs a separate
    # face-distance probe and deliberately remains a missing measurement.
    return result


def check(part, design, out):
    if part.kind != 'rail':
        return evaluate(part, {})
    result = run_measure(design, [
        {'command': 'inspect.measure', 'params': {}},
        {'command': 'model.faces', 'params': {'body': part.code}},
    ], out, 'qe-rail')
    faces = result[1]['faces'] if isinstance(result[1], dict) else result[1][0]['faces']
    return evaluate(part, rail_measurements(part, result[0], faces))
