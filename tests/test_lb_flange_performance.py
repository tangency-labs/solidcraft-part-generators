"""Independent page 379 performance inventory, including physical-only claims."""
import tomllib
import unittest
from runtime import registry


class FlangePerformance(unittest.TestCase):
    def setUp(self):
        self.gen = next(g for g in registry.generators()
                        if g.id == 'misumi.lb.linear-bushing')
        self.reader = self.gen.module('bushing')
        self.rows = self.reader.read('flange_single_performance')

    def test_every_printed_value_has_an_individual_source(self):
        dimensions = tomllib.loads((self.gen.dir / 'sources.toml').read_text())['dimension']
        citations = {row['item']: row for row in dimensions}
        self.assertEqual(len(citations), len(dimensions))
        self.assertEqual(len({r['id'] for r in dimensions}), len(dimensions))
        sizes = self.reader.read('flange_single_sizes')
        self.assertEqual([r['key'] for r in self.rows], [r['key'] for r in sizes])
        for row in self.rows:
            for field, value in row.items():
                if field in ('key', 'source', 'page', 'status'):
                    continue
                with self.subTest(size=row['key'], field=field):
                    cited = citations[row['key'] + ' ' + field]
                    self.assertEqual(cited['value'], float(value))
                    self.assertEqual(cited['source'], ['S10'])
                    self.assertEqual(cited['page'], '379')
                    self.assertEqual(cited['status'], 'labelled')
                    self.assertTrue(cited['note'])

    def test_printed_band_boundaries_and_physical_units(self):
        # Independently transcribed printed groups, not design tables.
        expected = {
            'shaft_d_minus': [.008]*3 + [.009]*6 + [.010]*3 + [.012]*3,
            'outer_d_minus': [.011]*3 + [.013]*2 + [.016]*4 + [.019]*3 + [.022]*3,
            'outer_d_treated_minus': [.015]*3 + [.018]*2 + [.021]*4 + [.025]*3 + [.030]*3,
            'eccentricity_max': [.008]*3 + [.012]*6 + [.015]*3 + [.020]*3,
            'ball_rows': [4]*9 + [5] + [6]*5,
        }
        for field, values in expected.items():
            self.assertEqual([float(r[field]) for r in self.rows], values, field)
        for row in self.rows:
            self.assertEqual(float(row['length_tolerance']), .3)
            self.assertEqual(row['eccentricity_max'], row['perpendicularity_max'])
            self.assertGreater(float(row['static_n']), float(row['dynamic_n']))
            self.assertGreater(float(row['outer_d_treated_minus']), float(row['outer_d_minus']))
        self.assertEqual([float(self.rows[0][k]) for k in
                          ('round_mass_g', 'square_mass_g', 'compact_mass_g')], [7, 5.1, 6])
        self.assertEqual([float(self.rows[-1][k]) for k in
                          ('dynamic_n', 'static_n', 'round_mass_g', 'square_mass_g', 'compact_mass_g')],
                         [3820, 7940, 2200, 2000, 2037])

    def test_35_mm_uses_the_last_printed_diameter_band(self):
        # S10 p.379: the merged D tolerance cells start at dr=35, not 40.
        row = next(r for r in self.rows if r['key'] == 'flange_single35')
        self.assertEqual(float(row['outer_d_minus']), .022)
        self.assertEqual(float(row['outer_d_treated_minus']), .030)
        self.assertEqual(row['source'], 'S10')
        self.assertEqual(row['page'], '379')

    def test_inventory_does_not_enable_unimplemented_geometry(self):
        for typ in ('LHFC', 'SLHFC'):
            for row in self.rows:
                size = row['key'].removeprefix('flange_single')
                with self.subTest(code=typ + size):
                    with self.assertRaisesRegex(ValueError, 'valid type, not modeled'):
                        self.reader.parse(typ + size)
