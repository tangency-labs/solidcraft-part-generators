"""Offline regression for the preserved EG catalogue and refusal list."""
import importlib.util
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIR = ROOT / 'vendors/hiwin/eg/guideway'
spec = importlib.util.spec_from_file_location('eg_catalogue_tests', DIR / 'src/catalogue.py')
eg = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = eg
spec.loader.exec_module(eg)


class EgCatalogue(unittest.TestCase):
    def test_codes(self):
        for line in (DIR / 'codes.txt').read_text().splitlines():
            code = line.split('#')[0].strip()
            if not code:
                continue
            with self.subTest(code=code):
                if code.startswith('!'):
                    with self.assertRaises(eg.CodeError):
                        eg.parse(code[1:])
                else:
                    part = eg.parse(code)
                    if part.kind != 'block':
                        self.assertAlmostEqual(part.rail_length, (part.holes-1)*part.rail['P']+2*part.end_distance)

    def test_no_fillets_to_overrun_edges(self):
        import json
        recipe = DIR / 'parametric/eg-guideway/eg-guideway.recipe.json'
        self.assertFalse(any('fillet' in c['command'] for c in json.loads(recipe.read_text())['commands']))

    def test_recipe_rows_match_all_accepted_codes(self):
        import json
        rows = {c['params']['name'] for c in json.loads(
            (DIR / 'parametric/eg-guideway/eg-guideway.recipe.json').read_text())['commands']
                if c['command'] == 'config.row'}
        codes = {line.split('#')[0].strip() for line in (DIR / 'codes.txt').read_text().splitlines()}
        self.assertEqual(rows, {c for c in codes if c and not c.startswith('!')})

    def test_check_never_echoes_an_unmeasured_dimension(self):
        import importlib
        from unittest.mock import patch
        name = 'eg_check_tests'
        package = type(sys)(name)
        package.__path__ = [str(DIR / 'src')]
        sys.modules[name] = package
        checker = importlib.import_module(name + '.check')
        with patch.object(checker, 'run_measure', return_value=[{'bodies': []}]):
            for code in ('EGR15R160', 'EGH20CA', 'EGW35SA', 'EGW15CBZAP'):
                with self.subTest(code=code):
                    rows = checker.check(eg.parse(code), None, None).rows
                    self.assertTrue(rows)
                    self.assertTrue(all(r[0] is False for r in rows))
                    self.assertTrue(any('mass' in r[1] for r in rows))

    def test_printed_masses_cover_every_size(self):
        from runtime.table import read_csv
        rows = read_csv(DIR / 'data/masses.csv')
        self.assertEqual({(r['series'], r['size']) for r in rows},
                         {(s, z) for s in ('EGH', 'EGW') for z in eg.SIZES})
        self.assertTrue(all(r['source'] == 'S15' and float(r['short_kg']) > 0 for r in rows))

    def test_proof_is_lazy_and_compares_rail_end_sections(self):
        import importlib
        from unittest.mock import patch
        name = 'eg_proof_tests'
        package = type(sys)(name)
        package.__path__ = [str(DIR / 'src')]
        sys.modules[name] = package
        with patch.dict(sys.modules, {'pypdf': None, 'pypdf.generic': None}):
            proof = importlib.import_module(name + '.proof')
            self.assertEqual(set(proof.DRAWINGS), set(eg.SIZES))
            spec = proof.drawing('EGR15R160')
            self.assertEqual((spec['plane'], spec['at'], spec['page']), ('x', 0, 60))
            with self.assertRaisesRegex(ValueError, 'Block end-view'):
                proof.drawing('EGH20CA')
