"""MISUMI wide linear bushing blocks: the printed values, the check on the recipe's own shape, the two code readers."""
import json
import math
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import fieldtemplate, recipe_static, registry
from tests import rhai_reader

ID = 'misumi.lhbb.bushing-block'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/bushing-block'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['bushing-block']
RECIPE = json.loads((PKG / 'bushing-block.recipe.json').read_text())['commands']

# 2019 US p.400, typed from the page: dr -> h, H, H1, H2, W, W1, W2, M, d, ell, A, B, N, P, C. None: a printed dash.
PRINTED = {6: (9, 18, 15, 6, 30, 20, 5, 4, 3.4, 8, 12, .4, 7.5, None, .5), 8: (11, 22, 18, 6, 34, 24, 5, 4, 3.4, 8, 16, .4, 7.5, None, 1),
           10: (13, 26, 21, 8, 40, 28, 6, 5, 4.3, 12, 15.5, .4, 7.5, 7, 1), 12: (15, 28, 24, 8, 42, 30.5, 5.75, 5, 4.3, 12, 17.5, .4, 7, 7, 1.5),
           13: (15, 30, 24.5, 8, 44, 33, 5.5, 5, 4.3, 12, 19, .85, 7, 7, 1.5), 16: (19, 38.5, 32.5, 9, 50, 36, 7, 5, 4.3, 12, 19.8, .85, 6.5, 7, 1.5),
           20: (21, 41, 35, 11, 54, 40, 7, 6, 5.2, 12, 21, .5, 7.5, 8, 1.5), 25: (26, 51.5, 42, 12, 76, 54, 11, 8, 7, 18, 36, 1, 4.5, 9, 1.5),
           30: (30, 59.5, 49, 15, 78, 58, 10, 8, 7, 18, 39.9, .75, 5.5, 9, 1.5), 35: (34, 68, 54, 18, 90, 70, 10, 8, 7, 18, 53, 1.5, 6, None, 1.5),
           40: (40, 78, 62, 20, 102, 80, 11, 10, 8.7, 25, 61, 1.5, 5.5, None, 1.5), 50: (52, 102, 80, 25, 122, 100, 11, 10, 8.7, 25, 81, 1.5, 5.5, None, 2)}
COLUMNS = ('h', 'H', 'H1', 'H2', 'W', 'W1', 'W2', 'M', 'd', 'ell', 'A', 'B', 'N', 'P', 'C')
# dr -> (L, L1) per block style.
DOUBLE = {6: (48, 36), 8: (58, 42), 10: (68, 46), 12: (70, 50), 13: (75, 50), 16: (85, 60), 20: (96, 70), 25: (130, 100), 30: (140, 110),
          35: (155, 120), 40: (175, 140), 50: (215, 160)}
MEDIUM = {16: (100, 74), 20: (115, 84), 25: (160, 118), 30: (170, 130)}
LONG = {10: (93, 70), 12: (96, 72), 13: (103, 78), 16: (118, 88), 20: (134, 100), 25: (185, 138), 30: (200, 150)}
# p.375 lists LMUF, SLMU and SLMUS bushings up to dr 30 only.
SMALL = {dr: v for dr, v in DOUBLE.items() if dr <= 30}
STYLES = {'LHBBW': DOUBLE, 'LHBBWF': SMALL, 'SLHBBW': SMALL, 'SLHBBWF': SMALL, 'LHBBS': MEDIUM, 'LHBBL': LONG}
LMU = {6: (12, 19), 8: (15, 24), 10: (19, 29), 12: (21, 30), 13: (23, 32), 16: (28, 37), 20: (32, 42), 25: (40, 59), 30: (45, 64), 35: (52, 70),
       40: (60, 80), 50: (80, 100)}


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


