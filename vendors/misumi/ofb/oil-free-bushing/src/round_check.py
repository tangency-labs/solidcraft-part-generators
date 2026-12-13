"""Independent round-flange diameter and mounting checks from US447.

Thickness and counterbore depth require separate face distances. Missing
measurements fail; no design lookup table is read by this checker.
"""
import math

from runtime.check import GAP, hole_cylinders
from .flange import catalogue
from .flange_check import evaluate as envelope


def evaluate(code, measurement, faces, flange_thickness=None, recess_depths=()):
    spec = catalogue(code)
    if spec['type'] != 'MPTZ':
        raise ValueError('round flange checker requires MPTZ')
    rows = envelope(code, measurement, faces)
    measured = {'H flange diameter', 'T flange thickness', 't counterbore depth',
                'd1 mounting clearance diameter', 'd2 counterbore diameter',
                'P.C.D. mounting circle', 'mounting hole count'}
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
    positions = [(0, pitch/2), (0, -pitch/2)]
    if count == 4:
        positions += [(pitch/2, 0), (-pitch/2, 0)]
    off_axis = [c for c in cylinders if math.hypot(c['origin'][1], c['origin'][2]) > .005]
    centers = {(round(c['origin'][1], 5), round(c['origin'][2], 5)) for c in off_axis}
    rows.eq('mounting hole count', count, len(centers), source)
    for index, (y, z) in enumerate(positions):
        local = sorted({c['radius'] for c in off_axis
                        if math.hypot(c['origin'][1]-y, c['origin'][2]-z) <= .005})
        for label, field, radius in [('d1 mounting clearance diameter', 'hole_d_mm', 0),
                                      ('d2 counterbore diameter', 'counterbore_d_mm', 1)]:
            rows.num(label + ' ' + str(index+1), float(spec[field]),
                     2*local[radius] if len(local) == 2 else None, 0, source)
        # A separate center check prevents a diameter match at the wrong pitch.
        candidates = [c for c in off_axis
                      if math.hypot(c['origin'][1]-y, c['origin'][2]-z) <= .005]
        actual = 2*math.hypot(candidates[0]['origin'][1], candidates[0]['origin'][2]) if candidates else None
        rows.num('P.C.D. mounting circle ' + str(index+1), pitch, actual, 0, source)
        rows.num('t counterbore depth ' + str(index+1), float(spec['counterbore_depth_mm']),
                 recess_depths[index] if index < len(recess_depths) else None, 0, source)
    for label, printed in [
            ('inlet guide axial length', '1 to 3 mm'),
            ('inlet guide angle', '15 deg'),
            ('detail A radius', 'R1 to R3 mm'),
            ('detail A angle', '10 deg'),
            ('detail A extent', '3 to 7 mm')]:
        rows.rows.append((GAP, label, printed, '-', '', source,
                          'Printed section-view label; end treatment not modeled.'))
    return rows


def check(part, design, out):
    """Request opposing planar faces; never substitute the expected distance."""
    from runtime.check import run_measure
    code = part if isinstance(part, str) else part.code
    spec = catalogue(code)
    radius = (float(spec['outer_mm'])+float(spec['flange_d_mm']))/4
    diagonal = radius/math.sqrt(2)
    datum = [0, diagonal, diagonal]
    thickness = float(spec['flange_t_mm']) + (
        float(spec['flange_t_lower_mm'])+float(spec['flange_t_upper_mm']))/2
    commands = [{'command': 'inspect.measure', 'params': {}},
                {'command': 'model.faces', 'params': {'body': code}}]

    def distance(point):
        return {'command': 'inspect.measure', 'params': {'items': [
            {'type': 'face', 'body': code, 'point': datum},
            {'type': 'face', 'body': code, 'point': point}]}}

    commands.append(distance([thickness, diagonal, diagonal]))
    pitch = float(spec['pcd_mm'])
    positions = [(0, pitch/2), (0, -pitch/2)]
    if spec['hole_count'] == '4':
        positions += [(pitch/2, 0), (-pitch/2, 0)]
    # Sample the counterbore's planar annulus, between d1 and d2, toward
    # the flange center where the printed mounting circle leaves clearance.
    annulus = (float(spec['hole_d_mm'])+float(spec['counterbore_d_mm']))/4
    for y, z in positions:
        scale = 1-annulus/(pitch/2)
        commands.append(distance([float(spec['counterbore_depth_mm']), y*scale, z*scale]))
    result = run_measure(design, commands, out, 'ofb-round')
    faces = result[1]
    if isinstance(faces, list):
        faces = faces[0]
    return evaluate(code, result[0], faces['faces'], result[2].get('distance_mm'),
                    [item.get('distance_mm') for item in result[3:]])
