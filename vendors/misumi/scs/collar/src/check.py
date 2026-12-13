"""Independent p.332 requirements for the unregistered slit recipe draft.

Observations are measured lengths in mm, keyed by printed label. This module
never reads recipe parameters or design tables. A SolidCraft measurement
adapter is still required before this can be registered as a public checker.
"""
from runtime.check import GAP, Rows
from .catalog import _rows, slit_selection


def requirements(code):
    """Return printed bounds, not an assumed nominal manufacturing tolerance."""
    spec = slit_selection(code)
    common = {r['key']: float(r['value']) for r in _rows('slit-standard-common')}
    bounds = {}
    for label in ('D', 'B', 'D1', 'd', 'R', 'W', 'X', 'Y', 'Z'):
        values = [float(v) for v in spec[label].split(':')]
        low, high = min(values), max(values)
        if label == 'D':
            low += common['bore_lower_deviation']
            high += common['bore_upper_deviation']
        elif label in ('B', 'D1'):
            tolerance = common['width_tolerance' if label == 'B' else 'outer_diameter_tolerance']
            low -= tolerance
            high += tolerance
        bounds[label] = (low, high)
    bounds['screw axial position'] = (float(spec['B']) * common['screw_axial_position'],) * 2
    bounds['counterbore diameter'] = (float(spec['R']) * common['counterbore_diameter'],) * 2
    return spec, bounds, common


def evaluate(code, observations):
    """Check independent observations; absent measurements cannot pass.

    Exact printed labels use a numerical comparison allowance of 1e-7 mm,
    not an invented catalog tolerance. Intervals and printed deviations retain
    their limits. Omitted features use explicit GAP rows, including when there
    is no meaningful numeric observation; no placeholder zero is measured.
    """
    spec, bounds, common = requirements(code)
    source = spec['source'] + ' ' + spec['page']
    rows = Rows()
    for label, (low, high) in bounds.items():
        rows.num(label, (low + high) / 2, observations.get(label),
                 (high - low) / 2 + 1e-7, source,
                 'Printed bounds ' + str(low) + ' to ' + str(high) + ' mm')
    bore = float(spec['D'])
    chamfer = common['chamfer_small' if bore <= 25 else
                     'chamfer_medium' if bore <= 60 else 'chamfer_large']
    for label, expected, reason in (
        ('M clamp thread', spec['M'], 'Clamp thread geometry is absent from the draft.'),
        ('edge chamfer', str(chamfer), 'Printed edge chamfers are absent from the draft.'),
        ('perpendicularity', str(common['perpendicularity']),
         'Datum-based perpendicularity measurement is not implemented.'),
    ):
        rows.rows.append((GAP, label, expected, '-', '', source, 'DECLARED GAP: ' + reason))
    return rows
