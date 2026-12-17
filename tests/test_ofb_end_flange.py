"""Exact-edge flange guide checks and static half-section validation."""
import csv
import json
import math
from pathlib import Path
import unittest
from test_ofb_flange import catalogue
from ofb_flange_src.end_measure_flange import inlet_guide
from runtime.check import Rows
from test_ofb_flange import real_edges

ROOT = Path(__file__).resolve().parents[1]/'vendors/misumi/ofb/oil-free-bushing'
DESIGNS = ('ofb-round-2', 'ofb-round-4', 'ofb-square', 'ofb-compact-2', 'ofb-compact-4')


class FlangeEnds(unittest.TestCase):
    def measure(self, extent=2, angle=15, missing=False):
        spec = catalogue('MPTZ12-30')
        faces = [{'cylinder': {'radius': r, 'axis': [1,0,0], 'origin': [0,0,0]}}
                 for r in (6.0125, 8.9955, 18)]
        stations = [(5,8.9955), (29.8-extent,8.9955),
                    (29.8,8.9955-extent*math.tan(math.radians(angle)))]
        edges = real_edges(stations)
        rows = Rows()
        inlet_guide(rows,spec,[] if missing else edges,faces,29.8)
        return rows.rows

    def test_printed_range_and_angle(self):
        for extent in (1,2,3):
            self.assertTrue(all(r[0] is True for r in self.measure(extent)))

    def test_each_dimension_wrong_alone(self):
        for args, label in [({'extent':3.2},'inlet guide axial length'),
                            ({'angle':16},'inlet guide angle')]:
            rows = self.measure(**args)
            self.assertEqual([r[1] for r in rows if r[0] is False], [label])

    def test_missing_measurement_fails(self):
        self.assertTrue(all(r[0] is False for r in self.measure(missing=True)))

    def test_closed_positive_wall_every_configuration(self):
        from ofb_flange_src.tables import flange_choices
        for design in DESIGNS:
            commands = json.loads((ROOT/'parametric'/design/(design+'.recipe.json')).read_text())['commands']
            defaults={c['params']['name']:c['params']['expression'] for c in commands if c['command']=='parameters.add'}
            profiles={}
            for c in commands:
                if c['command']=='sketch.create':
                    name=c['params']['name']; profiles[name]=[]
                elif c['command'] in ('sketch.line','sketch.arc.three_point'):
                    profiles[name].append(c)
            with (ROOT/'parametric'/design/'tables/sizes.csv').open() as stream:
                sizes=list(csv.DictReader(stream))
            configs={c['params']['name']:c['params'] for c in commands if c['command']=='config.row'}
            for size in sizes:
                config=configs[size['key']]
                active=[c for c in commands if c['command']=='solid.revolve' and not config['values']['suppress:'+c['params']['name']]]
                self.assertEqual(len(active),1)
                for length in size['lengths'].split('|'):
                    env={k:float(v) for k,v in defaults.items() if k not in ('part_type','size_code')}
                    env.update({k[6:]:float(v) for k,v in config['values'].items() if k.startswith('param:')})
                    env.update(length=float(length),tan=math.tan,sqrt=math.sqrt)
                    def point(p):
                        return tuple(eval(str(v).replace('15 deg',str(math.radians(15))),{'__builtins__':{}},env) for v in p)
                    segments=[]
                    for c in profiles[active[0]['params']['sketch']]:
                        p=c['params']
                        points=[point(v) for v in (p['points'] if 'points' in p else [p['start'],p['through'],p['end']])]
                        segments.extend(zip(points,points[1:]))
                    with self.subTest(design=design,size=size['key'],length=length):
                        for i,(a,b) in enumerate(segments):
                            for x,y in zip(b,segments[(i+1)%len(segments)][0]):self.assertAlmostEqual(x,y)
                            self.assertNotEqual(a,b)
                            self.assertGreater(a[1],0)
                        def cross(a,b,c):
                            return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
                        for i,(a,b) in enumerate(segments):
                            for j,(c,d) in enumerate(segments):
                                if abs(i-j)<=1 or {i,j}=={0,len(segments)-1}:continue
                                self.assertFalse(cross(a,b,c)*cross(a,b,d)<-1e-12 and cross(c,d,a)*cross(c,d,b)<-1e-12)
                        choices,_=flange_choices(config['values'],size['key'].rstrip('0123456789'))
                        self.assertLess(choices['front_e']+choices['back_e'],float(length)-.2)
                        self.assertGreaterEqual(env['outer_d']/2-env['guide_l']*math.tan(math.radians(15))-env['back_rc'],.05-1e-8)

