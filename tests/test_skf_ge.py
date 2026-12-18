"""SKF GE radial spherical plain bearings: the printed values, the check, the recipe rows, the code reader."""
import csv
import dataclasses
import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/skf/ge/radial-bearing'
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('skf_ge_catalogue', GEN / 'src/catalogue.py')
cat = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cat
spec.loader.exec_module(cat)


def load_check():
    from runtime import registry
    generator = [g for g in registry.generators() if g.id == 'skf.ge.radial-bearing'][0]
    return generator.module('check')


def reader(code):
    """Mirror the generator.rhai reader from its generated tables only: (part number, row key)."""
    from runtime import fieldtemplate
    from runtime.table import read_csv
    pkg = GEN / 'parametric/radial-bearing'
    match = fieldtemplate.load(pkg).match(code)
    if match is None:
        raise ValueError('no template matches')
    f = match[1]
    suffix, size = f['suffix'], str(f['size'])
    bearings = {r['key']: r for r in read_csv(pkg / 'tables/bearings.csv')}
    kinds = {r['key']: r for r in read_csv(pkg / 'tables/types.csv')}
    key = f'GE{size}{suffix}'
    if key not in bearings:
        raise ValueError(f"{key}: {size} is not a listed {suffix} size (SKF catalog p.{kinds[suffix]['page']}); listed: {kinds[suffix]['listed']}")
    return key, key


def python(code):
    p = cat.parse(code)
    return p.code, p.key


def measurement(part):
    """What inspect.measure and model.faces report for a bearing built to `part`'s numbers."""
    x0 = (part.B - part.C) / 2
    faces = [{'cylinder': {'radius': part.d / 2, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}},
             {'cylinder': {'radius': part.D / 2, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}},
             {'plane_normal': [1, 0, 0], 'centroid': [x0, 0, 0]},
             {'plane_normal': [1, 0, 0], 'centroid': [x0 + part.C, 0, 0]}]
    inner = {'closed': True, 'bbox': {'min': [0, -part.sphere_radius, -part.sphere_radius], 'max': [part.B, part.sphere_radius, part.sphere_radius]}}
    outer = {'closed': True, 'bbox': {'min': [x0, -part.D / 2, -part.D / 2], 'max': [x0 + part.C, part.D / 2, part.D / 2]}}
    return {'bodies': [inner, outer]}, faces


class PrintedValues(unittest.TestCase):
    def test_drawing_values(self):
        """Pinned to the printed tables: key -> (d, D, B, C, tilt angle)."""
        printed = {'GE4E': (4, 12, 5, 3, 16), 'GE5E': (5, 14, 6, 4, 13), 'GE6E': (6, 14, 6, 4, 13), 'GE8E': (8, 16, 8, 5, 15),
                   'GE12E': (12, 22, 10, 7, 10), 'GE15ES': (15, 26, 12, 9, 8), 'GE25ES': (25, 42, 20, 16, 7),
                   'GE40ES': (40, 62, 28, 22, 7), 'GE4C': (4, 12, 5, 3, 16), 'GE6C': (6, 14, 6, 4, 13),
                   'GE30C': (30, 47, 22, 18, 6), 'GE35CJ2': (35, 55, 25, 20, 6), 'GE60CJ2': (60, 90, 44, 36, 6)}
        for key, values in printed.items():
            row = cat.BEARINGS[key]
            self.assertEqual((row['d'], row['D'], row['B'], row['C'], row['a']), values, key)

    def test_loads_and_mass_as_printed(self):
        """Decimal commas of the catalog are decimal points in the data."""
        self.assertEqual((cat.BEARINGS['GE5E']['dyn'], cat.BEARINGS['GE5E']['stat'], cat.BEARINGS['GE5E']['mass']), (3.4, 17, 0.004))
        self.assertEqual((cat.BEARINGS['GE6C']['dyn'], cat.BEARINGS['GE6C']['stat']), (3.6, 9))
        self.assertEqual(cat.BEARINGS['GE60CJ2']['mass'], 1.1)

    def test_counts(self):
        counts = {}
        for row in cat.BEARINGS.values():
            counts[row['suffix']] = counts.get(row['suffix'], 0) + 1
        self.assertEqual(counts, {'E': 6, 'ES': 7, 'C': 10, 'CJ2': 5})

    def test_every_row_is_plausible(self):
        """Rings have a wall, the outer ring is narrower than the inner ring, and the sphere sits inside the outer ring."""
        for key, r in cat.BEARINGS.items():
            self.assertLess(r['d'], r['D'], key)
            self.assertLess(r['C'], r['B'], key)
            p = cat.parse(key)
            rs = p.sphere_radius
            end_inner = (rs * rs - (p.B / 2) ** 2) ** 0.5
            end_outer = (rs * rs - (p.C / 2) ** 2) ** 0.5
            self.assertGreater(end_inner, p.d / 2, key)
            self.assertLess(end_outer, p.D / 2, key)
            self.assertLess(2 * rs, p.D, key)

    def test_the_voron_size(self):
        p = cat.parse('GE5E')
        self.assertEqual((p.d, p.D, p.B, p.C), (5, 14, 6, 4))
        for code in ('GE5C', 'GE7E', 'GE15E', 'GE35C', 'GE65CJ2'):
            with self.assertRaises(ValueError, msg=code):
                cat.parse(code)


