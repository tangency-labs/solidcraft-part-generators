"""Check measured geometry against data/, independently of design tables."""
from runtime.check import Rows, run_measure, hole_cylinders


def evaluate(part, measurement, faces):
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
        rows.num('mount centre '+str(i),(-1 if i==0 else 1)*s['L1']/2,h['origin'][1],.005,source)
    # These omissions are explicit GAP rows, never fabricated measurements.
    for key in ('E','screw_d','d2','d1','counter_depth'):
        rows.rows.append(('GAP',key,str(s[key]),'-','',source,
                          'DECLARED GAP: clamp screw and clamp hole geometry not modelled'))
    for key in ('S','W','slit'):
        rows.rows.append(('GAP',key,str(s[key]),'-','',source,
                          'DECLARED GAP: local planar measurement hook outstanding'))
    if part.size in ('3','4'):
        rows.rows.append(('GAP','slit extension','4','-','',source,
                          'DECLARED GAP: additional slit below bore not modelled'))
    return rows


def check(part, design, out):
    result = run_measure(design,[{'command':'inspect.measure','params':{}},
        {'command':'model.faces','params':{'body':part.code}}],out,'shaft-support')
    faces = result[1]['faces'] if isinstance(result[1],dict) else result[1][0]['faces']
    return evaluate(part,result[0],faces)
