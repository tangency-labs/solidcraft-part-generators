"""MISUMI bearing lock nuts: the printed values, the check, the two recipes and the code readers."""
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
from tests import rhai_reader

ID = 'misumi.bng.bearing-nut'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGNS = {'square': 'square-nut', 'hexagon': 'hexagon-nut'}

# 2019 US p.1063, typed from the page.
COARSE = {3: .5, 4: .7, 5: .8, 6: 1, 8: 1.25, 10: 1.5, 12: 1.75, 16: 2, 20: 2.5, 24: 3, 30: 3.5}
FINE = {3: .35, 4: .5, 5: .5, 6: .75, 8: 1, 10: 1, 12: 1, 15: 1, 17: 1, 20: 1, 25: 1.5, 30: 1.5, 35: 1.5, 40: 1.5, 50: 1.5}
# M: D, d, F, B, C, S, m
SQUARE = {3: (11.5, 4, 10, 5.5, 3, .5, 3), 4: (11.5, 5, 10, 5.5, 3, .5, 3), 5: (13.5, 9, 11, 5.5, 3, .5, 3), 6: (14.5, 10, 12, 5.5, 3, .5, 3),
          8: (17, 13, 14, 6.5, 4, .5, 3), 10: (20, 16, 17, 8, 5, 1, 4), 12: (22, 17, 19, 8, 5, 1, 4), 15: (25, 21, 22, 10, 6, 1, 4),
          16: (25, 21, 22, 10, 6, 1, 4), 17: (25, 21, 22, 10, 6, 1, 4), 20: (35, 26, 30, 13, 8, 1, 4), 24: (43, 33, 35, 15, 10, 2, 5),
          25: (43, 33, 35, 15, 10, 2, 5), 30: (48, 39, 40, 20, 14, 2, 6), 35: (48, 43, 45, 20, 14, 2, 6), 40: (53, 48, 49, 25, 16, 2, 6),
          50: (66, 61, 63, 25, 16, 2, 6)}
# M: D, C, (e), F, B, b, M1
HEXAGON = {5: (9, .2, 19.6, 17, 9, 5, 3), 6: (10, .2, 19.6, 17, 9, 5, 3), 8: (13, .2, 21.9, 19, 9, 5, 3), 10: (16, .2, 25.4, 22, 10, 5, 3),
           12: (17, .2, 27.7, 24, 10, 6, 4), 15: (21, .2, 31.2, 27, 11, 6, 4), 16: (21, .2, 31.2, 27, 11, 6, 4), 20: (26, .2, 37, 32, 11, 6, 4),
           24: (33, .2, 47.3, 41, 13, 8, 5), 25: (33, .2, 47.3, 41, 13, 8, 5), 30: (39, .5, 57.7, 50, 16, 10, 6)}
SIZES = {'BNG': list(COARSE), 'BNR': list(FINE), 'BNCM': [m for m in COARSE if m >= 5],
         'BNSCC': [6, 8, 10, 12, 15, 20, 25, 30], 'BNSC': [5, 6, 8, 10, 12, 15, 20, 25, 30]}         # BNSCC first: base() takes the first match


def base(typ):
    return next(b for b in SIZES if typ.startswith(b))


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return reply(code)['properties']['part_number'], None


def reply(code):
    return rhai_reader.readers(GEN.dir)[DESIGNS[GEN.parse(code).form]].parse(code)[0]


