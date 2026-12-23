"""MISUMI HBLCR5 corner bracket: the printed values, the check, the recipe rows, the code reader, the codes file."""
import csv
import dataclasses
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/misumi/hblcr/corner-bracket'
PKG = GEN / 'parametric/hblcr-bracket'
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('misumi_hblcr_bracket', GEN / 'src/bracket.py')
cat = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cat
spec.loader.exec_module(cat)


def load_check():
    from runtime import registry
    generator = [g for g in registry.generators() if g.id == 'misumi.hblcr.corner-bracket'][0]
    return generator.module('check')


def reader(code):
    """Mirror generator.rhai from the generated tables only: the part number."""
    from runtime import fieldtemplate
    from runtime.table import read_csv
    match = fieldtemplate.load(PKG).match(code)
    if match is None:
        raise ValueError('no template matches')
    typ = match[1]['part_type'].upper()
    types = {r['key']: r for r in read_csv(PKG / 'tables/types.csv')}
    if typ not in types:
        raise ValueError('not an HBLCR5 ordering code')
    return typ


def measurement(part):
    """What inspect.measure and model.faces report for a bracket built to `part`'s numbers."""
    faces = []
    for axis in ([1, 0, 0], [0, 0, 1])[:part.access_hole_qty]:
        faces.append({'cylinder': {'radius': part.access_hole_d / 2, 'origin': [0, 0, 0], 'axis': axis}})
    for axis in ([1, 0, 0], [0, 1, 0], [0, 0, 1])[:part.screw_hole_qty]:
        faces.append({'cylinder': {'radius': part.screw_hole_d / 2, 'origin': [0, 0, 0], 'axis': axis}})
    for axis, center in ((0, (2.3, 9, 9.5)), (1, (9.5, 2.3, 9.5)), (2, (9.5, 9, 2.3)), (0, (16.7, 9, 9.5)), (2, (9.5, 9, 16.7))):
        normal = [int(i == axis) for i in range(3)]
        faces.append({'plane_normal': normal, 'centroid': list(center)})
    body = {'closed': True, 'bbox': {'min': [0, 0, 0], 'max': [part.width_x, part.depth_y, part.height_z]}}
    return {'bodies': [body]}, faces


class PrintedValues(unittest.TestCase):
    def test_drawing_values(self):
        """Pinned to the printed drawing labels and product table of 2019 US p.2703."""
        self.assertEqual((cat.DRAWING['width_x'], cat.DRAWING['depth_y'], cat.DRAWING['height_z']), (19, 18, 19))
        self.assertEqual((cat.DRAWING['access_hole_d'], cat.DRAWING['access_hole_qty']), (10, 2))
        self.assertEqual((cat.DRAWING['screw_hole_d'], cat.DRAWING['screw_hole_qty']), (5.1, 3))
        self.assertEqual((cat.PRODUCT['mass_g'], cat.PRODUCT['screw'], cat.PRODUCT['screw_qty'], cat.PRODUCT['load_n']),
                         (25, 'BCB5-15', 3, 676))
        cap = list(csv.DictReader((GEN / 'data/cap.csv').open()))[0]
        self.assertEqual((cap['edge_left'], cap['edge_right'], cap['height'], cap['wall']), ('30', '20', '20', '2'))

    def test_every_data_table_has_a_source_row(self):
        import tomllib
        notes = ' '.join(d['note'] for d in tomllib.loads((GEN / 'sources.toml').read_text()).get('dimension', []))
        for path in (GEN / 'data').glob('*.csv'):
            self.assertIn('data/' + path.name, notes)

    def test_two_codes(self):
        self.assertEqual(sorted(cat.TYPES), ['HBLCR5-B', 'HBLCR5-S'])
        self.assertEqual({k: r['cap_color'] for k, r in cat.TYPES.items()}, {'HBLCR5-B': 'Black', 'HBLCR5-S': 'Gray'})


