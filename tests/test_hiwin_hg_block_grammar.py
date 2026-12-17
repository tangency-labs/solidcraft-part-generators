"""Catalog field properties and the expected reader results CI can reuse."""
import importlib
import json
from pathlib import Path
import unittest

HG = importlib.import_module('vendors.hiwin.hg.guideway.src.catalogue')
ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT/'tests/fixtures/hiwin-hg-grammar.json'


class BlockGrammarTests(unittest.TestCase):
    def test_valid_fixture(self):
        cases = json.loads(FIXTURE.read_text())['valid']
        self.assertGreaterEqual(len(cases), 2000)
        self.assertEqual(len(cases), len({c['code'] for c in cases}))
        for case in cases:
            with self.subTest(code=case['code']):
                part = HG.parse(case['code'])
                for key, value in case.items():
                    if not key.startswith('reader_'):
                        self.assertEqual(getattr(part, key), value)
                topology = ('set'+part.rail_mount if part.kind=='set' else 'block') + ('F' if part.series=='HGW' else 'S')
                self.assertEqual(case['reader_configuration'], topology)
                self.assertEqual(case['reader_fields'], dict(preload_code=part.preload or 'NONE', accuracy_code=part.precision or 'NONE', material_code=part.material, accessory_code=part.options or 'NONE'))

    def test_invalid_fixture(self):
        cases = json.loads(FIXTURE.read_text())['invalid']
        self.assertGreaterEqual(len(cases), 500)
        self.assertEqual(len(cases), len({c['code'] for c in cases}))
        for case in cases:
            with self.subTest(code=case['code']), self.assertRaisesRegex(HG.CodeError, case['rule']):
                HG.parse(case['code'])

    def test_reader_does_not_lookup_codes(self):
        reader = (ROOT/'vendors/hiwin/hg/guideway/parametric/hg-guideway/generator.rhai').read_text()
        self.assertNotIn('table("codes"', reader)
        for field in ('preload_code', 'accuracy_code', 'material_code', 'accessory_code', 'block_count'):
            self.assertIn(field, reader)

    def test_fixture_field_coverage_is_in_ci_samples(self):
        sample_path = ROOT/'vendors/hiwin/hg/guideway/codes.txt'
        samples = [HG.parse(c) for line in sample_path.read_text().splitlines()
                   if (c := line.split('#')[0].strip()) and not c.startswith('!')]
        for field in ('series', 'load', 'mount', 'rail_mount', 'preload', 'precision', 'material', 'options'):
            fixture_values = {getattr(HG.parse(c['code']), field) for c in json.loads(FIXTURE.read_text())['valid']}
            sample_values = {getattr(p, field) for p in samples}
            self.assertTrue(fixture_values <= sample_values, (field, fixture_values - sample_values))
