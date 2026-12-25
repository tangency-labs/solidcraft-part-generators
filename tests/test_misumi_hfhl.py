"""MISUMI aluminum angles, channels, flat bars and tubes: the printed values, the check (wrong plane, wrong end, mirror image), the recipes and the readers."""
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

ID = 'misumi.hfhl.aluminum-profile'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGNS = {'HFHL': 'hfhl-angle', 'HFHC': 'hfhl-channel', 'HFHF': 'hfhl-flat', 'HFHQ': 'hfhl-tube'}
EXAMPLES = ('HFHL2040-2-90-N8-XA42-XB62-YA20-YB42', 'HFHC2040-2-90-N8-XA50-YA20-ZA20-ZB42', 'HFHF20-2-90-N8-YA20-YB55', 'HFHQ2040-2-90-N8-YA60-ZA20-QA45')
PLAIN = ('HFHL2040-2-90', 'HFHC2040-2-90', 'HFHF20-2-90', 'HFHQ2040-2-90')

# 2019 US pp.2884 and 2885, column Sectional Area in the order of the tables.
AREAS = {'HFHL': [86, 76, 111, 116, 171, 141, 216, 116, 171, 275, 156, 231, 375, 291, 575, 864, 1164, 1764], 'HFHC': [82, 112, 112, 152, 142, 282],
         'HFHQ': [81, 126, 144, 224, 184, 284, 224, 344, 304, 464, 384]}


def commands(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def circle(a, b, c):
    """Center and radius of the circle through three points of a sketch."""
    square = lambda p: p[0] * p[0] + p[1] * p[1]
    det = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    x = (square(a) * (b[1] - c[1]) + square(b) * (c[1] - a[1]) + square(c) * (a[1] - b[1])) / det
    y = (square(a) * (c[0] - b[0]) + square(b) * (a[0] - c[0]) + square(c) * (b[0] - a[0])) / det
    return [x, y], math.dist(a, (x, y))


def numbers_of(code):
    """The parameters of the recipe with the row and the values the reader gives for `code`, and the features the rules switch off."""
    design = DESIGNS[code[:4]]
    recipe, reply = commands(design), READERS[design].parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in recipe if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    row = next(c['params']['values'] for c in recipe if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k[6:]: v for k, v in row.items()})
    values.update({k: v for k, v in reply['parameters'].items() if k in values})
    values = {k: float(v) for k, v in values.items()}
    off = set()
    for rule in next(c['params']['rules'] for c in recipe if c['command'] == 'config.rule'):
        condition, true = rule['condition'], True
        if condition['type'] == 'not':
            condition, true = condition['condition'], False
        assert condition['operator'] == 'le'
        if (values[condition['parameter']] <= float(condition['expression'])) == true and rule['effect']['value']:
            off.add(rule['effect']['feature'])
    return recipe, values, off


def built(code, change=None):
    """inspect.measure and model.faces of the recipe, every number worked out: the walls of the section sketches and the holes that are switched on."""
    recipe, numbers, off = numbers_of(code)
    numbers.update(change or {})
    at = lambda v: [at(x) for x in v] if isinstance(v, list) else float(eval(v, {'__builtins__': {}}, numbers)) if isinstance(v, str) else float(v)
    length, faces, points = numbers['length'], [], []
    for c in recipe:
        p = c['params']
        if c['command'] == 'sketch.line':
            a, b = at(p['points'])
            size = math.dist(a, b)
            points += [a, b]
            faces.append({'surface_type': 'plane', 'plane_normal': [0, (b[1] - a[1]) / size, (a[0] - b[0]) / size],
                          'centroid': [length / 2, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2]})
        elif c['command'] == 'sketch.arc.three_point':
            center, radius = circle(at(p['start']), at(p['through']), at(p['end']))
            faces.append({'surface_type': 'cylinder', 'centroid': [length / 2, *center], 'cylinder': {'radius': radius, 'origin': [0, *center], 'axis': [1, 0, 0]}})
        elif c['command'] == 'solid.cylinder' and p['name'] not in off:
            base, height, axis = at(p['base']), at(p['height']), 'XYZ'.index(p['axis'])
            middle = [v + (height / 2 if i == axis else 0) for i, v in enumerate(base)]
            faces.append({'surface_type': 'cylinder', 'centroid': middle,
                          'cylinder': {'radius': at(p['diameter']) / 2, 'origin': base, 'axis': [int(i == axis) for i in range(3)]}})
    faces += [{'surface_type': 'plane', 'plane_normal': [1, 0, 0], 'centroid': [x, -1, 1]} for x in (0, length)]
    low, high = [min(p[i] for p in points) for i in (0, 1)], [max(p[i] for p in points) for i in (0, 1)]
    return {'bodies': [{'closed': True, 'bbox': {'min': [0, *low], 'max': [length, *high]}}]}, faces


