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
            self.assertEqual(commands[prefix+'RailHolePitch']['params']['count1'], 'hole_count')
        self.assertEqual(commands['c4_RailHole']['params']['diameter'], 'dynamic_bore')


class OfferedCodes(unittest.TestCase):
    """Lengths, protected block lengths and dust codes the catalog prints (S7 pp.24, 29, 32-34, 213)."""

    def refused(self, code, exception=None):
        with self.assertRaises(exception or HG.CodeError) as raised:
            HG.parse(code)
        return str(raised.exception)

    def test_shortest_rail_is_100_mm(self):
        for size in HG.SIZES:
            self.assertIn('p.24 Table 2-1-1', self.refused(f'HGR{size}R99'))
        self.assertEqual(HG.parse('HGR15R100').rail_length, 100)

    def test_blocks_must_fit_at_their_protected_length(self):
        self.assertEqual(HG.parse('HGH25HA1R110Z0C').n_blocks, 1)
        self.assertIn('are longer than this rail', self.refused('HGH25HA1R110Z0C+KK'))

    def test_a_grease_fitting_refuses_no_set(self):
        self.assertIn('are longer than this rail', self.refused('HGH25CA2R167Z0C'))
        self.assertEqual(HG.parse('HGH25CA2R168Z0C').n_blocks, 2)
        for length, gap in ((168, 0), (178, 10), (179, 11), (185, 17), (1000, 17)):
            self.assertAlmostEqual(HG.block_gap('HGH25CA', 84.0, 2, length), gap)

    def test_numerals_and_high_dust_codes_are_not_modeled(self):
        for code in ('HGH25CA2R1600ZAPII', 'HGH25CA2R1600ZAPV', 'HGH25CA2R1600ZAPX', 'HGH25CAZAH+SH',
                     'HGH25CAZAH+ZW'):
            with self.subTest(code=code):
                self.refused(code, HG.NotModelled)

    def test_reader_has_the_same_rules(self):
        reader = (ROOT/'parametric/hg-guideway/generator.rhai').read_text()
        for code in ('HGR15R60', 'HGH25HA1R110Z0C+KK', 'HGH25CA2R167Z0C', 'HGH25CAZAH+SH'):
            with self.subTest(code=code):
                self.assertIn(self.refused(code), reader)
