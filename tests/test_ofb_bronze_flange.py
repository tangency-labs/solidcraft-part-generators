"""SHTZ ordering limits and independent geometry requirements, US p.450."""
import unittest
from runtime import registry


class BronzeFlange(unittest.TestCase):
    def test_all_printed_sizes_and_lengths(self):
        gen = registry.find('SHTZ16-25')
        module = gen.module('bronze_flange')
        expected = {'6': '15', '8': '20|25', '10': '25|30', '12': '25|30',
                    '16': '25|30|35|40', '20': '30|35|40|50',
                    '25': '30|35|40|50|60', '30': '35|40|50|60|70'}
        self.assertEqual({k: v['lengths_mm'] for k, v in module.SIZES.items()}, expected)
        for code in module.samples():
            with self.subTest(code=code):
                part = gen.parse(code)
                self.assertEqual(part.spec['source'], 'S450')
                self.assertEqual(part.spec['page'], '450')
                self.assertEqual(part.spec['type'], 'SHTZ')
                rows = gen.module('round_check').evaluate(code, {}, []).rows
                self.assertTrue(any(row[0] is False for row in rows))
                gaps = [row for row in rows if row[0] == 'GAP']
                self.assertEqual({row[1] for row in gaps},
                                 {'inlet guide axial length', 'inlet guide angle', 'shoulder root rounds'})
                self.assertTrue(all(row[5] == 'S450 2019 US p.450' for row in rows))

    def test_no_invented_sizes_lengths_or_options(self):
        gen = registry.find('SHTZ16-25')
        for code in ('SHTZ6-20', 'SHTZ13-25', 'SHTZ30-30', 'SHTZ16-25-T'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, '2019 US p.450'):
                gen.parse(code)
        with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
            gen.parse('E-SHTZ16-25')