class FlangeDetailMeasurement(unittest.TestCase):
    def measure(self, kind='MPTZ', wrong=None, missing=False):
        from ofb_flange_src.end_measure_flange import flange_ends
        spec=catalogue(kind+'12-30')
        b=6.0125; length=29.8
        stations,lines=[],[]
        for side,extent in [('front',5),('back',3)]:
            r=1.25 if kind=='SHTZ' else 2
            if wrong==('radius',side):r=3.2 if kind!='SHTZ' else 2.2
            if kind=='SHTZ':points=[(0,b+r),(r,b)]
            else:
                if wrong==('extent',side):extent=7.2 if side=='front' else 4.2
                angle=11 if wrong==('angle',side) else 10
                a=math.radians(angle)
                rc=b+(extent-r)*math.tan(a)+r/math.cos(a)
                points=[(0,rc),(r*(1-math.sin(a)),rc-r*math.cos(a)),(extent,b)]
            points=[(x if side=='front' else length-x,y) for x,y in points]
            stations.extend(points)
            if kind!='SHTZ': lines.append(points[1:])
        # The barrel's circle at the flange back lies beside the cone.
        edges=real_edges(stations+[(3.95,8.9955)],lines)
        faces=[{'cylinder':{'radius':r,'axis':[1,0,0],'origin':[0,0,0]}} for r in (b,8.9955,18)]
        rows=Rows();flange_ends(rows,spec,[] if missing else edges,faces,length)
        return rows.rows

    def test_detail_a_and_bore_rounds(self):
        for kind in ('MPTZ','SHTZ'):
            self.assertTrue(all(r[0] is True for r in self.measure(kind)))
            self.assertTrue(all(r[0] is False for r in self.measure(kind,missing=True)))

    def test_each_detail_a_dimension_wrong_alone(self):
        for side in ('front','back'):
            for dimension in ('radius','extent','angle'):
                rows=self.measure(wrong=(dimension,side))
                label='detail A '+('opposite-side extent' if dimension=='extent' and side=='back' else dimension)+' '+side
                self.assertEqual([r[1] for r in rows if r[0] is False],[label])

    def test_bore_round_wrong_at_either_end(self):
        for side in ('front','back'):
            rows=self.measure('SHTZ',wrong=('radius',side))
            self.assertEqual([r[1] for r in rows if r[0] is False],['bore end rounds (2) '+side+' radial','bore end rounds (2) '+side+' axial'])

    def test_copper_rim_root_and_bore_round(self):
        from ofb_flange_src.end_measure_flange import flange_ends
        spec=catalogue('MPKZ12-20')
        b=6.0125;outer=9.00625;flange=18;length=29.8
        def measure(wrong=None,missing=False):
            r=1.5;e=3;a=math.radians(10)
            rc=b+(e-r)*math.tan(a)+r/math.cos(a)
            rim=1.6 if wrong=='rim' else 1.25
            root=.5 if wrong=='root' else .4
            bore_round=2.1 if wrong=='bore' else 1.5
            stations=[(0,rc),(r*(1-math.sin(a)),rc-r*math.cos(a)),(e,b),
                      (length-bore_round,b),(length,b+bore_round),
                      (0,flange-rim),(rim,flange),(4.985,outer+root),(4.985+root,outer)]
            edges=real_edges(stations,[stations[1:3]])
            faces=[{'cylinder':{'radius':r,'axis':[1,0,0],'origin':[0,0,0]}} for r in (b,outer,flange)]
            rows=Rows();flange_ends(rows,spec,[] if missing else edges,faces,length)
            return rows.rows
        self.assertTrue(all(r[0] is True for r in measure()))
        self.assertTrue(all(r[0] is False for r in measure(missing=True)))
        for wrong,label in [('rim','flange rim radius'),('root','shoulder root radius'),('bore','bore outlet radius')]:
            failures=[r[1] for r in measure(wrong) if r[0] is False]
            self.assertTrue(failures)
            self.assertTrue(all(s.startswith(label) for s in failures))
