"""MISUMI raised tracks and channels: the printed values, the two code readers and the check on what the recipe draws."""
import csv
import json
import math
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.gdt.chain-rail'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/gdt-rail'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['gdt-rail']
RECIPE = json.loads((PKG / 'gdt-rail.recipe.json').read_text())['commands']
ROWS = {c['params']['name']: {k.removeprefix('param:'): v for k, v in c['params']['values'].items()} for c in RECIPE if c['command'] == 'config.row'}
CODES = [c.code for c in GEN.codes() if c.valid]


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READER.parse(code)[0]['properties']['part_number'], None


def value(expression, names):
    if not isinstance(expression, str):
        return float(expression)
    return float(eval(expression.replace(' mm', ''), {'__builtins__': {}, 'sqrt': math.sqrt, 'tan': math.tan, 'pi': math.pi}, names))


def parameters(code):
    """The numbers SolidCraft has after the reader: the defaults, then the row, then the reader's own values, then the expressions."""
    reply = READER.parse(code)[0]
    raw = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    for source in (ROWS[reply['configuration']], reply['parameters']):
        raw.update({k: v for k, v in source.items() if k in raw})
    names = {}
    for name, expression in raw.items():
        names[name] = value(expression, names)
    return names


def holds(condition, names):
    if condition['type'] == 'not':
        return not holds(condition['condition'], names)
    if condition['type'] in ('all', 'any'):
        return {'all': all, 'any': any}[condition['type']](holds(c, names) for c in condition['conditions'])
    assert condition['operator'] == 'eq'
    return names[condition['parameter']] == float(condition['expression'])


def suppressed(names):
    return {r['effect']['feature'] for c in RECIPE if c['command'] == 'config.rule' for r in c['params']['rules']
            if r['effect']['value'] and holds(r['condition'], names)}


def circle(center, radius, axis):
    """A closed edge as SolidCraft gives it: start and end are one point, mid is opposite."""
    across = 1 if axis == 0 else 0
    start, mid = list(center), list(center)
    start[across] += radius
    mid[across] -= radius
    return {'start': start, 'mid': mid, 'end': list(start)}


def wall(center, radius, axis):
    return {'surface_type': 'cylinder', 'centroid': list(center),
            'cylinder': {'radius': radius, 'origin': list(center), 'axis': [float(i == axis) for i in range(3)]}}


def flat(center, normal, area=1.0):
    return {'surface_type': 'plane', 'centroid': list(center), 'plane_normal': [float(v) for v in normal], 'area': area}


# 2019 US p.1533, typed from the page a second time: A, B, C, D, then E, F, G, H for the channel, then kg/m.
PRINTED = {'GDT40': '7.4 2.4 20 10 0.16', 'GDT50': '8.8 2.8 20 10 0.16', 'GDT60': '11.8 3.5 25 10 0.36',
           'GDC40': '5 7.4 25 30 8.3 13.2 11.7 13.4 0.58', 'GDC50': '6.4 8.8 30 35 10.7 16.5 14.5 16.2 0.8',
           'GDC60': '7.4 11.8 35 40 12.5 19.8 18.5 20.5 1.04'}


def offered():
    return [f'{key}-{length}' for key in PRINTED for length in (450, 950, 2000)]


def section(rectangle, cuts):
    '''The flat faces of a rectangle (y0, z0, y1, z1) less the cut rectangles: (middle y, middle z, normal y, normal z) of every straight side.'''
    ys = sorted({v for r in [rectangle, *cuts] for v in (r[0], r[2])})
    zs = sorted({v for r in [rectangle, *cuts] for v in (r[1], r[3])})

    def solid(y, z):
        within = lambda r: r[0] < y < r[2] and r[1] < z < r[3]
        return within(rectangle) and not any(within(r) for r in cuts)
    middle = lambda values, i: (values[i] + values[i + 1]) / 2 if 0 <= i < len(values) - 1 else math.inf
    out = []
    for turned, across, along in ((False, ys, zs), (True, zs, ys)):
        inside = lambda i, j: solid(*((middle(along, j), middle(across, i)) if turned else (middle(across, i), middle(along, j))))
        for i, at in enumerate(across):
            for sign, near, far in ((1, i - 1, i), (-1, i, i - 1)):
                start = None
                for j in range(len(along)):
                    edge = j < len(along) - 1 and inside(near, j) and not inside(far, j)
                    if edge and start is None:
                        start = along[j]
                    elif not edge and start is not None:
                        half = (start + along[j]) / 2
                        out.append((half, at, 0, sign) if turned else (at, half, sign, 0))
                        start = None
    return out


def built(code, **change):
    '''What SolidCraft would measure on the features of the recipe with the reader's values, as far as the check reads it.'''
    n = parameters(code)
    n.update(change)
    off = suppressed(n)
    points = [[value(v, n) for v in p] for p in next(c['params']['points'] for c in RECIPE if c['command'] == 'sketch.line')]
    whole = (points[0][0], points[0][1], points[2][0], points[2][1])
    cuts = []
    for p in (c['params'] for c in RECIPE if c['command'] == 'solid.box' and c['params']['name'] not in off):
        start, y, z = (value(v, n) for v in p['corner'])
        assert start < 0 and start + value(p['length'], n) > n['bar_l']
        cuts.append((y, z, y + value(p['width'], n), z + value(p['height'], n)))
    sides = section(whole, cuts)
    faces = [flat((n['bar_l'] / 2, y, z), (0, ny, nz)) for y, z, ny, nz in sides]
    ys, zs = [s[0] for s in sides if s[2]], [s[1] for s in sides if s[3]]
    return {'bodies': [{'closed': True, 'bbox': {'min': [0, min(ys), min(zs)], 'max': [n['bar_l'], max(ys), max(zs)]}}]}, faces


