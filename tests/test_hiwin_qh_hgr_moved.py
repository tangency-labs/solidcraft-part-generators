"""QH 0.1.7: new HGR rails go to hiwin.hg.guideway; no HGR rail a design already holds may change."""
import csv
import hashlib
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
# sha256 of qh-guideway.recipe.json in QH 0.1.6 (main f5d9664a).
QH_016_RECIPE_SHA256 = 'c4ab407a1b46765f08a65a8dde20f49c90188b4f57942ef8dd2307f0dfc4d66a'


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

    def test_new_hgr_inserts_go_to_hg_only(self):
        manifest = tomllib.loads((QH / 'parametric/qh-guideway/generator.toml').read_text())
        # The series parameter keeps HGR for rails designs already hold; the template reads only QH.
        self.assertIn('HGR', manifest['parameters']['series']['values'])
        templates = fieldtemplate.load(QH / 'parametric/qh-guideway')
        for code in FORMER:
            with self.subTest(code=code):
                self.assertIsNone(templates.match(code))

    def test_existing_hgr_rail_rebuilds_as_in_0_1_6(self):
        # A link rebuilds from its stored row and parameters through the model (SolidCraft
        # docs/formats/generator.md section 4): with relief_extension at its only value, 1, the
        # 0.1.7 model is byte-identical to QH 0.1.6's, so an HGR rail rebuilds unchanged.
        recipe = (QH / 'parametric/qh-guideway/qh-guideway.recipe.json').read_text()
        manifest = tomllib.loads((QH / 'parametric/qh-guideway/generator.toml').read_text())
        self.assertEqual((manifest['parameters']['relief_extension']['min'],
                          manifest['parameters']['relief_extension']['max']), (1, 1))
        at_default = '\n'.join(line for line in recipe.split('\n')
                               if '"name": "relief_extension"' not in line
                               and '"name": "shape_revision"' not in line)
        # 0.2.0: a held rail keeps shape revision 1 (it has no block ports either way).
        at_default = at_default.replace('if(ge(shape_revision, 2), -cap_half-2 mm, cap_half-2)', 'cap_half-2')
        # 0.2.1: at revision 1 the right side of a block steps in as before.
        at_default = at_default.replace('if(ge(shape_revision, 2), -block_w/2, -block_w/2+notch_in)', '-block_w/2+notch_in').replace(
            'if(ge(shape_revision, 2), (h1+block_h-t_step)/2, block_h-t_step)', 'block_h-t_step')
        at_default = at_default.replace('h1-relief_extension', 'h1-1').replace(
            '(body_top-body_bot)*relief_extension/', '(body_top-body_bot)/')
        self.assertEqual(hashlib.sha256(at_default.encode()).hexdigest(), QH_016_RECIPE_SHA256)

    def test_reader_reads_hgr_rails_the_0_1_6_way(self):
        def functions(source):
            source = re.sub(r'^\s*//.*\n', '', source, flags=re.M).replace('HGR/QHR rail', 'QHR rail')
            return {m.group(1): m.group(0) for m in re.finditer(r'^fn (\w+)\(.*?^}', source, re.S | re.M)}
        old = functions((ROOT / 'tests/fixtures/hiwin-qh-0.1.6-generator.rhai').read_text())
        new = functions((QH / 'parametric/qh-guideway/generator.rhai').read_text())
        self.assertEqual(set(old), set(new))
        for name in old:
            with self.subTest(function=name):
                if name in ('square_params', 'flange_params'):
                    # Block reliefs only: the parameter set to 1, the literal 0.1.6 used.
                    self.assertEqual(new[name].replace('    params.relief_extension = "1";\n', ''), old[name])
                elif name == 'build':
                    # 0.2.0 passes the newest shape revision for blocks only, never for a rail.
                    block = new[name][new[name].index('        params.shape_revision'):new[name].index('        if order.kind == "block"')]
                    self.assertEqual(new[name].replace(block, ''), old[name])
                elif name == 'resolve':
                    # 0.1.8 refuses new QHR codes before anything else is read.
                    refusal = new[name][new[name].index('    if code.starts_with("QHR")'):new[name].index('    let groups')]
                    self.assertEqual(new[name].replace(refusal, ''), old[name])
                elif name == 'fields':
                    # 0.1.8 reads a held QHR rail as the HGR code of the same rail.
                    self.assertEqual(new[name].replace(' || code.starts_with("QHR")', ''), old[name])
                elif name == 'read_assembly':
                    # 0.1.9 reads every matched-rail numeral (p.94 note 1); an HGR rail has none.
                    start = new[name].index('    if tail == "I" {')
                    end = new[name].index('    if tail != "" { invalid(rule); };')
                    held = '    if tail == "II" || tail == "III" || tail == "IV" { order.axes = tail; tail = ""; };\n'
                    self.assertEqual(new[name][:start] + held + new[name][end:], old[name])
                else:
                    self.assertEqual(new[name].replace('expected a QHH or QHW block with', 'expected QHH/QHW block or QHR rail with'), old[name])
        self.assertIn('base.starts_with("HGR") || base.starts_with("QHR")', new['read_base'])
        for code in ACCEPTED_BEFORE:
            with self.subTest(code=code):
                hg.parse(code)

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
