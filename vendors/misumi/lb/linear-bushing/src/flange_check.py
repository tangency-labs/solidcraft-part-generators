"""Independent page 379 flange dimensions from native faces and bounds.

The square flange is W across its flats and its four corners are cut by the diameter H, so it also has a coaxial cylinder of diameter H."""
import math
from runtime.check import Rows, run_measure, hole_cylinders
from .bushing import read

PERFORMANCE = {r['key']: r for r in read('flange_single_performance')}


def farthest(values, expected):
    """The value farthest from where it belongs, so one right face never hides another on the wrong side."""
    return max(values, key=lambda x: abs(x-expected), default=None)


def evaluate(part, measurement, faces, distances):
    rows = Rows()
    source = 'S10 p.379'
    spec, perf = part.spec, PERFORMANCE[part.size]
    square = part.design_name == 'square_flange'
    envelope = 'square_w' if square else 'flange_h'
    def dim(name, key, actual):
        minus = float(perf.get(key+'_minus', 0))
        symmetric = float(perf['length_tolerance']) if key == 'length' else 0
        rows.num(name, float(spec[key])-minus/2, actual,
                 symmetric or minus/2+1e-9 if minus or symmetric else .005, source)
    bodies = measurement.get('bodies', [])
    rows.eq('one closed body', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, source)
    bbox = bodies[0].get('bbox', {}) if bodies else {}
    lo, hi = bbox.get('min'), bbox.get('max')
    rows.num('first end axial datum', 0, lo[0] if lo else None, .005, source)
    for axis, key in ((0, 'length'), (1, envelope), (2, envelope)):
        dim(key+str(axis), key, hi[axis]-lo[axis] if lo and hi else None)
    cylinders = [c for c in hole_cylinders(faces) if math.dist(c['axis'], [1,0,0]) < 1e-6]
    coaxial = sorted(c['radius'] for c in cylinders if math.hypot(*c['origin'][1:]) < .005)
    count = 3  # shaft bore, sleeve and flange rim (on the square flange, its four corners)
    rows.eq('coaxial cylinder count', count, len(coaxial), source)
    dim('shaft_d', 'shaft_d', 2*coaxial[0] if len(coaxial) == count else None)
    dim('outer_d', 'outer_d', 2*coaxial[1] if len(coaxial) == count else None)
    dim('flange_h corner diameter' if square else 'flange_h rim diameter', 'flange_h',
        2*coaxial[2] if len(coaxial) == count else None)
    # Group holes by their measured axis lines; do not select by expected diameter.
    groups = []
    for cylinder in cylinders:
        origin = cylinder['origin'][1:]
        if math.hypot(*origin) < .005:
            continue
        group = next((g for g in groups if math.dist(g[0]['origin'][1:], origin) < .005), None)
        if group is None:
            group = []
            groups.append(group)
        group.append(cylinder)
    rows.eq('mounting hole count', 4, len(groups), source)
    for i, group in enumerate(groups):
        radii = sorted(c['radius'] for c in group)
        rows.eq(f'hole {i+1} stepped cylinders', 2, len(radii), source)
        for index, key in enumerate(('mounting_d', 'counterbore_d')):
            dim(f'{key} {i+1}', key, 2*radii[index] if len(radii) == 2 else None)
        y, z = group[0]['origin'][1:]
        dim(f'pitch_d {i+1}', 'pitch_d', 2*math.hypot(y,z))
        offset = abs(abs(y)-abs(z)) if square else min(abs(y),abs(z))
        rows.num(f'hole axis pattern {i+1}', 0, offset, .005, source)
    for i, key in enumerate(('flange_t', 'counterbore_depth')):
        dim(key, key, distances[i] if i < len(distances) else None)
    # Page 379 draws the flange at the left end, X = 0, with the counterbores open on that end face.
    flange, bore = float(spec['flange_t']), float(spec['counterbore_depth'])/2
    end = hi[0]-.005 if hi else math.inf
    rows.num('flange on the left end: its back face from that end', flange,
             farthest([f['centroid'][0] for f in faces if f.get('plane_normal') and f.get('centroid')
                       and f['plane_normal'][0] > .999 and f['centroid'][0] < end], flange), .005, source,
             'the faces that look to the right, short of the right end')
    rows.num('counterbores open on the left end: middle from that end', bore,
             farthest([f['centroid'][0] for f in faces if f.get('cylinder') and f.get('centroid')
                       and abs(2*f['cylinder']['radius']-float(spec['counterbore_d'])) < .005
                       and math.hypot(*f['cylinder']['origin'][1:]) > .005], bore), .05, source,
             'larger: a counterbore opens on the sleeve side of the flange')
    for key in ('eccentricity_max', 'perpendicularity_max', 'ball_rows', 'dynamic_n', 'static_n', ('square_mass_g' if square else 'round_mass_g')):
        rows.rows.append(('GAP', key, perf[key], '-', '', source,
                          'DECLARED GAP: Physical accuracy, load capacity and complete bearing mass require physical evidence; no cited density or internal bearing model.'))
    return rows


def check(part, design, out, measure=None):
    s = {k: float(v) for k,v in part.spec.items() if k not in ('key','source','page','status') and v}
    # Flat annular face inside the bolt circle and outside the shaft bore.
    radial = (s['shaft_d']+s['outer_d'])/4
    shoulder = (s['outer_d']+s['pitch_d']-s['counterbore_d'])/4
    commands = [{'command':'inspect.measure','params':{}},
                {'command':'model.faces','params':{'body':part.code}}]
    for a,b in (([0,shoulder,0], [s['flange_t'],shoulder,0]),
                ([0,radial,0], [s['counterbore_depth'],s['pitch_d']/2+(s['mounting_d']+s['counterbore_d'])/4,0])):
        if part.design_name == 'square_flange' and b[0] == s['counterbore_depth']:
            b = [b[0], s['pitch_d']/(2*math.sqrt(2))+(s['mounting_d']+s['counterbore_d'])/4, s['pitch_d']/(2*math.sqrt(2))]
        commands.append({'command':'inspect.measure','params':{'items':[
            {'type':'face','body':part.code,'point':point} for point in (a,b)]}})
    result = (measure or run_measure)(design, commands, out, part.design_name)
    faces = result[1]
    faces = faces['faces'] if isinstance(faces, dict) else faces[0]['faces']
    return evaluate(part, result[0], faces, [r.get('distance_mm') for r in result[2:]])
