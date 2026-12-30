"""Independent round-flange diameter and mounting checks from S447.

Thickness and counterbore depth require separate face distances. Missing
measurements fail; no design lookup table is read by this checker.
"""
import math

from runtime.check import GAP, hole_cylinders
from .flange import catalogue
from .end_details import details
from .flange_check import evaluate as envelope


def positions(spec):
    """Printed mounting coordinates; compact holes use F/A, not round P.C.D."""
    if spec['type'] in ('SHTNZ', 'MPTNZ', 'MPTNP'):
        a = float(spec['compact_height_mm'])/2
        if spec['hole_count'] == '2':
            return [(0, a), (0, -a)]
        f = float(spec['flat_spacing_mm'])/2
        return [(f, a), (-f, a), (f, -a), (-f, -a)]
    pitch = float(spec['pcd_mm'])/2
    result = [(0, pitch), (0, -pitch)]
    if spec['hole_count'] == '4':
        result += [(pitch, 0), (-pitch, 0)]
    return result


def flange_point(spec):
    """(y, z) on the bare face of the flange, half way between barrel and flange edge and clear of every counterbore: on the diagonal, or
    straight up between the upper two holes of a compact flange with four, whose holes lie near the diagonal."""
    radius = (float(spec['outer_mm'])+float(spec['flange_d_mm']))/4
    if spec['type'] == 'MPTSZ':
        radius = (float(spec['outer_mm'])+float(spec['square_width_mm']))/4
    if spec['type'] in ('SHTNZ', 'MPTNZ', 'MPTNP') and spec['hole_count'] == '4':
        return 0, radius
    return radius/math.sqrt(2), radius/math.sqrt(2)


def evaluate(code, measurement, faces, flange_thickness=None, recess_depths=(), edges=()):
    spec = catalogue(code)
    if spec['type'] not in ('MPKZ', 'MPTZ', 'MPTSZ', 'MPTNZ', 'SHTZ', 'SHTNZ', 'MPTP', 'MPTNP'):
        raise ValueError('round flange checker requires MPTZ or SHTZ')
    rows = envelope(code, measurement, faces)
    measured = {'H flange diameter', 'T flange thickness', 't counterbore depth',
                'd1 mounting clearance diameter', 'd2 counterbore diameter',
                'P.C.D. mounting circle', 'mounting hole count'}
    if spec['type'] in ('SHTNZ', 'MPTNZ', 'MPTNP'):
        measured.update(('F compact flat spacing', 'A compact flange height'))
    rows.rows = [r for r in rows.rows if r[1] not in measured]
    source = spec['source'] + ' 2019 US p.' + spec['page']
    cylinders = [c for c in hole_cylinders(faces) if abs(c['axis'][0]) > .999]
    axial = sorted({c['radius'] for c in cylinders
                    if math.hypot(c['origin'][1], c['origin'][2]) <= .005})
    rows.num('H flange diameter', float(spec['flange_d_mm']),
             2*axial[-1] if len(axial) >= 3 else None, 0, source,
             'Printed nominal; no fit tolerance stated.')
    nominal = float(spec['flange_t_mm'])
    lo = nominal + float(spec['flange_t_lower_mm'])
    hi = nominal + float(spec['flange_t_upper_mm'])
    rows.num('T flange thickness', (lo+hi)/2, flange_thickness, (hi-lo)/2, source)
    count = int(spec['hole_count'])
    pitch = float(spec['pcd_mm'])
    locations = positions(spec)
    if spec['type'] in ('SHTNZ', 'MPTNZ', 'MPTNP'):
        bodies = measurement.get('bodies', [])
        bbox = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
        low, high = bbox.get('min'), bbox.get('max')
        width = high[1]-low[1] if low and high else None
        rows.num('D+6 compact flange width', float(spec['outer_mm'])+6, width, 0, source)
    off_axis = [c for c in cylinders if math.hypot(c['origin'][1], c['origin'][2]) > .005]
    centers = {(round(c['origin'][1], 5), round(c['origin'][2], 5)) for c in off_axis}
    rows.eq('mounting hole count', count, len(centers), source)
    for index, (y, z) in enumerate(locations):
        local = sorted({c['radius'] for c in off_axis
                        if math.hypot(c['origin'][1]-y, c['origin'][2]-z) <= .005})
        for label, field, radius in [('d1 mounting clearance diameter', 'hole_d_mm', 0),
                                      ('d2 counterbore diameter', 'counterbore_d_mm', 1)]:
            rows.num(label + ' ' + str(index+1), float(spec[field]),
                     2*local[radius] if len(local) == 2 else None, 0, source)
        # A separate center check prevents a diameter match at the wrong pitch.
        candidates = [c for c in off_axis
                      if math.hypot(c['origin'][1]-y, c['origin'][2]-z) <= .005]
        if spec['type'] in ('SHTNZ', 'MPTNZ', 'MPTNP'):
            for axis, coordinate, label in [(1, y, 'F mounting coordinate'),
                                             (2, z, 'A mounting coordinate')]:
                rows.num(label + ' ' + str(index+1), coordinate,
                         candidates[0]['origin'][axis] if candidates else None, 0, source)
        else:
            actual = 2*math.hypot(candidates[0]['origin'][1], candidates[0]['origin'][2]) if candidates else None
            rows.num('P.C.D. mounting circle ' + str(index+1), pitch, actual, 0, source)
        rows.num('t counterbore depth ' + str(index+1), float(spec['counterbore_depth_mm']),
                 recess_depths[index] if index < len(recess_depths) else None, 0, source)
    from .end_measure_flange import inlet_guide
    bodies = measurement.get('bodies', [])
    bounds = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
    low, high = bounds.get('min'), bounds.get('max')
    inlet_guide(rows, spec, edges, faces, high[0]-low[0] if low and high else None)
    from .end_measure_flange import flange_ends
    flange_ends(rows, spec, edges, faces, high[0]-low[0] if low and high else None)

    if spec['type'] != 'MPKZ':
        rows.rows.append((GAP, 'flange-back undercut', 'no printed size', '-', '', source,
                          'Not modeled: no size is printed.'))
    return rows


