"""G6 ordering, independent fits, mounting measurements and front overlays."""
from test_ofb_flange import guide_edges
import unittest
from runtime import registry


class G6Flanges(unittest.TestCase):
    def test_all_codes_and_measurements(self):
        gen = registry.find('MPTP6-15')
        inventory = gen.module('g6_flange')
        checker = gen.module('round_check')
        proof = gen.module('proof')
        self.assertEqual(len(inventory.SIZES), 18)
        self.assertEqual(len(inventory.samples()), 42)
        for code in inventory.samples():
            with self.subTest(code=code):
                spec = gen.parse(code).spec
                self.assertEqual((spec['source'], spec['page']), ('S447', '447'))
                def mid(field, prefix):
                    return float(spec[field])+(float(spec[prefix+'_lower_mm'])+float(spec[prefix+'_upper_mm']))/2
                faces = [{'cylinder': {'axis': [1, 0, 0], 'origin': [0, 0, 0], 'radius': radius}}
                         for radius in (mid('size', 'bore')/2, mid('outer_mm', 'outer')/2,
                                        float(spec['flange_d_mm'])/2)]
                for y, z in checker.positions(spec):
                    for field in ('hole_d_mm', 'counterbore_d_mm'):
                        faces.append({'cylinder': {'axis': [1, 0, 0], 'origin': [0, y, z],
                                                   'radius': float(spec[field])/2}})
                height = float(spec['flange_d_mm'])
                width = float(spec['outer_mm'])+6 if spec['type']=='MPTNP' else height
                measurement = {'bodies': [{'closed': True, 'bbox': {
                    'min': [0, -width/2, -height/2],
                    'max': [mid('length_mm', 'length'), width/2, height/2]}}]}
                depths = [float(spec['counterbore_depth_mm'])]*int(spec['hole_count'])
                rows = checker.evaluate(code, measurement, faces, mid('flange_t_mm', 'flange_t'), depths,
                                        edges=guide_edges(mid('length_mm', 'length'), mid('outer_mm', 'outer')/2, spec=spec)).rows
                self.assertFalse(any(r[0] is False for r in rows))
                self.assertTrue(any(r[1]=='d G6 bore diameter' for r in rows))
                # F7 geometry must fail the tighter, shifted G6 bore limits.
                faces[0]['cylinder']['radius'] = (float(spec['size'])+.025)/2
                rows = checker.evaluate(code, measurement, faces, mid('flange_t_mm', 'flange_t'), depths,
                                        edges=guide_edges(mid('length_mm', 'length'), mid('outer_mm', 'outer')/2, spec=spec)).rows
                self.assertTrue(any(r[0] is False and r[1]=='d G6 bore diameter' for r in rows))
                self.assertTrue(any(r[0] is False for r in checker.evaluate(code, {}, []).rows))
                drawing = proof.drawing(code)
                self.assertEqual(drawing['size_mm'], (width, height))
                self.assertEqual((drawing['plane'], drawing['at']), ('x', 0))
                self.assertEqual(proof.independent(code, {}, {}), [])
                for offset in (0, 1):
                    dims = proof.dimensions(code, {'bbox': [0, width+offset, 0, height+offset]}, {})
                    self.assertTrue(all((abs(r['ours']-r['printed']) <= r['tol']) == (offset==0) for r in dims))

    def test_ordering_boundaries(self):
        gen = registry.find('MPTP6-15')
        for code in ('MPTP6-20', 'MPTNP35-50', 'MPTP12-20', 'MPTP12-25-T'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'p.447'):
                gen.parse(code)
        self.assertEqual(gen.parse('MPTNP13-35').spec['hole_count'], '2')
        self.assertEqual(gen.parse('MPTNP16-40').spec['hole_count'], '4')
