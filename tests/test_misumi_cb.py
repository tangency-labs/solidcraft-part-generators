"""MISUMI CB, BCB, FB, SFB and PACK-SFB cap screws: the printed values, the check, the recipe rows, the code reader."""
import csv
import dataclasses
import importlib.util
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/misumi/cb/cap-screw'
sys.path.insert(0, str(ROOT))
from runtime.screw import countersink                              # noqa: E402
spec = importlib.util.spec_from_file_location('misumi_cb_catalogue', GEN / 'src/catalogue.py')
cat = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cat
spec.loader.exec_module(cat)

DESIGNS = {'cb-screw': ('CB',), 'bcb-screw': ('BCB',), 'flat-screw': ('FB', 'SFB', 'PACK-SFB')}


def load_check():
    from runtime import registry
    generator = [g for g in registry.generators() if g.id == 'misumi.cb.cap-screw'][0]
    return generator.module('check')


def reader(code):
    """Mirror the three generator.rhai readers from their generated tables only: (part number, row, parameters)."""
    from runtime import fieldtemplate
    from tests import rhai_reader
    from runtime.table import read_csv
    for design, types in DESIGNS.items():
        pkg = GEN / 'parametric' / design
        match = fieldtemplate.load(pkg).match(code)
        if match is None:
            continue
        if match[0] > 0:             # a hyphen is missing: the refusal of the real generator.rhai
            raise ValueError(rhai_reader.read(GEN, code)[1])
        f = match[1]
        typ = f.get('part_type') or types[0]
        screws = {r['key']: r for r in read_csv(pkg / 'tables/screws.csv')}
        kinds = {r['key']: r for r in read_csv(pkg / 'tables/types.csv')}
        size = str(f['size_code'])
        key = typ.replace('-', '') + size
        page = str(kinds[typ]['page'])
        if key not in screws:
            raise ValueError(f"{typ}{size}: not offered here; this generator models {typ} in {kinds[typ]['sizes_text']} "
                             f"(2019 US catalog p.{page})")
        listed = str(screws[key]['lengths']).split('|')
        requested = str(f['length'])
        if requested not in listed:
            raise ValueError(f"{typ}{size}-{requested}: {requested} mm is not a listed length (2019 US catalog p.{page}); "
                             f"listed: {', '.join(listed)}")
        return f'{typ}{size}-{requested}', key, int(requested)
    raise ValueError('no template matches')


def python(code):
    p = cat.parse(code)
    return p.code, p.key, p.length


def measurement(part):
    """What inspect.measure, model.faces and model.edges report for a screw built to `part`'s numbers."""
    a = part.A_max
    flat = part.part_type in ('FB', 'SFB', 'PACK-SFB')
    tip = part.length - part.E if flat else part.length
    depth = part.C_min or .6 * part.E
    faces = [{'cylinder': {'radius': part.size / 2, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}}]
    for k in range(6):
        angle = math.radians(60 * k + 30)
        faces.append({'plane_normal': [0, math.cos(angle), math.sin(angle)],
                      'centroid': [-part.E + depth / 2, part.B / 2 * math.cos(angle), part.B / 2 * math.sin(angle)]})
    for x in [-part.E, -part.E + depth, tip] + ([] if flat else [0]):      # head top, socket floor, tip, seat
        faces.append({'plane_normal': [1, 0, 0], 'centroid': [x, 0, 0]})
    body = {'closed': True, 'bbox': {'min': [-part.E, -a / 2, -a / 2], 'max': [tip, a / 2, a / 2]}}
    if not flat:
        return {'bodies': [body]}, faces, [circle(a / 2, -part.E), circle(a / 2, 0), circle(part.size / 2, 0), circle(part.size / 2, tip)]
    faces.append({'plane_normal': None, 'surface_type': 'cone', 'centroid': [-part.E / 2, 0, 0]})
    top = -(a - part.size) / 2                    # 45 degrees to the axis: as long as it is wide
    return {'bodies': [body]}, faces, [circle(a / 2, -part.E), circle(a / 2, top), circle(part.size / 2, 0), circle(part.size / 2, tip)]


