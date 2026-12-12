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


class CGChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('hiwin_cg_check', PATH.with_name('check.py'))
        cls.checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.checker)

    def test_all_printed_block_labels_have_rows(self):
        for model, source in cg.BLOCKS.items():
            part = cg.parse(model+'Z0C')
            requirements = list(self.checker.requirements(part))
            self.assertEqual({name for name, _, _ in requirements},
                             {'block.'+k for k in self.checker.BLOCK_LABELS if source.get(k)})
            self.assertTrue(all('p.'+source['page'] in citation for _, _, citation in requirements))

    def test_missing_measurements_fail_and_mass_is_gap(self):
        from runtime.check import GAP
        for code in ('CGH25CAZ0C', 'CGR25R280P', 'CGW25CC1T280ZAP'):
            part = cg.parse(code)
            rows = self.checker.evaluate(part, {}).rows
            self.assertTrue(all(row[0] is False for row in rows if row[0] != GAP))
            self.assertEqual(sum(row[0] == GAP for row in rows), 2 if part.kind == 'assembly' else 1)

    def test_supplied_measurement_changes_result(self):
        part = cg.parse('CGH25CAZ0C')
        rows = self.checker.evaluate(part, {'block.W': -1}).rows
        width = next(row for row in rows if row[1] == 'block.W')
        self.assertIs(width[0], False)
        self.assertEqual(width[3], '-1.0000')

    def test_bottom_rail_uses_page_149(self):
        part = cg.parse('CGR25T280P')
        specs = {name: (value, source) for name, value, source in self.checker.requirements(part)}
        self.assertEqual(specs['rail.depth'], (12, 'CG149 p.149'))
        self.assertNotIn('rail.D', specs)

    def test_length_maxima_and_unknown_size(self):
        for size, maximum in ((15,4000),(20,4000),(25,4000),(30,3960),(35,3960),(45,3930)):
            cg.rail_pattern(size, maximum)
            with self.assertRaises(ValueError):
                cg.rail_pattern(size, maximum+float(cg.LENGTHS[size]['P']))
        with self.assertRaisesRegex(ValueError, 'p.144'):
            cg.rail_pattern(12, 280)

    def test_matched_set_is_preserved(self):
        part = cg.parse('CGH25CA2R280ZAPII+CS')
        self.assertEqual(part.matched_set, 'II')
        self.assertEqual(part.options, ('CS',))
        self.assertEqual(part.count, 2)

    def test_special_parts_explain_drawing_requirement(self):
        for code in ('CGH25CAE2R1600EZAPII+DD+CS', 'CGH25CAEZAP+DD', 'CGR25R1200EP+CS'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'special E.*drawing'):
                cg.parse(code)
