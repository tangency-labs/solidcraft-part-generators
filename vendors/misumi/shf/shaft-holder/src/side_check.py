"""Independent checks for the US p.308 standard side-slit support."""
from runtime.check import Rows, hole_cylinders, run_measure
from .check import farthest

def evaluate(part, measurement, faces, planar=None):
    source = part.spec["source"] + " 2019 US p.308 side slit table"
    rows = Rows()
    s = part.spec
    def num(key):
        return float(s[key])
    bodies = measurement.get('bodies', [])
    rows.eq('one closed support', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, source)
    part.selection_rows(rows)
    for label, value in [('shaft fit','H7; may become H8 after slit machining'), ('height tolerance','+/-0.02 mm'), ('parallelism','0.02 mm'), ('perpendicularity','0.05/100 mm'), ('roughness','1.6 / 6.3 / 25'), ('thread helix','nominal major diameter only')]:
        rows.rows.append(('GAP', label, value, '-', '', source, 'DECLARED GAP: manufacturing callout not modeled'))
    if not bodies:
        return rows
    lo, hi = (bodies[0]['bbox'][key] for key in ('min', 'max'))
    for label, expected, actual in (
        ('T', num('T'), hi[0]-lo[0]), ('L', num('L'), hi[1]-lo[1]),
        ('H1', part.height+num('top_extra'), hi[2]-lo[2]),
        ('datum A', 0, lo[2]), ('extrusion start', 0, lo[0])):
        rows.num(label, expected, actual, .005, source)
    holes = hole_cylinders(faces)
    shafts = [h for h in holes if abs(h['axis'][0]) > .999]
    bore = shafts[0] if len(shafts) == 1 else None
    for label, expected, actual in (
        ('D', num('D'), 2*bore['radius'] if bore else None),
        ('H', part.height, bore['origin'][2] if bore else None),
        ('shaft center L/2', 0, bore['origin'][1] if bore else None),
        ('H1-H', num('top_extra'), hi[2]-bore['origin'][2] if bore else None)):
        rows.num(label, expected, actual, .005, source)
    vertical = [h for h in holes if abs(h['axis'][2]) > .999]
    stations = [num('T')/4, 3*num('T')/4] if part.part_type.endswith('N') and int(part.size) >= 30 else [num('T')/2]
    mounts = [h for h in vertical if abs(abs(h['origin'][1])-num('L1')/2)<.005]
    rows.eq('mounting holes', 2*len(stations), len(mounts), source)
    for station, x in enumerate(stations):
        selected = sorted([h for h in mounts if abs(h['origin'][0]-x)<.005], key=lambda h:h['origin'][1])
        for i in range(2):
            h = selected[i] if len(selected) == 2 else None
            for label, expected, actual in (
                ('mount d', num('mount_d'), 2*h['radius'] if h else None),
                ('mount depth station', x, h['origin'][0] if h else None),
                ('mount center L1/2', (-1 if i==0 else 1)*num('L1')/2, h['origin'][1] if h else None)):
                rows.num(label+' '+str(station)+'/'+str(i), expected, actual, .005, source)
        rows.num('L1 '+str(station), num('L1'), selected[1]['origin'][1]-selected[0]['origin'][1] if len(selected)==2 else None, .005, source)
        clamps = [h for h in vertical if abs(h['origin'][1]-num('E'))<.005 and abs(h['origin'][0]-x)<.005]
        rows.eq('clamp cylindrical surfaces '+str(station), 3, len(clamps), source)
        for key in ('d1', 'd2', 'screw_d'):
            candidates = [h for h in clamps if abs(2*h['radius']-num(key))<.005]
            h = candidates[0] if len(candidates)==1 else None
            rows.num(key+' '+str(station), num(key), 2*h['radius'] if h else None, .005, source)
            rows.num(key+' E '+str(station), num('E'), h['origin'][1] if h else None, .005, source)
            rows.num(key+' depth station '+str(station), x, h['origin'][0] if h else None, .005, source)
        middle = part.height+num('top_extra')-num('counter_depth')/2
        rows.num('d1 counterbore opens at the top, height of its middle '+str(station), middle,
                 farthest(faces, num('d1')/2, x, 2, middle), .05, source, 'too low: the counterbore is in the lower jaw')
    if len(stations) == 2:
        rows.num('T/2 station pitch', num('T')/2, max(h['origin'][0] for h in mounts)-min(h['origin'][0] for h in mounts) if len(mounts)==4 else None, .005, source)
    for key in ('S', 'W', 'slit', 'counter_depth', 'tap_depth'):
        expected = num(key)
        probes = [(key, key)]
        if len(stations) == 2 and key in ('counter_depth', 'tap_depth'):
            probes.append((key+' second station', key+' second'))
        for label, probe in probes:
            if key == 'tap_depth' and part.height-num('slit')/2-expected <= 0:
                rows.rows.append(('GAP', label, str(expected), '-', '', source,
                                  'DECLARED GAP: nominal tap depth reaches below stock; no blind floor exists'))
            elif planar is None:
                rows.rows.append(('GAP', label, str(expected), '-', '', source,
                                  'DECLARED GAP: planar probe unavailable'))
            else:
                rows.num(label, expected, planar.get(probe), .005, source)
    return rows