def circle(radius, x):
    return {'start': [x, radius, 0], 'mid': [x, -radius, 0], 'end': [x, radius, 0]}


def failures(check, part, reply):
    return [r[1] for r in check.evaluate(part, *reply).rows if r[0] is False]


class PrintedValues(unittest.TestCase):
    def test_drawing_values(self):
        """Pinned to the printed tables: key -> (A min, A max, E, B)."""
        printed = {'CB2': (3.8, 3.8, 2, 1.5), 'CB3': (5.5, 5.5, 3, 2.5), 'CB4': (7, 7, 4, 3), 'CB5': (8.5, 8.5, 5, 4),
                   'CB6': (10, 10, 6, 5), 'CB8': (13, 13, 8, 6),
                   'BCB3': (5.7, 5.7, 1.65, 2), 'BCB4': (7.6, 7.6, 2.2, 2.5), 'BCB5': (9.5, 9.5, 2.75, 3),
                   'BCB6': (10.5, 10.5, 3.3, 4), 'BCB8': (14.0, 14.0, 4.4, 5),
                   'FB4': (8, 8, 2.3, 2.5), 'FB5': (10, 10, 2.8, 3),
                   'SFB3': (5.54, 6.72, 1.86, 2), 'SFB4': (7.53, 8.96, 2.48, 2.5), 'SFB5': (9.43, 11.2, 3.1, 3),
                   'PACKSFB2': (3.7, 4.0, 1.2, 1.3)}
        self.assertEqual(sorted(cat.SCREWS), sorted(printed))
        for key, values in printed.items():
            row = cat.SCREWS[key]
            self.assertEqual((row['A_min'], row['A_max'], row['E'], row['B']), values, key)
        self.assertEqual({k for k, r in cat.SCREWS.items() if r['E_kind'] == 'max'}, {'SFB3', 'SFB4', 'SFB5', 'PACKSFB2'})

    def test_minimum_socket_depth(self):
        """p.2388 prints C (Min.) for BCB only."""
        self.assertEqual({k: r['C_min'] for k, r in cat.SCREWS.items() if r['C_min']},
                         {'BCB3': 1.04, 'BCB4': 1.3, 'BCB5': 1.56, 'BCB6': 2.08, 'BCB8': 2.6})

    def test_the_letters_make_a_plausible_screw(self):
        """Known without the page: a socket head is as high as the thread is thick, a socket is narrower than that and leaves a wall."""
        for key, row in cat.SCREWS.items():
            self.assertLess(row['B'], .75 * row['A_min'], key)
            if row['part_type'] == 'CB':
                self.assertEqual(row['E'], row['size'], key)
                self.assertLess(row['B'], row['E'], key)

    def test_sources_name_the_letters_as_drawn(self):
        """p.2378, 2388, 2389 and 2390 draw E as the head height and B as the hex socket across flats."""
        import tomllib
        items = {d['id']: d['item'] for d in tomllib.loads((GEN / 'sources.toml').read_text())['dimension']}
        for key in (1, 4, 7, 10):
            self.assertIn('head height E', items[key])
            self.assertIn('hex socket width across flats B', items[key])

    def test_strength_class_has_its_printed_range(self):
        """p.2378 prints strength class 12.9 for M3 to M12 only, so CB2 must not state a plain 12.9."""
        self.assertEqual(cat.parse('CB2-8').strength_class, '12.9 (M3 to M12)')

    def test_length_lists(self):
        lengths = lambda key: [int(x) for x in cat.SCREWS[key]['lengths'].split('|')]
        self.assertEqual(lengths('CB2'), [4, 5, 8, 10, 12, 15])
        self.assertEqual(lengths('CB3'), [5, 6, 8, 10, 12, 14, 15, 16, 18, 20, 22, 25, 30, 35, 40, 45, 50, 55])
        self.assertEqual(lengths('CB8')[-1], 75)
        self.assertEqual(lengths('BCB3'), [4, 5, 6, 8, 10, 12, 15, 20, 25])
        self.assertEqual(lengths('BCB8'), [10, 12, 15, 20, 25, 30, 35, 40, 45, 50])
        self.assertEqual(lengths('FB4'), [10, 15, 20, 25, 30, 35])
        self.assertEqual(lengths('SFB3'), [5, 6, 8, 10, 12, 15, 20, 25, 30])
        self.assertEqual(lengths('PACKSFB2'), [4, 5, 6])
        for key in cat.SCREWS:
            values = lengths(key)
            self.assertEqual(values, sorted(set(values)), key)

    def test_counts(self):
        counts = {}
        for row in cat.SCREWS.values():
            counts[row['part_type']] = counts.get(row['part_type'], 0) + len(row['lengths'].split('|'))
        self.assertEqual(counts, {'CB': 110, 'BCB': 43, 'FB': 15, 'SFB': 23, 'PACK-SFB': 3})

    def test_voron_rows(self):
        """Which Voron screws the catalog offers; the others are refused, never guessed."""
        offered = ['CB2-8', 'CB3-8', 'CB3-12', 'CB3-16', 'CB3-20', 'CB3-25', 'CB3-30', 'CB3-40', 'CB3-50', 'CB5-40',
                   'BCB3-6', 'BCB3-8', 'BCB3-10', 'BCB3-12', 'BCB3-25', 'BCB4-6', 'BCB4-8', 'BCB5-10', 'BCB5-30',
                   'SFB3-6', 'SFB3-8', 'SFB3-10', 'SFB3-12', 'PACK-SFB2-6']
        for code in offered:
            cat.parse(code)
        missing = ['CB2-6', 'BCB3-16', 'BCB3-30', 'BCB3-35', 'BCB3-40', 'BCB5-16', 'BCB5-40', 'BCB8-16']
        for code in missing:
            with self.assertRaises(ValueError, msg=code):
                cat.parse(code)


