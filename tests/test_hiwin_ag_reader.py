"""AG field boundaries and catalog grammar; native reader execution awaits CI."""
import importlib
import unittest
from pathlib import Path
from runtime.fieldtemplate import load

ag = importlib.import_module('vendors.hiwin.ag.guideway.src.catalogue')
BASE = Path(__file__).resolve().parents[1] / 'vendors/hiwin/ag/guideway'


class AGReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = load(BASE / 'parametric/ag-guideway')

    def test_all_sizes_preloads_mountings_and_unequal_lengths(self):
        for model in ag.SIZES:
            for preload in ('Z0', 'ZA', 'ZB'):
                for xm in ('R', 'T'):
                    for ym in ('R', 'T'):
                        # 520 and 1000 obey both printed pitch families.
                        code = f'{model}2{xm}520/{ym}1000{preload}PIX'
                        with self.subTest(code=code):
                            _, f = self.template.match(code)
                            part = ag.parse_catalogue(code)
                            self.assertEqual(f['size'], model[2:4])
                            self.assertEqual(f['load_type'], model[4:])
                            self.assertEqual(f['block_count'], part.blocks)
                            self.assertEqual(f['x_length'], part.x_length)
                            self.assertEqual(f['y_length'], part.y_length)
                            self.assertEqual(f['x_mounting'], part.x_mounting)
                            self.assertEqual(f['y_mounting'], part.y_mounting)
                            self.assertEqual(f['preload'], part.preload)
                            self.assertEqual(f['matched_set'], 'IX')

    def test_special_and_options_reach_explicit_refusals(self):
        for code, field, value in (
            ('AG25HE2R1000/R1000Z0PII', 'special_block', 'E'),
            ('AG25H2R1000E/R1000Z0PII', 'special_x', 'E'),
            ('AG25H2R1000/R1000EZ0PII', 'special_y', 'E'),
            ('AG25H2R1000/R1000Z0PII+DD/E2+RC', 'options', 'DD/E2+RC'),
        ):
            with self.subTest(code=code):
                _, fields = self.template.match(code)
                self.assertEqual(fields[field], value)
                with self.assertRaisesRegex(ValueError, 'p.203'):
                    ag.parse_catalogue(code)

    def test_codes_file_catalog_acceptance(self):
        for line in (BASE / 'codes.txt').read_text().splitlines():
            if not line or line.startswith('#'):
                continue
            with self.subTest(code=line):
                if line.startswith('!'):
                    with self.assertRaises(ValueError):
                        ag.parse_catalogue(line[1:])
                else:
                    self.template.match(line)
                    ag.parse_catalogue(line)

    def test_required_axis_separator(self):
        self.assertIsNone(self.template.match('AG25H2R1000R1000Z0PII'))
