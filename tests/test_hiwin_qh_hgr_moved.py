"""QH 0.1.7 moved standalone HGR rails to hiwin.hg.guideway: no former QH HGR code may be lost."""
import csv
import importlib.util
from pathlib import Path
import re
import sys
import tomllib
import unittest

from runtime import fieldtemplate

ROOT = Path(__file__).resolve().parents[1]
QH = ROOT / 'vendors/hiwin/qh/guideway'
HG = ROOT / 'vendors/hiwin/hg/guideway'
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HG / 'src'))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


qh = load('qh_catalogue_moved', QH / 'src/catalogue.py')
hg = load('hg_catalogue_moved', HG / 'src/catalogue.py')

# Every HGR code in QH 0.1.6's codes.txt.
ACCEPTED_BEFORE = ['HGR15R1600C', 'HGR20R1600C', 'HGR25R1600C', 'HGR30R1640C', 'HGR35R1640C',
                   'HGR45R1620C', 'HGR15R100C', 'HGR25R4000H', 'HGR45R150C', 'HGR30R200P']
REFUSED_BEFORE = ['HGR25R1600H+E2', 'HGR25R1600H+ZZ', 'HGR25R99H', 'HGR25R4001H', 'HGR25R101C',
                  'HGR30R1600H', 'HGR25T1600H', 'HGR25R1600EH', 'HGR25R1600H+RC', 'HGR25R640C']
FORMER = ACCEPTED_BEFORE + REFUSED_BEFORE


class MovedHgrRailTests(unittest.TestCase):
    def test_every_former_accepted_code_resolves_in_hg(self):
        for code in ACCEPTED_BEFORE:
            with self.subTest(code=code):
                hg.parse(code)

    def test_qh_refuses_every_former_code_naming_hg_and_the_code(self):
        for code in FORMER:
            with self.subTest(code=code):
                with self.assertRaises(ValueError) as caught:
                    qh.catalogue(code)
                message = str(caught.exception)
                self.assertIn('hiwin.hg.guideway', message)
                self.assertIn(f'insert {code} with', message)

    def test_reader_refuses_hgr_with_the_same_message(self):
        rhai = (QH / 'parametric/qh-guideway/generator.rhai').read_text()
        self.assertIn('if code.starts_with("HGR") { invalid(moved_rail(code)); };', rhai)
        self.assertIn('"p.94: HGR rails moved to hiwin.hg.guideway in QH 0.1.7: insert " + code + '
                      '" with hiwin.hg.guideway (the same catalog rail)"', rhai)
        manifest = tomllib.loads((QH / 'parametric/qh-guideway/generator.toml').read_text())
        # Stored 0.1.6 designs keep series HGR; new codes are read only by HG.
        self.assertIn('HGR', manifest['parameters']['series']['values'])
        templates = fieldtemplate.load(QH / 'parametric/qh-guideway')
        for code in FORMER:
            with self.subTest(code=code):
                self.assertIsNone(templates.match(code))

    def test_codes_txt_lists_every_former_code_as_a_refusal(self):
        refused = {line[1:].split('#')[0].strip()
                   for line in (QH / 'codes.txt').read_text().splitlines() if line.startswith('!')}
        self.assertLessEqual(set(FORMER), refused)

    def test_search_routes_hgr_codes_to_hg_only(self):
        def pattern(folder):
            m = tomllib.loads((folder / 'generator.toml').read_text())['declares']['matches']
            return [re.compile(x['pattern'], re.I) for x in m]
        for code in ACCEPTED_BEFORE:
            with self.subTest(code=code):
                self.assertFalse(any(p.match(code) for p in pattern(QH)))
                self.assertTrue(any(p.match(code) for p in pattern(HG)))

    def test_hg_builds_the_same_catalog_rail(self):
        qh_rails = {r['key']: r for r in csv.DictReader((QH / 'data/rails.csv').open())}
        hg_rails = {r['size']: r for r in csv.DictReader((HG / 'data/rails.csv').open())}
        masses = {r['key']: r for r in csv.DictReader((HG / 'data/rail-masses.csv').open())}
        for size in {code[3:5] for code in ACCEPTED_BEFORE}:
            with self.subTest(size=size):
                a, b = qh_rails[size], hg_rails[size]
                for column in ('WR', 'HR', 'D', 'h', 'd', 'P'):
                    self.assertEqual(float(a[column]), float(b[column]), column)
                self.assertEqual(float(a['E']), float(b['Es']))
                self.assertEqual(float(a['rail_kg_m']), float(masses[f'HGR{size}R']['mass_kg_m']))


if __name__ == '__main__':
    unittest.main()