class SpecCheck(unittest.TestCase):
    def test_a_built_screw_passes(self):
        check = load_check()
        for code in ('CB3-12', 'BCB4-8', 'FB4-10', 'SFB3-6', 'PACK-SFB2-6'):
            part = cat.parse(code)
            rows = check.evaluate(part, *measurement(part))
            failed = [r for r in rows.rows if r[0] is False]
            self.assertEqual(failed, [], code)

    def test_head_height_and_socket_swapped_is_caught(self):
        """Versions up to 0.1.3 drew B as the head height and E as the socket: every size must fail now."""
        check = load_check()
        for row in cat.SCREWS.values():
            part = cat.parse(f"{row['part_type']}{row['size']}-{row['lengths'].split('|')[-1]}")
            self.assertEqual([r for r in check.evaluate(part, *measurement(part)).rows if r[0] is False], [], row['key'])
            swapped = dataclasses.replace(part, E=part.B, B=part.E)
            failed = [r[1] for r in check.evaluate(part, *measurement(swapped)).rows if r[0] is False]
            self.assertIn('E head height', failed, row['key'])
            self.assertIn('B across flats 0', failed, row['key'])

    def test_a_shallow_button_head_socket_is_caught(self):
        check = load_check()
        part = cat.parse('BCB6-20')
        shallow = dataclasses.replace(part, C_min=.6 * part.E)
        failed = [r[1] for r in check.evaluate(part, *measurement(shallow)).rows if r[0] is False]
        self.assertEqual(failed, ['C socket depth at least the printed minimum'])

    def test_a_wrong_value_is_caught(self):
        """A screw built to a deliberately wrong table value fails the check against the printed value."""
        check = load_check()
        part = cat.parse('CB3-12')
        for field, wrong in (('B', 3.0), ('A_max', 6.0), ('E', 2.5), ('E', 3.5), ('size', 4), ('length', 14)):
            bad = dataclasses.replace(part, **{field: wrong, **({'A_min': wrong} if field == 'A_max' else {})})
            rows = check.evaluate(part, *measurement(bad))
            self.assertTrue([r for r in rows.rows if r[0] is False], field)
        flat = cat.parse('SFB4-10')
        bad = dataclasses.replace(flat, E=2.6)
        self.assertTrue([r for r in check.evaluate(flat, *measurement(bad)).rows if r[0] is False])
        bad = dataclasses.replace(flat, A_max=9.5)
        self.assertTrue([r for r in check.evaluate(flat, *measurement(bad)).rows if r[0] is False])


