"""Measure the catalog features themselves, from body bounds, planes and circular edges.

X runs from the left end/rear face; Z runs upward from the mounting plane.
The table is read by catalogue.py, independently of the SolidCraft design tables.
"""
import math
from runtime.check import GAP, Rows, run_measure, uniq
from .catalogue import SERIES, NOTE

EPS = 1e-5

def circular_edges(edges, axis=0, center=(0, 0, 0)):
    """Two opposite samples of closed circular edges; no inferred circle from a bore intersection."""
    radial = [i for i in range(3) if i != axis]
    result = []
    for edge in edges:
        pts = [edge.get(k) for k in ('start', 'mid', 'end')]
        if not all(isinstance(p, (tuple, list)) and len(p) == 3 for p in pts):
            continue
        if math.dist(pts[0], pts[2]) > EPS or math.dist(pts[0], pts[1]) < EPS:
            continue
        if max(p[axis] for p in pts) - min(p[axis] for p in pts) > EPS:
            continue
        # Closed drilled-bore intersection curves are not circular rims. Opposite samples
        # must have their midpoint on this feature's axis, inside its own radial region.
        if any(abs((pts[0][i] + pts[1][i])/2 - center[i]) > EPS for i in radial):
            continue
        r = math.sqrt(sum((pts[0][i]-center[i])**2 for i in radial))
        if r > EPS:
            result.append((pts[0][axis], r))
    return result

def ring(rows, edges, name, station, radius, src, axis=0, center=(0, 0, 0), tolerance=EPS):
    rims = circular_edges(edges, axis, center)
    # Filter to the region of this feature before comparing its own measured rim.
    candidates = [r for x, r in rims if abs(x-station) <= EPS]
    got = min(candidates, key=lambda r: abs(r-radius)) if candidates else None
    rows.num(name, 2*radius, None if got is None else 2*got, tolerance, src,
             f'circular rim at {"XYZ"[axis]}={station:g}; diameter')

def flat(rows, faces, name, axis, station, src, region=None):
    found = []
    for face in faces:
        if face.get('surface_type') != 'plane':
            continue
        normal, center = face.get('plane_normal'), face.get('centroid')
        if not normal or not center or abs(normal[axis]) < .999999:
            continue
        if region is not None and not region(center):
            continue
        found.append(center[axis])
    got = min(found, key=lambda v: abs(v-station)) if found else None
    rows.num(name, station, got, EPS, src, 'flat face in this feature region')

