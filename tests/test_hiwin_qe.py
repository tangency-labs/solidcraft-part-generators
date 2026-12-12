"""Catalogue ledger and Python grammar; no optional PDF dependencies."""
import importlib.util
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('qe_catalogue',ROOT/'vendors/hiwin/qe/guideway/src/guideway.py')
qe = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = qe
spec.loader.exec_module(qe)

class QE(unittest.TestCase):
    def test_all_printed_variants(self):
        self.assertEqual(len(qe.BLOCKS),30)
        for key in qe.BLOCKS:
            self.assertEqual(qe.parse(key+'ZAC').block,key)

    def test_examples(self):
        for line in (ROOT/'vendors/hiwin/qe/guideway/codes.txt').read_text().splitlines():
            if line.startswith('!'):
                with self.assertRaises(ValueError): qe.parse(line[1:])
            else: qe.parse(line)

    def test_rules(self):
        for code in ['QEH15CAZBC','QEW25CAZACM','QEW25CAZAC+DD+KK',
                     'EGR15R1000SP','EGR15T1000C','QEW15CAEZAC']:
            with self.assertRaises(ValueError): qe.parse(code)

    def test_printed_relations(self):
        for r in qe.BLOCKS.values():
            self.assertAlmostEqual(float(r['W']),float(r['WR'])+2*float(r['N']))
            self.assertAlmostEqual(float(r['W']),float(r['B'])+2*float(r['B1']))

    def test_no_fillets_claimed(self):
        import json
        recipe = json.loads((ROOT/'vendors/hiwin/qe/guideway/parametric/qe-guideway/qe-guideway.recipe.json').read_text())
        self.assertFalse(any(c['command']=='sketch.fillet' for c in recipe['commands']))
