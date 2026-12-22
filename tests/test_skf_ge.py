"""SKF GE radial spherical plain bearings: the printed values, the check, the recipe rows, the code reader."""
import csv
import dataclasses
import importlib.util
import itertools
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/skf/ge/radial-bearing'
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader

spec = importlib.util.spec_from_file_location('skf_ge_catalogue', GEN / 'src/catalogue.py')
cat = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cat
spec.loader.exec_module(cat)


def load_check():
    from runtime import registry
    generator = [g for g in registry.generators() if g.id == 'skf.ge.radial-bearing'][0]
    return generator.module('check')


def reader(code):
    """Run the design's own generator.rhai (tests/rhai_reader.py): (part number, row key)."""
    got = rhai_reader.readers(GEN)['radial-bearing'].parse(code)
    if got is None:
        raise ValueError('no template matches')
    reply, refusal = got
    if refusal is not None:
        raise ValueError(refusal)
    return reply['properties']['part_number'], reply['configuration']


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

    def test_sphere_diameter_as_printed(self):
        """dk is printed on the right-hand pages: p.105 for GE .. E and GE .. ES, p.133 for GE .. C and GE .. CJ2."""
        steel = {4: 8, 5: 10, 6: 10, 8: 13, 10: 16, 12: 18, 15: 22, 17: 25, 20: 29, 25: 35.5, 30: 40.7, 35: 47, 40: 53}
        bronze = {4: 8, 6: 10, 8: 13, 10: 16, 12: 18, 15: 22, 17: 25, 20: 29, 25: 35.5, 30: 40.7, 35: 47, 40: 53, 45: 60, 50: 66, 60: 80}
        for series, page, printed in (('E', 105, steel), ('C', 133, bronze)):
            got = {r['d']: (r['dk'], r['dk_page']) for r in cat.BEARINGS.values() if r['series'] == series}
            self.assertEqual(got, {d: (dk, page) for d, dk in printed.items()})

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
        for field, wrong in (('d', 6), ('D', 15), ('B', 7), ('C', 5), ('dk', 10.2)):
            bad = dataclasses.replace(part, **{field: wrong})
            rows = check.evaluate(part, *measurement(bad))
            self.assertTrue([r for r in rows.rows if r[0] is False], field)

    def test_the_sphere_is_checked_against_dk(self):
        """Up to 0.1.1 the ball followed the ring thickness; every size drawn that way must fail."""
        check = load_check()
        for key in cat.BEARINGS:
            part = cat.parse(key)
            end = part.d / 2 + .35 * (part.D - part.d) / 2
            old = dataclasses.replace(part, dk=2 * (end * end + (part.B / 2) ** 2) ** .5)
            row = [r for r in check.evaluate(part, *measurement(old)).rows if r[1] == 'dk sphere diameter'][0]
            self.assertIs(row[0], False, key)
        measured, faces = measurement(part)
        measured['bodies'].pop()
        row = [r for r in check.evaluate(part, measured, faces).rows if r[1] == 'dk sphere diameter'][0]
        self.assertIs(row[0], False)


