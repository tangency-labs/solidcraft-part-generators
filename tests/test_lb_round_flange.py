"""Round flange independent probes reject absent and incorrect geometry."""
import unittest
from runtime import registry


class RoundFlange(unittest.TestCase):
    def test_every_size_option_and_clearance(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        reader = gen.module('bushing')
        for row in reader.read('flange_single_sizes'):
            for typ in ('LHFR', 'SLHFR'):
                for suffix in ('', 'L', 'G', 'H'):
                    part = reader.parse(typ+row['shaft_d']+suffix)
                    self.assertEqual(part.design_name, 'round-flange')
                    s = part.spec
                    self.assertLess(float(s['counterbore_depth']), float(s['flange_t']))
                    self.assertLess(float(s['pitch_d'])+float(s['counterbore_d']), float(s['flange_h']))
                    self.assertGreater(float(s['pitch_d'])-float(s['counterbore_d']), float(s['outer_d']))

    def test_missing_native_geometry_fails_dimensions(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        rows = gen.module('flange_check').evaluate(gen.parse('LHFR12'), {}, [], [])
        failed = {r[1] for r in rows.rows if r[0] is False}
        self.assertTrue({'shaft_d', 'outer_d', 'flange_t', 'counterbore_depth', 'mounting hole count'} <= failed)
        self.assertIn('round_mass_g', {r[1] for r in rows.rows if r[0] == 'GAP'})

    def test_native_measurements_and_corrupted_pitch(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        part = gen.parse('LHFR12')
        evaluate = gen.module('flange_check').evaluate
        def face(radius, y=0, z=0):
            return {'cylinder': {'axis':[1,0,0], 'origin':[0,y,z], 'radius':radius}}
        faces = [face(6), face(10.5), face(21)]
        for y,z in ((16,0),(-16,0),(0,16),(0,-16)):
            faces += [face(2.25,y,z), face(3.75,y,z)]
        measurement = {'bodies':[{'closed':True, 'bbox':{'min':[0,-21,-21], 'max':[30,21,21]}}]}
        self.assertFalse(any(r[0] is False for r in evaluate(part, measurement, faces, [6,4.1]).rows))
        faces[-1]['cylinder']['origin'][2] = -15
        self.assertTrue(any(r[0] is False for r in evaluate(part, measurement, faces, [6,4.1]).rows))

    def test_square_sizes_and_independent_measurements(self):
        import math
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        reader = gen.module('bushing')
        for row in reader.read('flange_single_sizes'):
            for typ in ('LHFS', 'SLHFS'):
                for suffix in ('', 'L', 'G', 'H'):
                    self.assertEqual(reader.parse(typ+row['shaft_d']+suffix).design_name, 'square-flange')
        part = reader.parse('LHFS12')
        def face(radius,y=0,z=0):
            return {'cylinder':{'axis':[1,0,0],'origin':[0,y,z],'radius':radius}}
        faces = [face(6),face(10.5)]
        pitch = 16/math.sqrt(2)
        for y,z in ((pitch,pitch),(pitch,-pitch),(-pitch,-pitch),(-pitch,pitch)):
            faces += [face(2.25,y,z),face(3.75,y,z)]
        measurement = {'bodies':[{'closed':True,'bbox':{'min':[0,-16,-16],'max':[30,16,16]}}]}
        evaluate=gen.module('flange_check').evaluate
        self.assertFalse(any(r[0] is False for r in evaluate(part,measurement,faces,[6,4.1]).rows))
        measurement['bodies'][0]['bbox']['max'][1]=17
        self.assertTrue(any(r[0] is False for r in evaluate(part,measurement,faces,[6,4.1]).rows))
