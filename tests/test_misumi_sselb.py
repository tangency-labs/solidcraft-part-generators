"""MISUMI miniature linear guides with long blocks: the printed values, the recipe, the check and the two code readers."""
import copy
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
from runtime import recipe_static, recipe_units, registry, rhai_depth, rhai_static
from runtime.check import GAP
from tests import rhai_reader

ID = 'misumi.sselb.miniature-guide'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/miniature-guide-long'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['miniature-guide-long']
COMMANDS = json.loads((PKG / 'miniature-guide-long.recipe.json').read_text())['commands']
VALID = [line.code for line in GEN.codes() if line.valid]

# 2019 US p.620, typed from the page: H -> W, L1, B, C, S, l, L2, K, Cb, W1, W2, H1, Ca, d1, d2, h, F, G
COLUMNS = 'W L1 B C S S_depth L2 K Cb W1 W2 H1 Ca d1 d2 h F G'.split()
PRINTED = {'6': (12, 21, 8, None, 'M2', 1.5, 13.3, 4.5, .3, 5, 3.5, 4, .3, 2.4, 3.5, 1, 15, 5),
           '8': (17, 32, 12, 13, 'M2', 2.5, 22, 6.5, .3, 7, 5, 4.7, .3, 2.4, 4.2, 2.3, 15, 5),
           '10': (20, 40, 15, 16, 'M3', 3, 29, 7.8, .3, 9, 5.5, 5.5, .3, 3.5, 6, 3.5, 20, 7.5),
           '13': (27, 45.8, 20, 20, 'M3', 3.5, 31.8, 10, .5, 12, 7.5, 7.5, .5, 3.5, 6, 4.5, 25, 10),
           '16': (32, 58.3, 25, 25, 'M3', 4, 43.3, 12, .5, 15, 8.5, 9.5, .5, 3.5, 6, 4.5, 40, 15),
           '20': (40, 67.7, 30, 30, 'M4', 6, 52.3, 15, .5, 20, 10, 11, .5, 6, 9.5, 5.5, 60, 20)}
# shortest L with 1, 2, 3 and 4 blocks, longest L (pp.620 and 621)
LENGTHS = {'6': (40, 70, 85, None, 100), '8': (40, 85, 115, None, 130), '10': (55, 95, 155, 195, 275), '13': (70, 120, 170, 220, 470),
           '16': (110, 150, 230, 270, 670), '20': (160, 220, 280, 340, 700)}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    return (None, message) if design is None else (READER.parse(code)[0]['properties']['part_number'], None)


