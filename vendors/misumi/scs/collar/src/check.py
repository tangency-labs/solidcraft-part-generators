"""Independent p.332, p.334 and p.337 catalog requirements.

Observations are measured lengths in mm, keyed by printed label. This module
never reads recipe parameters or design tables. SolidCraft measurement
adapters cover only envelope and bore; remaining probes are explicit GAPs.
"""
from runtime.check import GAP, Rows, run_measure
from .catalog import _rows, slit_selection


def _length_row(rows, label, low, high, observations, source):
    """An unavailable probe is a GAP; a measured mismatch remains a failure."""
    note = 'Printed bounds ' + str(low) + ' to ' + str(high) + ' mm'
    actual = observations.get(label)
    if actual is None:
        rows.rows.append((GAP, label, str(low) + ' to ' + str(high), '-', '',
                          source, 'DECLARED GAP: No measurement available. ' + note))
    else:
        rows.num(label, (low + high) / 2, actual,
                 (high - low) / 2 + 1e-7, source, note)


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
    """Check independent observations; absent measurements are declared GAPs.

    Exact printed labels use a numerical comparison allowance of 1e-7 mm,
    not an invented catalog tolerance. Intervals and printed deviations retain
    their limits. Omitted features use explicit GAP rows, including when there
    is no meaningful numeric observation; no placeholder zero is measured.
    """
    spec, bounds, common = requirements(code)
    source = spec['source'] + ' ' + spec['page']
    rows = Rows()
    for label, (low, high) in bounds.items():
        _length_row(rows, label, low, high, observations, source)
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

    This selects source evidence independently of the family recipes.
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
        _length_row(rows, label, low, high, observations, source)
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


def remaining_requirements(code, family):
    """Independent printed lengths for p.338, p.343 and p.347.

    Both shoulder lengths remain source requirements; only the selected width
    is an overall envelope measurement. No recipe table supplies these bounds.
    """
    from .catalog import through_selection, urethane_selection, shoulder_selection
    selectors = {'through-holes': through_selection, 'urethane': urethane_selection,
                 'shoulder': shoulder_selection}
    if family not in selectors:
        raise ValueError('requirements family must be through-holes, urethane or shoulder')
    spec = selectors[family](code)
    labels = ['D', 'B', 'D1', 'd', 'R', 'W', 'X', 'Y', 'Z']
    if family == 'urethane':
        common = {r['dimension']: float(r['value']) for r in _rows('urethane-common')
                  if r['dimension'] in ('bore_lower', 'outer_diameter_tolerance')}
        lower = common['bore_lower']
        # Read the explicit exception and default from their independent rows.
        upper = float(next(r['value'] for r in _rows('urethane-common')
                           if r['dimension'] == 'bore_upper' and
                           (r['applies'] == 'SCD') == (spec['type'] == 'SCD')))
        labels += ['B1', 't']
    else:
        common = {r['key']: float(r['value']) for r in _rows(family + '-common')
                  if r['key'] in ('bore_lower_deviation', 'bore_upper_deviation',
                                  'outer_diameter_tolerance', 'width_tolerance',
                                  'shoulder_lower_deviation', 'shoulder_upper_deviation')}
        lower, upper = common['bore_lower_deviation'], common['bore_upper_deviation']
        labels += ['S', 'P'] if family == 'through-holes' else ['Ds', 'b']
        if family == 'shoulder':
            # B and B1 describe alternative types, not two faces on one part.
            spec = dict(spec, B=spec['width'])
    bounds = {}
    for label in labels:
        values = [float(v) for v in spec[label].split(':')]
        lo, hi = min(values), max(values)
        if label == 'D':
            lo, hi = lo + lower, hi + upper
        elif label == 'Ds':
            lo += common['shoulder_lower_deviation']
            hi += common['shoulder_upper_deviation']
        elif label == 'D1' or (family != 'urethane' and label in ('B', 'b')):
            tolerance = common['outer_diameter_tolerance' if label == 'D1' else 'width_tolerance']
            lo, hi = lo - tolerance, hi + tolerance
        bounds[label] = (lo, hi)
    bounds['counterbore diameter'] = (2 * float(spec['R']),) * 2
    if family != 'urethane':
        bounds['screw axial position'] = (float(spec['b' if family == 'shoulder' else 'B']) / 2,) * 2
    return spec, bounds


def evaluate_remaining(code, family, observations):
    """Missing observations are GAPs; unmeasurable manufacturing features are GAPs."""
    spec, bounds = remaining_requirements(code, family)
    source = spec['source'] + ' ' + spec['page']
    rows = Rows()
    for label, (lo, hi) in bounds.items():
        _length_row(rows, label, lo, hi, observations, source)
    gaps = [('M clamp thread', spec['M']), ('edge chamfer', 'printed C labels')]
    if family == 'through-holes':
        if 'tapped' in spec['mounting']:
            gaps.append(('M1 mounting thread', spec['M1']))
        gaps.append(('perpendicularity to A', '0.02 mm'))
    elif family == 'shoulder':
        gaps += [('perpendicularity to A', '0.02 mm'),
                 ('surface roughness', '6.3 um marked faces; 25 um general')]
    else:
        gaps += [('damper hardness', 'printed Shore A by size'),
                 ('allowable temperature', '70 C')]
    for label, expected in gaps:
        rows.rows.append((GAP, label, expected, '-', '', source,
                          'DECLARED GAP: No family recipe or measurement adapter exists.'))
    return rows


def check(part, design, out):
    """Measure the inserted envelope; retain explicit gaps for pending probes."""
    from runtime.check import hole_cylinders
    result = run_measure(design, [
        {'command': 'inspect.measure', 'params': {}},
        {'command': 'model.faces', 'params': {'body': part.code}},
    ], out, 'scs-collar')
    bodies = result[0].get('bodies', [])
    observations = {}
    if bodies:
        boxes = [b.get('bbox', {}) for b in bodies]
        if all(b.get('min') and b.get('max') for b in boxes):
            low = [min(b['min'][i] for b in boxes) for i in range(3)]
            high = [max(b['max'][i] for b in boxes) for i in range(3)]
            observations['B'] = high[2] - low[2]
            # A split removes material at the Y extrema; its bounding box
            # cannot honestly measure the original outer diameter.
            if part.family != 'split-standard':
                observations['D1'] = high[0] - low[0]
    reply = result[1]
    faces = reply.get('faces', []) if isinstance(reply, dict) else reply[0]['faces']
    cylinders = hole_cylinders(faces)
    axial = [c for c in cylinders if abs(c['axis'][2]) > .999]
    nominal = float(part.spec['D'])
    bores = [c for c in axial if nominal <= 2*c['radius'] <= nominal+.1]
    if len(bores) == 1:
        observations['D'] = 2*bores[0]['radius']
    rows = (evaluate(part.code, observations) if part.family == 'slit' else
            evaluate_mounting(part.code, part.family, observations))
    rows.at_least('inserted closed bodies', 1,
                  len(bodies) if all(b.get('closed') for b in bodies) else 0,
                  part.spec['source'] + ' ' + part.spec['page'])
    return rows
