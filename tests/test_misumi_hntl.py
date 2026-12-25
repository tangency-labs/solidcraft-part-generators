"""MISUMI HFS6 long nuts: the printed values, the check (swapped letters, turned bars), the recipe and the two code readers."""
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from runtime.check import label
from tests import rhai_reader

ID = 'misumi.hntl.long-nut'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['hntl-nut']
FOLDER = GEN.dir / 'parametric/hntl-nut'
COMMANDS = json.loads((FOLDER / 'hntl-nut.recipe.json').read_text())['commands']
SAMPLES = ('HNTLF6-1800', 'HNTALF6-400', 'HNTLP6-200-M3-N10-P30-7', 'HNTALP6-210-M5-N8-P15-8', 'SHNTLS6-1050-M5-XA20-XB105-XC250-XD500-XE755',
           'HNTALS6-1000-M5-XA25-XB55-XC78-XD975-XE992', 'HNTLS6-1050-M5-XA20-XB105')


def values_of(code):
    """The parameters and the switched off features the recipe has with the row and the parameters the reader gives for `code`."""
    reply = READER.parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in COMMANDS if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    row = next(c['params']['values'] for c in COMMANDS if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k[6:]: v for k, v in row.items() if k.startswith('param:')})
    values.update({k: v for k, v in reply['parameters'].items() if k in values})
    return {k: float(v) for k, v in values.items()}, {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}


def built(code, change=None):
    """inspect.measure and model.faces of the recipe: the section extruded along X, and the holes that are switched on."""
    numbers, off = values_of(code)
    numbers.update(change or {})
    at = lambda v: float(eval(v, {'__builtins__': {}}, numbers)) if isinstance(v, str) else float(v)
    length = numbers['length']
    points = [[at(v) for v in p] for p in next(c['params']['points'] for c in COMMANDS if c['command'] == 'sketch.line')]
    faces = []
    for a, b in zip(points, points[1:] + points[:1]):
        size = math.dist(a, b)
        faces.append({'surface_type': 'plane', 'plane_normal': [0, (b[1] - a[1]) / size, (a[0] - b[0]) / size],
                      'centroid': [length / 2, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2]})
    faces += [{'surface_type': 'plane', 'plane_normal': [1, 0, 0], 'centroid': [x, 0, 3]} for x in (0, length)]
    for c in COMMANDS:
        p = c['params']
        if c['command'] != 'solid.cylinder' or p['name'] in off:
            continue
        base = [at(v) for v in p['base']]
        count = int(numbers['holes']) if p['name'] == 'PitchHole' else 1
        assert ('PitchHoles' in off) == ('PitchHole' in off)
        faces += [{'surface_type': 'cylinder', 'cylinder': {'radius': at(p['diameter']) / 2, 'origin': [base[0] + i * numbers['pitch'], *base[1:]],
                                                            'axis': [0, 0, 1]}} for i in range(count)]
    ys, zs = [p[0] for p in points], [p[1] for p in points]
    back = max(y for y, z in points if z == 0) - min(y for y, z in points if z == 0)
    drilled = [f['cylinder'] for f in faces if f['surface_type'] == 'cylinder']
    if drilled and 2 * drilled[0]['radius'] >= back:       # every hole cuts the back from edge to edge
        i = next(i for i, f in enumerate(faces) if f['surface_type'] == 'plane' and f['centroid'][2] == 0 and abs(f['plane_normal'][2]) == 1)
        whole, spots = faces.pop(i), sorted(h['origin'][0] for h in drilled)
        faces += [{**whole, 'centroid': [(a + b) / 2, 0, 0]} for a, b in zip([0, *spots], [*spots, length])]
    return {'bodies': [{'closed': True, 'bbox': {'min': [0, min(ys), min(zs)], 'max': [length, max(ys), max(zs)]}}]}, faces


def verdicts(code, measured=None):
    return checker.evaluate(GEN.parse(code), *(measured or built(code))).rows


def failed(code, measured=None):
    return [r[1] for r in verdicts(code, measured) if label(r[0]) == 'FAIL']


def turned(code, axis):
    """The bar mirrored along one axis and moved back over the printed box."""
    measurement, faces = built(code)
    high = measurement['bodies'][0]['bbox']['max'][axis]
    for f in faces:
        spot = f['cylinder']['origin'] if 'cylinder' in f else f['centroid']
        spot[axis] = high - spot[axis]
    return measurement, faces


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    return (None, message) if design is None else (READER.parse(code)[0]['properties']['part_number'], None)


