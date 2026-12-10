"""EFS6 sections from named tangent features and shared HFS6 outlines.

Named wall distances and radii are cited in series-common.csv. Repeated chambers and corner
pockets are transformed copies, never separate traces. The interface slot uses
exactly the same printed dimensions as HFS6. No value is back-solved.
"""
import math
from runtime.table import read_csv
from . import free


def component(data, name, slot, overrides=None):
    """Intersect named walls and circles, then add shared tangent rounds."""
    values = {r['name']: float(r['value']) for r in read_csv(data / 'series-common.csv') if not r['fills']}
    values.update(overrides or {})
    def value(text):
        return (-1 if text.startswith('-') else 1) * values[text.lstrip('-')]
    if name=='bore90':
        return relieved_bore(values)
    if name in ('corner30','cornerL'):
        circles = []
        for row in read_csv(data / 'chamber-design6efs.csv'):
            if row['component']==name and row['kind']=='C':
                c=(value(row['a']),value(row['b']))
                if not any(math.dist(c,old[0])<.1 for old in circles):
                    circles.append((c,value(row['c'])))
        return pocket_hull(circles)
    elements = []
    for r in read_csv(data / 'chamber-design6efs.csv'):
        if r['component'] != name:
            continue
        elements.append(free.Elem(r['kind'], float(r['a']) if r['kind']=='L' else value(r['a']),
                                 value(r['b']), value(r['c']) if r['c'] else 0,
                                 int(r['sgn']), value(r['r']) if r['r'] else 0, (),
                                 tuple(map(float,r['hint'].split(':'))), ''))
    return tangent_loop(elements, slot)


