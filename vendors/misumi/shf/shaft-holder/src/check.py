"""Check measured geometry against data/, independently of design tables."""
from runtime.check import Rows, run_measure, hole_cylinders


def evaluate(part, measurement, faces, planar=None):
    rows = Rows()
    s = {k: float(v) for k, v in part.spec.items()
         if k in ('D', 'L', 'top_extra', 'T', 'S', 'W', 'L1', 'mount_d',
                  'E', 'screw_d', 'd2', 'd1', 'counter_depth', 'slit')}
    source = 'S307 2019 US p.307 standard slit support table'
    bodies = measurement.get('bodies', [])
    rows.eq('one closed support', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, source)
    if not bodies:
        return rows
    bounds = bodies[0]['bbox']; lo, hi = bounds['min'], bounds['max']
    for name, expected, actual in [('T',s['T'],hi[0]-lo[0]),('L',s['L'],hi[1]-lo[1]),
                                   ('H1',part.height+s['top_extra'],hi[2]-lo[2])]:
        rows.num(name,expected,actual,.005,source)
    holes = hole_cylinders(faces)
    shaft = [h for h in holes if abs(h['axis'][0])>.999]
    bore = shaft[0] if len(shaft)==1 else None
    rows.num('D',s['D'],2*bore['radius'] if bore else None,.005,source)
    rows.num('H',part.height,bore['origin'][2] if bore else None,.02,source)
    mounts = sorted([h for h in holes if abs(h['axis'][2])>.999],key=lambda h:h['origin'][1])
    rows.eq('mounting hole count',2,len(mounts),source)
    for i,h in enumerate(mounts):
        rows.num('mount d '+str(i),s['mount_d'],2*h['radius'],.005,source)
        rows.num('mount center '+str(i),(-1 if i==0 else 1)*s['L1']/2,h['origin'][1],.005,source)
    rows.num('L1', s['L1'],
             mounts[1]['origin'][1]-mounts[0]['origin'][1] if len(mounts) == 2 else None,
             .005, source)
    # These omissions are explicit GAP rows, never fabricated measurements.
    for key in ('E','screw_d','d2','d1','counter_depth'):
        rows.rows.append(('GAP',key,str(s[key]),'-','',source,
                          'DECLARED GAP: clamp screw and clamp hole geometry not modelled'))
    for key in ('S', 'W', 'slit'):
        if planar is None:
            rows.rows.append(('GAP', key, str(s[key]), '-', '', source,
                              'DECLARED GAP: planar probe results unavailable'))
        else:
            rows.num(key, s[key], planar.get(key), .005, source)
    if part.size in ('3','4'):
        rows.rows.append(('GAP','slit extension','4','-','',source,
                          'DECLARED GAP: additional slit below bore measurement not implemented'))
    return rows


def check(part, design, out):
    s = {key: float(part.spec[key]) for key in ('L', 'W', 'S', 'T', 'top_extra', 'slit', 'L1', 'mount_d')}
    # Probe flat interiors, away from mounting holes, bore and profile corners.
    x = s['T']/4
    pairs = [
        ([x, (s['W']+s['L1']-s['mount_d'])/4, 0],
         [x, (s['W']+s['L1']-s['mount_d'])/4, s['S']]),
        ([x, -s['W']/2, part.height+s['top_extra']/2],
         [x, s['W']/2, part.height+s['top_extra']/2]),
        ([x, -s['slit']/2, part.height+s['top_extra']/2],
         [x, s['slit']/2, part.height+s['top_extra']/2]),
    ]
    commands = [{'command':'inspect.measure','params':{}},
                {'command':'model.faces','params':{'body':part.code}}]
    for a, b in pairs:
        commands.append({'command': 'inspect.measure', 'params': {'items': [
            {'type': 'face', 'body': part.code, 'point': a},
            {'type': 'face', 'body': part.code, 'point': b}]}})
    result = run_measure(design, commands, out, 'shaft-support')
    faces = result[1]['faces'] if isinstance(result[1],dict) else result[1][0]['faces']
    planar = {key: result[i+2].get('distance_mm')
              for i, key in enumerate(('S', 'W', 'slit'))}
    return evaluate(part,result[0],faces,planar)
