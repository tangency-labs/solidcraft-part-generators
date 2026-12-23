"""MISUMI roller chain sprockets 25B and 35B: the printed values, the refusals, the two code readers, the recipe and the check."""
import dataclasses
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, recipe_units, registry, rhai_static
from runtime.check import label
from tests import rhai_reader

ID = 'misumi.sp25b.sprocket'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/sp25b-sprocket'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['sp25b-sprocket']
RECIPE = json.loads((PKG / 'sp25b-sprocket.recipe.json').read_text())['commands']
FEATURES = {c['params']['name']: c['params'] for c in RECIPE if c['command'].startswith('solid.')}
SWITCHED = {'Groove', 'Keyway', 'TapHole1', 'TapHole2'} | {f'Tap{i}M{m}' for i in (1, 2) for m in (4, 5, 6, 8)}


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


DEG = {'cos': lambda a: math.cos(math.radians(a)), 'sin': lambda a: math.sin(math.radians(a))}


def value(expression, names):
    if not isinstance(expression, str):
        return float(expression)
    return float(eval(expression.replace(' deg', '').replace(' mm', ''), {'__builtins__': {}}, dict(DEG, **names)))


def derived(given):
    """Every parameter of the recipe, with the values of `given` in place of the defaults."""
    names = {}
    for command in RECIPE:
        if command['command'] == 'parameters.add':
            p = command['params']
            names[p['name']] = value(given.get(p['name'], p['expression']), names)
    return names


