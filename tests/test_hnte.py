"""Carbon-steel stopper nuts use the shared drawing but their own availability."""
import importlib
import re
import unittest
from runtime.fieldtemplate import load

PKG = 'vendors.misumi.hnt.nut.src.'
n = importlib.import_module(PKG+'nut')
s = importlib.import_module(PKG+'shnte')


class HNTE(unittest.TestCase):
    def test_printed_availability_and_shared_geometry(self):
        reader = load(n.DATA.parent/'parametric/shnte-nut')
        for size, threads in [('6', (3, 4, 5, 6)), ('8', (4, 5, 6, 8))]:
            for m in threads:
                code = f'HNTE{size}-{m}'
                p = n.parse(code)
                self.assertTrue(reader.match(code))
                self.assertEqual(p.design_name, 'shnte-nut')
                self.assertIs(p.spec, s.SIZES[size])
                self.assertEqual(s.TYPES[p.part_type]['material'], '1010 carbon steel')
                self.assertEqual(s.TYPES[p.part_type]['surface'], 'trivalent chromate')

    def test_refusals(self):
        for code in ('HNTE6', 'HNTE8', 'HNTE8-3', 'HNTE6-8', 'HNTE5-5', 'HNTE8-9', 'PACK-HNTE6-6', 'PACK-HNTE8-8'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, re.escape(n.REFUSAL)):
                n.parse(code)

    def test_proof_routes_to_shared_drawing(self):
        proof = importlib.import_module(PKG+'proof')
        for size in ('6', '8'):
            self.assertEqual(proof.drawing(f'HNTE{size}-{size}'),
                             proof.drawing(f'SHNTE{size}-{size}'))
