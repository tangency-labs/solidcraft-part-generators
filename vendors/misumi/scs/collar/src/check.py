"""Independent p.332, p.334 and p.337 catalog requirements.

Observations are measured lengths in mm, keyed by printed label. This module
never reads recipe parameters or design tables. SolidCraft measurement
adapters are still required before this can be registered as a public checker.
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


def mounting_requirements(code, family):
    """Independent p.334/p.337 limits for future measurement adapters.

    This selects source evidence only. Neither family has a recipe yet.
    A caller must explicitly choose the family; selection never falls back
    after an availability or source-conflict refusal.
    """
    from .catalog import split_selection, counterbored_selection
    selectors = {'split-standard': split_selection, 'counterbored': counterbored_selection}
    if family not in selectors:
        raise ValueError('requirements family must be split-standard or counterbored')
    spec = selectors[family](code)
    common = {r['key']: float(r['value']) for r in _rows(family + '-common')}
    labels = ['D', 'B', 'D1', 'd', 'R', 'W', 'X', 'Y']
    if family == 'counterbored':
        labels += ['Z', 'P', 'd1', 'd2', 't']
    bounds = {}
    for label in labels:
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
    factor = common['counterbore_diameter' if family == 'split-standard'
                    else 'screw_counterbore_diameter']
    bounds['counterbore diameter'] = (float(spec['R']) * factor,) * 2
    if family == 'counterbored' and spec['holes'] == '3':
        bounds['third hole offset'] = (float(spec['P']) * common['third_hole_offset'],) * 2
    return spec, bounds, common


def evaluate_mounting(code, family, observations):
    """Evaluate supplied observations, never claim an inserted model passed.

    Clamp threads and chamfers have no measurement adapter and remain GAPs.
    Included screws are accessories, not assumed modeled body geometry.
    """
    spec, bounds, common = mounting_requirements(code, family)
    source = spec['source'] + ' ' + spec['page']
    rows = Rows()
    for label, (low, high) in bounds.items():
        rows.num(label, (low + high) / 2, observations.get(label),
                 (high - low) / 2 + 1e-7, source,
                 'Printed bounds ' + str(low) + ' to ' + str(high) + ' mm')
    bore = float(spec['D'])
    chamfer_key = ('chamfer_small' if bore <= 25 else
                   'chamfer_medium' if family == 'split-standard' and bore <= 60
                   else 'chamfer_large')
    for label, expected, reason in (
        ('M clamp thread', spec['M'], 'No thread measurement adapter or family recipe exists.'),
        ('edge chamfer', str(common[chamfer_key]), 'No chamfer measurement adapter or family recipe exists.'),
    ):
        rows.rows.append((GAP, label, expected, '-', '', source, 'DECLARED GAP: ' + reason))
    return rows