class Recipes(unittest.TestCase):
    @staticmethod
    def g(value):
        return ('%.4f' % float(value)).rstrip('0').rstrip('.')

    def rows(self):
        commands = json.loads((GEN / 'parametric/radial-bearing/radial-bearing.recipe.json').read_text())['commands']
        return {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}

    def test_recipe_rows_match_data(self):
        want = {r['key']: {'param:bore_d': self.g(r['d']), 'param:outer_d': self.g(r['D']), 'param:width_b': self.g(r['B']),
                           'param:width_c': self.g(r['C']), 'param:ball_d': self.g(r['dk'])} for r in csv.DictReader((GEN / 'data/bearings.csv').open())}
        self.assertEqual(self.rows(), want)

    def test_a_wrong_recipe_value_differs(self):
        rows = self.rows()
        self.assertEqual(rows['GE5E']['param:width_c'], '4')
        rows['GE5E']['param:width_c'] = '5'
        self.assertNotEqual(rows['GE5E']['param:width_c'], self.g(cat.BEARINGS['GE5E']['C']))

    def test_ring_faces_follow_the_ball(self):
        """The recipe's own expressions: the ball ends on the ring faces, outside the bore and inside D."""
        import math
        text = (GEN / 'parametric/radial-bearing/radial-bearing.recipe.json').read_text()
        self.assertNotIn('end_ratio', text)
        for key, row in self.rows().items():
            v = {k.removeprefix('param:'): float(x) for k, x in row.items()}
            for width in ('width_b', 'width_c'):
                expression = f'sqrt(ball_d*ball_d-{width}*{width})/2'
                self.assertIn(expression, text)
                end = eval(expression, {'sqrt': math.sqrt}, v)
                self.assertAlmostEqual(math.hypot(end, v[width] / 2), v['ball_d'] / 2)
                self.assertTrue(v['bore_d'] / 2 < end < v['outer_d'] / 2, key)

    def test_tables_follow_data(self):
        import subprocess
        done = subprocess.run([str(ROOT / 'tools/tables'), '--check', str(GEN)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


class Reader(unittest.TestCase):
    def test_reader_matches_parser(self):
        """Every series and suffix with every size 1 to 310: the same part, or the same refusal; only printed codes pass."""
        accepted = set()
        for series, suffix in itertools.product(('GE', 'GEH'), ('E', 'ES', 'ES-2RS', 'ES-2LS', 'ESL', 'C', 'CJ2')):
            for n in range(1, 311):
                code = f'{series}{n}{suffix}'
                try:
                    want = ('ok', reader(code))
                except ValueError as error:
                    want = ('refused', str(error))
                try:
                    got = ('ok', python(code))
                except ValueError as error:
                    got = ('refused', str(error))
                self.assertEqual(want, got, code)
                if got[0] == 'ok':
                    accepted.add(code)
        self.assertEqual(accepted, set(cat.BEARINGS))

    def test_printed_but_not_modeled(self):
        """Printed designations that are not drawn say so, with their page."""
        self.assertEqual(len(cat.UNMODELLED), 95)
        self.assertFalse(set(cat.UNMODELLED) & set(cat.BEARINGS))
        for code, page in (('GE45ES', 106), ('GE200ES', 108), ('GE15ES-2RS', 104), ('GE20ES-2LS', 104), ('GE300ES-2LS', 108),
                           ('GEH120ES-2RS', 106), ('GEH25C', 132)):
            for read in (python, reader):
                with self.assertRaises(ValueError, msg=code) as refused:
                    read(code)
                self.assertEqual(str(refused.exception), f'{code} (SKF catalog p.{page}) is not modeled')

    def test_spelling(self):
        """The checker reads and refuses the same spellings as the design."""
        for code in ('GE 5 E', 'GE-5-E', 'ge5e ', 'GE5 E'):
            self.assertEqual(python(code), ('GE5E', 'GE5E'), code)
            self.assertEqual(reader(code), ('GE5E', 'GE5E'), code)
        for code in ('GE05E', 'GE5EE', 'GEZ3C', 'GE15E\u017f', 'GE\u0665E', 'GE 5  E', 'GE5', 'GE1000ES', 'GE20ES2RS'):
            for read in (python, reader):
                with self.assertRaises(ValueError, msg=code):
                    read(code)
        for code in ('GE 20 ES-2RS', 'ge20es-2rs'):
            for read in (python, reader):
                with self.assertRaisesRegex(ValueError, r'^GE20ES-2RS \(SKF catalog p\.104\) is not modeled$', msg=code):
                    read(code)

    def test_saved_part_reads_back(self):
        """fields() gives back what the template printed, with the size as a number."""
        design = rhai_reader.readers(GEN)['radial-bearing']
        reply = design.parse('GE35CJ2')[0]
        fields = design.call('fields', reply['configuration'], reply['parameters'])
        self.assertEqual(design.templates.print(fields), 'GE35CJ2')

    def test_lower_case_is_the_same_part(self):
        self.assertEqual(python('ge5e'), python('GE5E'))
        self.assertEqual(python('ge35cj2'), python('GE35CJ2'))


if __name__ == '__main__':
    unittest.main()