class FlatHeadAndSocket(unittest.TestCase):
    ANGLE = 'countersink included angle (degrees)'
    OPENS = 'hex socket opens at the head top face'

    def test_the_cone_is_measured_at_90_degrees(self):
        check = load_check()
        for code, rim in (('FB4-10', .3), ('FB5-10', .3), ('SFB3-6', 0), ('SFB4-10', 0), ('SFB5-10', 0), ('PACK-SFB2-6', .2)):
            part = cat.parse(code)
            rows = {r[1]: r for r in check.evaluate(part, *measurement(part)).rows}
            with self.subTest(code=code):
                self.assertTrue(rows[self.ANGLE][0])
                self.assertAlmostEqual(part.E - (part.A_max - part.size) / 2, rim, 9)

    def test_one_cone_from_a_to_the_shank_over_e_fails_where_a_rim_is_needed(self):
        """The shape up to 0.1.4: 82 degrees on FB4, 84 on FB5, 80 on PACK-SFB2."""
        check = load_check()
        for code, angle in (('FB4-10', 82), ('FB5-10', 84), ('PACK-SFB2-6', 80)):
            part = cat.parse(code)
            body, faces, edges = measurement(part)
            edges[1] = edges[0]
            with self.subTest(code=code):
                self.assertAlmostEqual(countersink(part.size, edges)[2], angle, delta=.6)
                self.assertIn(self.ANGLE, failures(check, part, (body, faces, edges)))

    def test_a_cylindrical_head_on_a_flat_screw_fails(self):
        check = load_check()
        for code in ('FB4-10', 'SFB3-6', 'PACK-SFB2-6'):
            part = cat.parse(code)
            body, faces, edges = measurement(part)
            faces = [f for f in faces if f.get('surface_type') != 'cone']
            edges[1] = circle(part.A_max / 2, 0)
            with self.subTest(code=code):
                failed = failures(check, part, (body, faces, edges))
                self.assertIn('one conical face', failed)
                self.assertIn(self.ANGLE, failed)

    def test_a_socket_cut_at_the_tip_fails(self):
        check = load_check()
        for code in ('CB3-12', 'BCB4-8', 'FB4-10', 'SFB3-6', 'PACK-SFB2-6'):
            part = cat.parse(code)
            body, faces, edges = measurement(part)
            tip, depth = body['bodies'][0]['bbox']['max'][0], part.C_min or .6 * part.E
            for face in faces:
                normal, centroid = face.get('plane_normal'), face.get('centroid')
                if normal and abs(normal[0]) < .01:
                    centroid[0] = tip - depth / 2
                elif normal and abs(centroid[0] - (depth - part.E)) < 1e-9:
                    centroid[0] = tip - depth
            with self.subTest(code=code):
                self.assertIn(self.OPENS, failures(check, part, (body, faces, edges)))


