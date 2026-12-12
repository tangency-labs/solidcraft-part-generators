"""Offline catalogue transcription and ordering grammar regression checks."""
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

    def test_assembly_and_rail(self):
        for size in qh.RAILS:
            self.assertEqual(qh.catalogue('HGR'+size+'R1600H').length, 1600)
            p = qh.catalogue('QHW'+size+'CA2R1600ZAP')
            self.assertEqual((p.kind, p.count), ('assembly', 2))

    def test_refusals_name_rules(self):
        for code in ('QHW15HAZAH', 'QHH25CBZAH', 'QHW25CAZBP', 'QHW35CAZAHM',
                     'QHW25CAZAH+KK/DD', 'HGR25R1600H+E2', 'QHW25CAZAH+RC'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'p[p]?\\.'):
                qh.catalogue(code)

    def test_no_proof_dependency(self):
        self.assertNotIn('pypdf', qh.__dict__)


class GrammarRegressionTests(unittest.TestCase):
    def test_printed_examples(self):
        p = qh.catalogue('QHW25CAE2R1600EZAPMII+KK/E2+RC')
        self.assertEqual(p.options, 'KK/E2+RC')
        self.assertEqual((p.axes, p.special, p.material), ('II', True, 'M'))
        self.assertEqual(qh.catalogue('QHW25CAEZAPM+KK/E2').options, 'KK/E2')
        self.assertEqual(qh.catalogue('HGR25R1600EPM+RC').options, 'RC')

    def test_accessory_group_refusals(self):
        for suffix in ('+', '+RC+RC', '+KK/RC', '+KK+E2', '+KK/E2+RC+RC'):
            with self.subTest(suffix=suffix), self.assertRaisesRegex(ValueError, 'p.94'):
                qh.catalogue('QHW25CA2R1600ZAP'+suffix)
        for code in ('QHW25CAZAH+KK/E2+RC', 'HGR25R1600H+KK+RC'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'p.94'):
                qh.catalogue(code)

    def test_length_bounds(self):
        for length in (100, 4000):
            self.assertEqual(qh.catalogue(f'HGR25R{length}H').length, length)
        for length in (99, 4001):
            for code in (f'HGR25R{length}H', f'QHW25CA2R{length}ZAP'):
                with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'p.95'):
                    qh.catalogue(code)

    def test_additional_table_coverage(self):
        import tomllib
        source = tomllib.loads((PATH.parent.parent/'sources.toml').read_text())
        dimensions = {r['id']: r for r in source['dimension']}
        for name, count in [('lubrication', 6), ('installation', 6), ('seals', 6), ('accessory-lengths', 11)]:
            rows = qh.read(name+'.csv')
            self.assertEqual(len(rows), count)
            for key, row in rows.items():
                for field, value in row.items():
                    if field in ('key', 'source', 'page'):
                        continue
                    self.assertGreater(float(value), 0)
                    citation = dimensions[f'{name}-{key}-{field}']
                    self.assertEqual((citation['source'], citation['page']), (row['source'], row['page']))
            if name == 'accessory-lengths':
                for row in rows.values():
                    for option in ('SS', 'ZZ', 'DD', 'KK'):
                        self.assertGreaterEqual(float(row[option+'_max']), float(row[option]))

    def test_codes_file(self):
        for line in (PATH.parent.parent/'codes.txt').read_text().splitlines():
            code = line.strip()
            if not code or code.startswith('#'):
                continue
            with self.subTest(code=code):
                if code.startswith('!'):
                    with self.assertRaises(ValueError):
                        qh.catalogue(code[1:])
                else:
                    qh.catalogue(code)
