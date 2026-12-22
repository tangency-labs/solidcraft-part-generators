"""Round flange independent probes reject absent and incorrect geometry."""
import math
import unittest
from recipe_solids import Recipe
from runtime import registry


class RoundFlange(unittest.TestCase):
    def test_every_size_option_and_clearance(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        reader = gen.module('bushing')
        for row in reader.read('flange_single_sizes'):
            for typ in ('LHFR', 'SLHFR'):
                for suffix in ('', 'L', 'G', 'H'):
                    part = reader.parse(typ+row['shaft_d']+suffix)
                    self.assertEqual(part.design_name, 'round_flange')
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
            return {'cylinder': {'axis':[1,0,0], 'origin':[0,y,z], 'radius':radius}, 'centroid':[2.05,y,z]}
        back = {'plane_normal':[1,0,0], 'centroid':[6,0,0]}     # the flange's sleeve side; the counterbores are 4.1 deep from X = 0
        faces = [face(6), face(10.5), face(21), back]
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
                    self.assertEqual(reader.parse(typ+row['shaft_d']+suffix).design_name, 'square_flange')
        part = reader.parse('LHFS12')
        def face(radius,y=0,z=0):
            return {'cylinder':{'axis':[1,0,0],'origin':[0,y,z],'radius':radius},'centroid':[2.05,y,z]}
        back = {'plane_normal':[1,0,0],'centroid':[6,0,0]}
        faces = [face(6),face(10.5),face(21),back]   # H = 42 cuts the four corners
        pitch = 16/math.sqrt(2)
        for y,z in ((pitch,pitch),(pitch,-pitch),(-pitch,-pitch),(-pitch,pitch)):
            faces += [face(2.25,y,z),face(3.75,y,z)]
        measurement = {'bodies':[{'closed':True,'bbox':{'min':[0,-16,-16],'max':[30,16,16]}}]}
        evaluate=gen.module('flange_check').evaluate
        self.assertFalse(any(r[0] is False for r in evaluate(part,measurement,faces,[6,4.1]).rows))
        # The plain square W x W of version 0.1.2 has no corner cylinder; a wrong H fails too.
        for wrong in ([face(6),face(10.5)], [face(6),face(10.5),face(20)]):
            failed={r[1] for r in evaluate(part,measurement,wrong+faces[3:],[6,4.1]).rows if r[0] is False}
            self.assertIn('flange_h corner diameter',failed)
        measurement['bodies'][0]['bbox']['max'][1]=17
        self.assertTrue(any(r[0] is False for r in evaluate(part,measurement,faces,[6,4.1]).rows))

    def test_square_recipe_corners_are_cut_by_h(self):
        """Printed p.379: W across the flats, H across the corners, for all 15 sizes. Points of the recipe's own solids."""
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        printed = {3: (19, 15), 4: (20, 16), 5: (25, 20), 6: (28, 22), 8: (32, 25), 10: (40, 30), 12: (42, 32), 13: (43, 34),
                   16: (48, 37), 20: (54, 42), 25: (62, 50), 30: (74, 58), 35: (82, 64), 40: (96, 75), 50: (116, 92)}
        recipe = Recipe(gen.dir/'parametric/square_flange/square_flange.recipe.json')
        self.assertEqual({k.removeprefix('flange_single') for k in recipe.rows}, {str(k) for k in printed})
        for size, (h, w) in printed.items():
            with self.subTest(size=size):
                v = recipe.values('flange_single%d' % size)
                spec = gen.parse('LHFS%d' % size).spec
                self.assertEqual((float(spec['flange_h']), float(spec['square_w'])), (h, w))
                self.assertGreater(w*math.sqrt(2), h)      # H does cut the corners
                self.assertGreater(h, w)                   # and leaves the flats
                x = v['flange_t']*.98                      # behind the counterbores
                def at(radius, degrees):
                    a = math.radians(degrees)
                    return recipe.inside([x, radius*math.cos(a), radius*math.sin(a)], v)
                for quarter in range(0, 360, 90):
                    self.assertTrue(at(h/2-.01, quarter+45))
                    self.assertFalse(at(h/2+.01, quarter+45))
                    self.assertTrue(at(w/2-.01, quarter+1e-3))
                    self.assertFalse(at(w/2+.01, quarter+1e-3))
                # Material is left around every counterbore, to the corner arc and to the flats.
                pitch, bore = v['pitch_d'], v['counterbore_d']
                self.assertGreater(h/2-pitch/2-bore/2, .5)
                self.assertGreater(w/2-pitch/(2*math.sqrt(2))-bore/2, .5)
                self.assertGreater(pitch/2-bore/2-v['outer_d']/2, 0)
                self.assertGreater(w, v['outer_d'])
                # The sleeve behind the flange is whole.
                self.assertTrue(recipe.inside([v['length']-.01, 0, (v['outer_d']+v['shaft_d'])/4], v))
                self.assertFalse(recipe.inside([v['flange_t']+.01, (w/2+v['outer_d']/2)/2, 0], v))
