"""Printed ordering numbers and availability are distinct from geometry support."""
import unittest
from test_shf import holder


class CastGrammarTests(unittest.TestCase):
    def test_alternate_number_is_not_a_diameter_or_free_height(self):
        typ, row = holder.cast_order(' shat1220 ')
        self.assertEqual((typ, row['D'], row['H']), ('SHAT', '12', '20'))
        for code in ('SHA12-20', 'SHA012', 'SHA12.0', 'SHA12-TAP',
                     'SHAN1220', 'SHAT1221', 'SHAT１２'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                holder.cast_order(code)

    def test_unavailable_material_does_not_claim_a_valid_order(self):
        for code in ('SHAT3', 'SHAM5', 'SHASS18', 'SHAT35', 'SHAN35'):
            with self.subTest(code=code), self.assertRaises(ValueError) as error:
                holder.parse(code)
            self.assertNotIn('valid type', str(error.exception))
            self.assertIn('2019 US p.303', str(error.exception))

    def test_every_unambiguous_catalog_order_stays_refused_as_unmodeled(self):
        for typ, meta in holder.CAST_TYPES.items():
            sizes = (holder.CAST_WIDE_SIZES if meta['family'] == 'wide'
                     else holder.CAST_STANDARD_SIZES)
            for number, row in sizes.items():
                if meta['family'] == 'standard' and typ not in row['types'].split('|'):
                    continue
                code = typ + number
                with self.subTest(code=code):
                    if typ != 'SHAKD' and not (typ in ('SHAT', 'SHAM', 'SHASS') and number == '6'):
                        self.assertEqual(holder.cast_order(code), (typ, row))
                    with self.assertRaisesRegex(ValueError, 'valid type, not modeled'):
                        holder.parse(code)

    def test_ordering_conflicts_are_explained_without_aliasing(self):
        for code, message in (('SHAT6', 'starred-size'), ('SHAM6', 'starred-size'),
                              ('SHASS6', 'starred-size'), ('SHAKD12', 'SHAD'),
                              ('SHAD12', 'no alias')):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, message):
                holder.parse(code)
        self.assertEqual(holder.cast_order('SHA6')[0], 'SHA')
