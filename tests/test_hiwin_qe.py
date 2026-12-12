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

    def test_material_and_axis_fields(self):
        p = qe.parse('QEW15CA2U1000ZAPMIII+KK+RC')
        self.assertEqual((p.material, p.rail_mounting, p.rails_per_axis),
                         ('stainless steel', 'U', 3))
        self.assertEqual(qe.parse('QEH20CAZAC').rails_per_axis, 1)
        self.assertIsNone(qe.parse('QEH20CAZAC').rail_mounting)

    def test_checker_component_selection_and_mass_gap(self):
        import importlib
        check = importlib.import_module('vendors.hiwin.qe.guideway.src.check')
        for code in ('EGR15R1000C', 'QEH15CAZAC', 'QEH15CA2R1000ZAP'):
            part = qe.parse(code)
            selected = list(check.spec_rows(part))
            names = {r['dimension'] for r in selected}
            if part.kind == 'rail':
                self.assertEqual(names, check.RAIL_DIMENSIONS)
            elif part.kind == 'block':
                self.assertFalse(names & check.RAIL_DIMENSIONS)
            else:
                self.assertTrue(check.RAIL_DIMENSIONS <= names)
            # Even catalogue-exact injected values cannot turn mass into PASS.
            measured = {r['dimension']: float(r['value']) for r in selected}
            rows = check.evaluate(part, measured).rows
            for row in rows:
                if row[1] in check.MASS_DIMENSIONS:
                    self.assertEqual(row[0], 'GAP')
                    self.assertEqual(row[3], '-')
            missing = check.evaluate(part, {}).rows
            self.assertTrue(all(r[0] is False for r in missing
                                if r[1] not in check.MASS_DIMENSIONS))

    def test_protection_lengths_all_variants(self):
        import importlib
        check = importlib.import_module('vendors.hiwin.qe.guideway.src.check')
        self.assertEqual(len(qe.PROTECTION), 40)
        for key in qe.BLOCKS:
            for option in ('SS', 'ZZ', 'DD', 'KK'):
                suffix = '' if option == 'SS' else '+' + option
                part = qe.parse(key + 'ZAC' + suffix)
                selected = {r['dimension']: r for r in check.spec_rows(part)}
                self.assertEqual(selected['L']['source'], 'S114')
                self.assertEqual(selected['L_max']['page'], '114')
                self.assertEqual(selected['L']['value'], part.protection_spec['L'])
                self.assertGreater(float(selected['L_max']['value']),
                                   float(selected['L']['value']))
        part = qe.parse('QEH15CAZAC+KK')
        self.assertEqual(part.protection_spec['L'], '62.8')
        self.assertEqual(part.protection_spec['L_max'], '67.2')
        rail = qe.parse('EGR15R1000C')
        self.assertIsNone(rail.protection_spec)
        self.assertNotIn('L_max', {r['dimension'] for r in check.spec_rows(rail)})
