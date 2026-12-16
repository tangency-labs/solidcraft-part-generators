"""HG preserves the rail dimensions formerly accepted under QH."""
import csv
import importlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
HG = importlib.import_module('vendors.hiwin.hg.guideway.src.catalogue')
QH = importlib.import_module('vendors.hiwin.qh.guideway.src.catalogue')


class LegacyRails(unittest.TestCase):
    def test_legacy_rail_dimensions_and_acceptance(self):
        legacy = json.loads((ROOT/'tests/fixtures/hiwin-qh-hgr-legacy.json').read_text())
        with (ROOT/'vendors/hiwin/qh/guideway/data/rails.csv').open() as stream:
            qh_rows = {row['key']: row for row in csv.DictReader(stream)}
        for size, dimensions in legacy['rails'].items():
            for key, expected in dimensions.items():
                with self.subTest(size=size, dimension=key):
                    self.assertEqual(float(qh_rows[size][key]), expected)
                    self.assertEqual(HG.RAILS[size]['Es' if key == 'E' else key], expected)
            # Every modeled legacy length and accuracy, with the standard material.
            for length in range(100, 4001):
                if (length-2*dimensions['E']) % dimensions['P']:
                    continue
                for accuracy in ('C', 'H', 'P'):
                    for material in ('',):
                        code = f'HGR{size}R{length}{accuracy}{material}'
                        part = HG.parse(code)
                        self.assertEqual(part.end_distance, dimensions['E'])
                        self.assertEqual(part.holes, 1+(length-2*dimensions['E'])/dimensions['P'])
        for code in legacy['codes']:
            with self.subTest(code=code):
                self.assertEqual(HG.parse(code).kind, 'rail')
                with self.assertRaisesRegex(ValueError, 'HGR rail is made by hiwin.hg.guideway'):
                    QH.catalogue(code)