def built(code):
    """The recipe followed by calculation for `code`: the section [(y, z)], the cylinders {name: (diameter, base, axis, height)} and the
    threads {name: (designation, x, y, top, depth)}, without what the configuration row suppresses."""
    reply = READER.parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items() if k.startswith('param:')})
    off = {k.removeprefix('suppress:') for k, v in row['values'].items() if k.startswith('suppress:') and v}
    numbers = {}
    for name, text in values.items():                                  # in order: boss_w is a part of width
        if name not in ('part_type', 'size_code', 'grease'):
            numbers[name] = float(eval(text, {'__builtins__': {}}, numbers))
    at = lambda v: float(eval(v, {'__builtins__': {}}, numbers)) if isinstance(v, str) else float(v)
    section, cylinders, threads = [], {}, {}
    for command in RECIPE:
        p = command['params']
        if p.get('name') in off:
            continue
        if command['command'] == 'sketch.line':
            section = [(at(y), at(z)) for y, z in p['points']]
        elif command['command'] == 'solid.cylinder':
            cylinders[p['name']] = [at(p['diameter']), [at(v) for v in p['base']], p['axis'], at(p['height'])]
        elif command['command'] == 'solid.thread':
            # The thread sits on the drill of its own name, wherever the parameters have moved it, and is ell long.
            name = p['name']
            drill = cylinders[name[:-1] + 'Drill' + name[-1]]
            threads[name] = [p['designation'], drill[1][0], drill[1][1], numbers['h'], p['length']]
    return section, cylinders, threads


def circle(x, y, z, r):
    point = lambda a: [x + r * math.cos(a), y + r * math.sin(a), z]
    return {'start': point(0), 'mid': point(1), 'end': point(2)}


def line(a, b):
    return {'start': a, 'mid': [(u + v) / 2 for u, v in zip(a, b)], 'end': b}


def area(points):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))) / 2


def measured(section, cylinders, threads):
    """inspect.measure, model.faces, model.edges of the block and model.threads of the shape the recipe describes."""
    length = cylinders['BushingSeat'][3] - 2
    ys, zs = [p[0] for p in section], [p[1] for p in section]
    seat = cylinders['BushingSeat'][0]
    holes = {n: c for n, c in cylinders.items() if 'Drill' in n}
    volume = (area(section) - math.pi * seat**2 / 4) * length
    faces = {'Block': [{'cylinder': {'radius': seat / 2, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}}]}
    edges = []
    for x in (-length / 2, length / 2):
        edges += [line([x, *a], [x, *b]) for a, b in zip(section, section[1:] + section[:1])]
        edges.append({'start': [x, seat / 2, 0], 'mid': [x, 0, seat / 2], 'end': [x, -seat / 2, 0]})
    top = max(zs)
    for name, (diameter, (x, y, z), _, height) in holes.items():
        low, high = max(z, min(zs)), min(z + height, top)
        if name.startswith('Drill'):
            low = z + 1                                                # the d drill starts 1 below the flange face
        volume -= math.pi * diameter**2 / 4 * (high - low)
        faces['Block'].append({'cylinder': {'radius': diameter / 2, 'origin': [x, y, low], 'axis': [0, 0, 1]}})
        edges += [circle(x, y, low, diameter / 2), circle(x, y, high, diameter / 2)]
    bodies = [{'name': 'Block', 'closed': True, 'volume_mm3': volume,
               'bbox': {'min': [-length / 2, min(ys), min(zs)], 'max': [length / 2, max(ys), top]}}]
    for name in ('Bushing1', 'Bushing2'):
        (outer, (x, _, _), _, long), inner = cylinders[name], cylinders[name + 'Bore'][0]
        bodies.append({'name': name, 'closed': True, 'bbox': {'min': [x, -outer / 2, -outer / 2], 'max': [x + long, outer / 2, outer / 2]}})
        faces[name] = [{'cylinder': {'radius': d / 2, 'origin': [x, 0, 0], 'axis': [1, 0, 0]}} for d in (outer, inner)]
    diameter, (x, y, z), _, height = cylinders['GreaseFitting']
    bodies.append({'name': 'GreaseFitting', 'closed': True,
                   'bbox': {'min': [x - diameter / 2, y, z - diameter / 2], 'max': [x + diameter / 2, y + height, z + diameter / 2]}})
    found = [{'designation': m, 'axis_point': [x, y, top_z + 1], 'axis': [0, 0, -1], 'start': 1, 'end': 1 + deep}
             for m, x, y, top_z, deep in threads.values()]
    return {'bodies': bodies}, faces, edges, found


def failed(code, change=None, after=None):
    shape = built(code)
    if change:
        change(*shape)
    model = measured(*shape)
    if after:
        after(*model)
    return {r[1] for r in checker.evaluate(GEN.parse(code), *model).rows if not r[0]}


def offered():
    return [f'{typ}{dr}' for typ, sizes in STYLES.items() for dr in sizes]


