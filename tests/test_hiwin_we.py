"""Offline catalogue groundwork; these tests make no geometry claim."""
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    'hiwin_we_test', ROOT / 'vendors/hiwin/we/guideway/src/__init__.py',
    submodule_search_locations=[str(ROOT / 'vendors/hiwin/we/guideway/src')])
PKG = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = PKG
SPEC.loader.exec_module(PKG)
from hiwin_we_test.catalogue import BLOCKS, BOTTOM, LENGTHS, parse, rail_layout
from hiwin_we_test.check import specification_rows
from hiwin_we_test.tables import tables


class Catalogue(unittest.TestCase):
    def test_all_printed_models(self):
        self.assertEqual(len(BLOCKS), 10)
        self.assertEqual(set(BOTTOM), {17, 21, 27, 35, 50})
        for size in BOTTOM:
            for shape, mount in [('H', 'A'), ('W', 'C')]:
                for suffix, kind in [('ZAP', 'block'), ('2R1000ZBUPII+KK+RC', 'assembly')]:
                    part = parse(f'WE{shape}{size}C{mount}' + suffix)
                    self.assertEqual(part.kind, kind)
                    self.assertEqual(part.spec['page'], '73' if shape == 'H' else '74')
            for mount in ('R', 'T'):
                self.assertEqual(parse(f'WER{size}{mount}1000P+RC').kind, 'rail')

    def test_refusal_rules(self):
        for code, rule in [('WEH17CCZAP', 'square'), ('WEW21CAZAP', 'square'),
                           ('WEH27CAZBP', 'Z0 or ZA'), ('WEH35CAZASP', 'C, H or P'),
                           ('WER50R4001P', '100 to 4000'), ('WER17R110P+KK', 'RC only'),
                           ('WEW17CCZAP+KK+DD', 'one dust'), ('WEW17CCZAP+RC+RC', 'repetition'),
                           ('WER27R1000EP', 'customer drawing'), ('WER99R1000P', 'sizes')]:
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, rule):
                parse(code)

    def test_length_equation_and_standard_ends(self):
        for size, row in LENGTHS.items():
            for length in map(int, row['standard_lengths'].split('|')):
                count, end = rail_layout(size, length)
                self.assertEqual(end, float(row['E']))
                self.assertEqual((count - 1) * float(row['P']) + 2 * end, length)
            for length in range(100, 4001):
                count, end = rail_layout(size, length)
                self.assertGreater(end, 0)
                self.assertLessEqual(end, float(row['P']) / 2)
                self.assertEqual((count - 1) * float(row['P']) + 2 * end, length)

    def test_data_citations_and_table_limits(self):
        for name, rows in tables('we-guideway').items():
            columns = rows[0]
            for row in rows[1:]:
                self.assertEqual(row[columns.index('source')], 'S1')
                self.assertIn(row[columns.index('page')], ('68', '69', '72', '73', '74', '75'))
                self.assertTrue(all(len(str(value)) <= 512 for value in row))

    def test_every_dimension_is_in_inventory_and_no_gap_passes(self):
        rows = specification_rows()
        self.assertGreater(len(rows), 250)
        self.assertTrue(all(row['status'] == 'GAP' and row['measured'] is None for row in rows))
        self.assertEqual(sum(row['label'] == 'rail_kg_m' for row in rows), 15)
        self.assertEqual(sum(row['label'] == 'block_kg' for row in rows), 10)
        self.assertFalse(any(row['label'] == 'K1' and row['model'].startswith(('WEH17', 'WEW17')) for row in rows))

    def test_protection_lengths_and_citations(self):
        for size in BOTTOM:
            for shape, mount in [('H', 'A'), ('W', 'C')]:
                base = f'WE{shape}{size}C{mount}ZAP'
                standard = parse(base)
                for option in ('ZZ', 'DD', 'KK'):
                    part = parse(base + '+' + option)
                    self.assertGreater(float(part.spec['L']), float(standard.spec['L']))
                    self.assertGreater(float(part.spec['L_max']), float(part.spec['L']))
                    self.assertEqual(part.spec['length_page'], '69')
        with self.assertRaisesRegex(ValueError, 'maximum protected'):
            parse('WEH17CA2R110ZAP+KK')

    def test_maximum_standard_lengths(self):
        for size, row in LENGTHS.items():
            count, end = rail_layout(size, int(row['max_standard_length']))
            self.assertEqual(end, float(row['E']))
            self.assertGreater(count, 1)

    def test_optional_pdf_dependency_is_not_loaded(self):
        self.assertNotIn('pypdf', {name for name in sys.modules if name.startswith('hiwin_we_test.')})