def recipe(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def measured(code, change=None):
    """What SolidCraft measures on the recipe's own features, with the row and the parameters the reader gives for `code`.

    `change` maps a feature name to new values of its own (`base`, `axis`, `diameter`, `height`, `distance`, `points`), to test wrong parts."""
    commands, change = recipe(DESIGNS[GEN.parse(code).form]), change or {}
    answer = reply(code)
    values = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
    values.update({k.removeprefix('param:'): v for c in commands if c['command'] == 'config.row' and c['params']['name'] == answer['configuration']
                   for k, v in c['params']['values'].items()})
    values.update(answer['parameters'])
    numbers = {k: float(v) for k, v in values.items() if k not in ('part_type', 'size_code')}

    def at(value):
        if isinstance(value, (list, tuple)):
            return [at(v) for v in value]
        return eval(value, {'__builtins__': {}, 'sqrt': math.sqrt}, numbers) if isinstance(value, str) else float(value)
    sketches, name, features = {}, None, {}
    for c in commands:
        p = dict(c['params'], **change.get(c['params'].get('name'), {}))
        if c['command'] == 'sketch.create':
            name = p['name']
        elif c['command'] == 'sketch.line':
            sketches[name] = at(change.get(name, p)['points'])
        elif c['command'].startswith('solid.'):
            features[p['name']] = p
    # The outline of the body: the flats that lie inside the round blank, or the hexagon.
    square = 'RoundBlank' in features
    faces, edges = [], []

    def cylinder(radius, x0, x1):
        faces.append({'cylinder': {'radius': radius, 'origin': [x0, 0, 0], 'axis': [1, 0, 0]}, 'centroid': [(x0 + x1) / 2, 0, 0]})

    def ring(radius, x):
        edges.append({'start': [x, radius, 0], 'mid': [x, -radius, 0], 'end': [x, radius, 0]})

    def plane(normal, centroid):
        faces.append({'plane_normal': normal, 'centroid': centroid})
    if square:
        blank = features['RoundBlank']
        thick, reach = at(blank['height']), at(blank['diameter']) / 2
        outlines = [sketches[f['sketch']] for n, f in features.items() if n.startswith('Flat')]
        cylinder(reach, 0, thick)
        across = (reach, reach)
        collar = features['Collar']
        start = at(collar['base'])[0]
        end, wall, chamfer = start + at(collar['height']), at(collar['diameter']) / 2, 0
    else:
        thick, reach = at(features['Hexagon']['distance']), math.inf
        outlines = [sketches['HexagonSection']]
        across = [max(abs(q[i]) for q in outlines[0]) for i in (0, 1)]
        profile = sketches['CollarProfile']
        start, end, wall, chamfer = profile[0][0], profile[4][0], profile[1][1], profile[1][1] - profile[3][1]
        assert abs(end - profile[2][0] - chamfer) < 1e-9
    assert 0 <= start < thick < end                       # the collar is joined to the body
    for points in outlines:
        for a, b in zip(points, points[1:] + points[:1]):
            length = math.dist(a, b)
            normal = [(b[1] - a[1]) / length, (a[0] - b[0]) / length]
            distance = normal[0] * a[0] + normal[1] * a[1]
            if abs(distance) < reach:
                sign = math.copysign(1, distance)
                n = [sign * v for v in normal]
                plane([0, *n], [thick / 2, *(abs(distance) * v for v in n)])
    cylinder(wall, thick, end - chamfer)
    ring(wall, thick), ring(wall, end - chamfer), ring(wall - chamfer, end)
    bore = features['ThreadBore']
    x = at(bore['base'])[0]
    assert x < 0 and x + at(bore['height']) > end          # through the whole nut
    cylinder(at(bore['diameter']) / 2, 0, end)
    ring(at(bore['diameter']) / 2, 0), ring(at(bore['diameter']) / 2, end)
    plane([-1, 0, 0], [0, 0, 0]), plane([1, 0, 0], [thick, 0, 0]), plane([1, 0, 0], [end, 0, 0])
    for hole in (f for n, f in features.items() if n.startswith('SetScrewHole')):
        axis = [0, 0, 1] if hole['axis'] == 'Z' else hole['axis']
        origin, height = at(hole['base']), at(hole['height'])
        far = [o + height * a for o, a in zip(origin, axis)]
        assert math.hypot(*far[1:]) > (reach if square else across[1])                       # the cut ends outside the nut
        faces.append({'cylinder': {'radius': at(hole['diameter']) / 2, 'origin': origin, 'axis': list(axis)},
                      'centroid': [(o + f) / 2 for o, f in zip(origin, far)]})
        if math.hypot(*origin[1:]) > at(bore['diameter']) / 2:
            plane([-a for a in axis], origin)                                                # a blind hole keeps its bottom
    box = {'min': [0, -across[0], -across[1]], 'max': [end, across[0], across[1]]}
    return {'bodies': [{'closed': True, 'bbox': box}]}, faces, edges


def failures(code, change=None, parts=None):
    rows = checker.evaluate(GEN.parse(code), *(parts or measured(code, change)))
    return {r[1] for r in rows.rows if not r[0]}


class Printed(unittest.TestCase):
    def test_square_table(self):
        got = {int(k): (*(r[c] for c in ('D', 'd', 'F', 'B', 'C', 'S')), int(r['m'][1:])) for k, r in cat.SIZES['square'].items()}
        self.assertEqual(got, SQUARE)

    def test_hexagon_table(self):
        got = {int(k): (*(r[c] for c in ('D', 'C', 'e', 'F', 'B', 'b')), int(r['M1'][1:])) for k, r in cat.SIZES['hexagon'].items()}
        self.assertEqual(got, HEXAGON)
        for m, row in HEXAGON.items():
            self.assertAlmostEqual(row[2], row[3] / math.cos(math.pi / 6), delta=.05, msg=m)

    def test_threads(self):
        for form, sizes in (('square', SQUARE), ('hexagon', HEXAGON)):
            for m in sizes:
                for column, pitches in (('coarse', COARSE), ('fine', FINE)):
                    cell = cat.SIZES[form][str(m)][column]
                    self.assertEqual(bool(cell), m in pitches, (form, m, column))
                    if cell:
                        size, pitch = re.fullmatch(r'M(\d+) x (\d+\.\d+)', cell).groups()
                        self.assertEqual((int(size), float(pitch)), (m, pitches[m]))

    def test_types(self):
        self.assertEqual({t: (k['form'], k['thread'], k['pair']) for t, k in cat.TYPES.items()}, {
            'BNG': ('square', 'coarse', 'BNR'), 'BNGC': ('square', 'coarse', 'BNRC'), 'BNGS': ('square', 'coarse', 'BNRS'),
            'BNR': ('square', 'fine', 'BNG'), 'BNRC': ('square', 'fine', 'BNGC'), 'BNRS': ('square', 'fine', 'BNGS'),
            'BNCM': ('hexagon', 'coarse', 'BNSC'), 'BNCMS': ('hexagon', 'coarse', 'BNSCS'),
            'BNSC': ('hexagon', 'fine', 'BNCM'), 'BNSCC': ('hexagon', 'fine', 'none'), 'BNSCS': ('hexagon', 'fine', 'BNCMS')})
        self.assertEqual({t: (k['material'][:4], k['hardness'], k['surface'], k['set_screw'][:4]) for t, k in cat.TYPES.items()}, {
            **dict.fromkeys(('BNG', 'BNR', 'BNCM', 'BNSC'), ('1018', 'none printed', 'black oxide', '4137')),
            **dict.fromkeys(('BNGC', 'BNRC'), ('1045', '22-28 HRC', 'black oxide', '4137')),
            **dict.fromkeys(('BNGS', 'BNRS'), ('304 ', 'none printed', 'none printed', '304 ')),
            'BNSCC': ('1045', '20-24 HRC', 'black oxide', '4137'),
            **dict.fromkeys(('BNCMS', 'BNSCS'), ('303 ', 'none printed', 'none printed', '304 '))})

    def test_the_offered_sizes(self):
        for typ in cat.TYPES:
            self.assertEqual([int(s) for s in cat.offered(typ)], SIZES[base(typ)], typ)
        self.assertEqual(sum(len(cat.offered(t)) for t in cat.TYPES), 122)
        self.assertIn('122 codes', (GEN.dir / 'README.md').read_text())


class Shape(unittest.TestCase):
    def test_recipe_rows_are_the_printed_values(self):
        rows = {d: {c['params']['name']: {k.removeprefix('param:'): float(v) for k, v in c['params']['values'].items()}
                    for c in recipe(d) if c['command'] == 'config.row'} for d in DESIGNS.values()}
        self.assertEqual(rows['square-nut'], {f'M{m}': dict(zip(('corner_d', 'collar_d', 'flats', 'width', 'hole_c', 'collar_h', 'hole_d'), r), thread_d=m)
                                              for m, r in SQUARE.items()})
        self.assertEqual(rows['hexagon-nut'], {f'M{m}': dict(collar_d=r[0], chamfer=r[1], flats=r[3], width=r[4], hex_w=r[5], hole_d=r[6], thread_d=m)
                                               for m, r in HEXAGON.items()})

    def test_every_offered_code_passes_its_check(self):
        for typ in cat.TYPES:
            for size in cat.offered(typ):
                with self.subTest(code=typ + size):
                    self.assertEqual(failures(typ + size), set())

    def test_a_wrong_square_nut_fails(self):
        def bad(**change):
            return failures('BNR12', change)
        self.assertEqual(bad(ThreadBore={'diameter': 11}), {'M bore'})
        self.assertIn('d collar', bad(Collar={'diameter': 17.1}))
        self.assertIn('S collar height', bad(RoundBlank={'height': 6.5}))
        self.assertIn('B thickness', bad(Collar={'height': 5.2}))
        self.assertIn('D over the rounded corners', bad(RoundBlank={'diameter': 22.1}))
        self.assertIn('F across flats, 45 degrees', bad(FlatSection1={'points': [[22, -8.4], [22, 22], [-8.4, 22]]}))
        self.assertEqual(bad(SetScrewHole={'diameter': 3}), {'m set-screw hole 1, size'})
        # C measured from the plain back face instead of the collar end face
        self.assertEqual(bad(SetScrewHole={'base': [5, 0, 1.2]}), {'m set-screw hole 1, C to the collar end face'})
        # through a flat, and on the other side
        self.assertEqual(bad(SetScrewHole={'axis': [0, math.sqrt(.5), math.sqrt(.5)], 'base': [3, .8, .8]}), {'m set-screw hole 1, direction'})
        self.assertEqual(bad(SetScrewHole={'axis': [0, 0, -1], 'base': [3, 0, -1.2]}), {'m set-screw hole 1, direction'})
        self.assertIn('m set-screw hole 1, opens into the bore', bad(SetScrewHole={'base': [3, 0, 7]}))

    def test_a_wrong_hexagon_nut_fails(self):
        def bad(code='BNCM12', **change):
            return failures(code, change)
        profile = [[3, 0], [3, 8.5], [9.8, 8.5], [10, 8.3], [10, 0]]
        self.assertEqual(bad(CollarProfile={'points': profile}), set())
        self.assertEqual(bad(CollarProfile={'points': [[3, 0], [3, 8.39], [9.8, 8.39], [10, 8.19], [10, 0]]}), {'d collar'})        # below 17 - 0.2
        self.assertEqual(bad(CollarProfile={'points': [[3, 0], [3, 8.45], [9.8, 8.45], [10, 8.25], [10, 0]]}), set())               # inside 0/-0.2
        self.assertEqual(bad(CollarProfile={'points': [[3, 0], [3, 8.5], [9.5, 8.5], [10, 8], [10, 0]]}),
                         {'C chamfer on the collar edge, radial leg', 'C chamfer on the collar edge, axial leg'})
        self.assertIn('b hexagon thickness', bad(Hexagon={'distance': 5}))
        self.assertEqual(bad(ThreadBore={'diameter': 10.25}), {'M bore'})
        self.assertEqual(bad(SetScrewHole1={'base': [5, 0, 1.2]}), {'M1 set-screw hole 1, b/2 from the back face'})                 # B/2, not b/2
        side = {'axis': [0, -math.cos(math.pi / 6), .5], 'base': [3, -1.2 * math.cos(math.pi / 6), .6]}
        self.assertEqual(bad(SetScrewHole2=side), {'M1 set-screw hole 2, direction'})                                              # 60 degrees apart
        self.assertIn('M1 set-screw holes', bad(SetScrewHole2={'axis': [0, 0, -1], 'base': [3, 0, -1.2]}))                         # 180 degrees apart

    def test_the_slivers_of_the_m3_nut_are_not_flats(self):
        """The set-screw hole of the M3 nut is as wide as its bore and starts 0.3 mm from the axis, so two plane ends stay beside the opening."""
        for code in ('BNG3', 'BNR3'):
            body, faces, edges = measured(code)
            z = .3
            self.assertLess(1.5 - math.sqrt(1.5**2 - z**2), .0304)
            ends = [{'plane_normal': [0, 0, 1], 'centroid': [2.5, y, z]} for y in (-1.49, 1.49)]
            self.assertEqual(failures(code, parts=(body, faces + ends, edges)), set())

    def test_a_nut_turned_end_for_end_fails(self):
        for code in ('BNG20', 'BNCM20'):
            body, faces, edges = measured(code)
            end = body['bodies'][0]['bbox']['max'][0]
            turn = lambda p: [end - p[0], *p[1:]]
            faces = [dict(f, centroid=turn(f['centroid']), **({'cylinder': dict(f['cylinder'], origin=turn(f['cylinder']['origin']))} if 'cylinder' in f else {}))
                     for f in faces]
            edges = [{k: turn(p) for k, p in e.items()} for e in edges]
            self.assertTrue(failures(code, parts=(body, faces, edges)), code)

    def test_two_bodies_or_no_faces_fail(self):
        body, faces, edges = measured('BNR12')
        self.assertIn('one closed nut body', failures('BNR12', parts=({'bodies': body['bodies'] * 2}, faces, edges)))
        self.assertIn('M bore', failures('BNR12', parts=(body, [], [])))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_type_with_every_number(self):
        for typ in cat.TYPES:
            for m in range(0, 70):
                got = self.same(f'{typ}{m}')
                self.assertEqual(got[0], f'{typ}{m}' if m in SIZES[base(typ)] else None, f'{typ}{m}')

    def test_the_thread_is_stated_as_printed(self):
        for code, thread, screw in (('BNG12', 'M12 x 1.75', 'M4'), ('BNR12', 'M12 x 1.0', 'M4'), ('BNRC50', 'M50 x 1.5', 'M6'), ('BNCMS8', 'M8 x 1.25', 'M3'),
                                    ('BNSC12', 'M12 x 1.0', 'M4'), ('BNSCC6', 'M6 x 0.75', 'M3'), ('BNSCS25', 'M25 x 1.5', 'M5')):
            props = reply(code)['properties']
            self.assertEqual((props['main_thread'], props['set_screw_thread']), (thread, screw))
            self.assertEqual(GEN.parse(code).thread, thread)

    def test_the_thermal_refined_hexagon_nut(self):
        """BNSCC: a dash at M5, where the other two fine types have a dot; no coarse type to name; its groove is stated as left out."""
        listed = 'is not listed for BNSCC (2019 US catalog p.1063); listed: 6, 8, 10, 12, 15, 20, 25, 30'
        self.assertEqual([self.same(f'{t}5')[0] for t in ('BNSC', 'BNSCC', 'BNSCS')], ['BNSC5', None, 'BNSCS5'])
        for m in (5, 16, 24):
            self.assertEqual(self.same(f'BNSCC{m}'), (None, f'BNSCC{m}: size {m} {listed}'))
        self.assertEqual(self.same('BNSC-C6'), (None, 'BNSC-C6: did you mean BNSCC6?'))
        self.assertIn('identification groove', reply('BNSCC12')['properties']['description'])
        self.assertNotIn('identification groove', reply('BNSC12')['properties']['description'])

    def test_a_coarse_and_a_fine_hexagon_nut_have_the_same_shape(self):
        for m in (5, 12, 30):
            self.assertEqual(measured(f'BNCM{m}'), measured(f'BNSC{m}'))

    def test_one_spelling_per_part(self):
        for code in ('BNR12', 'bnr12', 'BNR-12', 'BNR 12'):
            self.assertEqual(self.same(code), ('BNR12', None))

    def test_the_other_thread_is_named(self):
        page = '(2019 US catalog p.1063)'
        for code, message in (('BNGC15', f'BNGC15: M15 is printed with a fine thread only {page}; did you mean BNRC15?'),
                              ('BNRS16', f'BNRS16: M16 is printed with a coarse thread only {page}; did you mean BNGS16?'),
                              ('BNCMS25', f'BNCMS25: M25 is printed with a fine thread only {page}; did you mean BNSCS25?'),
                              ('BNSC16', f'BNSC16: M16 is printed with a coarse thread only {page}; did you mean BNCM16?'),
                              ('BNSC-C8', 'BNSC-C8: did you mean BNSCC8?'), ('BNSC-M8', 'BNSCM8: did you mean BNSC8?'),
                              ('BNG-M12', 'BNGM12: did you mean BNG12?'), ('BNG-S12', 'BNG-S12: did you mean BNGS12?')):
            self.assertEqual(self.same(code), (None, message))

    def test_the_clamping_screw_nuts_are_not_modeled(self):
        self.assertEqual(set(cat.NOT_MODELED), {'BNBM', 'BNBMS', 'BNBS', 'BNBSC', 'BNBSS'})
        for typ in cat.NOT_MODELED:
            self.assertIn('are not modeled', self.same(typ + '12')[1])

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 15)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1063)
        for _ in range(700):
            code = rng.choice([*cat.TYPES, *cat.NOT_MODELED, 'bngs']) + rng.choice(['', '', '-', ' ', '.', '--']) + rng.choice(['', '', 'M', 'C', 'S'])
            code += rng.choice(['3', '8', '12', '15', '16', '012', '12.0', '50', '100', '1234567', '.5', '']) + rng.choice(['', '', '', '-5', 'X', '.'])
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-CSM.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_declared_patterns_match_exactly_the_offered_codes(self):
        import tomllib
        matches = tomllib.loads((GEN.dir / 'generator.toml').read_text())['declares']['matches']
        for typ in [*cat.TYPES, *cat.NOT_MODELED]:
            for m in range(0, 70):
                hits = [d['generator'] for d in matches if re.match(d['pattern'], f'{typ}{m}')]
                want = [DESIGNS[cat.TYPES[typ]['form']]] if typ in cat.TYPES and m in SIZES[base(typ)] else []
                self.assertEqual(hits, want, f'{typ}{m}')

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('BNG3', 'BNR12', 'BNRC50', 'BNCMS30', 'BNSC5', 'BNSCC25'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in DESIGNS.values():
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipes_and_readers_are_sound(self):
        for design in DESIGNS.values():
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [])
            self.assertNotIn('g', [c['params']['name'] for c in recipe(design) if c['command'] == 'parameters.add'])

    def test_proof_dimensions_are_the_printed_ones(self):
        proof = GEN.module('proof')
        for code, across in (('BNR12', 22), ('BNCM12', 24), ('BNSC25', 41)):
            box = measured(code)[0]['bodies'][0]['bbox']
            for row in proof.dimensions(code, None, None, {'properties': {'bodies': [{'bbox': box}]}}):
                self.assertAlmostEqual(row['ours'], row['printed'], 6, row['item'])
            self.assertAlmostEqual(proof.drawing(code)['size_mm'][1], across)
            self.assertTrue(proof.drawing(code)['schematic'])


if __name__ == '__main__':
    unittest.main()