def section(p, data, overrides=None):
    from . import profiles as pr
    size = p.key[1:]
    if size != '30300':
        base = pr.free_of(pr.P[size])
        loops = dict(base.loops)
        loops = {k:v for k,v in loops.items() if k == 'outer' or k.startswith('c')}
        frames, bbox = base.frames, base.bbox
    else:
        # The printed 300 envelope and ten positions on the printed 30 pitch.
        elements = [free.Elem('L',a,d,0,0,p.corner_r,slots,None,'') for a,d,slots in
                    [(270,p.h/2,(('s0',0),)),(0,p.w/2,tuple((f'r{i}',-135+30*i) for i in range(10))),
                     (90,p.h/2,(('s1',0),)),(180,p.w/2,tuple((f'l{i}',-135+30*i) for i in range(10)))]]
        frames = free.slot_frames(elements,p.slot)
        outer = free.build_loop(elements,p.slot,frames)
        loops, bbox = {'outer':outer}, free.bbox_of(outer)
    shift = lambda lp,x,y: [pr._shift_seg(s,x,y) for s in lp]
    rotate = lambda lp,n: [pr._rot_seg(s,n) for s in lp]
    if size in ('3030','3060','3090','30120','30300'):
        loops = {'outer':loops['outer']}
        if size == '3060':
            loops['c0'] = component(data,'chamber60',p.slot,overrides)
        elif size != '3030':
            name = {'3090':'chamber90','30120':'chamber120','30300':'chamber300'}[size]
            template = component(data,name,p.slot,overrides)
            centre = 0
            for i in range(int(p.h/30)-1):
                loops[f'c{i}'] = shift(template,0,p.h/2-30-30*i-centre)
        pocket = component(data,'corner60' if size=='3060' else 'corner30',p.slot,overrides)
        top = 30 if size=='3060' else 15
        pocket = shift(pocket,0,p.h/2-top)
        if size in ('3030','3060'):
            loops['corner0'] = pocket
        # Reflect a component without changing its region orientation.
        def reflect(lp,sx,sy):
            out=[]
            for seg in lp:
                if seg[0]=='L':
                    a,b=seg[1:];out.append(('L',(sx*a[0],sy*a[1]),(sx*b[0],sy*b[1])))
                else:
                    _,c,r,a,sw=seg
                    out.append(('A',(sx*c[0],sy*c[1]),r,math.atan2(sy*math.sin(a),sx*math.cos(a)),sx*sy*sw))
            if sx*sy<0:
                out=[('L',s[2],s[1]) if s[0]=='L' else ('A',s[1],s[2],s[3]+s[4],-s[4]) for s in out[::-1]]
            return out
        for i,(sx,sy) in enumerate(((-1,1),(-1,-1),(1,-1)),1):
            if size in ('3030','3060'): loops[f'corner{i}']=reflect(pocket,sx,sy)
    else:
        # HFS6 and EFS6 share the two L-section chambers; only pockets and bores differ.
        template = shift(component(data,'cornerL',p.slot,overrides),30,0)
        for i,(x,y,n) in enumerate(((-30,0,0),(-30,-30,1),(30,-30,2),(30,30,3),(0,30,0))):
            loops[f'corner{i}']=shift(rotate(template,n),x,y)
    if size == '606030':
        loops['c1'] = shift(component(data,'chamberL',p.slot,overrides),0,-15)
        # Reflection across y=-x maps the two L-section chambers.
        def swap(seg):
            pt=lambda q:(-q[1],-q[0])
            if seg[0]=='L': return ('L',pt(seg[2]),pt(seg[1]))
            _,c,r,a,sw=seg
            return ('A',pt(c),r,-math.pi/2-a-sw,sw)
        loops['c2']=[swap(seg) for seg in loops['c1'][::-1]]
    if size in ('3030','3060'):
        floor = floor_detail(data, p.slot, overrides)
        outer=[]
        for seg in loops['outer']:
            replaced=False
            if seg[0]=='L':
                for centre,n,t,_ in frames.values():
                    a,b=seg[1:]; da=sum((a[i]-centre[i])*n[i] for i in (0,1));db=sum((b[i]-centre[i])*n[i] for i in (0,1))
                    if abs(da+p.slot.depth)<1e-7 and abs(db+p.slot.depth)<1e-7 and math.dist(a,b)>8 and abs(sum(((a[i]+b[i])/2-centre[i])*t[i] for i in (0,1)))<.1:
                        # Local floor travels from positive x to negative x.
                        def point(q):return (centre[0]-p.slot.depth*n[0]+q[0]*t[0]+q[1]*n[0],centre[1]-p.slot.depth*n[1]+q[0]*t[1]+q[1]*n[1])
                        fs=[]
                        for z in floor:
                            if z[0]=='L':fs.append(('L',point(z[1]),point(z[2])))
                            else:
                                _,c,r,ang,sw=z;ax=point((math.cos(ang),math.sin(ang)));o=point((0,0));fs.append(('A',point(c),r,math.atan2(ax[1]-o[1],ax[0]-o[0]),-sw))
                        # Match the printed flank endpoints explicitly.
                        if math.dist(fs[0][1],a)>1:
                            fs=[('L',z[2],z[1]) if z[0]=='L' else ('A',z[1],z[2],z[3]+z[4],-z[4]) for z in fs[::-1]]
                        fs[0]=('L',a,fs[0][2]);fs[-1]=('L',fs[-1][1],b)
                        outer.extend(fs);replaced=True;break
            if not replaced:outer.append(seg)
        loops['outer']=outer
    bore = component(data,'bore30' if size in ('3030','3060') else 'bore300' if size=='30300' else 'boreL' if size=='606030' else 'bore90',p.slot,overrides)
    for i,(x,y,d) in enumerate(p.loop_bores):loops[f'bore{i}']=shift(bore,x,y)
    return free.Free(loops,frames,bbox)


def floor_detail(data, slot, overrides=None):
    """Open slot-floor chain: shared relief depth and symmetric 60 degree notch."""
    v = {r['name']: float(r['value']) for r in read_csv(data / 'series-common.csv') if not r['fills']}
    v.update(overrides or {})
    width, depth, notch = v['floor_relief_width6'], v['floor_relief_depth6'], v['floor_notch6']
    neck, tip = v['floor_neck6'], v['floor_tip6']
    pts = [(slot.floor_half,0),(width,0),(neck,-depth),(tip,v['floor_crest6']),(0,-notch),(-tip,v['floor_crest6']),(-neck,-depth),(-width,0),(-slot.floor_half,0)]
    from .profiles import _fillet_chain
    return _fillet_chain(pts,[0,0,0,v['shoulder_round6efs'],0,v['shoulder_round6efs'],0,0,0])