class Printed(unittest.TestCase):
    def test_sizes(self):
        for dr, printed in PRINTED.items():
            row = cat.SIZES[str(dr)]
            got = tuple(None if not row[c] else float(row[c].lstrip('M')) for c in COLUMNS)
            self.assertEqual(got, printed, dr)
        for style, sizes in (('double', DOUBLE), ('medium', MEDIUM), ('long', LONG)):
            have = {int(k): (float(r[f'L_{style}']), float(r[f'L1_{style}'])) for k, r in cat.SIZES.items() if r[f'L_{style}'] and r['ell']}
            self.assertEqual(have, sizes, style)
        self.assertEqual({int(k) for k, r in cat.SIZES.items() if not r['ell']}, {5})

    def test_w2_is_half_of_what_w1_leaves(self):
        for dr, (*_, w, w1, w2, _m, _d, _l, _a, _b, _n, _p, _c) in PRINTED.items():
            self.assertAlmostEqual((w - w1) / 2, w2, msg=dr)

    def test_bushings_are_the_lmu_page(self):
        other = registry.find('LMU12').module('catalogue')
        for dr, (outer, long) in LMU.items():
            self.assertEqual((float(cat.BUSHINGS[str(dr)]['D']), float(cat.BUSHINGS[str(dr)]['L'])), (outer, long))
            part = other.parse(f'LMU{dr}')
            self.assertEqual((part.D, part.L), (outer, long))

    def test_bushing_types_listed_on_p375(self):
        for dr, row in cat.BUSHINGS.items():
            self.assertEqual(row['listed_as'], 'LMU|LMUF|SLMU|SLMUS' if int(dr) <= 30 else 'LMU', dr)

    def test_types_drawing_and_refused(self):
        self.assertEqual({k: (t['style'], t['bushing'], t['holes'], t['temperature']) for k, t in cat.TYPES.items()},
                         {'LHBBW': ('double', 'LMU', '4', '-20 to 80'), 'LHBBWF': ('double', 'LMUF', '4', '-20 to 110'),
                          'SLHBBW': ('double', 'SLMU', '4', '-20 to 80'), 'SLHBBWF': ('double', 'SLMUS', '4', '-20 to 110'),
                          'LHBBS': ('medium', 'LMU', '4', '-20 to 80'), 'LHBBL': ('long', 'LMU', '6', '-20 to 80')})
        self.assertEqual({(t['material'], t['surface']) for t in cat.TYPES.values()}, {('aluminum alloy', 'clear anodize')})
        self.assertEqual(cat.DRAWING, {'boss_width_ratio': .54, 'fitting_d': 6})
        self.assertEqual(set(cat.NOT_MODELED), {'LHSSC', 'LHSLC', 'LHSSWC', 'LHSLWC'})


