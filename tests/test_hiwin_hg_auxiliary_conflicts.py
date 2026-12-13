"""Keep the incompatible printed end-screw locations reproducible."""
import csv
import importlib
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/hg/guideway'
parse = importlib.import_module('vendors.hiwin.hg.guideway.src.catalogue').parse


class AuxiliaryConflictTests(unittest.TestCase):
    def test_conflict_inventory_matches_independent_catalog_tables(self):
        with (ROOT/'data/auxiliary-conflicts.csv').open() as stream:
            recorded = {r['key']: r for r in csv.DictReader(stream)}
        expected = set()
        with (ROOT/'data/block-details.csv').open() as stream:
            for row in csv.DictReader(stream):
                b = parse(row['key']).block
                from_k1 = b['C']/2+float(row['K1'])
                from_k2 = b['L1']/2+float(row['K2'])
                if abs(from_k1-from_k2) <= .005:
                    continue
                expected.add(row['key'])
                saved = recorded[row['key']]
                self.assertAlmostEqual(float(saved['from_K1_mm']), from_k1)
                self.assertAlmostEqual(float(saved['from_K2_mm']), from_k2)
                self.assertAlmostEqual(float(saved['difference_mm']), from_k2-from_k1)
                self.assertEqual(saved['source'], row['source'])
                self.assertEqual(saved['page'], row['page'])
        self.assertEqual(set(recorded), expected)
        self.assertEqual(len(expected), 71)