def values(code, **changed):
    """The numbers of every recipe parameter for `code`: defaults, then its row, then what the reader gives, then `changed`."""
    reply = READER.parse(code)[0]
    row = next(c['params'] for c in COMMANDS if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    given = {**{k.removeprefix('param:'): v for k, v in row['values'].items()}, **reply['parameters'], **changed}
    out = {}
    for c in COMMANDS:
        if c['command'] == 'parameters.add' and c['params']['unit'] != 'text':
            out[c['params']['name']] = number(given.get(c['params']['name'], c['params']['expression']), out)
    return out


def number(expression, env):
    return float(eval(str(expression), {'__builtins__': {}}, env))


class Body:
    def __init__(self, x0, x1, section):
        self.x0, self.x1, self.section, self.bores = x0, x1, section, []          # bores: x, y, radius, floor (None: no floor), middle of the wall

    def reply(self):
        faces, middle = [], (self.x0 + self.x1) / 2
        ys, zs = zip(*self.section)
        for (y0, z0), (y1, z1) in zip(self.section, self.section[1:] + self.section[:1]):      # counterclockwise: outward is (dz, -dy)
            run = math.hypot(y1 - y0, z1 - z0)
            faces.append({'plane_normal': [0, (z1 - z0) / run, (y0 - y1) / run], 'centroid': [middle, (y0 + y1) / 2, (z0 + z1) / 2]})
        for x, y, r, floor, wall in self.bores:
            faces.append({'plane_normal': None, 'centroid': [x, y, wall], 'cylinder': {'radius': r, 'origin': [x, y, 0], 'axis': [0, 0, 1]}})
            if floor is not None:
                faces.append({'plane_normal': [0, 0, 1], 'centroid': [x, y, floor]})
        return {'min': [self.x0, min(ys), min(zs)], 'max': [self.x1, max(ys), max(zs)]}, faces


def build(env):
    """The bodies of the recipe for the parameter values `env`; knows only the commands this recipe uses."""
    features = suppressed(env)
    bodies, sections, points, made, name = {}, {}, {}, {}, None
    for c in COMMANDS:
        kind, p = c['command'], c['params']
        at = lambda v: number(v, env)
        if kind == 'sketch.create':
            name = p['name']
            origin = at(p['plane']['origin'][0])
        elif kind == 'sketch.line':
            assert p['closed']
            sections[name] = (origin, [(at(y), at(z)) for y, z in p['points']])
        elif kind == 'sketch.point':
            points[name] = [at(v) for v in p['point']]
        elif kind.startswith('solid.') and p['name'] in features:
            continue
        elif kind == 'solid.extrude':
            x, section = sections[p['sketch']]
            bodies[p['body_name']] = Body(x, x + at(p['distance']), section)
        elif kind == 'solid.hole':
            x, y = points[p['sketch']]
            top = env['rail_height']
            floor = top - at(p['cb_depth'])
            made[p['name']] = ('Rail', [(x, y, at(p['diameter']) / 2, None, floor / 2), (x, y, at(p['cb_diameter']) / 2, floor, (top + floor) / 2)])
            bodies['Rail'].bores += made[p['name']][1]
        elif kind == 'solid.cylinder':
            x, y, z = [at(v) for v in p['base']]
            target = bodies[p['targets'][0]]
            zs = [q[1] for q in target.section]
            assert p['axis'] == 'Z' and p['operation'] == 'cut' and z + at(p['height']) >= max(zs) - 1e-9
            made[p['name']] = (p['targets'][0], [(x, y, at(p['diameter']) / 2, z if z > min(zs) else None, (max(z, min(zs)) + max(zs)) / 2)])
            target.bores += made[p['name']][1]
        elif kind == 'solid.pattern.rectangular':
            body, bores = made[p['features'][0]]
            for i in range(1, round(at(p['count1']))):
                bodies[body].bores += [(x + i * at(p['spacing1']), *rest) for x, *rest in bores]
        else:
            assert not kind.startswith('solid.'), kind
    return bodies


def suppressed(env):
    out = set()
    for rule in next(c for c in COMMANDS if c['command'] == 'config.rule')['params']['rules']:
        condition = rule['condition']
        inner = condition.get('condition', condition)
        left, right = env[inner['parameter']], float(inner['expression'])
        true = {'gt': left > right, 'le': left <= right}[inner['operator']]
        if (true if condition is inner else not true) and rule['effect']['value']:
            out.add(rule['effect']['feature'])
    return out


def results(code, bodies):
    replies = {name: body.reply() for name, body in bodies.items()}
    measured = [{'name': n, 'closed': True, 'volume_mm3': 1.0, 'bbox': {'min': r[0]['min'], 'max': r[0]['max']}} for n, r in replies.items()]
    rows = checker.evaluate(GEN.parse(code), measured, {n: r[1] for n, r in replies.items()}).rows
    return {r[1]: r[0] for r in rows}


def failing(code, bodies):
    return {name for name, ok in results(code, bodies).items() if not ok}


def mirrored(bodies, axis):
    out = copy.deepcopy(bodies)
    total = bodies['Rail'].x1
    top = max(z for b in bodies.values() for _, z in b.section)
    for b in out.values():
        if axis == 'x':
            b.x0, b.x1 = total - b.x1, total - b.x0
            b.bores = [(total - x, *rest) for x, *rest in b.bores]
        elif axis == 'z':
            b.section = [(y, top - z) for y, z in reversed(b.section)]
            b.bores = [(x, y, r, None if f is None else top - f, top - w) for x, y, r, f, w in b.bores]
    if axis == 'x':                                      # bodies are numbered along x, the start cap first
        out = {n.replace('start', '#').replace('end', 'start').replace('#', 'end'): b for n, b in out.items()}
        if 'Block 2' in out:
            out = {n.replace('1', '#').replace('2', '1').replace('#', '2'): b for n, b in out.items()}
    return out


class Printed(unittest.TestCase):
    def test_dimension_table(self):
        self.assertEqual({h: tuple(r[c] for c in COLUMNS) for h, r in cat.SIZES.items()}, PRINTED)
        self.assertEqual({h: (r['L_min'], r['L_min2'], cat.OPTIONS[h]['L_min3'], cat.OPTIONS[h]['L_min4'], r['L_max'])
                          for h, r in cat.SIZES.items()}, LENGTHS)

    def test_the_printed_letters_fit_together(self):
        for h, r in cat.SIZES.items():
            self.assertAlmostEqual(r['W'], r['W1'] + 2 * r['W2'], msg=h)
            self.assertLess(r['H'] - r['K'], r['H1'], h)                 # the block reaches below the top of the rail
            self.assertLess(r['H1'], r['H'] - r['S_depth'] + .5 * r['K'], h)

    def test_every_printed_limit_is_a_selectable_length(self):
        for h, limits in LENGTHS.items():
            for length in filter(None, limits):
                self.assertIsNotNone(cat.holes_of('SSELB', h, length), (h, length))

    def test_alterations(self):
        self.assertEqual({h: (o['MC'], o['cut'], o['N']) for h, o in cat.OPTIONS.items()},
                         {'6': ('M2.6', None, None), '8': ('M3', None, None), '10': ('M4', 2.5, 5), '13': ('M4', 5, 5), '16': ('M5', 10, 5),
                          '20': ('M6', None, None)})
        for h, o in cat.OPTIONS.items():
            if o['cut']:
                self.assertEqual(cat.SIZES[h]['G'] - o['cut'], o['N'], h)       # N follows from G and L Cut

    def test_hole_table_is_gapless_and_matches_the_pitch(self):
        """p.608: one more hole every F mm, from the first full pitch on."""
        for h, size in cat.SIZES.items():
            rows = [r for r in cat.HOLES if str(r['H']) == h]
            self.assertEqual([r['M'] for r in rows], list(range(rows[0]['M'], rows[0]['M'] + len(rows))))
            for a, b in zip(rows, rows[1:]):
                self.assertEqual(b['l_min'], a['l_max'] + 1, (h, b['M']))
            for r in rows[1:-1]:
                self.assertEqual(r['l_max'] - r['l_min'] + 1, size['F'], (h, r['M']))
            for r in rows:
                for length in (r['l_min'], r['l_max']):
                    self.assertGreater((length - (r['M'] - 1) * size['F']) / 2, size['d2'] / 2, (h, length))
        self.assertEqual([(r['H'], r['M'], r['l_max']) for r in cat.HOLES if r['l_max'] in (129, 274, 469, 669, 699)],
                         [(6, 9, 129), (8, 9, 129), (10, 14, 274), (13, 19, 469), (16, 17, 669), (20, 12, 699)])


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for code in VALID:
            with self.subTest(code=code):
                rows = results(code, build(values(code)))
                self.assertEqual([n for n, ok in rows.items() if not ok], [])
                self.assertEqual(sum(ok == GAP for ok in rows.values()), 2)

    def test_the_sample_codes_build_every_size_and_type(self):
        parts = [GEN.parse(c) for c in VALID]
        self.assertEqual({(p.height, p.blocks) for p in parts if p.blocks < 3}, {(h, n) for h in PRINTED for n in (1, 2)})
        self.assertEqual({p.part_type for p in parts}, set(cat.TYPES))
        self.assertEqual({p.height for p in parts if p.tapped}, set(PRINTED))
        self.assertEqual({(p.height, p.alteration) for p in parts if p.alteration in ('LLC', 'RLC')}, {(h, a) for h in ('10', '13', '16') for a in ('LLC', 'RLC')})
        self.assertLess(len(VALID), 150)

    def test_swapped_letters_fail(self):
        """Every size built with two printed letters exchanged fails, unless the page prints the same number for both."""
        pairs = [('cap_length', 'body_length'), ('asm_height', 'block_k'), ('bore_d', 'cb_d'), ('mount_b', 'mount_c'), ('pitch', 'end_distance'),
                 ('cb_depth', 'rail_height'), ('mount_d', 'mount_depth'), ('rail_width', 'rail_height'), ('mount_depth', 'cb_depth'),
                 ('tap_d', 'bore_d'), ('block_edge', 'rail_edge')]
        for h, limits in LENGTHS.items():
            for code in (f'SSELB{h}-{limits[0]}', f'SSELB{h}-{limits[0]}-MC'):
                env = values(code)
                for a, b in pairs:
                    if env[a] == env[b] or ('tap_d' in (a, b)) != code.endswith('MC') or ('cb_d' in (a, b) or 'cb_depth' in (a, b)) and code.endswith('MC'):
                        continue
                    if h == '6' and 'mount_c' in (a, b):
                        continue                                          # one row of threads: there is no C
                    with self.subTest(code=code, letters=(a, b)):
                        self.assertTrue(failing(code, build(values(code, **{a: env[b], b: env[a]}))))

    def test_every_dimension_is_checked(self):
        """Each printed dimension, moved by 0.05 mm alone, fails a row, on every size."""
        for h, limits in LENGTHS.items():
            code = f'SSELB{h}-{limits[0]}'
            env = values(code)
            for name in ('asm_height', 'block_width', 'cap_length', 'body_length', 'block_k', 'block_edge', 'mount_b', 'mount_c', 'mount_d', 'mount_depth',
                         'rail_width', 'rail_height', 'rail_edge', 'bore_d', 'cb_d', 'cb_depth', 'pitch', 'end_distance', 'rail_length'):
                if h == '6' and name == 'mount_c':
                    continue
                with self.subTest(code=code, dimension=name):
                    self.assertTrue(failing(code, build(values(code, **{name: env[name] + .05}))))
            tapped = code + '-MC'
            self.assertTrue(failing(tapped, build(values(tapped, tap_d=values(tapped)['tap_d'] + .05))), h)

    def test_a_mirror_image_of_a_cut_rail_fails(self):
        for code, other in (('SSELB10-55-LLC', 'SSELB10-55-RLC'), ('SSEL2B16-150-RLC', 'SSEL2B16-150-LLC')):
            bodies = build(values(code))
            self.assertEqual(failing(code, bodies), set())
            self.assertEqual({'G at the LLC end (x = 0)', 'G at the RLC end'}, {n for n in failing(code, mirrored(bodies, 'x')) if n.startswith('G ')})
            self.assertEqual(failing(other, mirrored(bodies, 'x')), set())
        self.assertEqual((GEN.parse('SSELB10-55-LLC').end_left, GEN.parse('SSELB10-55-LLC').end_right), (5, 7.5))

    def test_upside_down_fails(self):
        bad = failing('SSELB13-95', mirrored(build(values('SSELB13-95')), 'z'))
        self.assertIn('rail hole 1, h from the top face', bad)
        self.assertIn('Ca rail bottom edges, reference side (+Y), leg upright', bad)
        self.assertIn('block 1 Cb top edges, product ID side (-Y), leg upright', bad)

    def test_a_block_moved_to_one_side_names_the_side(self):
        bodies = build(values('SSELB13-95'))
        for name, body in bodies.items():
            if name != 'Rail':
                body.section = [(y + .1, z) for y, z in body.section]
                body.bores = [(x, y + .1, *rest) for x, y, *rest in body.bores]
        self.assertEqual(failing('SSELB13-95', bodies), {'block 1 W2, reference side (+Y)', 'block 1 W2, product ID side (-Y)'})

    def test_one_missing_or_displaced_feature_fails(self):
        def bad(code, edit):
            bodies = build(values(code))
            edit(bodies)
            return failing(code, bodies)
        self.assertTrue(bad('SSELB13-95', lambda b: b['Block 1'].bores.pop(3)))
        self.assertTrue(bad('SSELB13-95', lambda b: b['Rail'].bores.pop()))
        self.assertTrue(bad('SSEL2B13-120', lambda b: b.pop('End cap 2 end')))
        self.assertTrue(bad('SSELB6-40', lambda b: b['Block 1'].bores.append((25, 4, 1, 4.5, 5.25))))
        self.assertTrue(bad('SSELB13-95-MC', lambda b: b['Rail'].bores.__setitem__(0, (*b['Rail'].bores[0][:3], 1.0, 4.0))))    # a blind rail thread

    def test_blocks_fit_on_the_shortest_printed_rail(self):
        for h, limits in LENGTHS.items():
            for blocks, length in enumerate(limits[:4], 1):
                if length:
                    used = blocks * cat.SIZES[h]['L1'] + (blocks - 1) * cat.BLOCK_GAP
                    self.assertLessEqual(used, length, (h, blocks))
                    if h in ('10', '13', '16') and blocks < 3:
                        self.assertLessEqual(used, length - cat.OPTIONS[h]['cut'], (h, blocks))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('SSELB10-275', 'SSELB10L-75', 'SSELB10G-75', 'SSEL2BL16-450-MC', 'SSELB10-215-B3', 'SSELBZ13-220-B4'):
            self.assertEqual(self.same(code), (code, None))

    def test_one_spelling_per_part(self):
        for code in ('sselb10-275', 'SSELB-10-275', 'SSELB 10-275'):
            self.assertEqual(self.same(code), ('SSELB10-275', None))
        for code in ('sselb-mx10-275', 'SSELB-MX-10-275', 'SSELB-MX 10-275'):
            self.assertEqual(self.same(code), ('SSELB-MX10-275', None))

    def test_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 25)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_the_code_a_refusal_names_is_a_real_one(self):
        for h, limits in LENGTHS.items():
            for length in range(limits[0], limits[-1] + 1):
                accepted, message = python(f'SSELBL{h}-{length}')
                if not accepted:
                    self.assertIsNotNone(python(message.split('; order ')[1])[0], message)
                    self.assertIn(length, (limits[0], limits[-1]))          # p.608 leaves out only the ends, which are selectable

    def test_every_type_and_size_at_the_ends_of_its_range(self):
        for typ, kind in cat.TYPES.items():
            for h, limits in LENGTHS.items():
                low, high = limits[kind['blocks'] - 1], limits[-1]
                inside = low + PRINTED[h][16] if kind['length'] == 'selectable' else low + 1
                for length, ok in ((low - 1, False), (inside, True), (high - (kind['length'] == 'configurable'), True), (high + 1, False)):
                    if typ.startswith('SSELBL') and h == '6' and length == 99:
                        length = 100
                    accepted = self.same(f'{typ}{h}-{length}')[0]
                    self.assertEqual(accepted is not None, ok and (h != '6' or kind['grade'] == 'high'), (typ, h, length))

    def test_the_two_readers_agree_on_the_shape(self):
        for h, limits in LENGTHS.items():
            for typ in ('SSELB', 'SSELBL', 'SSEL2B', 'SSEL2BL'):
                for length in range(limits[0], limits[-1] + 1, 1 if limits[-1] < 300 else 7):
                    code = f'{typ}{h}-{length}'
                    if not self.same(code)[0]:
                        continue
                    part, given = GEN.parse(code), READER.parse(code)[0]
                    p = given['parameters']
                    self.assertEqual((given['configuration'], p['rail_length'], p['hole_count'], p['end_distance'], p['block_count']),
                                     (part.height, part.rail_length, part.holes, part.end_left, part.blocks), code)
                    self.assertAlmostEqual(part.end_left + part.end_right + (part.holes - 1) * part.size['F'], part.rail_length)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(620)
        kinds = [*cat.TYPES, *cat.TYPES, *cat.NOT_MODELED, 'sselb', 'SSELBN']
        for _ in range(1200):
            code = (rng.choice(kinds) + rng.choice(['', '', '-', ' ', '-MX', '-MX', 'MX', '-MX-', '--']) + rng.choice(['6', '8', '10', '13', '16', '20', '9', '010'])
                    + rng.choice(['', '', '', 'L', 'G', 'X', '-L']) + rng.choice(['-', '-', '-', '-', '', '--', '.'])
                    + rng.choice(['40', '70', '75', '85', '95', '120', '215', '220', '275', '270', '075', '75.5', '7.', '1234567', '0'])
                    + rng.choice(['', '', '', '-MC', '-LLC', '-RLC', '-B3', '-B4', '-WC', '-XX', 'MC', '-', '-MC-LLC']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-BLV0.7M') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_misplaced_hyphen_is_answered_with_the_real_code(self):
        for code, meant in (('SSELBMX-13-270', 'SSELB-MX13-270'), ('SSELB-L10-56', 'SSELBL10-56'), ('SSELB10275', 'SSELB10-275'),
                            ('SSELB10-275MC', 'SSELB10-275-MC')):
            self.assertEqual(self.same(code), (None, f'{code}: did you mean {meant}?'))

    def test_a_double_hyphen_is_not_read_as_a_part(self):
        self.assertIsNone(self.same('SSELB-MX--10-275')[0])

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('SSELB10-275', 'SSELB-MX13-270', 'SSEL2BL16-450-MC'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('miniature-guide-long').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        source = (PKG / 'generator.rhai').read_text()
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertEqual(recipe_units.check(COMMANDS)[0], [])
        self.assertEqual([x for x in rhai_static.budgets(source) + rhai_static.nesting(source) if x[1] > x[2]], [])
        self.assertEqual(list(rhai_static.check(source)), [])
        self.assertEqual(list(rhai_depth.too_deep(source)), [])
        self.assertLess(len(source.encode()), 32 * 1024)
        self.assertNotIn('g', [c['params']['name'] for c in COMMANDS if c['command'] == 'parameters.add'])
        for code in ('SSELBLZ20-699', 'SSELBLZ20699MC', 'SSEL2BLZ-MX20699MCMCMC'):
            READER.parse(code)
            self.assertLess(READER.operations, 50_000, code)

    def test_a_design_reads_back_as_its_code(self):
        for code in ('SSELB10L-75', 'SSEL2BL-MX16-333', 'SSELB10-55-LLC'):
            reply = READER.parse(code)[0]
            back = READER.call('fields', reply['configuration'], reply['parameters'])
            again = back['part_type'] + ('-MX' if back['mx'] else '') + back['height_code'] + '-' + back['length_code']
            self.assertEqual(again + ('-' + back['alt'] if back['alt'] else ''), code)

    def test_every_data_row_is_cited(self):
        for path in (GEN.dir / 'data').glob('*.csv'):
            with path.open(newline='') as f:
                for row in csv.DictReader(f):
                    self.assertTrue(row['source'] and row['page'] and row['status'], (path.name, row))


if __name__ == '__main__':
    unittest.main()
