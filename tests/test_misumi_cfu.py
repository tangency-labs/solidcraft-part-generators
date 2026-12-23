"""MISUMI cam followers: the printed values, the check against the recipe's own profile, the two code readers."""
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader, thread_picks

ID = 'misumi.cfu.cam-follower'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGNS = ('crowned-cam-follower', 'flat-cam-follower')
READERS = rhai_reader.readers(GEN.dir)

# 2019 US p.1070, typed from the page: (d, D): B, B1, L, d1, l, r, M
PRINTED = {(5, 13): (9, 10, 23, 3.1, 7.5, .5, 'M5'), (6, 16): (11, 12, 28, 4, 9, .5, 'M6'), (8, 19): (11, 12, 32, 4, 11, .5, 'M8'),
           (10, 22): (12, 13, 36, 4, 13, 1, 'M10x1.25'), (10, 26): (12, 13, 36, 4, 13, 1, 'M10x1.25')}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[design].parse(code)[0]['properties']['part_number'], None


def recipe(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def built(code):
    """(profile points and arc ends, thread command) of the recipe with the row the reader picks for `code`."""
    design, _ = rhai_reader.read(GEN.dir, code)
    reply = READERS[design].parse(code)[0]
    commands = recipe(design)
    values = {}
    row = next(c['params'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    given = {k.removeprefix('param:'): v for k, v in row['values'].items()}

    def at(expression):
        if not isinstance(expression, str):
            return float(expression)
        return eval(expression, {'__builtins__': {}, 'sqrt': math.sqrt}, values)
    for c in commands:
        if c['command'] == 'parameters.add' and c['params']['unit'] == 'mm':
            name = c['params']['name']
            values[name] = at(given.get(name, c['params']['expression']))
    points = []
    for c in commands:
        if c['command'] == 'sketch.line':
            points += [tuple(at(v) for v in p) for p in c['params']['points']]
        if c['command'] == 'sketch.arc.three_point':
            points += [tuple(at(v) for v in c['params'][k]) for k in ('start', 'end')]
    threads = [c['params'] for c in commands if c['command'] == 'solid.thread' and c['params']['name'] == f"ThreadM{int(values['d'])}"]
    return points, threads[0]


def measured(points, thread):
    xs, radii = [p[0] for p in points], [p[1] for p in points]
    outer = max(radii)
    part_top = max(outer, thread['faces'][0]['point'][1])
    body = {'closed': True, 'bbox': {'min': [min(xs), -part_top, -part_top], 'max': [max(xs), part_top, part_top]}}
    edges = [{'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]} for x, r in points if r > 0]
    end = max(xs)
    threads = [{'designation': thread['designation'], 'axis': [-1, 0, 0], 'axis_point': [end, 0, 0], 'start': 0, 'end': thread['length']}]
    return {'bodies': [body]}, edges, threads


def results(code, points=None, thread=None, outer=None):
    p, t = built(code)
    measurement, edges, threads = measured(points or p, thread or t)
    if outer:                          # the crown's largest diameter lies between the arc ends
        box = measurement['bodies'][0]['bbox']
        box['min'][1:], box['max'][1:] = [-outer / 2] * 2, [outer / 2] * 2
    elif GEN.parse(code).crown_r:
        half = GEN.parse(code).outer / 2
        box = measurement['bodies'][0]['bbox']
        box['min'][1:], box['max'][1:] = [-half] * 2, [half] * 2
    return {r[1]: r[0] for r in checker.evaluate(GEN.parse(code), measurement, edges, threads).rows}


def failed(*args, **kwargs):
    return {name for name, ok in results(*args, **kwargs).items() if not ok}


class Printed(unittest.TestCase):
    def test_sizes(self):
        got = {(r['d'], r['D']): (r['B'], r['B1'], r['L'], r['d1'], r['l'], r['r']) for r in cat.SIZES.values()}
        self.assertEqual(got, {k: v[:6] for k, v in PRINTED.items()})
        for (d, outer), v in PRINTED.items():
            self.assertEqual(GEN.parse(f'CFUR{d}-{outer}').thread, v[6])

    def test_crown_radius_and_tolerances(self):
        for (d, outer) in PRINTED:
            self.assertEqual(GEN.parse(f'CFUR{d}-{outer}').crown_r, 250 if d == 5 else 500)
            self.assertEqual(GEN.parse(f'CFFR{d}-{outer}').crown_r, 0)
            self.assertEqual(GEN.parse(f'CFU{d}-{outer}').outer_lower, -.05)
            self.assertEqual(GEN.parse(f'CFR{d}-{outer}').outer_lower, -.008 if outer < 19 else -.009)
            self.assertEqual(GEN.parse(f'CFR{d}-{outer}').d_lower, -.012 if d < 8 else -.015)
        rows = {c['params']['name']: c['params']['values']['param:crown_r'] for c in recipe('crowned-cam-follower')
                if c['command'] == 'config.row'}
        self.assertEqual(rows, {f'{d}-{D}': '250' if d == 5 else '500' for d, D in PRINTED})

    def test_scaled_values_stay_the_smallest_scaling(self):
        drawn = dict(L=63.02, B1=23.79, B=21.07, l=22.51)     # along the axis only (sources.toml)
        for key, row in cat.SIZES.items():
            depth = min(7.46 / drawn[k] * row[k] for k in drawn)
            self.assertEqual(cat.SCALED[key]['hole_h'], math.floor(depth * 10) / 10, key)
            self.assertEqual(cat.SCALED[key]['plate_d'], math.floor(34.73 / 53.49 * row['D'] * 10) / 10, key)


class Shape(unittest.TestCase):
    def test_every_code_of_codes_txt_passes(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), set())

    def test_crown_round_is_tangent(self):
        for (d, outer), v in PRINTED.items():
            part = GEN.parse(f'CFUR{d}-{outer}')
            (side_r, side_x), (top_r, top_x) = checker.round_points(part)
            center = (side_x + part.round_r, side_r)
            self.assertAlmostEqual(math.dist(center, (top_x, top_r)), part.round_r, 9)
            self.assertAlmostEqual(math.dist((part.overall / 2, outer / 2 - part.crown_r), (top_x, top_r)), part.crown_r, 7)

    def test_mirror_image_fails(self):
        for code in ('CFUR5-13', 'CFFR10-26'):
            points, thread = built(code)
            length = GEN.parse(code).length
            bad = failed(code, points=[(length - x, r) for x, r in points])
            self.assertLessEqual({'d1 grease hole opens in the head face', 'no hole at the thread end'}, bad, code)

    def test_wrong_values_fail(self):
        points, thread = built('CFUR10-22')

        def moved(test, dx=0, dr=0):
            return [(x + dx, r + dr) if test(x, r) else (x, r) for x, r in points]
        self.assertIn('L head face to thread end', failed('CFUR10-22', points=moved(lambda x, r: x > 35, dx=.5)))
        self.assertIn('grease hole depth', failed('CFUR10-22', points=moved(lambda x, r: 2.9 < x < 3.1, dx=1)))
        self.assertIn('d1 grease hole opens in the head face', failed('CFUR10-22', points=moved(lambda x, r: abs(r - 2) < .01, dr=.2)))
        self.assertIn('thread size', failed('CFUR10-22', thread=dict(thread, designation='M10')))
        self.assertIn('l thread length', failed('CFUR10-22', thread=dict(thread, length=12)))
        self.assertIn('D outer diameter (Y)', failed('CFUR10-22', outer=26))
        self.assertIn('B outer ring width', failed('CFUR10-22', points=moved(lambda x, r: r > 7.2 and x < 2, dx=-.3)))

    def test_crowned_and_flat_are_told_apart(self):
        flat = built('CFFR10-22')[0]
        self.assertIn('r round meets the crown R500, head side', failed('CFUR10-22', points=flat))
        self.assertIn('r round meets the flat outer surface, head side', failed('CFFR10-22', points=built('CFUR10-22')[0]))

    def test_swapped_letters_fail(self):
        points, thread = built('CFFR10-22')
        measurement, edges, threads = measured(points, thread)
        for first, second, name in [('width', 'overall', 'side plate edge, B1 far face'), ('length', 'overall', 'L head face to thread end'),
                                    ('outer', 'd', 'D outer diameter (Y)'), ('thread_length', 'width', 'l thread length')]:
            part = GEN.parse('CFFR10-22')
            a, b = getattr(part, first), getattr(part, second)
            setattr(part, first, b)
            setattr(part, second, a)
            bad = {r[1] for r in checker.evaluate(part, measurement, edges, threads).rows if not r[0]}
            self.assertIn(name, bad, f'{first} <-> {second}')


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples_and_every_offered_code(self):
        for code in ('CFUR10-22', 'CFFRC10-26'):
            self.assertEqual(self.same(code), (code, None))
        for typ in cat.TYPES:
            for d, outer in PRINTED:
                self.assertEqual(self.same(f'{typ}{d}-{outer}'), (f'{typ}{d}-{outer}', None))

    def test_refusals(self):
        for code, message in [
                ('CFUC5-13', 'CFUC5-13: the low dust type is printed with a seal only (2019 US catalog p.1070); did you mean CFURC5-13?'),
                ('CFUR12-30', 'CFUR12-30: d 12 and above was changed to a new part type, CFUH, which is not modeled (2019 US catalog p.1071)'),
                ('CFR4-12', 'CFR4-12: d 4 mm is not listed (2019 US catalog p.1070); listed: 5, 6, 8, 10'),
                ('CFFR10-19', 'CFFR10-19: D 19 mm is not listed for d 10 mm (2019 US catalog p.1070); listed: 22, 26'),
                ('CFUR1022', 'CFUR1022: did you mean CFUR10-22?')]:
            self.assertEqual(self.same(code), (None, message))

    def test_codes_txt_states_the_reasons(self):
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            if line.startswith('!'):
                code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
                self.assertEqual(self.same(code), (None, message))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1070)
        for _ in range(500):
            code = (rng.choice([*cat.TYPES, *cat.UNPRINTED, 'cfur']) + rng.choice(['', '', '', '-', ' ', '--'])
                    + rng.choice(['5', '05', '6', '8', '10', '12', '30', '3', '100'])
                    + rng.choice(['-', '-', '-', '', '--', '.']) + rng.choice(['13', '16', '19', '22', '26', '30', '013', '']))
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('CFUR10-22', 'CFRS5-13', 'CFFRC10-26'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        for design in DESIGNS:
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [])

    def test_thread_starts_beyond_the_part(self):
        for design in DESIGNS:
            for c in recipe(design):
                if c['command'] == 'solid.thread':
                    self.assertGreater(c['params']['from'][0], 100)


class ThreadPicks(unittest.TestCase):
    def test_each_thread_is_picked_on_a_stud_of_its_own_size(self):
        for design in DESIGNS:
            self.assertEqual(thread_picks.check_picks(self, recipe(design), design), 4)
            for thread, _, live in thread_picks.picks(recipe(design)):
                size = float(re.match(r'M(\d+)', thread['designation'])[1])
                on = thread_picks.walls(thread_picks.pick_of(thread), live)
                self.assertEqual([2 * c['radius'] for c in on], [size], (design, thread['name']))

if __name__ == '__main__':
    unittest.main()