def verdicts(code, measured=None):
    return checker.evaluate(GEN.parse(code), *(measured or built(code))).rows


def failed(code, measured=None):
    return [r[1] for r in verdicts(code, measured) if label(r[0]) == 'FAIL']


def flipped(code, axis):
    """The bar mirrored along one axis and moved back over the printed box."""
    measurement, faces = built(code)
    box = measurement['bodies'][0]['bbox']
    total = box['min'][axis] + box['max'][axis]
    for f in faces:
        spots = [f['centroid']] + ([f['cylinder']['origin']] if 'cylinder' in f else [])
        for spot in spots:
            spot[axis] = total - spot[axis]
    return measurement, faces


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    return (None, message) if design is None else (READERS[design].parse(code)[0]['properties']['part_number'], None)


class Printed(unittest.TestCase):
    def test_sizes_agree_with_the_printed_section_areas(self):
        """A, B and T typed from the tables give the printed area of every angle, channel and tube, the corner rounds left out."""
        for typ, areas in AREAS.items():
            rows = [r for r in cat.PROFILES.values() if r['type'] == typ]
            self.assertEqual([r['area_mm2'] for r in rows], areas)
            for r in rows:
                a, b, t = r['side_a'], r['side_b'], r['wall_t']
                self.assertAlmostEqual({'HFHL': t * (a + b - t), 'HFHC': t * (2 * a + b - 2 * t), 'HFHQ': 2 * t * (a + b - 2 * t)}[typ], r['area_mm2'])

    def test_flat_bars_agree_with_the_printed_mass(self):
        """The area column of A 25 is wrong on the page (75, 125, 184), the mass column is not: every bar has the 2.7 g/cm3 of the others."""
        rows = [r for r in cat.PROFILES.values() if r['type'] == 'HFHF']
        self.assertEqual([(r['side_b'], r['side_a']) for r in rows],
                         [(10, 3), (15, 2), (15, 3), (20, 2), (20, 3), (20, 5), (25, 2), (25, 3), (25, 5), (30, 2), (30, 3), (30, 5), (40, 3), (40, 5), (50, 3), (50, 5)])
        for r in rows:
            self.assertAlmostEqual(r['mass_kg_m'] / (r['side_a'] * r['side_b'] * 1e-3), 2.7, delta=.06)

    def test_holes_as_printed(self):
        self.assertEqual({k: r['d'] for k, r in cat.HOLES.items()}, {'N3': 3.5, 'N4': 4.5, 'N5': 5.5, 'N6': 6.5, 'N8': 9})
        self.assertEqual({k: t['planes'] for k, t in cat.TYPES.items()}, {'HFHL': 'X|Y', 'HFHC': 'X|Y|Z', 'HFHF': 'Y', 'HFHQ': 'X|Y|Z|Q'})
        self.assertEqual({k for k, r in cat.SIZES.items() if r['screws'] == 'N3|N4|N5'}, {'HFHL1530', 'HFHC1515', 'HFHC1530', 'HFHF10', 'HFHQ1515', 'HFHQ1530'})

    def test_every_row_has_a_code(self):
        built_rows = {line.code[:4] + '-'.join(line.code[4:].split('-')[:2]) for line in GEN.codes() if line.valid}
        self.assertEqual(built_rows, set(cat.PROFILES))


