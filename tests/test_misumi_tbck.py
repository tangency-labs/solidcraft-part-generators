"""MISUMI belt fittings TBCK: the printed values, the two code readers and the check on what the recipe draws."""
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

ID = 'misumi.tbck.overpressure-clamp'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/tbck-clamp'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['tbck-clamp']
RECIPE = json.loads((PKG / 'tbck-clamp.recipe.json').read_text())['commands']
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


# 2019 US p.1448, typed from the page a second time. Per belt type: A, T1, T2, T3, h, L, M, d, holes; then per width: W, B, P.
PRINTED = {
    'XL': ('66 6 4.5 2.1 1.3 56 4 4.5 6', {'025': '6.4 24 13', '037': '9.5 26 16', '050': '12.7 30 20'}),
    'L': ('124 8 5.5 3.33 2.05 111 5 5.5 8', {'050': '12.7 32 21', '075': '19.1 38 27', '100': '25.4 46 34'}),
    'H': ('165 10 6.5 4.15 2.55 147 5 5.5 8', {'075': '19.1 38 27', '100': '25.4 46 34', '150': '38.1 58 46', '200': '50.8 70 59'}),
    'S3M': ('39 4 3.5 1.94 1.25 31 3 3.4 6', {'060': '6 18 11'}),
    'S5M': ('65 6 5.5 3.14 2 51 4 4.5 6', {'100': '10 26 17', '150': '15 32 22', '250': '25 42 32'}),
    'S8M': ('104 8 6.5 4.72 3 84 5 5.5 8', {'150': '15 34 23', '250': '25 44 33', '300': '30 50 38', '400': '40 60 48'}),
    'MA3': ('39 4 3.5 1.8 1.1 31 3 3.4 6', {'070': '7 20 13', '100': '10 24 16', '150': '15 29 21'}),
    'MA5': ('65 6 5.5 2.9 1.7 51 4 4.5 6', {'150': '15 32 22'}),
    'MA8': ('104 8 6.5 4.3 2.8 84 5 5.5 8', {'150': '15 34 23', '200': '20 39 28', '250': '25 45 33', '400': '40 60 48'}),
    'T5': ('65 6 4.5 2.2 1.4 51 4 4.5 6', {'100': '10 26 17', '150': '15 32 22', '200': '20 38 27', '250': '25 43 32'}),
    'T10': ('130 8 6.5 4.3 2.7 111 5 5.5 8', {'150': '15 34 23', '250': '25 44 33', '300': '30 50 38', '400': '40 60 48', '500': '50 70 58'}),
    'AT5': ('65 6 4.5 2.6 1.4 51 4 4.5 6', {'150': '15 32 22'}),
    'AT10': ('130 8 6.5 4.3 2.7 111 5 5.5 8', {'200': '20 40 28', '250': '25 44 33'})}
NAMES = 'plate_a rack_t support_t slot_t tooth_h hole_l screw_m hole_d hole_n belt_w plate_b hole_p'.split()
DERIVED = ('shoulder', 'pitch_x')


