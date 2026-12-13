"""Independent checks for the US p.308 standard side-slit support."""
from runtime.check import Rows, hole_cylinders, run_measure

SOURCE = 'S308_SIDE 2019 US p.308 standard side slit table'


def evaluate(part, measurement, faces, planar=None):
    SOURCE = part.spec["source"] + " 2019 US p.308 side slit table"
    rows = Rows()
    s = part.spec
    def num(key):
        return float(s[key])
    bodies = measurement.get('bodies', [])
    rows.eq('one closed support', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, SOURCE)
    if not bodies:
        return rows
    lo, hi = (bodies[0]['bbox'][key] for key in ('min', 'max'))
    for label, expected, actual in (
        ('T', num('T'), hi[0]-lo[0]), ('L', num('L'), hi[1]-lo[1]),
        ('H1', part.height+num('top_extra'), hi[2]-lo[2]),
        ('datum A', 0, lo[2]), ('extrusion start', 0, lo[0])):
        rows.num(label, expected, actual, .005, SOURCE)
    holes = hole_cylinders(faces)
    shafts = [h for h in holes if abs(h['axis'][0]) > .999]
    bore = shafts[0] if len(shafts) == 1 else None
    for label, expected, actual in (
        ('D', num('D'), 2*bore['radius'] if bore else None),
        ('H', part.height, bore['origin'][2] if bore else None),
        ('shaft center L/2', 0, bore['origin'][1] if bore else None),
        ('H1-H', num('top_extra'), hi[2]-bore['origin'][2] if bore else None)):
        rows.num(label, expected, actual, .005, SOURCE)
    vertical = [h for h in holes if abs(h['axis'][2]) > .999]
    mounts = sorted([h for h in vertical if abs(abs(h['origin'][1])-num('L1')/2)<.005], key=lambda h:h['origin'][1])
    rows.eq('mounting holes', 2, len(mounts), SOURCE)
    for i in range(2):
        h = mounts[i] if len(mounts) == 2 else None
        for label, expected, actual in (
            ('mount d', num('mount_d'), 2*h['radius'] if h else None),
            ('mount center T/2', num('T')/2, h['origin'][0] if h else None),
            ('mount center L1/2', (-1 if i==0 else 1)*num('L1')/2, h['origin'][1] if h else None)):
            rows.num(label+' '+str(i), expected, actual, .005, SOURCE)
    rows.num('L1', num('L1'), mounts[1]['origin'][1]-mounts[0]['origin'][1] if len(mounts)==2 else None, .005, SOURCE)
    clamps = [h for h in vertical if abs(h['origin'][1]-num('E'))<.005]
    rows.eq('clamp cylindrical surfaces', 3, len(clamps), SOURCE)
    for key in ('d1', 'd2', 'screw_d'):
        candidates = [h for h in clamps if abs(2*h['radius']-num(key))<.005]
        h = candidates[0] if len(candidates)==1 else None
        rows.num(key, num(key), 2*h['radius'] if h else None, .005, SOURCE)
        rows.num(key+' E', num('E'), h['origin'][1] if h else None, .005, SOURCE)
        rows.num(key+' center T/2', num('T')/2, h['origin'][0] if h else None, .005, SOURCE)
    for key in ('S', 'W', 'slit', 'counter_depth', 'tap_depth'):
        expected = num(key)
        if planar is None:
            rows.rows.append(('GAP', key, str(expected), '-', '', SOURCE, 'DECLARED GAP: planar probe unavailable'))
        else:
            rows.num(key, expected, planar.get(key), .005, SOURCE)
    for label, value in [('shaft fit','H7; may become H8 after slit machining'), ('height tolerance','+/-0.02 mm'), ('parallelism','0.02 mm'), ('perpendicularity','0.05/100 mm'), ('roughness','1.6 / 6.3 / 25'), ('thread helix','nominal major diameter only')]:
        rows.rows.append(('GAP', label, value, '-', '', SOURCE, 'DECLARED GAP: manufacturing callout not modeled'))
    return rows


def check(part, design, out):
    s = {k: float(v) for k,v in part.spec.items() if k in ('T','L1','mount_d','W','S','E','D','slit','top_extra','counter_depth','tap_depth','d1','d2')}
    x=s['T']/4
    pairs=[
        ([x,(s['W']+s['L1']-s['mount_d'])/4,0], [x,(s['W']+s['L1']-s['mount_d'])/4,s['S']]),
        ([x,-s['W']/2,part.height-s['D']/2], [x,s['W']/2,part.height-s['D']/2]),
        ([x,(s['D']/2+s['W']/2)/2,part.height-s['slit']/2], [x,(s['D']/2+s['W']/2)/2,part.height+s['slit']/2]),
        ([s['T']/2,s['E']+(s['d1']/2+s['W']/2-s['E'])/2,part.height+s['top_extra']], [s['T']/2,s['E']+(s['d1']+s['d2'])/4,part.height+s['top_extra']-s['counter_depth']]),
        ([s['T']/2,s['E'],part.height-s['slit']/2-s['tap_depth']], [x,s['E'],part.height-s['slit']/2]),
    ]
    commands=[{'command':'inspect.measure','params':{}}, {'command':'model.faces','params':{'body':part.code}}]
    for a,b in pairs:
        commands.append({'command':'inspect.measure','params':{'items':[{'type':'face','body':part.code,'point':p} for p in (a,b)]}})
    result=run_measure(design,commands,out,'side-slit-support')
    faces=result[1]['faces'] if isinstance(result[1],dict) else result[1][0]['faces']
    planar={k:result[i+2].get('distance_mm') for i,k in enumerate(('S','W','slit','counter_depth','tap_depth'))}
    return evaluate(part,result[0],faces,planar)
