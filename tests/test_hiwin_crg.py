"""Catalogue transcription and incomplete-envelope regression checks."""
import importlib.util
import json
import unittest
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/crg/guideway'
spec = importlib.util.spec_from_file_location('crg_catalogue', ROOT / 'src/guideway.py')
reader = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = reader
spec.loader.exec_module(reader)

class CRGTests(unittest.TestCase):
    def test_printed_sizes(self):
        self.assertEqual({r['size'] for r in reader.BLOCKS.values()}, {'15','20','25','30','35','45','55','65'})
        self.assertEqual(len(reader.BLOCKS), 43)
    def test_reader(self):
        for model in reader.BLOCKS:
            self.assertEqual(reader.parse(model+'ZAP+CS').model, model)
    def test_refusals(self):
        for code in ('CRGH15HAZAP+CS','CRGH20CAZBP+CS','CRGH20CAZASP+CS','CRGH20CAZAP+KK+CS'):
            with self.assertRaises(ValueError): reader.parse(code)
    def test_fillet_fit(self):
        recipe = json.loads((ROOT / 'parametric/crg-block/crg-block.recipe.json').read_text())
        # This envelope has no rounds; no pair can consume an edge.
        self.assertFalse(any(c['command'] == 'sketch.fillet' for c in recipe['commands']))
        for row in reader.BLOCKS.values():
            self.assertGreater(float(row['H']), float(row['H1']))

    def test_catalogue_family_limits(self):
        for family, count in [('CRGH', 15), ('CRGL', 13), ('CRGW', 15)]:
            self.assertEqual(sum(m.startswith(family) for m in reader.BLOCKS), count)
        for code in ('CRGL65CAZAP+CS', 'CRGW15HCZAP+CS', 'CRGW20CAZAP+CS'):
            with self.assertRaisesRegex(ValueError, 'not tabulated'):
                reader.parse(code)
        self.assertEqual(reader.BLOCKS['CRGL15CA']['tap_depth'], '5.5')
        self.assertEqual(reader.BLOCKS['CRGW65HC']['C1'], '82')
        self.assertEqual(reader.BLOCKS['CRGW65HC']['K1'], '72.3')

    def test_check_rows_and_missing_model(self):
        import types
        package = types.ModuleType('crg_check_test')
        package.__path__ = [str(ROOT / 'src')]
        sys.modules[package.__name__] = package
        from importlib import import_module
        check = import_module('crg_check_test.check')
        for model, spec in reader.BLOCKS.items():
            part = reader.parse(model+'ZAP+CS')
            measurement = {'bodies': [{'bbox': {'min': [0, -float(spec['W'])/2, float(spec['H1'])],
                                               'max': [float(spec['L']), float(spec['W'])/2, float(spec['H'])]}}]}
            result = check.evaluate(part, measurement).rows
            self.assertFalse(any(r[0] is False for r in result), model)
            gaps = {r[1] for r in result if r[0] == 'GAP'}
            self.assertIn('block mass kg', gaps)
            for key in ('B', 'C', 'nominal_M', 'C1', 'T1', 'tap_depth'):
                if spec.get(key): self.assertIn(key, gaps)
            missing = check.evaluate(part, {}).rows
            self.assertTrue(any(r[0] is False for r in missing), model)
            broken = {'bodies': [{'bbox': {'min': [0, 0, 0], 'max': [1, 1, 1]}}]}
            self.assertTrue(any(r[0] is False for r in check.evaluate(part, broken).rows))

    def test_refusal_rules(self):
        for code, rule in [('CRGH20CAZBP+CS', 'ZB preload'),
                           ('CRGH20CAZASP+CS', 'SP/UP accuracy'),
                           ('CRGR25R1240P+CS', 'rail recipe'),
                           ('CRGW35CC2R1640ZAPII+CS', 'assembly recipe'),
                           ('CRGH20CAEZAP+CS', 'special block')]:
            with self.assertRaisesRegex(ValueError, rule):
                reader.parse(code)

    def test_code_samples(self):
        for line in (ROOT / 'codes.txt').read_text().splitlines():
            code = line.strip()
            if not code or code.startswith('#'): continue
            if code.startswith('!'):
                with self.assertRaises(ValueError, msg=code): reader.parse(code[1:])
            else:
                self.assertEqual(reader.parse(code).code, code)
