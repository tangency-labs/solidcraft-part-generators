"""Closed revolved end profiles and independent edge measurements."""
import json
import math
import unittest
from pathlib import Path
from test_ofb_straight import ROOT
from runtime import registry

GEN=ROOT/'vendors/misumi/ofb/oil-free-bushing'


def profile(code, overrides=None):
    design='ofb-straight' if code.startswith('MPBZ') else 'ofb-bronze-shoulder'
    commands=json.loads((GEN/'parametric'/design/(design+'.recipe.json')).read_text())['commands']
    key=code.split('-')[0]
    values=next(c['params']['values'] for c in commands if c['command']=='config.row' and c['params']['name']==key)
    env={k[6:]:float(v.replace(' deg',''))*(math.pi/180 if ' deg' in v else 1) for k,v in values.items() if k.startswith('param:')}
    env.update(length=float(code.split('-')[1]),sin=math.sin,cos=math.cos,tan=math.tan,sqrt=math.sqrt)
    env.update(overrides or {})
    active=next(k[9:] for k,v in values.items() if k.startswith('suppress:') and not v)
    index=active[-1];start=next(i for i,c in enumerate(commands) if c['command']=='sketch.create' and c['params']['name']=='EndSection'+index)
    def pt(p):return tuple(eval(str(x).replace('90 deg',str(math.pi/2)).replace('15 deg',str(math.pi/12)).replace('0 deg','0'),{'__builtins__':{}},env) for x in p)
    result=[]
    for c in commands[start+1:]:
        if c['command']=='sketch.finish':break
        p=c['params']
        if c['command']=='sketch.line':
            a,b=map(pt,p['points']);mid=tuple((x+y)/2 for x,y in zip(a,b))
        else:a,mid,b=map(pt,(p['start'],p['through'],p['end']))
        result.append((a,mid,b))
    return result,env


def edge_fixture(code, overrides=None):
    points,env=profile(code, overrides)
    edges=[]
    for a,m,b in points:
        edges.append(dict(start=[*a,0],mid=[*m,0],end=[*b,0]))
        for x,r in (a,b):edges.append(dict(start=[x,r,0],mid=[x,0,r],end=[x,-r,0]))
    return edges


class EndProfiles(unittest.TestCase):
    def test_every_listed_code_closed_positive_and_simple(self):
        from test_ofb_straight import samples
        from test_ofb_bronze import samples as bronze
        from runtime import registry
        gen=registry.find('MPGZ6-10')
        codes=samples()+[c for c in bronze() if c.startswith('SHFZ')]+['MPGZ'+s+'-'+l for (_,s),r in gen.module('bronze').COPPER_SIZES.items() for l in r['lengths_mm'].split('|')]
        for code in codes:
            with self.subTest(code=code):
                points,e=profile(code)
                for i,(a,m,b) in enumerate(points):
                    self.assertLess(math.dist(b,points[(i+1)%len(points)][0]),1e-8)
                    self.assertGreater(a[1],0)
                    self.assertGreater(math.dist(a,b),1e-8)
                # Nonadjacent chords must not cross. Arc points also subdivide
                # the exact section to detect reversed end lands.
                poly=[p for a,m,b in points for p in (a,m)]
                def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
                segments=list(zip(poly,poly[1:]+poly[:1]))
                for i,(a,b) in enumerate(segments):
                    for c,d in segments[i+2:]:
                        self.assertFalse(cross(a,b,c)*cross(a,b,d)<-1e-12 and cross(c,d,a)*cross(c,d,b)<-1e-12)

    def test_end_faces_keep_a_flat_of_0_2_mm(self):
        from test_ofb_straight import samples
        for code in samples():
            points, e = profile(code)
            for face in (0, e['length'] - .2):
                flat = [abs(a[1] - b[1]) for a, _, b in points if abs(a[0] - face) < 1e-9 and abs(b[0] - face) < 1e-9]
                with self.subTest(code=code, face=face):
                    self.assertEqual(len(flat), 1)
                    self.assertGreaterEqual(flat[0], .2)

    def test_measurements_and_absent_details(self):
        for code in ('MPBZ5-8','MPBZU5-8','MPBZU12-10','SHFZ5-10','MPGZ6-10'):
            g=registry.find(code);spec=g.parse(code).spec
            edges=edge_fixture(code);_,e=profile(code)
            from runtime.check import Rows
            measure=g.module('end_measure_straight').measure_ends
            args=(spec,edges,e['bore_d'],e['outer_d'],e['length']-.2)
            rows=Rows();measure(rows,*args,e.get('flange_t'),e.get('flange_d'))
            self.assertFalse([r for r in rows.rows if r[0] is False],(code,rows.rows))
            missing=Rows();measure(missing,spec,[],*args[2:],e.get('flange_t'),e.get('flange_d'))
            self.assertTrue(all(r[0] is False for r in missing.rows))

    def test_each_new_dimension_wrong(self):
        cases = {
            'MPBZ5-8': [('blend', 4, 'end radius R'), ('a', .3, 'end angle'),
                        ('extent', 5, 'end axial extent'), ('guide_l', 4, 'inlet axial extent'),
                        ('chamfer', .7, 'outer edge chamfer C')],
            'MPBZU5-8': [('blend', .4, 'inner end radius'), ('ro', .4, 'outer end radius')],
            'SHFZ5-10': [('blend', 2.5, 'bore end rounds'), ('root_r', .7, 'shoulder root round'),
                         ('chamfer', .7, 'flange outer chamfers'), ('guide_l', 3, 'inlet guide axial length')],
            'MPGZ6-10': [('ri', 2, 'flange rim radius'), ('rr', 3, 'bore outlet radius'),
                         ('root_r', .7, 'shoulder root radius'), ('blend', 3, 'detail A radius'),
                         ('a', .3, 'detail A angle'), ('extent', 7, 'detail A extent'),
                         ('guide_l', 3, 'inlet guide axial length')],
        }
        from runtime.check import Rows
        for code, changes in cases.items():
            g=registry.find(code); spec=g.parse(code).spec; _,e=profile(code)
            for param,value,label in changes:
                with self.subTest(code=code,dimension=label):
                    rows=Rows()
                    g.module('end_measure_straight').measure_ends(rows,spec,
                        edge_fixture(code,{param:value}),e['bore_d'],e['outer_d'],e['length']-.2,
                        e.get('flange_t'),e.get('flange_d'))
                    self.assertTrue(any(r[0] is False and r[1].startswith(label) for r in rows.rows))

    def test_only_guide_angle_wrong(self):
        from runtime.check import Rows
        for code,label in [('MPBZ5-8','inlet angle'),('SHFZ5-10','inlet guide angle'),('MPGZ6-10','inlet guide angle')]:
            g=registry.find(code);_,e=profile(code);edges=edge_fixture(code)
            for edge in edges:
                a,c=edge['start'],edge['end']
                if a[0]!=c[0] and min(a[0],c[0])>(e['length']-.2)/2 and max(a[1],c[1])>=e['outer_d']/2-.005 and abs(a[1]-c[1])>.001:
                    # Change the slope while preserving its axial stations.
                    for p in (a,c):
                        if abs(p[1]-e['outer_d']/2)>.005:
                            p[1]-=.1
                    edge['mid']=[(a[i]+c[i])/2 for i in range(3)]
            rows=Rows()
            g.module('end_measure_straight').measure_ends(rows,g.parse(code).spec,edges,
                e['bore_d'],e['outer_d'],e['length']-.2,e.get('flange_t'),e.get('flange_d'))
            self.assertEqual([r[1] for r in rows.rows if r[0] is False],[label])