def failed(code, reply=None, part=None):
    return [r[1] for r in checker.evaluate(part or GEN.parse(code), *(reply or built(code))).rows if r[0] is False]


class Printed(unittest.TestCase):
    def test_every_table_cell(self):
        self.assertEqual({k: ' '.join(r[c] for c in [*'ABCDEFGH', 'kg_per_m'] if r[c]) for k, r in cat.SIZES.items()}, PRINTED)
        self.assertEqual(cat.LENGTHS, ['450', '950', '2000'])

    def test_recipe_rows(self):
        self.assertEqual(ROWS, {k: dict(zip(('rib_a', 'rib_b', 'wide_c', 'high_d'), v.split())) for k, v in PRINTED.items()})

    def test_the_slot_steps_down_in_order(self):
        for key, r in cat.SIZES.items():
            if r['type'] == 'GDC':
                a, b, c, d, e, f, g, h = (float(r[k]) for k in 'ABCDEFGH')
                self.assertTrue(a < e < f < c and b < g < h < d, key)

    def test_the_printed_mass_of_gdt60_does_not_fit(self):
        density = {}
        for code in ('GDT40-450', 'GDT50-450', 'GDT60-450', 'GDC40-450', 'GDC50-450', 'GDC60-450'):
            p = GEN.parse(code)
            area = p.C * (p.D - p.B) + p.A * p.B if p.type == 'GDT' else p.C * p.D - p.E * p.B - p.F * (p.G - p.B) - p.A * (p.H - p.G)
            density[p.type + p.no] = 1000 * p.mass_per_m / area
        self.assertGreater(density.pop('GDT60'), 1.7)
        self.assertTrue(all(.93 <= v <= .95 for v in density.values()), density)


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in CODES:
            self.assertEqual(failed(code), [], code)

    def test_every_wrong_value_fails(self):
        for code, names in (('GDT50-450', 'rib_a rib_b wide_c high_d bar_l'), ('GDC50-450', 'rib_a rib_b wide_c high_d bar_l slot_e pocket_f pocket_d groove_h')):
            n = parameters(code)
            for name in names.split():
                for by in (-.1, .1):
                    self.assertNotEqual(failed(code, built(code, **{name: n[name] + by})), [], (code, name, by))
        self.assertNotEqual(failed('GDT50-450', built('GDC50-450')), [])
        self.assertNotEqual(failed('GDC50-450', built('GDT50-450')), [])

    def test_swapped_letters_fail(self):
        for code, letters in (('GDT50-450', 'ABCD'), ('GDC50-450', 'ABCDEFGH')):
            for i, a in enumerate(letters):
                for b in letters[i + 1:]:
                    wrong, part = GEN.parse(code), GEN.parse(code)
                    setattr(wrong, a, getattr(part, b))
                    setattr(wrong, b, getattr(part, a))
                    self.assertNotEqual(failed(code, part=wrong), [], (code, a, b))

    def test_a_section_turned_over_fails(self):
        for code in ('GDT50-450', 'GDC50-450'):
            high = parameters(code)['high_d']
            measurement, faces = built(code)
            for face in faces:
                face['centroid'][2] = high - face['centroid'][2]
                face['plane_normal'][2] *= -1
            self.assertNotEqual(failed(code, (measurement, faces)), [], code)

    def test_the_mass_is_a_gap(self):
        rows = checker.evaluate(GEN.parse('GDT60-450'), *built('GDT60-450')).rows
        self.assertEqual([r[1] for r in rows if r[0] == 'GAP'], ['mass per meter'])


class Readers(unittest.TestCase):
    def refused(self, code, message):
        self.assertEqual(python(code), (None, message))
        self.assertEqual(solidcraft(code), (None, message))

    def test_offered_codes(self):
        for code in CODES + list(offered()):
            self.assertEqual(python(code), (code, None))
            self.assertEqual(solidcraft(code), (code, None))

    def test_the_sample_codes_build_every_row(self):
        self.assertLess(len(CODES), 150)
        self.assertEqual({READER.parse(c)[0]['configuration'] for c in CODES}, set(ROWS))
        self.assertEqual({GEN.parse(c).type for c in CODES}, set(cat.TYPES))

    def test_refusals_of_codes_txt(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 8)
        for line in lines:
            code, reason = line[1:].split('  # ')
            with self.subTest(code=code):
                self.refused(code, reason)

    def test_small_letters_and_one_separator_after_the_type(self):
        code = CODES[0]
        typ = GEN.parse(code).type
        for loose in (code.lower(), f'{typ} {code[len(typ):]}', f'{typ}-{code[len(typ):]}'):
            self.assertEqual((python(loose), solidcraft(loose)), ((code, None),) * 2)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1533)
        letters = sorted(set(''.join(CODES))) + [' ', '.', '/']
        for _ in range(800):
            code = rng.choice(CODES)
            for _ in range(rng.randint(1, 2)):
                at = rng.randrange(len(code) + 1)
                code = rng.choice([code[:at] + code[at + 1:], code[:at] + rng.choice(letters) + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        for code in CODES:
            reply = READER.parse(code)[0]
            again = READER.call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(again['part_type'] + again['code'], code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in CODES:
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('gdt-rail').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), [[str(v) for v in row] for row in rows], name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        names = [c['params']['name'] for c in RECIPE if c['command'] == 'parameters.add']
        self.assertLess(len(names), 64)
        self.assertNotIn('g', names)
        self.assertNotIn('Body', [c['params'].get('body_name') for c in RECIPE])


if __name__ == '__main__':
    unittest.main()
