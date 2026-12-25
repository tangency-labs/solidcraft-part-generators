"""MISUMI belt fittings TBCF: the printed values, the two code readers and the check on what the recipe draws."""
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

ID = 'misumi.tbcf.configurable-rack'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/tbcf-rack'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['tbcf-rack']
RECIPE = json.loads((PKG / 'tbcf-rack.recipe.json').read_text())['commands']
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
    return float(eval(expression.replace(' mm', '').replace(' deg', '*pi/180'), {'__builtins__': {}, 'sqrt': math.sqrt, 'sin': math.sin, 'cos': math.cos, 'tan': math.tan, 'pi': math.pi}, names))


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
    got, wanted = names[condition['parameter']], float(condition['expression'])
    return {'eq': got == wanted, 'ge': got >= wanted}[condition['operator']]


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


# 2019 US p.1449, typed from the page a second time. Per belt type: A, T1, h, largest L; then per width: W, B, P range, screw sizes.
PRINTED = {
    'MXL': ('26 4 0.6 17', {'025': '6.4 18 11 11 3', '037': '9.5 22 14 15 3', '050': '12.7 26 17 19 3|4'}),
    'XL': ('66 6 1.3 57', {'025': '6.4 24 11 17', '031': '7.9 25 12 18', '037': '9.5 26 14 19', '050': '12.7 30 17 23'}),
    'L': ('124 8 2.05 115', {'050': '12.7 32 17 25', '075': '19.1 38 24 31', '100': '25.4 46 30 39'}),
    'H': ('165 10 2.55 156', {'075': '19.1 38 24 31', '100': '25.4 46 30 39', '150': '38.1 58 43 51', '200': '50.8 70 55 63'}),
    'S2M': ('26 4 0.9 17', {'040': '4 16 8 9 3', '060': '6 18 10 11 3', '100': '10 24 14 17 3|4'}),
    'S3M': ('39 4 1.25 30', {'060': '6 18 10 11 3', '100': '10 22 14 15 3', '150': '15 28 19 21 3|4'}),
    'S5M': ('65 6 2 56', {'100': '10 26 14 19', '150': '15 32 19 25', '250': '25 42 29 35'}),
    'S8M': ('104 8 3 95', {'150': '15 34 19 27', '250': '25 44 29 37', '300': '30 50 34 43', '400': '40 60 44 53'}),
    'MA3': ('39 4 1.1 30', {'070': '7 20 11 13', '100': '10 24 14 17', '150': '15 29 19 22'}),
    'MA5': ('65 6 1.7 56', {'100': '10 26 14 19', '150': '15 32 19 25', '250': '25 42 29 35'}),
    'MA8': ('104 8 2.8 95', {'150': '15 34 19 27', '200': '20 39 24 32', '250': '25 45 29 38', '400': '40 60 44 53'}),
    'T5': ('65 6 1.4 56', {'100': '10 26 14 19', '150': '15 32 19 25', '200': '20 38 24 31', '250': '25 43 29 36'}),
    'T10': ('130 8 2.7 121', {'150': '15 34 19 27', '200': '20 40 24 33', '250': '25 44 29 37', '300': '30 50 34 43', '400': '40 60 44 53', '500': '50 70 54 63'}),
    'AT5': ('65 6 1.4 56', {'100': '10 26 14 19', '150': '15 32 19 25'}),
    'AT10': ('130 8 2.7 121', {'150': '15 34 19 27', '200': '20 40 24 33', '250': '25 44 29 37'})}
THROUGH = {'3': 3.5, '4': 4.5, '5': 5.5}
DERIVED = ('shoulder', 'pitch_x')
FULL = [f'TBCF-S5M250-{n}H-{spec}-L48-P31' for n in (4, 6, 8) for spec in ('N3', 'N4', 'M3', 'M4', 'M5')]


def offered():
    '''One code of every size with the smallest hole, and every hole count and specification on one size.'''
    for belt, (shared, widths) in PRINTED.items():
        for width, own in widths.items():
            smallest = math.ceil(2 * (float(own.split()[0]) + 4)) / 2                      # W + 3 + 1, in steps of 0.5
            yield f'TBCF-{belt}{width}-4H-M3-L12-P{max(smallest, float(own.split()[2])):g}'
    yield from FULL


def numbers(code, **change):
    n = parameters(code)
    n.update(change)
    for name in DERIVED:
        n[name] = value(next(c['params']['expression'] for c in RECIPE if c['params'].get('name') == name), n)
    return n