def offered():
    return [f'TBCK-{belt}{width}' for belt, (_, widths) in PRINTED.items() for width in widths]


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
    (rack, _), (_, strip), (low, high), (cut, floor) = (span[k] for k in ('RackPlate', 'ToothStrip', 'Support', 'Channel'))
    top, half = span['RackPlate'][1], span['ToothStrip'][0][1]
    faces = {'Rack': [flat((0, 0, rack[2]), (0, 0, -1)), flat((0, 0, strip[2]), (0, 0, 1))],
             'SupportPlate': [flat((0, 0, high[2]), (0, 0, 1)), flat((0, 0, floor[2]), (0, 0, -1))]}
    for side in (-1, 1):
        faces['Rack'] += [flat((0, side * (top[1] - half) / 2, top[2]), (0, 0, 1)), flat((0, side * top[1], top[2] / 2), (0, side, 0)),
                          flat((0, side * strip[1], (top[2] + strip[2]) / 2), (0, side, 0))]
        faces['SupportPlate'] += [flat((0, side * (high[1] + floor[1]) / 2, low[2]), (0, 0, -1)), flat((0, side * high[1], (low[2] + high[2]) / 2), (0, side, 0)),
                                  flat((0, side * floor[1], (low[2] + floor[2]) / 2), (0, -side, 0))]
    assert cut[0] < low[0] and cut[2] < low[2]                                  # the channel is open at both ends and below
    edges, threads, axes = {'Rack': [], 'SupportPlate': []}, [], {}
    ends = {'Rack': (rack[2], top[2]), 'SupportPlate': (low[2], high[2])}
    for p in (c['params'] for c in RECIPE if c['command'] == 'solid.cylinder' and c['params']['name'] not in off):
        body, base = p['targets'][0], [value(v, n) for v in p['base']]
        assert base[2] < ends[body][0] and base[2] + value(p['height'], n) > ends[body][1]
        axes[p['name']] = base
        faces[body].append(wall(base, value(p['diameter'], n) / 2, 2))
        edges[body] += [circle((base[0], base[1], z), value(p['diameter'], n) / 2, 2) for z in ends[body]]
    for p in (c['params'] for c in RECIPE if c['command'] == 'solid.thread' and c['params']['name'] not in off):
        if 'Tap' + p['name'].split('No')[1] not in axes:
            continue                                                            # its hole is off
        x, y, _ = axes['Tap' + p['name'].split('No')[1]]
        threads.append({'designation': p['designation'], 'axis': [0.0, 0.0, 1.0], 'axis_point': [x, y, 0.0], 'start': 0.0, 'end': value(p['length'], n)})
    bodies = [{'name': 'Rack', 'closed': True, 'bbox': {'min': rack, 'max': [top[0], top[1], strip[2]]}},
              {'name': 'SupportPlate', 'closed': True, 'bbox': {'min': low, 'max': high}}]
    return {'bodies': bodies}, faces, edges, threads


def failed(code, reply=None, part=None):
    return [r[1] for r in checker.evaluate(part or GEN.parse(code), *(reply or built(code))).rows if r[0] is False]


