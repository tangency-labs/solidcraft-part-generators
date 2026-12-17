"""Missing assembly features must identify the particular block in CI reports."""
import importlib
import unittest
from unittest.mock import patch

from runtime.check import Rows

checker = importlib.import_module('vendors.hiwin.hg.guideway.src.check')


class InstanceRowsTests(unittest.TestCase):
    def test_missing_features_identify_every_assembly_block(self):
        part = checker.parse('HGH20CA2R1000ZAH')
        with patch.object(checker, 'run_measure', return_value=[{'bodies': []}]):
            rows = checker.check(part, 'unused', 'unused')
        for number in (1, 2):
            prefix = f'block {number} '
            for label in ('mounting hole count', 'mounting depth l axis count',
                          'channel boundary count', 'grease envelope count',
                          'end envelope count -1', 'end envelope count 1',
                          'K1 axis count -1', 'K2 axis count 1'):
                matches = [r for r in rows.rows if r[1] == prefix + label]
                self.assertEqual(len(matches), 1, prefix + label)
                self.assertIs(matches[0][0], False)
                self.assertEqual(matches[0][3], '0')
        self.assertFalse(any(r[1].startswith('block mounting') for r in rows.rows))

    def test_labeling_preserves_all_measurement_evidence(self):
        rows = Rows()
        rows.num('block C', 30, 31, .005, 'S7 p.38', 'Measured axes')
        rows.num('block 2 L1', 50, 50, .005, 'S7 p.38')
        original = list(rows.rows)
        checker.identify_block_rows(rows, 0, 2)
        for before, after in zip(original, rows.rows):
            self.assertEqual(before[0], after[0])
            self.assertEqual(before[2:], after[2:])
        self.assertEqual([r[1] for r in rows.rows], ['block 2 C', 'block 2 L1'])