class Printed(unittest.TestCase):
    def test_sections_as_printed(self):
        """2019 US p.2763, Cross Section Shape."""
        self.assertEqual({k: [r[c] for c in ('neck_w', 'width', 'flange_h', 'plate_t')] for k, r in cat.SECTIONS.items()},
                         {'pre': [7.8, 15, 5.5, 6.3], 'post': [7.8, 11.5, 5.5, 6.3]})

    def test_types_as_printed(self):
        pre = {lead + 'HNTL' + letter + '6' for lead in ('', 'S') for letter in 'FPS'}
        post = {'HNTALF6', 'HNTALP6', 'HNTALS6', 'SHNTALP6', 'SHNTALS6'}
        self.assertEqual(set(cat.TYPES), pre | post)
        for key, kind in cat.TYPES.items():
            self.assertEqual((kind['section'], kind['l_min'], kind['l_max']), ('post', 50, 1000) if key in post else ('pre', 50, 2000), key)
            self.assertEqual(kind['form'], {'F': 'plain', 'P': 'pitch', 'S': 'spots'}[key[-2]], key)
            self.assertEqual((kind['material'], kind['surface']), ('303 stainless steel or equivalent', 'none printed') if key.startswith('S')
                             else ('1010 carbon steel', 'trivalent chromate'))

    def test_width_of_the_back_is_the_scaled_one(self):
        """6.45 points in the figure, over every printed length of the figure in that direction; the smallest result rounded down to 0.1 mm."""
        for key, b in (('pre', 15), ('post', 11.5)):
            smallest = min(6.45 * mm / points for mm, points in ((b, 12.30), (7.8, 5.31)))
            self.assertEqual(cat.SCALED[key]['bottom_w'], math.floor(smallest * 10) / 10)

    def test_the_example_of_the_page_has_its_seven_holes(self):
        self.assertEqual(GEN.parse('HNTLP6-200-M3-N10-P30-7').holes, (10, 40, 70, 100, 130, 160, 190))
        self.assertEqual(GEN.parse('HNTALS6-1000-M5-XA25-XB55-XC78-XD975-XE992').holes, (25, 55, 78, 975, 992))