def check(part, design, out, *, measure=run_measure):
    s = {k: float(v) for k,v in part.spec.items() if k in ('T','L1','mount_d','W','S','E','D','slit','top_extra','counter_depth','tap_depth','d1','d2','screw_d')}
    double = part.part_type.endswith('N') and int(part.size) >= 30
    clamp_x = s['T']/4 if double else s['T']/2
    x=s['T']/8 if double else s['T']/4
    pairs=[
        ([x,(s['W']+s['L1']-s['mount_d'])/4,0], [x,(s['W']+s['L1']-s['mount_d'])/4,s['S']]),
        ([x,-s['W']/2,part.height-s['D']/2], [x,s['W']/2,part.height-s['D']/2]),
        ([x,(s['D']/2+s['W']/2)/2,part.height-s['slit']/2], [x,(s['D']/2+s['W']/2)/2,part.height+s['slit']/2]),
        ([clamp_x,s['E']+(s['d1']/2+s['W']/2-s['E'])/2,part.height+s['top_extra']], [clamp_x,s['E']+(s['d1']+s['d2'])/4,part.height+s['top_extra']-s['counter_depth']]),
        ([clamp_x,s['E'],part.height-s['slit']/2-s['tap_depth']], [clamp_x,(s['E']+s['screw_d']/2+s['W']/2)/2,part.height-s['slit']/2]),
    ]
    keys = ['S','W','slit','counter_depth','tap_depth']
    if part.height-s['slit']/2-s['tap_depth'] <= 0:
        # The cutter exits the stock: there is no blind floor to select.
        pairs.pop()
        keys.pop()
    if double:
        # Probe the second station independently; the first cannot prove its depth.
        for i, key in ((3, 'counter_depth'), (4, 'tap_depth')):
            pairs.append([[p[0]+s['T']/2, p[1], p[2]] for p in pairs[i]])
            keys.append(key+' second')
    commands=[{'command':'inspect.measure','params':{}}, {'command':'model.faces','params':{'body':part.code}}]
    for a,b in pairs:
        commands.append({'command':'inspect.measure','params':{'items':[{'type':'face','body':part.code,'point':p} for p in (a,b)]}})
    # Use the entry module's adapter: inserted bodies retain the recipe name.
    result=measure(design,commands,out,'side-slit-support')
    faces=result[1]['faces'] if isinstance(result[1],dict) else result[1][0]['faces']
    planar={k:result[i+2].get('distance_mm') for i,k in enumerate(keys)}
    return evaluate(part,result[0],faces,planar)
