"""End detail measurements use only fields returned by model.edges."""
import math
import unittest
from test_ofb_bronze import BronzeChecks, catalogue, samples
from ofb_bronze_src.bronze_check import evaluate
from ofb_bronze_src.end_measure import axial_circles


def edges_for(measurement, faces, radius=1.25, chamfer=.4, guide=1.75, angle=15):
    length = measurement['bodies'][0]['bbox']['max'][0]
    bore, outer = [f['cylinder']['radius'] for f in faces[:2]]
    stations = [(0, bore+radius), (radius, bore), (length-radius, bore),
                (length, bore+radius), (0, outer-chamfer), (chamfer, outer),
                (length-guide, outer), (length, outer-guide*math.tan(math.radians(angle)))]
    return [{'start': [x,r,0], 'mid': [x,0,r], 'end': [x,-r,0]} for x,r in stations]


class BronzeEndMeasurements(unittest.TestCase):
    def test_every_straight_code(self):
        for code in samples():
            if not code.startswith(('SHBZ', 'SHBR')):
                continue
            m, f = BronzeChecks.geometry(code)
            with self.subTest(code=code):
                rows = evaluate(code, m, f, edges=edges_for(m,f)).rows
                self.assertFalse([r for r in rows if r[0] is False])
                self.assertFalse([r for r in rows if r[0] == 'GAP'])

    def test_each_detail_wrong_independently(self):
        m, f = BronzeChecks.geometry('SHBZ10-12')
        for change, label in [({'radius':2.1}, 'bore end rounds (2)'),
                              ({'chamfer':.6}, 'outside end chamfer'),
                              ({'guide':2.6}, 'inlet guide axial length'),
                              ({'angle':17}, 'inlet guide angle')]:
            with self.subTest(change=change):
                rows = evaluate('SHBZ10-12',m,f,edges=edges_for(m,f,**change)).rows
                self.assertTrue(any(r[0] is False and r[1].startswith(label) for r in rows))

    def test_missing_edges_and_off_axis_circles_fail(self):
        m, f = BronzeChecks.geometry('SHBZ10-12')
        edges = edges_for(m,f)
        for e in edges:
            for p in e.values():
                p[1] += 3
        self.assertEqual(axial_circles(edges), [])
        self.assertTrue(any(r[0] is False for r in evaluate('SHBZ10-12',m,f,edges=edges).rows))

class BronzeProfiles(unittest.TestCase):
    def test_closed_simple_positive_wall_for_every_code(self):
        import json
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        commands = json.loads((root/'vendors/misumi/ofb/oil-free-bushing/parametric/ofb-bronze-straight/ofb-bronze-straight.recipe.json').read_text())['commands']
        profile = [c for c in commands if c['command'] in ('sketch.line', 'sketch.arc.three_point')]
        self.assertEqual(sum(c['command']=='solid.revolve' for c in commands), 1)
        self.assertFalse(any(c['command']=='solid.cylinder' for c in commands))
        for code in samples():
            if not code.startswith(('SHBZ','SHBR')):
                continue
            m,f = BronzeChecks.geometry(code)
            env = dict(bore_d=2*f[0]['cylinder']['radius'], outer_d=2*f[1]['cylinder']['radius'],
                       length=float(catalogue(code)['length_mm']),end_r=1.25,end_c=.4,guide_l=1.75,
                       tan=math.tan,sqrt=math.sqrt)
            def point(p):
                return tuple(eval(str(v).replace('15 deg',str(math.radians(15))), {'__builtins__':{}}, env) for v in p)
            endpoints = []
            for c in profile:
                p=c['params']
                endpoints.append(tuple(map(point, p['points'])) if c['command']=='sketch.line'
                                 else (point(p['start']),point(p['end'])))
            with self.subTest(code=code):
                for i, (a,b) in enumerate(endpoints):
                    self.assertEqual(b,endpoints[(i+1)%len(endpoints)][0])
                    self.assertGreater(a[1],0)
                    self.assertNotEqual(a,b)
                # The two bore arcs stay below their end-face tangencies;
                # the outer chamfer and guide stay above those tangencies.
                bore, outer=env['bore_d']/2,env['outer_d']/2
                self.assertGreater(outer-.4-(bore+1.25),0)
                self.assertGreater(outer-1.75*math.tan(math.radians(15))-(bore+1.25),0)
                self.assertGreater(env['length']-.2-2*1.75,0)
                self.assertGreater(env['length']-.2-2*1.25,0)