def check(part, design, out, *, measure=None):
    """Request opposing planar faces; never substitute the expected distance."""
    from runtime.check import run_measure
    code = part if isinstance(part, str) else part.code
    spec = catalogue(code)
    bare = flange_point(spec)
    datum = [0, *bare]
    thickness = float(spec['flange_t_mm']) + (
        float(spec['flange_t_lower_mm'])+float(spec['flange_t_upper_mm']))/2
    commands = [{'command': 'inspect.measure', 'params': {}},
                {'command': 'model.faces', 'params': {'body': code}}]

    def distance(point):
        return {'command': 'inspect.measure', 'params': {'items': [
            {'type': 'face', 'body': code, 'point': datum},
            {'type': 'face', 'body': code, 'point': point}]}}

    commands.append(distance([thickness, *bare]))
    pitch = float(spec['pcd_mm'])
    locations = positions(spec)
    # Sample the counterbore's planar annulus, between d1 and d2, toward
    # the flange center where the printed mounting circle leaves clearance.
    annulus = (float(spec['hole_d_mm'])+float(spec['counterbore_d_mm']))/4
    for y, z in locations:
        scale = 1-annulus/math.hypot(y, z)
        commands.append(distance([float(spec['counterbore_depth_mm']), y*scale, z*scale]))
    commands.append({'command': 'model.edges', 'params': {'body': code}})
    result = (measure or run_measure)(design, commands, out, 'ofb-round')
    faces = result[1]
    if isinstance(faces, list):
        faces = faces[0]
    return evaluate(code, result[0], faces['faces'], result[2].get('distance_mm'),
                    [item.get('distance_mm') for item in result[3:-1]],
                    edges=(result[-1][0] if isinstance(result[-1], list) else result[-1]).get('edges', []))