class Recipe(unittest.TestCase):
    def test_static(self):
        self.assertEqual(recipe_static.check(FOLDER), [])
        manifest = tomllib.loads((FOLDER / 'generator.toml').read_text())
        self.assertEqual(manifest['id'], 'hntl-nut')
        names = [c['params']['name'] for c in COMMANDS if c['command'] == 'parameters.add']
        self.assertNotIn('g', names)
        self.assertLessEqual(len(names), 64)
        self.assertEqual({c['params']['name'] for c in COMMANDS if c['command'] == 'config.row'},
                         {f'{s}-{f}' for s in ('pre', 'post') for f in ('plain', 'pitch', *'12345')})
        self.assertLessEqual(len(tomllib.loads((GEN.dir / 'generator.toml').read_text())['name']), 128)

    def test_holes_go_through_with_a_millimeter_on_each_side(self):
        for c in COMMANDS:
            if c['command'] == 'solid.cylinder':
                self.assertEqual((c['params']['base'][1:], c['params']['height'], c['params']['axis']), ([0, -1], 'plate_t+2', 'Z'))

    def test_holes_do_not_touch_while_the_model_is_built(self):
        start = {c['params']['name']: float(c['params']['expression']) for c in COMMANDS if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
        places = [start['first'] + i * start['pitch'] for i in range(int(start['holes']))] + [start['x_' + letter] for letter in 'abcde']
        places.sort()
        self.assertTrue(all(b - a > start['thread_m'] for a, b in zip(places, places[1:])))
        self.assertLess(places[-1], start['length'])

    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('hntl-nut').items():
            with (FOLDER / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)


class Check(unittest.TestCase):
    def test_every_code_passes(self):
        for line in GEN.codes():
            if line.valid:
                self.assertEqual(failed(line.code), [], line.code)

    def test_every_size_is_checked(self):
        """A part with one parameter 0.1 mm off fails; the scaled width of the back is the only size that may differ."""
        for code in SAMPLES:
            numbers = values_of(code)[0]
            form = cat.TYPES[code.split('-')[0]]['form']
            used = ['neck_w', 'width', 'flange_h', 'plate_t', 'length']
            used += {'plain': [], 'pitch': ['thread_m', 'first', 'pitch'], 'spots': ['thread_m'] + ['x_' + c for c in 'abcde'[:code.count('X')]]}[form]
            for name in used:
                self.assertTrue(failed(code, built(code, {name: numbers[name] + .1})), (code, name))
            self.assertEqual(failed(code, built(code, {'bottom_w': numbers['bottom_w'] + .1})), [], code)

    def test_swapped_letters_fail(self):
        for code, pairs in {'HNTLP6-200-M3-N10-P30-7': [('neck_w', 'width'), ('flange_h', 'plate_t'), ('first', 'pitch')],
                            'HNTLS6-1050-M5-XA20-XB105': [('neck_w', 'flange_h'), ('x_a', 'length')]}.items():
            numbers = values_of(code)[0]
            for a, b in pairs:
                self.assertTrue(failed(code, built(code, {a: numbers[b], b: numbers[a]})), (code, a, b))

    def test_holes_counted_from_the_other_end_fail(self):
        for code in ('HNTLS6-1050-M5-XA20-XB105', 'HNTALP6-210-M5-N8-P15-8'):
            self.assertTrue(any(n.startswith('hole 1 from the first end') for n in failed(code, turned(code, 0))), code)

    def test_a_bar_lying_on_its_neck_fails(self):
        for code in SAMPLES:
            self.assertTrue(any(n.startswith('E, ') for n in failed(code, turned(code, 2))), code)

    def test_the_other_section_fails(self):
        self.assertTrue(failed('HNTLF6-400', built('HNTALF6-400')))
        self.assertTrue(failed('HNTALF6-400', built('HNTLF6-400')))

    def test_a_missing_extra_or_blind_hole_fails(self):
        code = 'HNTLP6-200-M3-N10-P30-7'
        measurement, faces = built(code)
        self.assertTrue(failed(code, (measurement, faces[:-1])))
        self.assertTrue(failed(code, (measurement, [*faces, {'surface_type': 'cylinder', 'cylinder': {'radius': 1, 'origin': [25, 0, 0], 'axis': [0, 0, 1]}}])))
        floor = {'surface_type': 'plane', 'plane_normal': [0, 0, 1], 'centroid': [10, 0, 2]}
        self.assertEqual(failed(code, (measurement, [*faces, floor])), ['holes go through the bar: floors found'])
        self.assertTrue(failed('HNTLF6-200', (built('HNTLF6-200')[0], faces)))

    def test_sizes_that_are_not_printed_are_never_a_pass(self):
        gaps = [r[1] for r in verdicts('HNTLP6-200-M3-N10-P30-7') if label(r[0]) == 'GAP']
        self.assertEqual(gaps, ['width of the back between the flanks', 'thread'])

    def test_an_empty_measurement_fails(self):
        for code in SAMPLES:
            self.assertTrue(failed(code, ({'bodies': []}, [])), code)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_listed_codes(self):
        for line in GEN.codes():
            if line.valid:
                self.assertEqual(self.same(line.code), (line.code, None))
                self.assertEqual(self.same(line.code.lower()), (line.code, None))
                self.assertEqual(registry.find(line.code).id, ID)

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreaterEqual(len(lines), 38)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            self.assertEqual(self.same(code), (None, message), code)

    def test_types_that_are_not_made(self):
        for typ, words in {'HNTK6': 'height of the flange', 'SHNTLG8': 'height of the flange', 'HNTLF8': 'p.2803', 'SHNTALS8': 'p.2838',
                           'SHNTALF6': 'did you mean HNTALF6?'}.items():
            for code in (typ, typ + '-400', typ + '-SET', typ + '400'):
                got, message = self.same(code)
                self.assertIsNone(got, code)
                self.assertIn(words, message, code)

    def test_the_edges_of_every_range(self):
        for good, bad in (('HNTLF6-50', 'HNTLF6-49'), ('HNTLF6-2000', 'HNTLF6-2001'), ('HNTALF6-1000', 'HNTALF6-1001'),
                          ('HNTLP6-100-M3-N5-P6-2', 'HNTLP6-100-M3-N4-P6-2'), ('HNTLP6-100-M3-N89-P6-2', 'HNTLP6-100-M3-N90-P6-2'),
                          ('HNTLP6-100-M4-N5-P8-2', 'HNTLP6-100-M4-N5-P7-2'), ('HNTLP6-100-M4-N5-P90-2', 'HNTLP6-100-M4-N5-P93-2'),
                          ('HNTLP6-200-M4-N5-P8-20', 'HNTLP6-200-M4-N5-P8-21'), ('HNTLP6-200-M6-N5-P12-2', 'HNTLP6-200-M7-N5-P14-2'),
                          ('HNTLS6-100-M4-XA95', 'HNTLS6-100-M4-XA96'), ('HNTLS6-100-M4-XA5-XB10', 'HNTLS6-100-M4-XA5-XB9')):
            self.assertEqual(self.same(good), (good, None))
            self.assertIsNone(self.same(bad)[0], bad)

    def test_a_code_without_its_hyphen_names_the_printed_code(self):
        for code, listed in {'HNTLF61800': 'HNTLF6-1800', 'HNTLF6 1800': 'HNTLF6-1800', 'HNTLS6100-M4-XA95': 'HNTLS6-100-M4-XA95'}.items():
            self.assertIn(f': did you mean {listed}?', self.same(code)[1], code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2763)
        kinds = [line.code for line in GEN.codes()] + ['HNTLP6', 'HNTK6', 'HNTL6-100', 'HNTLF5-100']
        for _ in range(800):
            code = rng.choice(kinds)
            for _ in range(rng.choice((0, 1, 1, 2))):
                at = rng.randrange(len(code) + 1)
                code = rng.choice([code[:at] + code[at + 1:], code[:at] + rng.choice('-0159MNPXAB. ') + code[at:]]) or 'H'
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not an ordering code', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        for code in SAMPLES:
            values = READER.parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + '-' + values['rest'], code)


if __name__ == '__main__':
    unittest.main()