class Printed(unittest.TestCase):
    def test_every_table_cell(self):
        def cells(row, letters):
            return ' '.join(f'{float(row[c]):g}' for c in letters.split())
        for belt, (shared, widths) in PRINTED.items():
            rows = {r['width']: r for r in cat.SIZES.values() if r['belt'] == belt}
            self.assertEqual({k: cells(r, 'W B P') for k, r in rows.items()}, widths, belt)
            self.assertEqual({cells(r, 'A T1 T2 T3 h L M d holes') for r in rows.values()}, {shared}, belt)
        self.assertEqual([f'TBCK-{k}' for k in cat.SIZES], offered())
        self.assertEqual(cat.DRAWING, {'channel_more': 1})

    def test_recipe_rows(self):
        self.assertEqual(list(ROWS), list(cat.SIZES))
        for belt, (shared, widths) in PRINTED.items():
            for width, own in widths.items():
                row = {k: float(v) for k, v in ROWS[belt + width].items()}
                self.assertEqual([row[k] for k in NAMES], [float(v) for v in f'{shared} {own}'.split()], belt + width)
                self.assertEqual(row['pilot'], cat.TAP[f"{row['screw_m']:g}"])

    def test_the_holes_stay_beside_the_channel_and_inside_the_plate(self):
        for code in CODES:
            p = GEN.parse(code)
            self.assertGreater(p.P / 2 - p.d / 2, p.channel / 2, code)
            self.assertGreater(p.B / 2, p.P / 2 + p.d / 2 + .5, code)
            self.assertLess(p.h, p.T3, code)                                    # the teeth stay clear of the channel floor
            self.assertLess(p.T3, p.T2, code)


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in CODES:
            self.assertEqual(failed(code), [], code)

    def test_every_wrong_value_fails(self):
        for code in ('TBCK-XL025', 'TBCK-L075', 'TBCK-S3M060', 'TBCK-T10500'):
            n = parameters(code)
            for name in [x for x in NAMES if x not in ('screw_m', 'hole_n')] + ['channel_more']:
                for by in (-.1, .1):
                    self.assertNotEqual(failed(code, built(code, **{name: n[name] + by})), [], (code, name, by))
            self.assertNotEqual(failed(code, built(code, hole_n=14 - n['hole_n'])), [], code)
            self.assertNotEqual(failed(code, built(code, screw_m=3 if n['screw_m'] > 3 else 4)), [], code)

    def test_swapped_letters_fail(self):
        letters = 'W A B T1 T2 T3 h L P d'.split()
        for i, a in enumerate(letters):
            for b in letters[i + 1:]:
                wrong, part = GEN.parse('TBCK-L075'), GEN.parse('TBCK-L075')
                if getattr(part, a) == getattr(part, b):                        # T2 and d are both 5.5 on L075
                    wrong, part = GEN.parse('TBCK-H075'), GEN.parse('TBCK-H075')
                setattr(wrong, a, getattr(part, b))
                setattr(wrong, b, getattr(part, a))
                wrong.channel = wrong.W + 1
                self.assertNotEqual(failed(part.code, part=wrong), [], (a, b))

    def test_a_plate_turned_upside_down_fails(self):
        for body, wanted in (('Rack', 'Rack: shoulder T1 - h over the back, +Y side'), ('SupportPlate', 'SupportPlate: channel floor T3 deep, in the middle')):
            for code in CODES:
                measurement, faces, edges, threads = built(code)
                box = next(b['bbox'] for b in measurement['bodies'] if b['name'] == body)
                for face in faces[body]:
                    face['centroid'][2] = box['min'][2] + box['max'][2] - face['centroid'][2]
                    if 'plane_normal' in face:
                        face['plane_normal'][2] *= -1
                self.assertIn(wanted, failed(code, (measurement, faces, edges, threads)))

    def test_a_support_plate_off_the_rack_fails(self):
        measurement, faces, edges, threads = built('TBCK-L075')
        box = measurement['bodies'][1]['bbox']
        box['min'][2] += 1
        box['max'][2] += 1
        self.assertIn('SupportPlate: lower side', failed('TBCK-L075', (measurement, faces, edges, threads)))


class Threads(unittest.TestCase):
    def test_each_thread_is_added_on_a_row_of_its_own_size(self):
        names, seen, hidden = {}, [], set()
        for command in RECIPE:
            kind, p = command['command'], command['params']
            if kind == 'parameters.add' and p['unit'] != 'text' and p['name'] not in DERIVED:
                names[p['name']] = float(p['expression'])
            elif kind == 'parameters.change':
                self.assertIn(p['changes'], list(ROWS.values()))
                names.update({k: float(v) for k, v in p['changes'].items()})
            elif kind == 'timeline.suppress':
                (hidden.add if p['suppressed'] else hidden.discard)(p['feature'])
            elif kind == 'solid.thread':
                hole = 'Tap' + p['name'].split('No')[1]
                self.assertNotIn(hole, hidden)
                column, side = int(hole[3]) - 1, -1 if hole[4] == 'L' else 1
                self.assertLess(column, names['hole_n'] / 2)
                x = -names['hole_l'] / 2 + column * names['hole_l'] / (names['hole_n'] / 2 - 1)
                y = side * names['hole_p'] / 2
                (px, py, pz), far = p['faces'][0]['point'], p['from']
                for got, wanted in ((px, x + names['pilot'] / 2), (py, y), (far[0], x), (far[1], y)):
                    self.assertAlmostEqual(got, wanted, 3)
                self.assertTrue(0 < pz < names['rack_t'] - names['tooth_h'])
                self.assertLess(far[2], -100)
                self.assertEqual(p['designation'], f"M{names['screw_m']:g}")
                seen.append(p['name'])
        self.assertEqual(len(set(seen)), 6 + 6 + 8)
        self.assertEqual({k: float(v) for k, v in ROWS['L075'].items()}, {k: v for k, v in names.items() if k != 'channel_more'})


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
        rng = random.Random(1448)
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
        for name, rows in GEN.module('tables').tables('tbck-clamp').items():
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