def solve(code):
    """(parameter values, suppressed features) of the recipe with the row and the parameters the reader gives for `code`."""
    reply = READER.parse(code)[0]
    row = next(c['params'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    names = derived({**{k.removeprefix('param:'): v for k, v in row['values'].items()}, **reply['parameters']})
    off = {}
    for rule in next(c for c in RECIPE if c['command'] == 'config.rule')['params']['rules']:
        condition, negated = rule['condition'], rule['condition']['type'] == 'not'
        condition = condition['condition'] if negated else condition
        assert condition['operator'] == 'eq'
        if (names[condition['parameter']] == float(condition['expression'])) != negated:
            assert rule['effect']['feature'] not in off
            off[rule['effect']['feature']] = rule['effect']['value']
    return names, {f for f, hidden in off.items() if hidden}


def turn(p, degrees):
    c, s = DEG['cos'](degrees), DEG['sin'](degrees)
    return [p[0], p[1] * c - p[2] * s, p[1] * s + p[2] * c]


def circle(x, r):
    return {'start': [x, r, 0.0], 'mid': [x, -r, 0.0], 'end': [x, r, 0.0]}


def gap(names):
    """(bottom of the seat, center of the seat, where the flank crosses the outside circle), the sketch points on YZ: (u, v) = (Y, Z)."""
    at = lambda point: [value(v, names) for v in point]
    arc = next(c['params'] for c in RECIPE if c['command'] == 'sketch.arc.three_point')
    a, b, c = at(arc['start']), at(arc['through']), at(arc['end'])
    d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    sq = [p[0] ** 2 + p[1] ** 2 for p in (a, b, c)]
    center = [(sq[0] * (b[1] - c[1]) + sq[1] * (c[1] - a[1]) + sq[2] * (a[1] - b[1])) / d,
              (sq[0] * (c[0] - b[0]) + sq[1] * (a[0] - c[0]) + sq[2] * (b[0] - a[0])) / d]
    line = next(c['params'] for c in RECIPE if c['command'] == 'sketch.line')['points']
    outer, seat = at(line[0]), at(line[1])
    low, high = 0.0, 1.0            # along the flank from the seat outward to the end of the sketch line
    for _ in range(60):
        mid = (low + high) / 2
        p = [s + mid * (o - s) for s, o in zip(seat, outer)]
        low, high = (mid, high) if math.hypot(*p) < names['tip_d'] / 2 else (low, mid)
    return b, center, p


def built(code):
    """What SolidCraft measures on the recipe: (measurement, faces, edges, threads)."""
    names, off = solve(code)
    return measured(names, off)


def measured(names, off):
    at = lambda v: value(v, names)
    faces, edges, threads = [], [], []
    cylinder = lambda r, origin, axis, center: faces.append(
        {'surface_type': 'cylinder', 'cylinder': {'radius': r, 'origin': origin, 'axis': axis}, 'centroid': center})
    plane = lambda normal, center: faces.append({'surface_type': 'plane', 'plane_normal': normal, 'centroid': center})
    blank, hub, bore = FEATURES['Blank'], FEATURES['Hub'], at(FEATURES['Bore']['diameter']) / 2
    tip, width = at(blank['diameter']) / 2, at(blank['height'])
    count = int(at(FEATURES['Gaps']['count']))
    root, center, corner = gap(names)
    seat, half = math.dist(root, center), math.degrees(math.atan2(corner[1], corner[0]))        # the first gap is above the tooth on +Y
    for k in range(count):
        a = 360 / count * k
        cylinder(seat, turn([0.0, *center], a), [1, 0, 0], turn([width / 2, *root], a))
        cylinder(tip, [0, 0, 0], [1, 0, 0], turn([width / 2, tip, 0.0], a))
        for x in (0.0, width):
            edges.append(dict(zip(('start', 'mid', 'end'), (turn([x, tip, 0.0], a + d) for d in (-half, 0, half)))))
    plane([-1, 0, 0], [0.0, 0.0, 0.0])
    plane([1, 0, 0], [width, 0.0, 0.0])
    start, radius = at(hub['base'][0]), at(hub['diameter']) / 2
    end = start + at(hub['height'])
    plane([1, 0, 0], [end, 0.0, 0.0])
    if 'Groove' not in off:
        box = [[at(v) for v in p] for p in next(c['params'] for c in RECIPE if c['command'] == 'sketch.line' and c['params'].get('closed'))['points']]
        assert box[0][0] == start and box[2][1] > radius
        bottom, start = box[0][1], box[1][0]
        cylinder(bottom, [0, 0, 0], [1, 0, 0], [(box[0][0] + start) / 2, 0.0, 0.0])
        plane([-1, 0, 0], [start, 0.0, 0.0])
        edges.append(circle(start, bottom))
    cylinder(radius, [0, 0, 0], [1, 0, 0], [(start + end) / 2, 0.0, 0.0])
    cylinder(bore, [-1, 0, 0], [1, 0, 0], [end / 2, 0.0, 0.0])
    edges += [circle(start, radius), circle(end, radius), circle(0.0, bore), circle(end, bore)]
    if 'Keyway' not in off:
        box = FEATURES['Keyway']
        top, low = at(box['corner'][1]) + at(box['width']), at(box['corner'][2])
        high = low + at(box['height'])
        plane([0, -1, 0], [end / 2, top, (low + high) / 2])
        for z, side in ((low, 1), (high, -1)):
            plane([0, 0, side], [end / 2, (bore + top) / 2, z])
        edges += [{'start': [x, top, low], 'mid': [x, top, 0.0], 'end': [x, top, high]} for x in (0.0, end)]
    for i in (1, 2):
        if f'TapHole{i}' in off:
            continue
        drill = FEATURES[f'TapHole{i}']
        x, axis = at(drill['base'][0]), drill['axis']
        cylinder(at(drill['diameter']) / 2, [x, 0, 0], axis, [x, axis[1] * radius, axis[2] * radius])
        for name, thread in FEATURES.items():
            if name.startswith(f'Tap{i}M') and name not in off:
                threads.append({'designation': thread['designation'], 'axis_point': [x, axis[1] * radius, axis[2] * radius],
                                'axis': [-v for v in axis], 'start': 0, 'end': at(thread['length'])})
    body = {'closed': True, 'bbox': {'min': [0.0, -tip, -tip], 'max': [end, tip, tip]}}
    return {'bodies': [body]}, faces, edges, threads


def failed(code, parts=None, **changes):
    part = dataclasses.replace(GEN.parse(code), **changes)
    return {r[1] for r in checker.evaluate(part, *(parts or built(code))).rows if label(r[0]) not in ('PASS', 'GAP')}


def mirrored(parts, axis, length=0.0):
    """The same model mirrored in the plane normal to `axis`; X mirrors about the middle of the part."""
    flip = lambda p: [(length - v if axis == 0 else -v) if i == axis else v for i, v in enumerate(p)]
    direction = lambda d: [-v if i == axis else v for i, v in enumerate(d)]
    measurement, faces, edges, threads = parts
    out = []
    for f in faces:
        f = dict(f, centroid=flip(f['centroid']))
        if 'cylinder' in f:
            f['cylinder'] = dict(f['cylinder'], origin=flip(f['cylinder']['origin']))
        else:
            f['plane_normal'] = direction(f['plane_normal'])
        out.append(f)
    return (measurement, out, [{k: flip(v) for k, v in e.items()} for e in edges],
            [dict(t, axis_point=flip(t['axis_point']), axis=direction(t['axis'])) for t in threads])


def listed_codes():
    return [e.code for e in GEN.codes() if e.valid]


class Printed(unittest.TestCase):
    ROWS = {        # Dp, Do, H, GD, L, script l, S bore, N bores, read from the page image
        'SP25B16': (32.55, 36, 25, '', 15, 6, 9, '10|10K|12'), 'SP25B21': (42.61, 46, 28, '', 15, 6, 9, '10|10K|12'),
        'SP25B30': (60.75, 64, 35, '', 15, 6, 9, '12|15|16'), 'SP25B32': (64.78, 68, 40, '', 20, 8, 10, '15|16|20'),
        'SSP25B16': (32.55, 36, 21, '', 16, 6, 9, 10), 'SSP25B20': (40.59, 44, 28, '', 16, 6, 9, '10|12'),
        'SSP25B30': (60.75, 64, 30, '', 18, 7, 9, '12|15'), 'SSP25B32': (64.78, 68, 30, '', 18, 8, 10, '12|15'),
        'SP35B9': (27.5, 32, 21.5, 17, 20, 6, 8, '10|10K'), 'BSP35B9': (27.85, 32, 21.5, 17, 20, 6, '', '10|10K'),
        'SP35B13': (39.8, 44, 32, 29, 20, 6, 9, '10|10K|12|14|15|16|17'), 'SP35B14': (42.81, 47, 32, '', 20, 6, 9, '10|10K|12|14|15|16|17'),
        'SP35B24': (72.97, 78, 53, '', 22, 8, 11, '12|14|15|16|17|18|19|20|22|24|25|28|30'),
        'SP35B36': (109.29, 115, 53, '', 22, 8, 12, '20|22|24|25|28|30'), 'SP35B38': (115.34, 121, 63, '', 25, 10, 12, '20|22|24|25|28|30'),
        'SSP35B12': (36.8, 41, 30.5, 26, 20, 6, 9, '10|12|15'), 'SSP35B40': (121.4, 127, 63, '', 25, 10, 12, '18|20|22|25')}

    def test_rows(self):
        for key, want in self.ROWS.items():
            row = cat.SIZES[key]
            self.assertEqual(tuple(row[c] if row[c] is not None else '' for c in ('Dp', 'Do', 'H', 'GD', 'L', 'l', 's_bore', 'n_bores')), want, key)

    BORES = {       # first and last number of teeth, S bore, N bores
        'SP25B': (
            (16, 21, '9', '10 10K 12'),
            (22, 24, '9', '12 15'),
            (25, 30, '9', '12 15 16'),
            (32, 40, '10', '15 16 20'),
        ),
        'SSP25B': (
            (16, 18, '9', '10'),
            (19, 20, '9', '10 12'),
            (21, 30, '9', '12 15'),
            (32, 32, '10', '12 15'),
        ),
        'SP35B': (
            (9, 9, '8', '10 10K'),
            (10, 11, '8', '10 10K 12'),
            (12, 14, '9', '10 10K 12 14 15 16 17'),
            (15, 15, '9', '10 10K 12 14 15 16 17 18 19 20'),
            (16, 16, '9', '10 10K 12 14 15 16 17 18 19 20 22'),
            (17, 19, '11', '12 14 15 16 17 18 19 20 22 24 25'),
            (20, 24, '11', '12 14 15 16 17 18 19 20 22 24 25 28 30'),
            (25, 32, '11', '15 16 17 18 19 20 22 24 25 28 30'),
            (34, 35, '11', '20 22 24 25 28 30'),
            (36, 40, '12', '20 22 24 25 28 30'),
        ),
        'BSP35B': (
            (9, 9, '', '10 10K'),
            (10, 11, '', '10 10K 12'),
            (12, 14, '', '10 10K 12 14 15 16 17'),
            (15, 15, '', '10 10K 12 14 15 16 17 18 19 20'),
            (16, 16, '', '10 10K 12 14 15 16 17 18 19 20 22'),
            (17, 19, '', '12 14 15 16 17 18 19 20 22 24 25'),
            (20, 24, '', '12 14 15 16 17 18 19 20 22 24 25 28 30'),
            (25, 32, '', '15 16 17 18 19 20 22 24 25 28 30'),
            (34, 40, '', '20 22 24 25 28 30'),
        ),
        'SSP35B': (
            (10, 11, '8', '10 12'),
            (12, 12, '9', '10 12 15'),
            (13, 15, '9', '10 12 15 16'),
            (16, 16, '9', '10 12 15 16 18 20'),
            (17, 23, '11', '12 15 16 18 20'),
            (24, 24, '11', '12 15 16 18 20 22 25'),
            (30, 32, '11', '15 16 18 20 22 25'),
            (40, 40, '12', '18 20 22 25'),
        ),
    }

    def test_every_printed_bore(self):
        for typ, groups in self.BORES.items():
            want = {r['key']: (s, n) for a, b, s, n in groups for r in cat.SIZES.values() if r['type'] == typ and a <= r['teeth'] <= b}
            got = {r['key']: (cat.printed(r['s_bore']), cat.printed(r['n_bores']).replace('|', ' ')) for r in cat.SIZES.values() if r['type'] == typ}
            self.assertEqual(got, want)

    def test_the_listed_teeth(self):
        self.assertEqual(cat.LISTED, {'SP25B': '16-26, 28, 30, 32, 34-36, 38, 40', 'SSP25B': '16-26, 28, 30, 32',
                                      'SP35B': '9-26, 28, 30, 32, 34-36, 38, 40', 'BSP35B': '9-26, 28, 30, 32, 34-36, 38, 40',
                                      'SSP35B': '10-18, 20-24, 30, 32, 40'})

    def test_stock_dots(self):
        found = {typ: [r['teeth'] for r in cat.SIZES.values() if r['type'] == typ and r['in_stock'] != 'yes'] for typ in cat.TYPES}
        self.assertEqual(found, {'SP25B': [34, 35, 36, 38], 'SSP25B': [17, 23, 24, 26, 28, 30], 'SP35B': [34, 35, 36, 38],
                                 'BSP35B': [17, 19, 21, *range(23, 27), 28, 30, 32, 34, 35, 36, 38, 40], 'SSP35B': [17, 23, 30, 32, 40]})
        self.assertEqual(cat.SIZES['SP35B36']['in_stock'], 'blank')

    def test_the_pitch_diameter_follows_the_printed_pitch_except_in_the_declared_conflict(self):
        """The standard relation Dp = p / sin(180 / teeth): the printed values are cut or rounded to two decimals."""
        off = {key for key, r in cat.SIZES.items()
               if abs(cat.SERIES[cat.TYPES[r['type']]['series']]['pitch'] / math.sin(math.pi / r['teeth']) - r['Dp']) > .0151}
        self.assertEqual(off, {'SP35B9'})
        self.assertEqual(set(cat.CONFLICTS), off)

    def test_keyways_and_screws(self):
        got = {k: (r['D'], r['b2'], r['t2'], r['M']) for k, r in cat.BORES.items()}
        for key, want in (('25B-10', (10, 3, 1.4, 4)), ('25B-10K', (10, 4, 1.8, 5)), ('25B-12', (12, 4, 1.8, 5)), ('25B-16', (16, 5, 2.3, 6)),
                          ('25B-20', (20, 6, 2.8, 6)), ('35B-10K', (10, 4, 1.8, 5)), ('35B-14', (14, 5, 2.3, 6)), ('35B-17', (17, 5, 2.3, 6)),
                          ('35B-18', (18, 6, 2.8, 6)), ('35B-22', (22, 6, 2.8, 6)), ('35B-24', (24, 8, 3.3, 8)), ('35B-30', (30, 8, 3.3, 8))):
            self.assertEqual(got[key], want, key)
        for row in cat.SIZES.values():
            for bore in cat.printed(row['n_bores']).split('|'):
                self.assertIn(f"{cat.TYPES[row['type']]['series']}-{bore}", got)

    def test_m6_for_17_teeth_and_25_mm(self):
        self.assertEqual({c: GEN.parse(c).screw for c in ('SP35B17-N-25', 'BSP35B17-N-25', 'SP35B17-N-24', 'SP35B18-N-25')},
                         {'SP35B17-N-25': 6, 'BSP35B17-N-25': 6, 'SP35B17-N-24': 8, 'SP35B18-N-25': 8})


    def test_the_misprinted_pitch_diameter_is_replaced_and_said(self):
        for code in ('SP35B9-N-10', 'SP35B9-S-8'):
            self.assertEqual(GEN.parse(code).pitch_d, 27.85, code)
            self.assertEqual(solve(code)[0]['ref_d'], 27.85, code)
            said = READER.parse(code)[0]['properties']['description']
            self.assertIn('Dp 27.85 mm as printed for BSP35B9 (the SP35B9 row prints 27.5', said)
        self.assertIn('Dp 27.85 mm, outside', READER.parse('BSP35B9-N-10')[0]['properties']['description'])

    def test_the_tap_drills(self):
        """A usual tap drill, except where it would be exactly as wide as the keyway."""
        got = {c: solve(c)[0]['pilot'] for c in ('SP25B16-N-10', 'SP25B16-N-10K', 'SP25B25-N-16', 'SP35B17-N-17', 'SP35B17-N-25', 'SP35B18-N-25')}
        self.assertEqual(got, {'SP25B16-N-10': 3.3, 'SP25B16-N-10K': 4.2, 'SP25B25-N-16': 4.8, 'SP35B17-N-17': 4.8, 'SP35B17-N-25': 5,
                               'SP35B18-N-25': 6.8})

    def test_the_groove_cut_stays_inside_the_roots(self):
        box = next(c['params'] for c in RECIPE if c['command'] == 'sketch.line' and c['params'].get('closed'))['points']
        for code in cat.all_codes():
            names, off = solve(code)
            if 'Groove' not in off:
                self.assertLess(value(box[2][1], names), names['root_r'], code)


class Codes(unittest.TestCase):
    REFUSED = {
        'SP35B9-N-12': 'printed: 10, 10K',
        'BSP35B16-S-9': 'SP35B16-S-9 (no black oxide) is', 'BSP35B9-S-8': 'SP35B9-S-8 (no black oxide) is',
        'SSP35B9-N-10': 'listed: 10-18', 'SSP35B19-N-12': 'listed: 10-18, 20-24', 'SP25B15-N-10': 'listed: 16-26',
        'SP25B27-N-12': '27 teeth is not listed', 'SP25B16-S-10': 'write SP25B16-S-9, or SP25B16-N-10', 'SP25B16-S-8': 'write SP25B16-S-9',
        'SP25B16-N-9': 'the pilot bore is SP25B16-S-9', 'SP25B16-N-15': 'printed: 10, 10K, 12', 'SP25B22-N-10': 'printed: 12, 15',
        'SSP25B16-N-10K': 'printed: 10', 'SSP35B17-N-25': 'printed: 12, 15, 16, 18, 20', 'SP25B16-P-10': 'write S (pilot bore) or N',
        'SP25B16N-10': 'did you mean SP25B16-N-10?', 'SP25B16-N10': 'did you mean SP25B16-N-10?', 'SP25B16': 'ordering code',
        'SP25B016-N-10': 'ordering code', 'SP25B16-N-010': 'ordering code', 'SP25B16-N-10.0': 'ordering code',
    }

    def test_refusals_say_why_in_both_readers(self):
        for code, words in self.REFUSED.items():
            number, message = python(code)
            self.assertIsNone(number, code)
            self.assertIn(words, message, code)
            self.assertEqual(solidcraft(code), (None, message), code)

    def test_the_suggested_codes_are_made(self):
        for code in ('BSP35B9-N-10', 'SP35B9-S-8', 'SP35B16-S-9', 'SP25B16-S-9', 'SP25B16-N-10'):
            self.assertEqual(python(code), (code, None))

    def test_both_readers_agree_on_every_bore_and_every_number_of_teeth(self):
        bores = ('8', '9', '10', '10K', '11', '12', '17', '20', '25', '30')
        for typ in cat.TYPES:
            for teeth in range(8, 42):
                for i, bore in enumerate(bores):
                    code = f"{typ}{teeth}-{'SN'[(teeth + i) % 3 > 0]}-{bore}"
                    self.assertEqual(solidcraft(code), python(code), code)

    def test_every_offered_code(self):
        codes = cat.all_codes()
        self.assertEqual(len(codes), len(set(codes)))
        self.assertEqual(len(codes), 699)
        for code in codes:
            self.assertEqual(python(code), (code, None))

    def test_spelling(self):
        for code in ('sp25b16-n-10k', 'SP25B-16-N-10K', ' SP25B16-N-10K '):
            self.assertEqual(python(code), ('SP25B16-N-10K', None), code)
            self.assertEqual(solidcraft(code), ('SP25B16-N-10K', None), code)

    def test_a_part_is_read_back_as_its_code(self):
        for code in ('SP25B16-N-10', 'SP25B16-N-10K', 'SSP35B17-S-11', 'BSP35B9-N-10K', 'SP25B32-S-10'):
            reply = READER.parse(code)[0]
            back = READER.call('fields', reply['configuration'], reply['parameters']) if hasattr(READER, 'call') else None
            if back:
                self.assertEqual(f"{back['part_type']}{back['teeth_code']}-{back['spec']}-{back['bore_code']}", code)

    def test_codes_txt_builds_every_size_and_every_bore(self):
        codes = listed_codes()
        self.assertLess(len(codes), 150)
        parts = [GEN.parse(c) for c in codes]
        self.assertEqual({p.key for p in parts}, set(cat.SIZES))
        self.assertEqual({f'{p.series}-{p.bore_code}' for p in parts if p.spec == 'N'}, set(cat.BORES))


class Model(unittest.TestCase):
    def test_static(self):
        self.assertEqual(rhai_static.check((PKG / 'generator.rhai').read_text()), [])
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertEqual(recipe_units.check(RECIPE)[0], [])
        self.assertLessEqual(sum(c['command'] == 'parameters.add' for c in RECIPE), 64)

    def test_every_offered_code_passes_the_check(self):
        for code in cat.all_codes():
            self.assertEqual(failed(code), set(), code)

    def test_the_features_of_each_variant(self):
        for code, on in (('SP25B16-S-9', set()), ('SP25B16-N-10', {'Keyway', 'TapHole1', 'TapHole2', 'Tap1M4', 'Tap2M4'}),
                         ('SP35B13-S-9', {'Groove'}), ('SP35B14-S-9', set()),
                         ('SP35B13-N-10K', {'Groove', 'Keyway', 'TapHole1', 'TapHole2', 'Tap1M5', 'Tap2M5'}),
                         ('SP35B17-N-25', {'Keyway', 'TapHole1', 'TapHole2', 'Tap1M6', 'Tap2M6'}),
                         ('SP35B18-N-25', {'Keyway', 'TapHole1', 'TapHole2', 'Tap1M8', 'Tap2M8'})):
            self.assertEqual(SWITCHED - solve(code)[1], on, code)

    def test_walls_and_teeth_of_every_code(self):
        for code in cat.all_codes():
            part, (names, _) = GEN.parse(code), solve(code)
            keyed = part.bore / 2 + part.key_t
            self.assertGreater((part.groove_d or part.hub_d) / 2 - keyed, 1.5, code)
            self.assertGreater(names['root_r'], part.hub_d / 2 + .3, code)            # the gaps stay clear of the hub
            self.assertGreater(part.length - part.tap_off - names['pilot'] / 2, part.tooth_w + part.groove_w + .5, code)
            corner = gap(names)[2]
            self.assertGreater(math.atan2(corner[1], corner[0]) * part.outside_d / 2, .3, code)      # half the tip width
            if part.screw:                                                              # never just touching the keyway walls
                self.assertGreater(abs(names['pilot'] - names['key_b']), .19, code)

    def test_every_thread_is_picked_on_its_own_hole(self):
        """The pick and `from` are plain numbers; the pick lies on the hole as it is at that step, in the wall of the hub."""
        given, count, hidden = {}, 0, set()
        for command in RECIPE:
            p = command['params']
            if command['command'] == 'parameters.change':
                given.update(p['changes'])
            if command['command'] == 'timeline.suppress':
                hidden.add(p['feature'])
            if command['command'] != 'solid.thread':
                continue
            names, hole = derived(given), FEATURES['TapHole' + p['name'][3]]
            point, start = p['faces'][0]['point'], p['from']
            self.assertTrue(all(isinstance(v, float) for v in point + start), p['name'])
            axis, x = hole['axis'], value(hole['base'][0], names)
            along = point[1] * axis[1] + point[2] * axis[2]
            self.assertAlmostEqual(math.dist(point, [x, along * axis[1], along * axis[2]]), value(hole['diameter'], names) / 2, places=5)
            floor = names['bore'] / 2 + (names['key_t'] if p['name'][3] == '1' else 0)
            self.assertTrue(floor < along < names['hub_d'] / 2, p['name'])
            self.assertAlmostEqual(start[0], x)
            self.assertAlmostEqual(start[1] * axis[1] + start[2] * axis[2], 1000, places=3)
            self.assertAlmostEqual(value(p['length'], names), names['hub_d'] / 2 - floor)
            size = p['designation'][1:]
            self.assertEqual((names['screw_m'], names['pilot']), (float(size), cat.THREADS[size]['pilot']))
            row = next(r for r in cat.SIZES.values() if (r['teeth'], r['Dp']) == (names['teeth'], names['ref_d']))
            self.assertEqual([names[k] for k in ('tip_d', 'hub_d', 'total_l', 'tap_off')], [row[k] for k in ('Do', 'H', 'L', 'l')])
            self.assertEqual({f for f in hidden if f.startswith('Tap')}, {f'Tap{i}M{m}' for i in (1, 2) for m in (4, 5, 6, 8) if m < int(size)})
            count += 1
        self.assertEqual(count, 8)
        self.assertEqual(derived(given), derived({}))         # back at the defaults


class Checker(unittest.TestCase):
    CODE = 'SP35B13-N-10K'

    def test_mirrored_models_fail(self):
        parts = built(self.CODE)
        self.assertEqual(failed(self.CODE, parts), set())
        self.assertEqual(failed(self.CODE, mirrored(parts, 2)), set())       # the side of the second tap is not on the page
        found = failed(self.CODE, mirrored(parts, 1))
        self.assertIn('t2 keyway floor above the shaft axis (+Y): D/2 + t2', found)
        self.assertIn('angle of the tapped hole over the keyway', found)
        found = failed(self.CODE, mirrored(parts, 0, 20.0))
        self.assertIn('flat faces across the axis (x, side)', found)
        self.assertIn('l tapped hole axis from the end of the hub', found)
        parts = built('SP25B16-S-9')
        self.assertIn('flat faces across the axis (x, side)', failed('SP25B16-S-9', mirrored(parts, 0, 15.0)))

    def test_swapped_letters_fail(self):
        part = GEN.parse(self.CODE)
        for a, b in (('pitch_d', 'outside_d'), ('hub_d', 'groove_d'), ('groove_w', 'tooth_w'), ('length', 'tap_off'), ('key_b', 'key_t'),
                     ('hub_d', 'pitch_d'), ('tap_off', 'tooth_w')):
            self.assertNotEqual(failed(self.CODE, **{a: getattr(part, b), b: getattr(part, a)}), set(), (a, b))

    def test_wrong_values_fail_in_their_own_row(self):
        for changes, row in ((dict(teeth=14), 'roller seats'), (dict(pitch_d=39.7), 'Dp pitch circle through the centers of the roller seats'),
                             (dict(outside_d=44.1), 'Do outside diameter'), (dict(hub_d=32.1), 'H at the end of the hub (x = L)'),
                             (dict(groove_d=28.9), 'GD groove diameter'), (dict(groove_w=4.3), 'x of the hub-side end of the groove'),
                             (dict(tooth_w=4.4), 'x of the hub-side face of the plate'), (dict(length=20.1), 'L overall length'),
                             (dict(tap_off=6.1), 'l tapped hole axis from the end of the hub'), (dict(bore=10.1), 'D shaft bore'),
                             (dict(key_b=3.0), 'b2 keyway width'), (dict(key_t=1.4), 't2 keyway floor above the shaft axis (+Y): D/2 + t2'),
                             (dict(screw=4), 'M4 threads')):
            self.assertIn(row, failed(self.CODE, **changes), changes)

    def test_a_flat_tooth_flank_is_no_keyway(self):
        for code in ('SP25B18-N-12', 'SP35B30-S-11', 'BSP35B9-N-10'):
            measurement, faces, edges, threads = built(code)
            out = GEN.parse(code).pitch_d / 2
            for normal, center in (([0, 1, 0], [1.0, 2.0, out]), ([0, 0, 1], [1.0, out, 2.0]), ([0, 0, -1], [1.0, -out, -2.0])):
                faces.append({'surface_type': 'plane', 'plane_normal': normal, 'centroid': center})
            self.assertEqual(failed(code, (measurement, faces, edges, threads)), set(), code)

    def test_the_wrong_variant_fails(self):
        for code, other, row in (('SP25B16-N-10', 'SP25B16-N-10K', 'b2 keyway width'), ('SP25B16-S-9', 'SP25B16-N-10', 'no keyway (S)'),
                                 ('SP25B16-S-9', 'SP25B16-N-10', 'no tapped holes (S)'), ('SP25B16-N-10', 'SP25B16-S-9', 'tapped hole axes'),
                                 ('SP35B14-S-9', 'SP35B13-S-9', 'diameters around the shaft axis'), ('SP35B13-S-9', 'SP35B14-S-9', 'GD groove diameter'),
                                 ('SP35B17-N-25', 'SP35B18-N-25', 'M6 threads'), ('SP25B16-S-9', 'SSP25B16-S-9', 'L overall length'),
                                 ('BSP35B9-N-10', 'BSP35B10-N-10', 'teeth on the free face of the plate')):
            self.assertIn(row, failed(code, built(other)), (code, other))

    def test_a_missing_feature_fails(self):
        names, off = solve(self.CODE)
        for feature, row in (('Groove', 'GD groove diameter'), ('Keyway', 'b2 keyway width'), ('TapHole2', 'tapped hole axes'),
                             ('Tap2M5', 'M5 threads')):
            self.assertIn(row, failed(self.CODE, measured(names, off | {feature})), feature)

    def test_a_tooth_beside_the_keyway_fails(self):
        """The page allows 0.5 mm between tooth tip and keyway."""
        measurement, faces, edges, threads = built(self.CODE)
        name = 'offset between tooth tip and keyway (+Y)'
        for shift, wrong in ((.4, False), (.6, True)):
            degrees = math.degrees(shift / 22)
            moved = [{k: turn(v, degrees) for k, v in e.items()} if abs(math.hypot(*e['mid'][1:]) - 22) < 1e-6 else e for e in edges]
            self.assertEqual(name in failed(self.CODE, (measurement, faces, moved, threads)), wrong, shift)

    def test_what_is_not_printed_is_a_gap(self):
        rows = checker.evaluate(GEN.parse(self.CODE), *built(self.CODE)).rows
        gaps = ' '.join(r[1] for r in rows if label(r[0]) == 'GAP')
        for word in ('tooth form', 'taper', 'hub edge', 'tap drill', 'side of the second tapped hole'):
            self.assertIn(word, gaps)


if __name__ == '__main__':
    unittest.main()
