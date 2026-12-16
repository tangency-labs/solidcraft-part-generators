"""Printed end details measured from meridian edges and axial tangent circles."""
import math
from .end_measure import axial_circles
from .end_details import details


def meridians(edges):
    """Recover line segments and circular arcs in the axial/radial half-section."""
    lines, arcs = [], []
    for e in edges:
        if not all(e.get(k) is not None for k in ('start', 'mid', 'end')):
            continue
        a, b, c = [(e[k][0], math.hypot(*e[k][1:])) for k in ('start', 'mid', 'end')]
        if abs(a[0]-c[0]) < 1e-8:
            continue
        u,v=b[0]-a[0],b[1]-a[1]
        s,t=c[0]-a[0],c[1]-a[1]
        det=2*(u*t-v*s)
        # Straight when the midpoint lies on the chord (within 1e-6 mm).
        if abs(u*t-v*s) < 1e-6*math.hypot(s,t):
            lines.append((a,c))
        else:
            x=a[0]+((u*u+v*v)*t-(s*s+t*t)*v)/det
            r=a[1]+(u*(s*s+t*t)-s*(u*u+v*v))/det
            arcs.append((a,c,x,r,math.hypot(a[0]-x,a[1]-r)))
    return lines, arcs


def measure_ends(rows, spec, edges, bore, outer, length, thickness=None, flange=None):
    """Use measured edges only; absent features produce failed numeric rows."""
    lines, arcs=meridians(edges)
    circles=axial_circles(edges)
    kind=spec['type']
    if None in (bore,outer,length):
        lines,arcs,circles=[],[],[]
        bore=outer=length=0
    B,O=bore/2,outer/2
    def emit(label,actual,suffix=''):
        d=next(d for d in details(kind) if d['dimension']==label)
        lo,hi=float(d['lower']),float(d['upper'])
        rows.num(label+suffix,(lo+hi)/2,actual,max((hi-lo)/2, .005),
                 d['source']+' 2019 US p.'+d['page'],'Measured from exact model edges.')
    def radius(label,side,region):
        found=[q[4] for q in arcs if (max(q[0][0],q[1][0])<length/2 if side==0 else min(q[0][0],q[1][0])>length/2) and region(q)]
        emit(label,found[0] if len(found)==1 else None,' left' if side==0 else ' right')
    def slope(label,extent_label,side,region):
        found=[(a,c) for a,c in lines if region(a,c) and abs(a[1]-c[1])>1e-7]
        pair=found[0] if len(found)==1 else None
        emit(label,math.degrees(math.atan(abs((pair[1][1]-pair[0][1])/(pair[1][0]-pair[0][0])))) if pair else None)
        emit(extent_label,(max(p[0] for p in pair) if side==0 else length-min(p[0] for p in pair)) if pair else None)
    if kind=='MPBZU':
        for side in (0,1):
            radius('inner end radius (two places)',side,lambda q:min(q[0][1],q[1][1])<B+.005)
            radius('outer end radius (two places)',side,lambda q:min(q[0][1],q[1][1])>B+.3)
        return
    copper=kind in ('MPGZ','MPKZ')
    shoulder=kind in ('SHFZ','MPGZ','MPKZ')
    if kind=='MPBZ' or copper:
        for side in ((0,) if copper else (0,1)):
            radius('detail A radius' if copper else 'end radius R',side,lambda q:min(q[0][1],q[1][1])<B+1)
            slope('detail A angle' if copper else 'end angle','detail A extent' if copper else 'end axial extent',side,
                  lambda a,c: min(a[1],c[1])<B+.005 and (max(a[0],c[0])<length/2 if side==0 else min(a[0],c[0])>length/2))
    if shoulder:
        for side in ((1,) if copper else (0,1)):
            radius('bore outlet radius' if copper else 'bore end rounds (2)',side,lambda q:min(q[0][1],q[1][1])<B+.005)
        found=[q[4] for q in arcs if thickness is not None and abs(min(q[0][0],q[1][0])-thickness)<.005 and min(q[0][1],q[1][1])>=O-.005]
        emit('shoulder root radius' if copper else 'shoulder root round',found[0] if len(found)==1 else None)
        if copper:
            radius('flange rim radius',0,lambda q:flange is not None and max(q[0][1],q[1][1])>flange/2-.005)
        else:
            for side in (0,1):
                found=[abs(a[0]-c[0]) for a,c in lines if flange is not None and max(a[1],c[1])>flange/2-.005 and abs(a[1]-c[1])>.001 and (min(a[0],c[0])<.005 if side==0 else max(a[0],c[0])>thickness-.005)]
                emit('flange outer chamfers (2)',found[0] if len(found)==1 else None,str(side))
    else:
        found=[abs(a[0]-c[0]) for a,c in lines if min(a[0],c[0])<.005 and max(a[1],c[1])>O-.005]
        emit('outer edge chamfer C',found[0] if len(found)==1 else None)
    slope('inlet angle' if kind=='MPBZ' else 'inlet guide angle', 'inlet axial extent' if kind=='MPBZ' else 'inlet guide axial length',1,
          lambda a,c:min(a[0],c[0])>length/2 and max(a[1],c[1])>O-.005)