def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f'{part.source} 2019 US p.{part.page}'
    n = part.n
    bodies = measurement.get('bodies', [])
    rows.eq('one closed part', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    box = body.get('bbox', {})
    lo, hi = box.get('min'), box.get('max')
    if SERIES in ('fcl', 'rfc', 'rfs'):
        length = part.length
        diameter = n('D') if SERIES == 'fcl' else n('D') + (n('lower')+n('upper'))/2
        outside = n('H') if SERIES == 'rfs' else diameter
        shaft_tol = (n('upper')-n('lower'))/2 if SERIES!='fcl' else EPS
        bounds = ([0, -outside/2, -outside/2], [length, outside/2, outside/2])
        for name, x in [('left end',0),('right end',length)]:
            r = n('H')/2 if SERIES=='rfs' and x==0 else diameter/2
            ring(rows, edges, name+' D' if r==diameter/2 else name+' H', x, r, src, tolerance=shaft_tol if r==diameter/2 else EPS)
            flat(rows, faces, name+' plane',0,x,src)
        if SERIES=='rfs':
            ring(rows, edges, 'H flange at LEFT shoulder',n('T'),n('H')/2,src)
            ring(rows, edges, 'D shaft at LEFT shoulder',n('T'),diameter/2,src,tolerance=shaft_tol)
            flat(rows, faces, 'T left flange thickness',0,n('T'),src)
        if SERIES!='fcl':
            starts=[('right',length-n('M'))]
            if SERIES=='rfc':starts.insert(0,('left',n('M')-n('m')))
            for side,begin in starts:
                for label,x in [('inboard' if side=='right' else 'outboard',begin),
                                ('outboard' if side=='right' else 'inboard',begin+n('m'))]:
                    ring(rows,edges,side+' groove '+label+' d',x,n('d')/2,src)
                    ring(rows,edges,side+' groove '+label+' D',x,diameter/2,src,tolerance=shaft_tol)
                    flat(rows,faces,side+' groove '+label+' wall',0,x,src)
    elif SERIES=='edc':
        bounds=([0,-n('D1')/2,-n('D1')/2],[n('T'),n('D1')/2,n('D1')/2])
        # Each letter is read at the end belonging to it. The floor and mouth cannot be exchanged.
        for name,x,r in [('left d through hole',0,n('d')/2),
                         ('left outside chamfer rim',0,n('D1')/2-n('left_c')),
                         ('left outside chamfer wall',n('left_c'),n('D1')/2),
                         ('right outside chamfer wall',n('T')-n('right_c'),n('D1')/2),
                         ('right outside chamfer rim',n('T'),n('D1')/2-n('right_c')),
                         ('right recess mouth',n('T'),n('D')/2+n('right_c')),
                         ('right recess chamfer wall',n('T')-n('right_c'),n('D')/2),
                         ('right recess floor D',n('T')-n('F'),n('D')/2),
                         ('right recess floor d',n('T')-n('F'),n('d')/2)]:
            ring(rows,edges,name,x,r,src)
        for name,x in [('left end',0),('right end',n('T')),('F recess floor from RIGHT',n('T')-n('F'))]:
            flat(rows,faces,name,0,x,src)
    else:
        height=part.value+n('top')
        depth=n('W') if SERIES=='cmfl' else n('T')
        bounds=([0,-n('L')/2,0],[depth,n('L')/2,height])
        for x in (0,n('T')):
            ring(rows,edges,'d follower bore at '+('rear' if x==0 else 'front'),x,n('D')/2,src,0,(0,0,part.value))
        for side,y in [('left',-n('L1')/2),('right',n('L1')/2)]:
            x=n('W1') if SERIES=='cmfl' else n('T')/2
            center=(x,y,0)
            top=n('T') if SERIES=='cmfl' else height-n('t')
            for end,z in [('bottom',0),('upper small-bore end',top)]:
                ring(rows,edges,side+' mounting '+end,z,n('d1' if SERIES=='cmfl' else 'd2')/2,src,2,center)
            if SERIES=='cmf':
                for end,z in [('TOP mouth',height),('floor',height-n('t'))]:
                    ring(rows,edges,side+' d1 counterbore '+end,z,n('d1')/2,src,2,center)
                # The annular counterbore floor is a flat of its own, in this mounting feature only.
                region=lambda p: abs(p[0]-x)<EPS and abs(p[1]-y)<EPS
                flat(rows,faces,side+' t counterbore floor from TOP',2,height-n('t'),src,region)
        if SERIES=='cmfl':
            flat(rows,faces,'T foot TOP',2,n('T'),src,lambda p:p[0]>n('T'))
            flat(rows,faces,'T upright FRONT above foot',0,n('T'),src,lambda p:p[2]>n('T'))
    count={'fcl':2,'rfc':6,'rfs':5,'edc':3,'cmf':8,'cmfl':8}[SERIES]
    rows.eq('planar feature faces including floors',count,sum(f.get('surface_type')=='plane' for f in faces),src)
    for end,got,want in [('min',lo,bounds[0]),('max',hi,bounds[1])]:
        for i in range(3):
            tol=(part.n('upper')-part.n('lower'))/4 if SERIES=='rfc' and i>0 else EPS
            rows.num(end+' '+ 'XYZ'[i]+' location',want[i],got[i] if got else None,tol,src)
    if SERIES in ('rfc','rfs'):
        rows.rows.append((GAP,'shaft size selected within g6 limits','midpoint','-', '',src,'Chosen midpoint is never checked as an exact target; D rows check the printed interval.'))
    rows.rows.append((GAP,'omitted details and nongeometric catalog properties','declared','-', '',src,NOTE+' Never checked.'))
    return rows

def _reply(result, key):
    reply = result[0] if isinstance(result,list) else result
    return reply.get(key,[])

def check(part, design, out):
    result=run_measure(design,[{'command':'inspect.measure','params':{}},
                              {'command':'model.faces','params':{'body':part.code}},
                              {'command':'model.edges','params':{'body':part.code}}],out,SERIES)
    return evaluate(part,result[0],_reply(result[1],'faces'),_reply(result[2],'edges'))