class Recipe(unittest.TestCase):
    def test_static(self):
        for typ, design in DESIGNS.items():
            folder = GEN.dir / 'parametric' / design
            self.assertEqual(recipe_static.check(folder), [])
            manifest = tomllib.loads((folder / 'generator.toml').read_text())
            self.assertEqual(manifest['id'], design)
            names = [c['params']['name'] for c in commands(design) if c['command'] == 'parameters.add']
            self.assertNotIn('g', names)
            self.assertLessEqual(len(names), 64)
            self.assertEqual({typ + c['params']['name'] for c in commands(design) if c['command'] == 'config.row'}, {k for k in cat.PROFILES if k.startswith(typ)})
            self.assertEqual(commands(design)[-1]['command'], 'config.activate')
        self.assertEqual({p.name for p in (GEN.dir / 'parametric').iterdir()}, set(DESIGNS.values()))
        self.assertLessEqual(len(tomllib.loads((GEN.dir / 'generator.toml').read_text())['name']), 128)

    def test_sections_are_closed(self):
        for code in PLAIN:
            recipe, numbers, _ = numbers_of(code)
            at = lambda v: [at(x) for x in v] if isinstance(v, list) else float(eval(v, {'__builtins__': {}}, numbers)) if isinstance(v, str) else float(v)
            chain = []
            for c in recipe:
                if c['command'] == 'sketch.line':
                    chain.append(at(c['params']['points']))
                elif c['command'] == 'sketch.arc.three_point':
                    chain.append(at([c['params']['start'], c['params']['end']]))
                elif c['command'] == 'sketch.finish':
                    for one, two in zip(chain, chain[1:] + chain[:1]):
                        self.assertLess(math.dist(one[1], two[0]), 1e-9, code)
                    chain = []

    def test_holes_cut_one_wall_only(self):
        for code in PLAIN:
            design = DESIGNS[code[:4]]
            for c in commands(design):
                if c['command'] == 'solid.cylinder':
                    self.assertEqual(c['params']['height'], 'wall_t+2')
        for key, row in cat.PROFILES.items():
            if not key.startswith('HFHF'):
                self.assertGreater(min(row['side_a'], row['side_b']) - 2 * row['wall_t'], 1, key)     # the tool ends in the air

    def test_the_rules_switch_exactly_the_holes_of_the_code(self):
        for code in (*EXAMPLES, *PLAIN):
            recipe, _, off = numbers_of(code)
            every = {c['params']['name'] for c in recipe if c['command'] == 'solid.cylinder'}
            self.assertEqual(every - off, {f'Hole{p}{letter}' for p, letter, _ in GEN.parse(code).holes}, code)

    def test_tables_follow_the_data(self):
        for design in DESIGNS.values():
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)


