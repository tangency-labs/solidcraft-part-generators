"""Deterministic rail grammar probes; these do not execute the Rhai reader."""
import importlib
import unittest
from pathlib import Path

HG = importlib.import_module('vendors.hiwin.hg.guideway.src.catalogue')
ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/hg/guideway'


class RailGrammarTests(unittest.TestCase):
    def test_2000_valid_computed_lengths(self):
        count = 0
        for size in HG.SIZES:
            r = HG.RAILS[size]
            for i in range(125):
                # Vary hole count and nonstandard end distance independently.
                n = 2+i % 20
                end = r['Es']+(r['P']/2-r['Es'])*(i//20)/7
                length = (n-1)*r['P']+2*end
                for mounting in 'RT':
                    code = f'HGR{size}{mounting}{length:.6f}'
                    part = HG.parse(code)
                    self.assertEqual(part.holes, n)
                    self.assertAlmostEqual(part.end_distance, end, places=5)
                    count += 1
        self.assertEqual(count, 2000)

    def test_500_invalid_lengths(self):
        for i in range(500):
            size = HG.SIZES[i % len(HG.SIZES)]
            with self.subTest(i=i), self.assertRaisesRegex(HG.CodeError, 'maximum'):
                HG.parse(f'HGR{size}R{4001+i}')

    def test_rail_reader_has_no_code_lookup(self):
        reader = (ROOT/'parametric/hg-guideway/generator.rhai').read_text()
        rail = reader.split('fn rail(code)', 1)[1]
        self.assertNotIn('table("codes"', rail)
        for parameter in ('rail_length', 'hole_count', 'end_distance', 'dynamic_bore'):
            self.assertIn('"'+parameter+'"', rail)

    def test_design_count_and_bottom_bore_use_parameters(self):
        import json
        recipe = json.loads((ROOT/'parametric/hg-guideway/hg-guideway.recipe.json').read_text())
        commands = {c['params'].get('name'): c for c in recipe['commands']}
        for prefix in ('c3_', 'c4_'):
            self.assertEqual(commands[prefix+'RailHolePitch']['params']['count1'], prefix+'hole_count')
        self.assertEqual(commands['c4_RailHole']['params']['diameter'], 'c4_dynamic_bore')
