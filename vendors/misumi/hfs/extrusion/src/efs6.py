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
    # Printed 300 envelope and ten bore positions on the printed 30 pitch.
    elements = [free.Elem('L',a,d,0,0,p.corner_r,slots,None,'') for a,d,slots in
                [(270,p.h/2,(('s0',0),)),(0,p.w/2,tuple((f'r{i}',-135+30*i) for i in range(10))),
                 (90,p.h/2,(('s1',0),)),(180,p.w/2,tuple((f'l{i}',-135+30*i) for i in range(10)))]]
    frames = free.slot_frames(elements,p.slot)
    outer = free.build_loop(elements,p.slot,frames)
    loops = {'outer':outer}
    shift = lambda lp,x,y: [pr._shift_seg(s,x,y) for s in lp]
    chamber = component(data,'chamber300',p.slot,overrides)
    for i in range(9):
        loops[f'c{i}'] = shift(chamber,0,p.h/2-30-30*i)
    bore = component(data,'bore300',p.slot,overrides)
    for i,(x,y,d) in enumerate(p.loop_bores):
        loops[f'bore{i}'] = shift(bore,x,y)
    return free.Free(loops,frames,free.bbox_of(outer))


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
