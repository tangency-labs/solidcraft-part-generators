"""Clean-room CG table and ordering-rule regressions; no PDF dependency."""
import importlib.util
import sys
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / 'vendors/hiwin/cg/guideway/src/guideway.py'
spec = importlib.util.spec_from_file_location('hiwin_cg_rules', PATH)
cg = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cg
spec.loader.exec_module(cg)


class CGRules(unittest.TestCase):
    def test_published_rows(self):
        self.assertEqual(len(cg.BLOCKS), 42)
        for name, row in cg.BLOCKS.items():
            self.assertEqual(row['source'], 'CG'+row['page'])
            self.assertAlmostEqual(float(row['W']), float(row['WR'])+2*float(row['N']))
            self.assertAlmostEqual(float(row['W']), float(row['B'])+2*float(row['B1']))
            self.assertGreater(float(row['D']),float(row['d']))
            self.assertLess(float(row['h']),float(row['HR']))
            self.assertGreater(float(row['L']),float(row['L1']))

    def test_all_blocks(self):
        for model in cg.BLOCKS:
            self.assertEqual(cg.parse(model+'Z0C').model, model)
            self.assertEqual(cg.parse(model+'1R'+('570' if '45' in model else '280')+'ZBP').kind,'assembly')

    def test_rails(self):
        for size in cg.SIZES:
            length=570 if size==45 else 280
            for mounting in ('R','T'):
                p=cg.parse(f'CGR{size}{mounting}{length}P')
                pitch,end,n=cg.rail_pattern(size,p.length)
                self.assertEqual((n-1)*pitch+2*end,length)

    def test_refusals(self):
        for code in ('CGL20CAZ0C','CGH15HAZ0C','CGH25CAZBC','CGH25CAZ0SP','CGR25R281P','CGR25R4060C','CGH25CA0R280Z0C','CGH25CAZ0C+RC','CGR25R280P+DD'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError,'p\\.|pp\\.'):
                cg.parse(code)
