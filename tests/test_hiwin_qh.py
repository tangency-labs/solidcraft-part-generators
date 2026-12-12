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