class Shape(unittest.TestCase):
    def test_every_offered_code_passes_its_check(self):
        for code in offered():
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())

    def test_every_thread_is_as_long_as_ell(self):
        for code in offered():
            part = GEN.parse(code)
            self.assertEqual({t[4] for t in built(code)[2].values()}, {part.tap_l}, code)

    def test_a_long_block_followed_by_hand(self):
        section, cylinders, threads = built('LHBBL16')
        for y, z in ((9.9, 19), (9.05, 18.15), (23.5, 19), (25, 17.5), (25, 10), (23.5, 8.5), (23.5, -13.5), (13.5, -13.5), (7.5, -19.5)):
            for side in (-1, 1):
                self.assertTrue(any(math.dist(p, (side * y, z)) < 1e-9 for p in section), (side * y, z))
        self.assertEqual(sorted((t[1], t[2]) for t in threads.values()), [(x, y) for x in (-44, 0, 44) for y in (-18, 18)])
        self.assertEqual({t[0] for t in threads.values()}, {'M5'})
        self.assertEqual(cylinders['GreaseFitting'][1], [-7, 23.5, 0])
        self.assertEqual((cylinders['Bushing1'][1][0], cylinders['Bushing2'][1][0]), (-59, 22))

    def test_holes_miss_the_bore_the_boss_the_recess_and_the_edges(self):
        for code in offered():
            part = GEN.parse(code)
            y, outer = part.pitch_w / 2, part.width / 2 - part.chamfer
            self.assertGreater(y - part.drill_d / 2, part.bush_d / 2, code)
            self.assertGreater(y - part.drill_d / 2, part.boss_w / 2, code)
            self.assertGreaterEqual(y - part.tap_d / 2, part.recess_w / 2, code)
            self.assertLess(y + part.drill_d / 2, outer, code)
            self.assertLess(part.tap_l, part.wing_h, code)
            self.assertGreater(part.drill_d, part.tap_d, code)
            self.assertLess(part.pitch + part.drill_d, part.length, code)
            self.assertLess(2 * part.bush_l, part.length, code)

    def test_the_bushing_seat_stays_inside_the_block(self):
        for code in offered():
            part, (section, *_) = GEN.parse(code), built(code)
            for (ay, az), (by, bz) in zip(section, section[1:] + section[:1]):
                dy, dz = by - ay, bz - az
                t = max(0, min(1, -(ay * dy + az * dz) / (dy * dy + dz * dz)))
                self.assertGreater(math.hypot(ay + t * dy, az + t * dz), part.bush_d / 2 + .5, code)

    def test_a_wrong_corner_fails_by_its_letter(self):
        def move(y, z, dy=0.0, dz=0.0):
            def change(section, cylinders, threads):
                i = next(i for i, p in enumerate(section) if math.dist(p, (y, z)) < 1e-9)
                section[i] = (y + dy, z + dz)
            return change
        # LHBBL16, the +Y side: h 19, H 38.5, H1 32.5, H2 9, W 50, A 19.8, B 0.85, C 1.5.
        for letter, change in (('(A) top recess width', move(9.9, 19, dy=.2)), ('(B) top recess depth', move(9.05, 18.15, dz=-.2)),
                               ('C top corner chamfer across', move(23.5, 19, dy=.3)), ('C top corner chamfer down', move(25, 17.5, dz=.3)),
                               ('(H2) full width depth', move(25, 10, dz=-.5)), ('side step C below H2', move(23.5, 8.5, dz=-.5)),
                               ('(H1) lower flange face', move(23.5, -13.5, dz=.5)), ('lower boss width at its root', move(13.5, -13.5, dy=.5)),
                               ('lower boss width at the bottom', move(7.5, -19.5, dy=.5))):
            with self.subTest(letter=letter):
                bad = failed('LHBBL16', change)
                self.assertIn(f'{letter}, +Y side, -X end', bad)
                self.assertNotIn(f'{letter}, -Y side, -X end', bad)

    def test_a_wrong_hole_or_thread_fails(self):
        def edit(name, part, index, by):
            def change(section, cylinders, threads):
                value = cylinders[name]
                if part == 'base':
                    value[1][index] += by
                else:
                    value[part] += by
            return change
        self.assertIn('hole at x -44, +Y: L1 and W1 place, d hole and tap drill', failed('LHBBL16', edit('TapM5DrillB', 'base', 0, .5)))
        self.assertIn('hole at x 44, -Y: d from the face H1 up to ell', failed('LHBBL16', edit('DrillC', 'base', 2, .5)))
        self.assertIn('d hole: number', failed('LHBBL16', edit('DrillE', 0, None, .3)))

        def deeper(section, cylinders, threads):
            threads['TapM5A'][4] += 2

        def other(section, cylinders, threads):
            threads['TapM5A'][0] = 'M6'

        def gone(section, cylinders, threads):
            del threads['TapM5F']
        self.assertIn('hole at x -44, -Y: thread ell deep', failed('LHBBL16', deeper))
        self.assertIn('hole at x -44, -Y: thread', failed('LHBBL16', other))
        self.assertLessEqual({'hole at x 0, +Y: thread', 'threads in the part'}, failed('LHBBL16', gone))

    def test_a_mirrored_or_turned_block_fails(self):
        def mirror(axis):
            def after(measurement, faces, edges, threads):
                for body in measurement['bodies']:
                    box = body['bbox']
                    box['min'][axis], box['max'][axis] = -box['max'][axis], -box['min'][axis]
            return after
        # A long block: the fitting on the wrong side, or P the wrong way.
        self.assertIn('N grease fitting beyond the side face, opposite the datum side', failed('LHBBL16', after=mirror(1)))
        self.assertIn('P grease fitting from the middle, toward -x', failed('LHBBL16', after=mirror(0)))
        self.assertIn('h mounting face above the bore axis', failed('LHBBL16', after=mirror(2)))

    def test_a_wrong_bushing_fails(self):
        def edit(section, cylinders, threads):
            cylinders['Bushing1'][3] += 1
            cylinders['Bushing2Bore'][0] += 1
        self.assertLessEqual({'Bushing1: L length', 'Bushing2: dr shaft bore'}, failed('LHBBW12', edit))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_type_and_dr_from_1_to_60(self):
        listed = lambda sizes: ', '.join(map(str, sizes))
        for typ, sizes in STYLES.items():
            for dr in range(1, 61):
                code, got = f'{typ}{dr}', self.same(f'{typ}{dr}')
                if dr in sizes:
                    self.assertEqual(got, (code, None))
                    self.assertEqual(self.same(code + 'H'), (code + 'H', None))
                elif dr in DOUBLE and sizes is SMALL:
                    bushing = cat.TYPES[typ]['bushing']
                    self.assertEqual(got[1], f'{code}: dr {dr} is not offered as {typ}, p.375 lists no {bushing} bushing above dr 30 '
                                             f'(2019 US catalog p.375); LHBBW{dr} is offered')
                elif dr == 5 and sizes in (DOUBLE, SMALL):
                    self.assertIn('not modeled, the page prints no thread depth', got[1])
                elif dr in PRINTED or dr == 5:
                    self.assertEqual(got[1], f'{code}: dr {dr} is not offered as {typ} (2019 US catalog p.400); listed: {listed(sizes)}')
                else:
                    self.assertEqual(got[1], f'{code}: dr {dr} is not listed (2019 US catalog p.400); listed: {listed(sizes)}')

    def test_codes_txt_builds_every_offered_code(self):
        self.assertLessEqual(set(offered()), {l.code for l in GEN.codes() if l.valid})

    def test_refusal_lines(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 8)
        for text in lines:
            code, message = text[1:].split('  # ')
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_a_near_code_is_named(self):
        for code, meant in (('LHBBW012', 'LHBBW12'), ('LHBBW012-L', 'LHBBW12L'), ('LHBBL-M16', 'LHBBL16'), ('LHBBS016G', 'LHBBS16G')):
            self.assertTrue((self.same(code)[1] or '').endswith(f': did you mean {meant}?'), code)
        for code in ('LHBBW12X', 'LHBBS012', 'LHBBW12LL', 'LHBBW12.5'):
            self.assertNotIn('did you mean', self.same(code)[1] or '', code)

    def test_one_separator_between_the_parts(self):
        for code in ('LHBBW12-L', 'LHBBW-12L', 'lhbbw 12 l'):
            self.assertEqual(self.same(code), ('LHBBW12L', None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(400)
        for _ in range(900):
            code = (rng.choice(['LHBBW', 'LHBBWF', 'SLHBBW', 'lhbbs', 'LHBBL', 'LHBBZ', 'LHSSC']) + rng.choice(['', '', '-', ' ', 'M', '0', '--'])
                    + rng.choice([*cat.SIZES, '9', '100']) + rng.choice(['', '', 'L', 'G', 'H', '-L', 'X', '.0', 'LL']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-LGM0.W') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)


class Ownership(unittest.TestCase):
    """The six types were on misumi.lb.linear-bushing's "valid type, not modeled" list, so it never built one and no saved part holds one."""
    def test_every_code_of_the_six_types_has_one_owner(self):
        designs = [(g.id, fieldtemplate.load(m.parent)) for g in registry.generators() for m in sorted(g.dir.glob('parametric/*/generator.toml'))]
        codes = [e.code for e in GEN.codes() if e.valid]
        self.assertEqual({c.rstrip('LGH').rstrip('0123456789') for c in codes} - set(STYLES), set())
        for code in codes + [t + '16' for t in STYLES]:
            with self.subTest(code=code):
                self.assertEqual([owner for owner, template in designs if template.match(code) is not None], [ID])

    def test_the_other_wide_types_stay_with_the_linear_bushing(self):
        lb = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        bushing = lb.module('bushing')
        self.assertFalse(set(STYLES) & bushing.UNMODELLED)
        for code in ('LHBB12', 'LHBBN12', 'LHBBC12', 'SLHBB12'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, '^valid type, not modeled$'):
                bushing.parse(code)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        import csv
        for name, rows in GEN.module('tables').tables('bushing-block').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), [[str(v) for v in row] for row in rows], name)

    def test_recipe_is_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertNotIn('g', [c['params']['name'] for c in RECIPE if c['command'] == 'parameters.add'])

    def test_a_design_reads_back_as_its_code(self):
        for code in ('LHBBW12', 'LHBBL20H'):
            values = READER.parse(code)[0]['parameters']
            grease = '' if values['grease'] == 'none' else values['grease']
            self.assertEqual(values['part_type'] + values['size_code'] + grease, code)


if __name__ == '__main__':
    unittest.main()