def built(code, **change):
    '''What SolidCraft would measure on the features of the recipe with the reader's values, as far as the check reads it.'''
    n = numbers(code, **change)
    off = suppressed(n)
    span = {}
    for p in (c['params'] for c in RECIPE if c['command'] == 'solid.box'):
        low = [value(v, n) for v in p['corner']]
        span[p['name']] = low, [a + value(p[k], n) for a, k in zip(low, ('length', 'width', 'height'))]
    (low, top), (_, strip) = span['RackPlate'], span['ToothStrip']
    faces = [flat((0, 0, low[2]), (0, 0, -1)), flat((0, 0, strip[2]), (0, 0, 1))]
    for side in (-1, 1):
        faces += [flat((0, side * (top[1] + strip[1]) / 2, top[2]), (0, 0, 1)), flat((0, side * top[1], top[2] / 2), (0, side, 0)),
                  flat((0, side * strip[1], (top[2] + strip[2]) / 2), (0, side, 0))]
    edges, threads, axes = [], [], {}
    for p in (c['params'] for c in RECIPE if c['command'] == 'solid.cylinder' and c['params']['name'] not in off):
        base = axes[p['name']] = [value(v, n) for v in p['base']]
        assert base[2] < low[2] and base[2] + value(p['height'], n) > top[2]
        faces.append(wall(base, value(p['diameter'], n) / 2, 2))
        edges += [circle((base[0], base[1], z), value(p['diameter'], n) / 2, 2) for z in (low[2], top[2])]
    for p in (c['params'] for c in RECIPE if c['command'] == 'solid.thread' and c['params']['name'] not in off):
        x, y, _ = axes['Hole' + p['name'].split('No')[1]]
        threads.append({'designation': p['designation'], 'axis': [0.0, 0.0, 1.0], 'axis_point': [x, y, 0.0], 'start': 0.0, 'end': value(p['length'], n)})
    return {'bodies': [{'name': 'Rack', 'closed': True, 'bbox': {'min': low, 'max': [top[0], top[1], strip[2]]}}]}, faces, edges, threads


def failed(code, reply=None, part=None):
    return [r[1] for r in checker.evaluate(part or GEN.parse(code), *(reply or built(code))).rows if r[0] is False]


class Printed(unittest.TestCase):
    def test_every_table_cell(self):
        def cells(row, letters):
            return ' '.join(f'{float(row[c]):g}' for c in letters.split())
        for belt, (shared, widths) in PRINTED.items():
            rows = {r['width']: r for r in cat.SIZES.values() if r['belt'] == belt}
            self.assertEqual({k: f"{cells(r, 'W B P_min P_max')} {r['screws']}" for k, r in rows.items()},
                             {k: v if len(v.split()) == 5 else v + ' 3|4|5' for k, v in widths.items()}, belt)
            self.assertEqual({(cells(r, 'A T1 h L_max'), r['L_min']) for r in rows.values()}, {(shared, '6')}, belt)
        self.assertEqual(cat.SCREWS, THROUGH)
        self.assertEqual(cat.COLUMNS, {'4H': 2, '6H': 3, '8H': 4})
        self.assertEqual(cat.LIMITS, {'end_wall': 6, 'between': 3, 'side_wall': 4, 'tooth_gap': 1, 'P_step': .5})

    def test_recipe_rows(self):
        self.assertEqual(list(ROWS), list(cat.SIZES))
        for key, row in ROWS.items():
            self.assertEqual(row, {n: cat.SIZES[key][c] for n, c in zip('belt_w plate_a plate_b rack_t tooth_h'.split(), ('W', 'A', 'B', 'T1', 'h'))}, key)