class Check(unittest.TestCase):
    def test_every_code_passes(self):
        for line in GEN.codes():
            if line.valid:
                self.assertEqual(failed(line.code), [], line.code)

    def test_every_size_is_checked(self):
        for code in EXAMPLES:
            _, numbers, off = numbers_of(code)
            on = {f'{p}_{letter}'.lower() for p, letter, _ in GEN.parse(code).holes}
            used = {'side_a', 'side_b', 'wall_t', 'corner_r', 'length', 'hole_d'} | on
            if code.startswith('HFHF'):
                used.remove('wall_t')                                 # only the depth of the holes; T of a flat bar is side_a
            for name in used:
                self.assertTrue(failed(code, built(code, {name: numbers[name] + .05})), (code, name))

    def test_swapped_sides_fail(self):
        for code in PLAIN:
            numbers = numbers_of(code)[1]
            self.assertTrue(failed(code, built(code, {'side_a': numbers['side_b'], 'side_b': numbers['side_a']})), code)

    def test_mirrored_bars_fail(self):
        for code in EXAMPLES:
            self.assertTrue(failed(code, flipped(code, 0)), code)              # holes counted from the other end
        for code in (EXAMPLES[0], EXAMPLES[1], EXAMPLES[3]):
            self.assertTrue(failed(code, flipped(code, 1)), code)              # the legs on the other side, or Q for Y
            self.assertTrue(failed(code, flipped(code, 2)), code)              # upside down, or Z for X

    def test_a_hole_in_the_wrong_wall_fails(self):
        self.assertTrue(failed('HFHC2040-2-90-N8-XA50', built('HFHC2040-2-90-N8-ZA50')))
        self.assertTrue(failed('HFHQ2040-2-90-N8-YA60', built('HFHQ2040-2-90-N8-QA60')))
        self.assertTrue(failed('HFHQ2040-2-90-N8-XA50-ZA50', built('HFHQ2040-2-90-N8-XA50')))
        self.assertEqual(failed('HFHQ2040-2-90-N8-XA50-ZA50'), [])

    def test_a_missing_or_blind_hole_fails(self):
        for code in EXAMPLES:
            measurement, faces = built(code)
            at = next(i for i, f in enumerate(faces) if 'cylinder' in f and not f['cylinder']['axis'][0])
            self.assertTrue(failed(code, (measurement, faces[:at] + faces[at + 1:])), code)
        measurement, faces = built('HFHL4040-3-200-N6-XA50')
        floor = {'surface_type': 'plane', 'plane_normal': [0, 0, 1], 'centroid': [50, -20, 1.5]}
        self.assertEqual(failed('HFHL4040-3-200-N6-XA50', (measurement, [*faces, floor])), ['plane X, holes go through the wall: floors found'])

    def test_an_empty_measurement_fails(self):
        for code in PLAIN:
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
        self.assertGreaterEqual(len(lines), 20)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            self.assertEqual(self.same(code), (None, message), code)

    def test_the_edges_of_every_range(self):
        for good, bad in (('HFHF10-3-50', 'HFHF10-3-49'), ('HFHQ5050-2-2000', 'HFHQ5050-2-2001'), ('HFHF15-3-100-N8-YA9', 'HFHF15-3-100-N8-YA8'),
                          ('HFHF15-3-100-N8-YA91', 'HFHF15-3-100-N8-YA92'), ('HFHF15-3-100-N3-YA7', 'HFHF15-3-100-N3-YA6'),
                          ('HFHF15-3-100-N3-YA93', 'HFHF15-3-100-N3-YA94'), ('HFHF15-3-100-N8-YA10-YB20', 'HFHF15-3-100-N8-YA10-YB19'),
                          ('HFHF10-3-100-N5-YA20', 'HFHF10-3-100-N6-YA20'), ('HFHL2525-3-100', 'HFHL2525-2-100')):
            self.assertEqual(self.same(good), (good, None))
            self.assertIsNone(self.same(bad)[0], bad)

    def test_the_order_of_the_holes(self):
        good = 'HFHQ3030-2-500-N5-XA20-XB60-XC100-XD140-XE180-ZA20-QA300'
        self.assertEqual(self.same(good), (good, None))
        for tail, words in {'YA20-XA40': 'plane by plane', 'XB40': 'in the order A', 'XA40-XC80': 'in the order A', 'XA40-XA80': 'in the order A',
                            'XA20-XB60-XC100-XD140-XE180-XF220': 'up to five holes', 'WA20': 'plane W is not printed', 'XA80-XB40': 'must be larger'}.items():
            self.assertIn(words, self.same('HFHQ3030-2-500-N5-' + tail)[1], tail)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2884)
        kinds = [line.code for line in GEN.codes()] + ['HFHX20-2-100', 'HFHL', 'HFHL-2040-2-90']
        for _ in range(800):
            code = rng.choice(kinds)
            for _ in range(rng.choice((0, 1, 1, 2))):
                at = rng.randrange(len(code) + 1)
                code = rng.choice([code[:at] + code[at + 1:], code[:at] + rng.choice('-0159NXYZQAB. ') + code[at:]]) or 'H'
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not an ordering code', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        for code in (*EXAMPLES, *PLAIN):
            values = READERS[DESIGNS[code[:4]]].parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + values['rest'], code)


if __name__ == '__main__':
    unittest.main()
