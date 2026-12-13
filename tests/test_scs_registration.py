"""Registration and measurement dispatch without running SolidCraft."""
from pathlib import Path
import unittest
from unittest.mock import patch
from vendors.misumi.scs.collar.src.collar import parse
from vendors.misumi.scs.collar.src.check import check
from runtime.check import GAP

ROOT = Path(__file__).resolve().parents[1] / 'vendors/misumi/scs/collar'


class Registration(unittest.TestCase):
    def test_every_listed_code_has_independent_selection(self):
        for code in ROOT.joinpath('codes.txt').read_text().splitlines():
            with self.subTest(code=code):
                if code.startswith('!'):
                    with self.assertRaises(ValueError):
                        parse(code[1:])
                else:
                    self.assertTrue(parse(code).spec['source'].startswith('US'))

    def test_probe_mismatch_fails_and_absent_probes_are_gaps(self):
        part = parse('SCS10-10')
        measurement = {'bodies': [{'closed': True,
                        'bbox': {'min': [-15, -15, 0], 'max': [15, 15, 99]}}]}
        with patch('vendors.misumi.scs.collar.src.check.run_measure',
                   return_value=[measurement, {'faces': []}]):
            rows = check(part, 'unused', 'unused').rows
        width = next(r for r in rows if r[1] == 'B')
        self.assertIs(width[0], False)
        self.assertEqual(next(r for r in rows if r[1] == 'D')[0], GAP)
        self.assertTrue(next(r for r in rows if r[1] == 'inserted closed bodies')[0])
