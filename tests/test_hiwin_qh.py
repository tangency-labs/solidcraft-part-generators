"""Offline catalog transcription and ordering grammar regression checks."""
import importlib.util
from pathlib import Path
import sys
import unittest

PATH = Path(__file__).resolve().parents[1] / 'vendors/hiwin/qh/guideway/src/catalogue.py'
SPEC = importlib.util.spec_from_file_location('qh_catalogue', PATH)
qh = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = qh
SPEC.loader.exec_module(qh)


class CatalogueTests(unittest.TestCase):
    def test_table_coverage(self):
        self.assertEqual(len(qh.BLOCKS), 44)
        self.assertEqual(len(qh.RAILS), 6)
        for key, row in qh.BLOCKS.items():
            self.assertEqual(row['source'], 'S'+row['page'])
            self.assertAlmostEqual(float(row['W']), float(qh.RAILS[row['size']]['WR'])+2*float(row['N']))
            self.assertAlmostEqual(float(row['W']), float(row['B'])+2*float(row['B1']))

    def test_each_block(self):
        for typ in qh.BLOCKS:
            with self.subTest(typ=typ):
                self.assertEqual(qh.catalogue(typ+'ZAH').block, typ)

    def test_assembly(self):
        for size in qh.RAILS:
            p = qh.catalogue('QHW'+size+'CA2R1600ZAP')
            self.assertEqual((p.kind, p.count), ('assembly', 2))

    def test_refusals_name_rules(self):
        for code in ('QHW15HAZAH', 'QHH25CBZAH', 'QHW25CAZBP', 'QHW35CAZAHM',
                     'QHW25CAZAH+KK/DD', 'QHR25R1600H+E2', 'QHW25CAZAH+RC'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'p[p]?\\.'):
                qh.catalogue(code)

    def test_qhr_is_refused_with_the_hgr_code(self):
        # p.94 prints the QH rail as HG R 25 R 1600 E P M + RC; QHR is not a catalog code.
        hg = __import__('importlib').import_module('vendors.hiwin.hg.guideway.src.catalogue')
        for code in ('QHR15R340C', 'QHR20R580PM', 'qhr25r640c', 'QHR45R1620H'):
            with self.subTest(code=code), self.assertRaises(ValueError) as caught:
                qh.catalogue(code)
            named = 'HGR' + code[3:].upper()
            self.assertIn(f'insert {named} with hiwin.hg.guideway', str(caught.exception))
            hg.parse(named)

    def test_no_proof_dependency(self):
        self.assertNotIn('pypdf', qh.__dict__)


class GrammarRegressionTests(unittest.TestCase):
    def test_printed_examples(self):
        p = qh.catalogue('QHW25CAE2R1600EZAPMII+KK/E2+RC')
        self.assertEqual(p.options, 'KK/E2+RC')
        self.assertEqual((p.axes, p.special, p.material), ('II', True, 'M'))
        self.assertEqual(qh.catalogue('QHW25CAEZAPM+KK/E2').options, 'KK/E2')

    def test_accessory_group_refusals(self):
        for suffix in ('+', '+RC+RC', '+KK/RC', '+KK+E2', '+KK/E2+RC+RC'):
            with self.subTest(suffix=suffix), self.assertRaisesRegex(ValueError, 'p.94'):
                qh.catalogue('QHW25CA2R1600ZAP'+suffix)
        for code in ('QHW25CAZAH+KK/E2+RC', 'QHR25R1600H+KK+RC'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'p.94'):
                qh.catalogue(code)

    def test_length_bounds(self):
        for length in (100, 4000):
            self.assertEqual(qh.catalogue(f'QHW25CA2R{length}ZAP').length, length)
        for length in (99, 4001):
            code = f'QHW25CA2R{length}ZAP'
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'p.95'):
                qh.catalogue(code)

    def test_additional_table_coverage(self):
        import tomllib
        source = tomllib.loads((PATH.parent.parent/'sources.toml').read_text())
        dimensions = {r['key']: r for r in source['dimension']}
        for name, count in [('lubrication', 6), ('installation', 6), ('seals', 6), ('accessory-lengths', 11)]:
            rows = qh.read(name+'.csv')
            self.assertEqual(len(rows), count)
            for key, row in rows.items():
                for field, value in row.items():
                    if field in ('key', 'source', 'page', 'status'):
                        continue
                    self.assertGreater(float(value), 0)
                    citation = dimensions[f'{name}-{key}-{field}']
                    self.assertEqual((citation['source'], citation['page']), ([row['source']], row['page']))
            if name == 'accessory-lengths':
                for row in rows.values():
                    for option in ('SS', 'ZZ', 'DD', 'KK'):
                        self.assertGreaterEqual(float(row[option+'_max']), float(row[option]))


class DrawnStatusTests(unittest.TestCase):
    # The catalog draws no port depth and no block gap, and its flange relief is a slot, not a round pocket.
    APPROXIMATE = {'port_depth', 'pocket_ratio', 'block_gap'}

    def test_only_shapes_on_the_page_are_called_measured(self):
        import csv
        import tomllib
        folder = Path(qh.__file__).resolve().parent.parent
        with (folder / 'data/drawn.csv').open() as stream:
            rows = {row['key']: row['status'] for row in csv.DictReader(stream)}
        sources = tomllib.loads((folder / 'sources.toml').read_text())['dimension']
        ledger = {row['key'].removeprefix('drawn-'): row['status'] for row in sources
                  if str(row.get('key', '')).startswith('drawn-')}
        self.assertEqual(rows, ledger)
        self.assertEqual({key for key, status in rows.items() if status == 'approximate'}, self.APPROXIMATE)


class MatchedRailNumerals(unittest.TestCase):
    def test_every_numeral_gets_the_catalog_reason(self):
        import importlib
        checker = importlib.import_module('vendors.hiwin.qh.guideway.src.guideway')
        single = 'p.94 note 1: a single rail has no symbol, so the numeral I is not a code'
        reader = (PATH.parents[1]/'parametric/qh-guideway/generator.rhai').read_text()
        for numeral in ('II', 'III', 'IV', 'V', 'VI', 'X', 'XII'):
            with self.subTest(numeral=numeral), self.assertRaisesRegex(
                    ValueError, 'p.94 note 1: matched multi-rail axis sets are not modeled'):
                checker.parse('QHH25CA2R640ZAC'+numeral)
        with self.assertRaises(ValueError) as raised:
            checker.parse('QHH25CA2R640ZACI')
        self.assertEqual(str(raised.exception), single)
        self.assertIn(single, reader)


if __name__ == '__main__':
    unittest.main()