class SpecCheck(unittest.TestCase):
    def test_a_built_bearing_passes(self):
        check = load_check()
        for code in ('GE5E', 'GE12E', 'GE15ES', 'GE6C', 'GE35CJ2'):
            part = cat.parse(code)
            rows = check.evaluate(part, *measurement(part))
            failed = [r for r in rows.rows if r[0] is False]
            self.assertEqual(failed, [], code)

    def test_a_wrong_value_is_caught(self):
        """A bearing built to a deliberately wrong table value fails the check against the printed value."""
        check = load_check()
        part = cat.parse('GE5E')
        for field, wrong in (('d', 6), ('D', 15), ('B', 7), ('C', 5)):
            bad = dataclasses.replace(part, **{field: wrong})
            rows = check.evaluate(part, *measurement(bad))
            self.assertTrue([r for r in rows.rows if r[0] is False], field)


class Recipes(unittest.TestCase):
    @staticmethod
    def g(value):
        return ('%.4f' % float(value)).rstrip('0').rstrip('.')

    def rows(self):
        commands = json.loads((GEN / 'parametric/radial-bearing/radial-bearing.recipe.json').read_text())['commands']
        return {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}

    def test_recipe_rows_match_data(self):
        want = {r['key']: {'param:bore_d': self.g(r['d']), 'param:outer_d': self.g(r['D']), 'param:width_b': self.g(r['B']),
                           'param:width_c': self.g(r['C'])} for r in csv.DictReader((GEN / 'data/bearings.csv').open())}
        self.assertEqual(self.rows(), want)

    def test_a_wrong_recipe_value_differs(self):
        rows = self.rows()
        self.assertEqual(rows['GE5E']['param:width_c'], '4')
        rows['GE5E']['param:width_c'] = '5'
        self.assertNotEqual(rows['GE5E']['param:width_c'], self.g(cat.BEARINGS['GE5E']['C']))

    def test_tables_follow_data(self):
        import subprocess
        done = subprocess.run([str(ROOT / 'tools/tables'), '--check', str(GEN)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


class Reader(unittest.TestCase):
    def test_reader_matches_parser(self):
        """Every suffix with every size 1 to 99: the same part, or the same refusal."""
        for suffix in ('E', 'ES', 'C', 'CJ2'):
            for n in range(1, 100):
                code = f'GE{n}{suffix}'
                try:
                    want = ('ok', reader(code))
                except ValueError as error:
                    want = ('refused', str(error))
                try:
                    got = ('ok', python(code))
                except ValueError as error:
                    got = ('refused', str(error))
                self.assertEqual(want, got, code)

    def test_lower_case_is_the_same_part(self):
        self.assertEqual(python('ge5e'), python('GE5E'))
        self.assertEqual(python('ge35cj2'), python('GE35CJ2'))


if __name__ == '__main__':
    unittest.main()