class Limits(unittest.TestCase):
    def test_both_readers_hold_every_printed_limit(self):
        '''Every L and P about the ends of the ranges, against the limits worked out here once more.'''
        for size in ('MXL050', 'S5M250', 'S2M100', 'T5250', 'H075'):
            belt = next(b for b in sorted(PRINTED, key=len, reverse=True) if size.startswith(b))
            shared, widths = PRINTED[belt]
            A, _, _, longest = map(float, shared.split())
            W, B, low, high = map(float, widths[size[len(belt):]].split()[:4])
            screws = (widths[size[len(belt):]].split() + ['3|4|5'])[4].split('|')
            for count, columns in ((4, 2), (6, 3), (8, 4)):
                for spec in ('N3', 'M3', 'N4', 'M4', 'N5', 'M5'):
                    hole = float(spec[1]) if spec[0] == 'M' else THROUGH[spec[1]]
                    middle = min(p / 2 for p in range(2 * int(low), 200) if p / 2 >= round(W + hole + 1, 6))
                    for long in {5, 6, 7, 12, 15, 18, 21, 24, int(longest) - 3, int(longest) - 1, int(longest), int(longest) + 1}:
                        for across in {low - .5, low, middle - .5, middle, high - .5, high, high + .5}:
                            fits = (spec[1] in screws and 6 <= long <= longest and low <= across <= high and (count < 8 or long % 3 == 0)
                                    and A >= long + hole + 6 and long >= (columns - 1) * (hole + 3) and B >= across + hole + 4 and across >= round(W + hole + 1, 6))
                            code = f'TBCF-{size}-{count}H-{spec}-L{long}-P{across:g}'
                            ours = python(code)
                            self.assertEqual(ours, solidcraft(code))
                            self.assertEqual(ours[1] is None, fits, code)

    def test_each_limit_has_its_own_words(self):
        for tail, words in (('4H-M4-L56-P31', 'too long'), ('8H-M4-L18-P31', 'too short'), ('4H-N5-L48-P35', 'too wide'), ('4H-N5-L48-P31', 'too narrow'),
                            ('8H-M4-L47-P31', 'multiple of 3'), ('4H-M4-L57-P31', 'outside 6-56'), ('4H-M4-L48-P36', 'outside 29-35')):
            self.assertIn(words, python('TBCF-S5M250-' + tail)[1])


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in CODES + FULL:
            self.assertEqual(failed(code), [], code)

    def test_every_wrong_value_fails(self):
        for code in FULL:
            n = parameters(code)
            names = 'belt_w plate_a plate_b rack_t tooth_h hole_l hole_p'.split() + (['hole_d'] if not n['tapped'] else [])
            for name in names:
                for by in (-.1, .1):
                    self.assertNotEqual(failed(code, built(code, **{name: n[name] + by})), [], (code, name, by))
            for change in ({'columns': 2 if n['columns'] > 2 else 3}, {'tapped': 1 - n['tapped']}):
                self.assertNotEqual(failed(code, built(code, **change)), [], (code, change))
            if n['tapped']:
                self.assertNotEqual(failed(code, built(code, screw_m=8 - n['screw_m'] if n['screw_m'] != 4 else 5)), [], code)

    def test_swapped_letters_fail(self):
        letters = 'W A B T1 h L P d'.split()
        for i, a in enumerate(letters):
            for b in letters[i + 1:]:
                wrong, part = GEN.parse('TBCF-S5M250-6H-N4-L48-P31'), GEN.parse('TBCF-S5M250-6H-N4-L48-P31')
                setattr(wrong, a, getattr(part, b))
                setattr(wrong, b, getattr(part, a))
                self.assertNotEqual(failed(part.code, part=wrong), [], (a, b))

    def test_a_rack_turned_upside_down_fails(self):
        for code in CODES:
            measurement, faces, edges, threads = built(code)
            top = measurement['bodies'][0]['bbox']['max'][2]
            for face in faces:
                face['centroid'][2] = top - face['centroid'][2]
                if 'plane_normal' in face:
                    face['plane_normal'][2] *= -1
            self.assertIn('shoulder T1 - h over the back, +Y side', failed(code, (measurement, faces, edges, threads)))      # the back and the strip only change places


class Threads(unittest.TestCase):
    def test_each_thread_is_added_on_holes_of_its_own_size(self):
        names, seen = {}, []
        for command in RECIPE:
            kind, p = command['command'], command['params']
            if kind == 'parameters.add' and p['unit'] != 'text' and p['name'] not in DERIVED:
                names[p['name']] = value(p['expression'], names)
            elif kind == 'parameters.change':
                self.assertEqual(set(p['changes']), {'screw_m', 'hole_d'})
                names.update({k: float(v) for k, v in p['changes'].items()})
            elif kind == 'solid.thread':
                hole = p['name'].split('No')[1]
                x = -names['hole_l'] / 2 + (int(hole[0]) - 1) * names['hole_l'] / (names['columns'] - 1)
                y = (-1 if hole[1] == 'L' else 1) * names['hole_p'] / 2
                (px, py, pz), far = p['faces'][0]['point'], p['from']
                self.assertEqual(names['hole_d'], cat.TAP[f"{names['screw_m']:g}"])
                for got, wanted in ((px, x + names['hole_d'] / 2), (py, y), (far[0], x), (far[1], y)):
                    self.assertAlmostEqual(got, wanted, 3)
                self.assertTrue(0 < pz < names['rack_t'] - names['tooth_h'])
                self.assertLess(far[2], -100)
                self.assertEqual(p['designation'], f"M{names['screw_m']:g}")
                seen.append(p['name'])
        self.assertEqual(len(set(seen)), 3 * 8)
        self.assertEqual((names['screw_m'], names['hole_d']), (4, 3.3))

    def test_the_default_holes_lie_on_every_plate(self):
        """SolidCraft builds each row with the default holes before a code sets its own, so they must meet the plate beside the teeth."""
        defaults = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add'}
        for name, row in ROWS.items():
            names = {k: float(v) for k, v in row.items()}
            along, across, r = value(defaults['hole_l'], names), value(defaults['hole_p'], names), max(cat.TAP.values()) / 2
            with self.subTest(row=name):
                self.assertLess(along / 2 + r, names['plate_a'] / 2)
                self.assertGreater(along / 3, 2 * r)
                self.assertLess(across / 2 + 1.65, names['plate_b'] / 2)
                self.assertGreater(across / 2 - 1.65, names['belt_w'] / 2)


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

    def test_small_letters_and_any_separator_after_the_type(self):
        code = CODES[0]
        for loose in (code.lower(), code.replace('-', '', 1), code.replace('-', ' ', 1)):
            self.assertEqual((python(loose), solidcraft(loose)), ((code, None),) * 2)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1449)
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
        for name, rows in GEN.module('tables').tables('tbcf-rack').items():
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
