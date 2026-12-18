"""MISUMI LMU and LMUW standard linear bushings: the printed values, the check, the recipe rows, the code reader."""
import csv
import dataclasses
import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/misumi/lmu/linear-bushing'
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('misumi_lmu_catalogue', GEN / 'src/catalogue.py')
cat = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cat
spec.loader.exec_module(cat)

PKG = GEN / 'parametric/linear-bushing'


def load_check():
    from runtime import registry
    generator = [g for g in registry.generators() if g.id == 'misumi.lmu.linear-bushing'][0]
    return generator.module('check')


def reader(code):
    """Mirror the generator.rhai reader from its generated tables only: (part number, row key)."""
    from runtime import fieldtemplate
    from runtime.table import read_csv
    match = fieldtemplate.load(PKG).match(code)
    if match is None:
        raise ValueError('no template matches')
    f = match[1]
    typ, size = f['part_type'], str(f['shaft_dia'])
    bushings = {r['key']: r for r in read_csv(PKG / 'tables/bushings.csv')}
    kinds = {r['key']: r for r in read_csv(PKG / 'tables/types.csv')}
    key = typ + size
    if key not in bushings:
        raise ValueError(f"{typ}{size}: {size} mm is not a listed {typ} shaft diameter (2019 US catalog p.{kinds[typ]['page']}); "
                         f"listed: {kinds[typ]['listed']}")
    return f'{typ}{size}', key


def python(code):
    p = cat.parse(code)
    return p.code, p.key


def measurement(part):
    """What inspect.measure and model.faces report for a bushing built to `part`'s numbers."""
    faces = [{'cylinder': {'radius': part.dr / 2, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}},
             {'cylinder': {'radius': part.D / 2, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}}]
    body = {'closed': True, 'bbox': {'min': [0, -part.D / 2, -part.D / 2], 'max': [part.L, part.D / 2, part.D / 2]}}
    return {'bodies': [body]}, faces


class PrintedValues(unittest.TestCase):
    def test_drawing_values(self):
        """Pinned to the printed tables: key -> (dr, D, L)."""
        printed = {'LMU3': (3, 7, 10), 'LMU4': (4, 8, 12), 'LMU5': (5, 10, 15), 'LMU6': (6, 12, 19), 'LMU8': (8, 15, 24),
                   'LMU10': (10, 19, 29), 'LMU12': (12, 21, 30), 'LMU13': (13, 23, 32), 'LMU16': (16, 28, 37),
                   'LMU20': (20, 32, 42), 'LMU25': (25, 40, 59), 'LMU30': (30, 45, 64), 'LMU35': (35, 52, 70),
                   'LMU40': (40, 60, 80), 'LMU50': (50, 80, 100),
                   'LMUW3': (3, 7, 19), 'LMUW4': (4, 8, 23), 'LMUW5': (5, 10, 28), 'LMUW6': (6, 12, 35), 'LMUW8': (8, 15, 45),
                   'LMUW10': (10, 19, 55), 'LMUW12': (12, 21, 57), 'LMUW13': (13, 23, 61), 'LMUW16': (16, 28, 70),
                   'LMUW20': (20, 32, 80), 'LMUW25': (25, 40, 112), 'LMUW30': (30, 45, 123), 'LMUW35': (35, 52, 135),
                   'LMUW40': (40, 60, 151), 'LMUW50': (50, 80, 192)}
        self.assertEqual(sorted(cat.BUSHINGS), sorted(printed))
        for key, values in printed.items():
            row = cat.BUSHINGS[key]
            self.assertEqual((row['dr'], row['D'], row['L']), values, key)

    def test_double_is_longer_than_single(self):
        for dr in (3, 4, 5, 6, 8, 10, 12, 13, 16, 20, 25, 30, 35, 40, 50):
            single, double = cat.BUSHINGS[f'LMU{dr}'], cat.BUSHINGS[f'LMUW{dr}']
            self.assertEqual(single['D'], double['D'], dr)
            self.assertGreater(double['L'], single['L'], dr)

    def test_voron_row(self):
        """LM8LUU (8 x 15 x 45) is the double bushing LMUW8; LM8UU (8 x 15 x 24) the single LMU8."""
        p = cat.parse('LMUW8')
        self.assertEqual((p.dr, p.D, p.L), (8, 15, 45))
        p = cat.parse('LMU8')
        self.assertEqual((p.dr, p.D, p.L), (8, 15, 24))
        for code in ('LMU7', 'LMUW14', 'LMU60', 'LMU-N8', 'LM8LUU'):
            with self.assertRaises(ValueError, msg=code):
                cat.parse(code)