def tangent_loop(elements, slot):
    """Join supporting curves through their named rounds, including separated supports."""
    junctions = []
    for i,e in enumerate(elements):
        other = elements[(i+1)%len(elements)]
        if e.r:
            c,a,b,left = free._round(e,other,e.hint,e.r,slot,{})
            junctions.append((a,b,free._arc_seg(c,e.r,a,b,left)))
        else:
            q = free._inter(e,other,e.hint,slot,{})
            junctions.append((q,q,None))
    out = []
    for i,e in enumerate(elements):
        a,b = junctions[i-1][1],junctions[i][0]
        if math.dist(a,b)>1e-9:
            out.append(('L',a,b) if e.kind=='L' else free._arc_seg((e.a,e.b),e.c,a,b,e.sgn>0))
        if junctions[i][2]:out.append(junctions[i][2])
    return out


def pocket_hull(circles):
    """Convex pocket bounded by circular lobes and their common external tangents."""
    cx=sum(c[0][0] for c in circles)/len(circles)
    cy=sum(c[0][1] for c in circles)/len(circles)
    circles=sorted(circles,key=lambda c:math.atan2(c[0][1]-cy,c[0][0]-cx))
    feet=[]
    for i,(a,ra) in enumerate(circles):
        b,rb=circles[(i+1)%len(circles)]
        angle=math.atan2(b[1]-a[1],b[0]-a[0])-math.acos((ra-rb)/math.dist(a,b))
        n=(math.cos(angle),math.sin(angle))
        feet.append(((a[0]+ra*n[0],a[1]+ra*n[1]),(b[0]+rb*n[0],b[1]+rb*n[1])))
    out=[]
    for i,(c,r) in enumerate(circles):
        out.append(free._arc_seg(c,r,feet[i-1][1],feet[i][0],True))
        out.append(('L',*feet[i]))
    return out


def relieved_bore(v):
    """Four symmetric bore sectors with tangent core, relief and neck circles."""
    radius=v['tapped_core_radius6efs']; relief=v['bore_relief_radius6']; neck=v['bore_neck_radius6']
    x=v['bore_relief_offset6']; high=math.sqrt((radius+relief)**2-x*x)
    outer=(x,high)
    shoulder=(v['bore_shoulder_side6'],v['bore_shoulder_roof6'])
    small=min(free._circ_circ(outer,relief-neck,shoulder,neck+v['shoulder_round6efs']),key=lambda p:abs(p[0]-v['bore_neck_side6']))
    core=(radius*x/(radius+relief),radius*high/(radius+relief))
    foot=lambda c,r,d,R:(c[0]+r*(d[0]-c[0])/R,c[1]+r*(d[1]-c[1])/R)
    a=foot(outer,relief,small,relief-neck)
    b=foot(small,neck,shoulder,neck+v['shoulder_round6efs'])
    angle=math.radians(v['bore_shoulder_angle6efs'])
    round_r=v['shoulder_round6efs']
    c=(shoulder[0]+round_r*math.cos(angle),shoulder[1]+round_r*math.sin(angle))
    side=v['bore_lobe_extent6efs']; d=( (shoulder[0]*math.cos(angle)+shoulder[1]*math.sin(angle)+round_r-side*math.sin(angle))/math.cos(angle),side)
    # One lobe sector, mirrored about y=x, joined to the next core sector.
    chain=[free._arc_seg(outer,relief,core,a,True),free._arc_seg(small,neck,a,b,True),free._arc_seg(shoulder,round_r,b,c,False),('L',c,d),('L',d,(side,side-round_r))]
    # Round the square lobe corner, then reflect the sector towards the x axis.
    corner=(side-round_r,side-round_r)
    chain[-1]=('L',d,(side-round_r,side))
    chain.append(free._arc_seg(corner,round_r,(side-round_r,side),(side,side-round_r),False))
    def swap(s):
        pt=lambda q:(q[1],q[0])
        if s[0]=='L':return ('L',pt(s[2]),pt(s[1]))
        return ('A',pt(s[1]),s[2],math.pi/2-s[3]-s[4],s[4])
    chain += [swap(z) for z in chain[:-1][::-1]]
    # Reverse to the counter-clockwise region convention.
    from . import profiles as pr
    chain=pr._rev(chain)
    result=[]
    for i in range(4):
        part=[pr._rot_seg(z,i) for z in chain]
        end=free._arc_pt(part[-1],1)
        nxt=[pr._rot_seg(z,(i+1)%4) for z in chain]
        start=free._arc_pt(nxt[0],0)
        result+=part+[free._arc_seg((0,0),radius,end,start,True)]
    return result
