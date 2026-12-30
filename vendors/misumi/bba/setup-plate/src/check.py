"""Measure each feature on its own axis and named side, against catalog data."""
import math
from runtime.check import Rows, GAP, hole_cylinders, run_measure
from .catalogue import TAPS, EDGES, CONFLICTS
TOL = .005


def rings(edges, x, y):
    """Circular edges on this feature only; a closed edge may supply only two distinct opposite points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ('start','mid','end')]
        if not all(isinstance(p,(list,tuple)) and len(p)==3 for p in points): continue
        if math.dist(points[0],points[1]) < 1e-6: continue
        # Closed circles supply the start and its opposite midpoint. This also
        # excludes another bore's two points equidistant from this feature.
        if abs((points[0][0]+points[1][0])/2-x)>1e-6 or abs((points[0][1]+points[1][1])/2-y)>1e-6: continue
        radii = [math.hypot(p[0]-x,p[1]-y) for p in points]
        stations = [p[2] for p in points]
        if max(radii)-min(radii) < 1e-6 and max(stations)-min(stations) < 1e-6:
            out.append((radii[0],stations[0]))
    return out


def text_positions(values):
    return '|'.join(f'{v:g}' for v in sorted({round(v,5)+0.0 for v in values}))


def thread_spans(threads,x,y):
    out=[]
    for t in threads:
        axis,point=t.get('axis',[0,0,0]),t.get('axis_point',[1e9]*3)
        if abs(axis[2]) < .999999 or math.hypot(point[0]-x,point[1]-y) > TOL: continue
        low,high=sorted(point[2]+axis[2]*t[e] for e in ('start','end'))
        out.append((t.get('designation'),low,high))
    return out


def evaluate(part, measurement, faces, edges, threads):
    rows=Rows(); r=part.row; src=f"S1 2019 US p.{r['page']}"
    width,height,thick=r['width'],r['height'],r['thick']
    bodies=measurement.get('bodies',[])
    rows.eq('one closed plate body',1,len(bodies) if all(b.get('closed') for b in bodies) else 0,src)
    body=bodies[0] if len(bodies)==1 else {}
    box=body.get('bbox',{})
    for i,(name,low,high) in enumerate((('B / width',-width/2,width/2),('A / height',-height/2,height/2),('T / thickness',0,thick))):
        rows.num(name+' low',low,box.get('min',[None]*3)[i],TOL,src)
        rows.num(name+' high',high,box.get('max',[None]*3)[i],TOL,src)
    planes=[f for f in faces if f.get('surface_type')=='plane' and f.get('plane_normal') and f.get('centroid')]
    floors=sum(bool(h['cb_d']) or bool(h['blind']) for h in part.holes)
    rows.eq('flat faces, including each counterbore and blind floor',6+4*bool(r['chamfer'])+floors,len(planes),src)
    if r['chamfer']:
        for sx,sy in ((-1,-1),(-1,1),(1,-1),(1,1)):
            mine=[f for f in planes if abs(f['plane_normal'][0]-sx/math.sqrt(2))<1e-6 and abs(f['plane_normal'][1]-sy/math.sqrt(2))<1e-6]
            got=mine[0] if len(mine)==1 else None
            c=got['centroid'] if got else None
            leg=(width+height)/2-sx*c[0]-sy*c[1] if c else None
            rows.num(f'C corner {sx:+},{sy:+}',r['chamfer'],leg,TOL,src)
    cylinders=hole_cylinders(faces)
    rows.eq('all bore and counterbore cylinders',sum(1+bool(h['cb_d']) for h in part.holes),len(cylinders),src)
    expected_volume=(width*height-2*r['chamfer']**2)*thick
    nthreads=0
    for h in part.holes:
        label=h['key']; x,y=h['x'],h['y']
        depth=h['blind'] or thick
        low,high=(thick-depth,thick) if h['blind'] else (0,thick)
        mine=[c for c in cylinders if abs(c['axis'][2])>.999999 and math.hypot(c['origin'][0]-x,c['origin'][1]-y)<TOL]
        rows.eq(label+': coaxial walls',1+bool(h['cb_d']),len(mine),src)
        circles=rings(edges,x,y)
        # Classify by the end belonging to the bore, rather than sorting swapped diameters.
        bore_end=0 if not h['cb_d'] or h['cb_side']=='top' else thick
        if h['blind']: bore_end=thick
        at_end=[rad for rad,z in circles if abs(z-bore_end)<TOL]
        bore_r=at_end[0] if len(at_end)==1 else None
        bore_d=2*bore_r if bore_r is not None else None
        if h['thread']:
            nthreads+=1
            ts=thread_spans(threads,x,y); one=ts[0] if len(ts)==1 else None
            rows.eq(label+': thread',h['thread'],one[0] if one else None,src)
            rows.num(label+': thread bottom',low,one[1] if one else None,TOL,src)
            rows.num(label+': thread top',high,one[2] if one else None,TOL,src)
            rows.true(label+': bore exists',bore_d is not None and bore_d>0,src)
            rows.rows.append((GAP,label+': tap drill diameter','chosen','-' if bore_d is None else str(bore_d),'',src,'appearance, approximate; never checked'))
        else:
            rows.num(label+': through diameter',h['diameter'],bore_d,TOL,src)
        bore_positions=[z for rad,z in circles if bore_r is not None and abs(rad-bore_r)<TOL]
        bore_limit=thick-h['cb_depth'] if h['cb_side']=='top' else h['cb_depth']
        expected=[low,high] if not h['cb_d'] else [0,bore_limit] if h['cb_side']=='top' else [bore_limit,thick]
        rows.eq(label+': bore ends Z',text_positions(expected),text_positions(bore_positions),src)
        if h['cb_d']:
            mouth=thick if h['cb_side']=='top' else 0
            rim=[rad for rad,z in circles if abs(z-mouth)<TOL]
            cb_r=rim[0] if len(rim)==1 else None
            rows.num(label+': '+h['cb_side']+' counterbore diameter',h['cb_d'],2*cb_r if cb_r is not None else None,TOL,src)
            stations=[z for rad,z in circles if cb_r is not None and abs(rad-cb_r)<TOL]
            rows.eq(label+': '+h['cb_side']+' counterbore ends Z',text_positions([mouth,bore_limit]),text_positions(stations),src)
        if h['cb_d'] or h['blind']:
            sign=1 if h['blind'] or h['cb_side']=='top' else -1
            limit=low if h['blind'] else bore_limit
            radius=(h['cb_d']/2 if h['cb_d'] else (bore_r or 0))
            # A whole broad face can have the same centroid as a central blind floor.
            # Restrict the search to a face whose area fits inside this feature.
            own=[f for f in planes if f['plane_normal'][2]*sign>.999999 and math.hypot(f['centroid'][0]-x,f['centroid'][1]-y)<TOL and 0<f.get('area',0)<=math.pi*radius**2+TOL]
            rows.num(label+': '+('top blind' if h['blind'] else h['cb_side']+' counterbore')+' floor Z',limit,own[0]['centroid'][2] if len(own)==1 else None,TOL,src)
        if bore_d is not None:
            expected_volume-=math.pi*bore_d**2/4*depth
            expected_volume-=math.pi*(h['cb_d']**2-bore_d**2)/4*h['cb_depth'] if h['cb_d'] else 0
    # E and F run from the plate's edge to the axis of the outer mounting holes, taken from the built walls and the built box.
    mounts=[c['origin'] for c in cylinders if any(h['cb_d'] and math.hypot(c['origin'][0]-h['x'],c['origin'][1]-h['y'])<TOL for h in part.holes)]
    edge=EDGES[part.key]
    for letter,axis,printed in (('F',0,edge['edge_f']),('E',1,edge['edge_e'])):
        low,high=box.get('min',[None]*3)[axis],box.get('max',[None]*3)[axis]
        known=mounts and low is not None and high is not None
        ends=(('low side',min(m[axis] for m in mounts)-low if known else None),('high side',high-max(m[axis] for m in mounts) if known else None))
        for side,got in ends:
            name=f'{letter}: edge to mounting holes, {side}'
            why=CONFLICTS.get((part.key,letter))
            if why: rows.conflict(name,printed,got,TOL,src,why+' (data/conflicts.csv)')
            else: rows.num(name,printed,got,TOL,src)
    rows.eq('thread annotations in all',nthreads,len(threads),src)
    rows.num('volume from printed outline and measured tap bores',expected_volume,body.get('volume_mm3'),max(.002,expected_volume*1e-6),src,'tap diameters as measured; never a catalog tap-diameter claim')
    rows.rows.append((GAP,'material, surface treatment and roughness','catalog description','-','',src,'not geometry; never checked'))
    return rows


def _reply(result,key):
    return (result[0] if isinstance(result,list) else result).get(key,[])


def check(part, design, out):
    result=run_measure(design,[{'command':'inspect.measure','params':{}},{'command':'model.faces','params':{'body':part.code}},{'command':'model.edges','params':{'body':part.code}},{'command':'model.threads','params':{}}],out,'catalog-plate')
    return evaluate(part,result[0],_reply(result[1],'faces'),_reply(result[2],'edges'),_reply(result[3],'threads'))