class SpecCheck(unittest.TestCase):
    def test_a_built_bushing_passes(self):
        check = load_check()
        for code in ('LMU8', 'LMUW8', 'LMUW50'):
            part = cat.parse(code)
            rows = check.evaluate(part, *measurement(part))
            self.assertEqual([r for r in rows.rows if r[0] is False], [], code)

    def test_a_wrong_value_is_caught(self):
        check = load_check()
        part = cat.parse('LMUW8')
        for field, wrong in (('dr', 9), ('D', 16), ('L', 24)):
            bad = dataclasses.replace(part, **{field: wrong})
            rows = check.evaluate(part, *measurement(bad))
            self.assertTrue([r for r in rows.rows if r[0] is False], field)


class Recipes(unittest.TestCase):
    @staticmethod
    def g(value):
        return ('%.4f' % float(value)).rstrip('0').rstrip('.')

    def rows(self):
        commands = json.loads((PKG / 'linear-bushing.recipe.json').read_text())['commands']
        return {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}

    def test_recipe_rows_match_data(self):
        want = {r['key']: {'param:bore_d': self.g(r['dr']), 'param:outer_d': self.g(r['D']), 'param:length': self.g(r['L'])}
                for r in csv.DictReader((GEN / 'data/bushings.csv').open())}
        self.assertEqual(self.rows(), want)

    def test_a_wrong_recipe_value_differs(self):
        rows = self.rows()
        self.assertEqual(rows['LMUW8']['param:length'], '45')
        rows['LMUW8']['param:length'] = '24'
        self.assertNotEqual(rows['LMUW8']['param:length'], self.g(cat.BUSHINGS['LMUW8']['L']))

    def test_tables_follow_data(self):
        import subprocess
        done = subprocess.run([str(ROOT / 'tools/tables'), '--check', str(GEN)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


class Reader(unittest.TestCase):
    def test_reader_matches_parser(self):
        """Both types, shaft diameters 1 to 99: the same part, or the same refusal."""
        for typ in ('LMU', 'LMUW'):
            for size in range(1, 100):
                code = f'{typ}{size}'
                try:
                    want = ('ok', reader(code))
                except ValueError as error:
                    want = ('refused', str(error))
                try:
                    got = ('ok', python(code))
                except ValueError as error:
                    got = ('refused', str(error))
                self.assertEqual(want, got, code)

    def test_codes_file(self):
        for line in (GEN / 'codes.txt').read_text().splitlines():
            text, _, why = line.partition('#')
            text = text.strip()
            if not text:
                continue
            code = text.lstrip('!')
            if text.startswith('!'):
                with self.assertRaises(ValueError, msg=text) as refused:
                    cat.parse(code)
                self.assertEqual(str(refused.exception), why.strip(), text)
                with self.assertRaises(ValueError) as refused:
                    reader(code)
                self.assertEqual(str(refused.exception), why.strip(), text)
            else:
                self.assertEqual(python(code), reader(code), text)

    def test_codes_stay_ours(self):
        from runtime import registry
        for code in ('LMU8', 'LMUW8', 'LMUW50'):
            self.assertEqual(registry.find(code).id, 'misumi.lmu.linear-bushing', code)

    def test_voron_row_has_a_code(self):
        lines = {l.split('#')[0].strip() for l in (GEN / 'codes.txt').read_text().splitlines()}
        self.assertIn('LMUW8', lines)


if __name__ == '__main__':
    unittest.main()
