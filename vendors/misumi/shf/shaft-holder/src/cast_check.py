"""Independent p.303 checks for pending precision-cast support recipes.

No geometry is accepted by this module. A future recipe must supply measured
values under the printed labels; missing probes remain explicit runtime GAPs.
"""
import math
from runtime.check import Rows
from .holder import cast_order, CAST_TYPES, read

STANDARD_DIMENSIONS = ('D', 'H', 'L', 'H1', 'T', 'L1', 'd', 'L2', 'A',
                       'S', 'E', 'C', 'B1', 'B2', 'B3', 'screw_d')
WIDE_DIMENSIONS = ('D', 'H', 'L', 'H1', 'T', 'T1', 'L1', 'd', 'L2',
                   'S', 'E', 'C', 'screw_d', 'd1', 'd2', 'counter_depth')


def finite_probe(feature, value):
    """Reject invalid measurement evidence before it reaches numeric rows."""
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(feature + ': measurements must be finite numbers')
    return value


def evaluate(code, measured=None):
    """Compare independent measurements in mm with every printed table label.

    ``screw_d`` represents the nominal M major diameter, not a thread proof.
    Mass cannot be inferred from volume until a material density is cited.
    Manufacturing callouts remain GAPs even when nominal geometry matches.
    """
    typ, spec = cast_order(code)
    family = CAST_TYPES[typ]['family']
    source = spec['source'] + ' ' + spec['page'] + ' precision-cast table'
    measured = {} if measured is None else measured
    rows = Rows()
    dimensions = WIDE_DIMENSIONS if family == 'wide' else STANDARD_DIMENSIONS
    for key in dimensions:
        if spec[key] == 'NONE':
            continue  # The table prints a dash, not a zero dimension.
        value = measured.get(key)
        if value is None:
            rows.rows.append(('GAP', key, spec[key], '-', '', source,
                              'DECLARED GAP: precision-cast geometry probe unavailable'))
        else:
            rows.num(key, float(spec[key]), finite_probe(key, value), .005, source)
    for callout in read('cast_callouts'):
        if callout['family'] == family and callout['size'] == spec['key']:
            feature = callout['feature']
            # A manufacturing tolerance cannot be established by measuring the
            # nominal solid. Each repeated radius/chamfer needs its own probe.
            count = int(callout['count'])
            values = measured.get(feature)
            if 'tolerance' in feature:
                rows.rows.append(('GAP', feature, callout['value'], '-', '',
                                  source, 'DECLARED GAP: drawing callout not verified'))
                continue
            if values is None:
                for index in range(1, count + 1):
                    rows.rows.append(('GAP', feature + ' ' + str(index),
                                      callout['value'], '-', '', source,
                                      'DECLARED GAP: drawing callout probe unavailable'))
                continue
            if not isinstance(values, (list, tuple)) or len(values) != count:
                raise ValueError(feature + ': supply one measurement per printed occurrence ('
                                 + str(count) + ')')
            for index, value in enumerate(values, 1):
                finite_probe(feature, value)
                rows.num(feature + ' ' + str(index), float(callout['value']),
                         value, .005, source)
    # A nominal solid cannot verify the ordered alloy or coating. Preserve
    # both printed selections independently, including the dash for no finish.
    for key in ('material', 'finish'):
        rows.rows.append(('GAP', key, CAST_TYPES[typ][key], '-', '', source,
                          'DECLARED GAP: catalog selection; physical ' + key + ' not verified'))
    aluminum = CAST_TYPES[typ]['material'].startswith('Aluminum')
    mass = spec['mass_aluminum_g' if aluminum else 'mass_steel_g']
    rows.rows.append(('GAP', 'mass (g)', mass, '-', '', source,
                      'DECLARED GAP: no cited density for ' + CAST_TYPES[typ]['material']))
    rows.rows.append(('GAP', 'shaft fit', 'H7; may become H8 after slit machining',
                      '-', '', source, 'DECLARED GAP: manufacturing fit not verified'))
    rows.rows.append(('GAP', 'thread helix', 'M' + spec['screw_d'], '-', '', source,
                      'DECLARED GAP: nominal major diameter does not verify a thread'))
    return rows