class SpecCheck(unittest.TestCase):
    def test_a_built_bracket_passes(self):
        check = load_check()
        for code in ('HBLCR5-B', 'HBLCR5-S'):
            part = cat.parse(code)
            rows = check.evaluate(part, *measurement(part))
            self.assertEqual([r for r in rows.rows if r[0] is False], [], code)

    def test_a_wrong_value_is_caught(self):
        check = load_check()
        part = cat.parse('HBLCR5-B')
        for field, wrong in (('width_x', 20), ('depth_y', 19), ('height_z', 18), ('access_hole_d', 9.5),
                             ('screw_hole_d', 5.5), ('access_hole_qty', 1), ('screw_hole_qty', 2)):
            bad = dataclasses.replace(part, **{field: wrong})
            self.assertTrue([r for r in check.evaluate(part, *measurement(bad)).rows if r[0] is False], field)


    def test_the_old_hole_lengths_are_caught(self):
        """Screw holes to the block center (9.5, 9, 9.5) and 4 mm pockets, as before 0.1.2."""
        check = load_check()
        part = cat.parse('HBLCR5-B')
        old = {(2.3, 9, 9.5): (9.5, 9, 9.5), (9.5, 2.3, 9.5): (9.5, 9, 9.5), (9.5, 9, 2.3): (9.5, 9, 9.5),
               (16.7, 9, 9.5): (15, 9, 9.5), (9.5, 9, 16.7): (9.5, 9, 15)}
        for now, before in old.items():
            with self.subTest(hole=now):
                measured, faces = measurement(part)
                moved = [f for f in faces if f.get('centroid') == list(now)]
                self.assertEqual(len(moved), 1)
                moved[0]['centroid'] = list(before)
                self.assertEqual(len([r for r in check.evaluate(part, measured, faces).rows if r[0] is False]), 1)

    def test_a_hole_of_another_length_is_caught(self):
        check = load_check()
        part = cat.parse('HBLCR5-B')
        measured, faces = measurement(part)
        for face in faces:
            if face.get('centroid') == [2.3, 9, 9.5]:
                face['centroid'] = [9.5, 9, 9.5]    # the old hole, to the block center
        failed = [r for r in check.evaluate(part, measured, faces).rows if r[0] is False]
        self.assertEqual(len(failed), 1, failed)


class Recipes(unittest.TestCase):
    def test_recipe_rows_match_data(self):
        commands = json.loads((PKG / 'hblcr-bracket.recipe.json').read_text())['commands']
        rows = {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}
        d = cat.DRAWING
        g = lambda v: ('%.4f' % float(v)).rstrip('0').rstrip('.')
        self.assertEqual(rows, {'HBLCR5': {'param:width_x': g(d['width_x']), 'param:depth_y': g(d['depth_y']),
                                           'param:height_z': g(d['height_z']), 'param:access_d': g(d['access_hole_d']),
                                           'param:screw_d': g(d['screw_hole_d']), 'param:wall': g(cat.SCALED['wall'])}})

    def test_every_hole_is_one_wall_long(self):
        commands = json.loads((PKG / 'hblcr-bracket.recipe.json').read_text())['commands']
        holes = {c['params']['name']: c['params']['height'] for c in commands if c['command'] == 'solid.cylinder'}
        self.assertEqual(holes, dict.fromkeys(('ScrewHoleX', 'ScrewHoleY', 'ScrewHoleZ', 'AccessPocketX', 'AccessPocketZ'), 'wall'))
        self.assertEqual(cat.SCALED, {'wall': 2.3})

    def test_tables_follow_data(self):
        done = subprocess.run([str(ROOT / 'tools/tables'), '--check', str(GEN)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


class Reader(unittest.TestCase):
    def test_reader_matches_parser(self):
        """Every cap letter, series digit and a few typos: the same part, or both refuse."""
        for series in ('4', '5', '6'):
            for tail in ('B', 'S', 'G', 'b', 's', '', 'BS', 'B-S'):
                for prefix in ('HBLCR', 'HBLCS', 'hblcr'):
                    code = f'{prefix}{series}-{tail}'
                    try:
                        want = ('ok', reader(code))
                    except ValueError:
                        want = ('refused',)
                    try:
                        got = ('ok', cat.parse(code).code)
                    except ValueError:
                        got = ('refused',)
                    self.assertEqual(want, got, code)

    def test_codes_file(self):
        for line in (GEN / 'codes.txt').read_text().splitlines():
            text, _, why = line.partition('#')
            text = text.strip()
            if not text:
                continue
            if text.startswith('!'):
                with self.assertRaises(ValueError, msg=text):
                    cat.parse(text[1:])
                self.assertTrue(why.strip(), text)
            else:
                self.assertEqual(cat.parse(text).code, text)
                self.assertEqual(reader(text), text)


if __name__ == '__main__':
    unittest.main()