class Recipes(unittest.TestCase):
    @staticmethod
    def g(value):
        return ('%.4f' % float(value)).rstrip('0').rstrip('.')

    def rows(self, design):
        commands = json.loads((GEN / f'parametric/{design}/{design}.recipe.json').read_text())['commands']
        return {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}

    def test_recipe_rows_match_data(self):
        data = list(csv.DictReader((GEN / 'data/screws.csv').open()))
        for design, types in DESIGNS.items():
            rows = self.rows(design)
            want = {r['key']: {'param:head_d': self.g(r['A_max']), 'param:head_h': self.g(r['E']),
                               'param:socket_af': self.g(r['B']), 'param:shank_d': self.g(r['size']),
                               **({'param:socket_depth': self.g(r['C_min'])} if r['C_min'] else {})}
                    for r in data if r['part_type'] in types}
            self.assertEqual(rows, want, design)

    def test_defaults_are_one_of_the_rows(self):
        for design in DESIGNS:
            commands = json.loads((GEN / f'parametric/{design}/{design}.recipe.json').read_text())['commands']
            defaults = {'param:' + c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
            rows = self.rows(design).values()
            self.assertTrue(any(all(float(defaults[k]) == float(v) for k, v in row.items()) for row in rows), design)

    def test_the_socket_stays_inside_the_head(self):
        """The floor lies above the seat, and the hexagon's corners stay inside the head at its top and at the floor."""
        for design in DESIGNS:
            for key, row in self.rows(design).items():
                head_d, head_h, socket, shank = (float(row['param:' + n]) for n in ('head_d', 'head_h', 'socket_af', 'shank_d'))
                depth = float(row.get('param:socket_depth', .6 * head_h))
                corner = socket / math.sqrt(3)
                self.assertLess(depth, head_h, key)
                top = .6 * head_d / 2 if design == 'bcb-screw' else head_d / 2
                rim = head_h - (head_d - shank) / 2
                floor = head_d / 2 - max(depth - rim, 0) if design == 'flat-screw' else head_d / 2
                self.assertLess(corner, top, key)
                self.assertLess(corner, floor, key)

    def test_the_flat_head_has_a_90_degree_cone_and_the_rim_e_leaves(self):
        commands = json.loads((GEN / 'parametric/flat-screw/flat-screw.recipe.json').read_text())['commands']
        of = lambda name: [c['params'] for c in commands if c['command'] == name]
        profile = of('sketch.line')[0]['points']
        self.assertEqual(profile[:3], [['-(head_d-shank_d)/2', 0], ['-(head_d-shank_d)/2', 'head_d/2'], [0, 'shank_d/2']])
        rim = [p for p in of('solid.cylinder') if p['name'] == 'HeadRim']
        self.assertEqual([(p['diameter'], p['base'][0], p['operation']) for p in rim], [('head_d', '-head_h', 'join')])
        self.assertEqual([p['expression'] for p in of('parameters.add') if p['name'] == 'rim_h'], ['head_h-(head_d-shank_d)/2'])
        rules = of('config.rule')[0]['rules']
        self.assertEqual([r['effect'] for r in rules],
                         [{'type': 'drive_suppression', 'feature': 'HeadRim', 'value': v} for v in (False, True)])
        heights = {key: float(r['param:head_h']) - (float(r['param:head_d']) - float(r['param:shank_d'])) / 2
                   for key, r in self.rows('flat-screw').items()}
        self.assertEqual({key for key, h in heights.items() if h >= .01}, {'FB4', 'FB5', 'PACKSFB2'})
        self.assertTrue(all(abs(h) < 1e-9 or h >= .2 - 1e-9 for h in heights.values()), heights)

    def test_a_wrong_recipe_value_differs(self):
        rows = self.rows('cb-screw')
        self.assertEqual(rows['CB3']['param:head_h'], '3')
        rows['CB3']['param:head_h'] = '2.5'
        self.assertNotEqual(rows['CB3']['param:head_h'], self.g(cat.SCREWS['CB3']['E']))

    def test_tables_follow_data(self):
        import subprocess
        done = subprocess.run([str(ROOT / 'tools/tables'), '--check', str(GEN)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


class Reader(unittest.TestCase):
    def test_reader_matches_parser(self):
        """Every type, size 1 to 12 and length 1 to 100: the same part, or the same refusal."""
        for typ in ('CB', 'BCB', 'FB', 'SFB', 'PACK-SFB'):
            for size in range(1, 13):
                for length in range(1, 101):
                    code = f'{typ}{size}-{length}'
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
        """Valid codes parse and reach their design; each refusal gives the reason written after it."""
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
        for code in ('CB3-12', 'BCB4-8', 'FB4-10', 'SFB3-6', 'PACK-SFB2-6'):
            self.assertEqual(registry.find(code).id, 'misumi.cb.cap-screw', code)

    def test_voron_rows_have_codes(self):
        lines = {l.split('#')[0].strip() for l in (GEN / 'codes.txt').read_text().splitlines()}
        for code in ('CB2-8', 'CB3-8', 'CB3-50', 'CB5-40', 'BCB3-25', 'BCB4-6', 'BCB5-30', 'SFB3-12', 'PACK-SFB2-6'):
            self.assertIn(code, lines)


if __name__ == '__main__':
    unittest.main()
