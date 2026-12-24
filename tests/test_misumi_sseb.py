"""MISUMI miniature linear guides with standard, short and wide blocks: the printed values, the recipe, the check and the two code readers."""
import copy
import csv
from fractions import Fraction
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

ID = 'misumi.sseb.miniature-guide'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/sseb-miniature-guide'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['sseb-miniature-guide']
COMMANDS = json.loads((PKG / 'sseb-miniature-guide.recipe.json').read_text())['commands']
VALID = [line.code for line in GEN.codes() if line.valid]

# 2019 US pp.614, 610 and 618, typed from the pages: block and H -> W, L1, B, C, S, l, L2, K, Cb, W1, W2, H1, Ca, d1, d2, h, F, G
COLUMNS = 'W L1 B C S S_depth L2 K Cb W1 W2 H1 Ca d1 d2 h F G'.split()
_ = None
PRINTED = {
    'SSEB6': (12, 17.4, 8, _, 'M2', 1.5, 9.7, 4.5, .3, 5, 3.5, 4, .3, 2.4, 3.5, 1, 15, 5),
    'SSEB8': (17, 23.6, 12, 8, 'M2', 2.5, 13.6, 6.5, .3, 7, 5, 4.7, .3, 2.4, 4.2, 2.3, 15, 5),
    'SSEB10': (20, 30, 15, 10, 'M3', 3, 19, 7.8, .3, 9, 5.5, 5.5, .3, 3.5, 6, 3.5, 20, 7.5),
    'SSEB13': (27, 33.9, 20, 15, 'M3', 3.5, 19.9, 10, .5, 12, 7.5, 7.5, .5, 3.5, 6, 4.5, 25, 10),
    'SSEB16': (32, 42.4, 25, 20, 'M3', 4, 27.4, 12, .5, 15, 8.5, 9.5, .5, 3.5, 6, 4.5, 40, 15),
    'SSEB20': (40, 50, 30, 25, 'M4', 6, 34.6, 15, .5, 20, 10, 11, .5, 6, 9.5, 5.5, 60, 20),
    'SSEBS8': (17, 19.6, 12, _, 'M2', 2.5, 9.6, 6.5, .3, 7, 5, 4.7, .3, 2.4, 4.2, 2.3, 15, 5),
    'SSEBS10': (20, 22.9, 15, _, 'M3', 3, 11.9, 7.8, .3, 9, 5.5, 5.5, .3, 3.5, 6, 3.5, 20, 7.5),
    'SSEBS13': (27, 27, 20, _, 'M3', 3.5, 13, 10, .5, 12, 7.5, 7.5, .5, 3.5, 6, 4.5, 25, 10),
    'SSEBS16': (32, 32.7, 25, _, 'M3', 4, 17.7, 12, .5, 15, 8.5, 9.5, .5, 3.5, 6, 4.5, 40, 15),
    'SSEBM8': (24, 23.6, 19, 8, 'M3', _, 13.6, 6.5, .3, 7, 8.5, 4.7, .3, 2.4, 4.2, 2.3, 15, 5),
    'SSEBM10': (31, 30, 24, 10, 'M4', _, 19, 7.8, .3, 9, 11, 5.5, .3, 3.5, 6, 3.5, 20, 7.5),
    'SSEBM13': (38, 33.9, 31, 12, 'M4', _, 19.9, 10, .5, 12, 13, 7.5, .5, 3.5, 6, 4.5, 25, 10),
    'SSEBM16': (44, 42.4, 36, 16, 'M4', _, 27.4, 12, .5, 15, 14.5, 9.5, .5, 3.5, 6, 4.5, 40, 15),
    'SSEBM20': (54, 50, 46, 25, 'M5', _, 34.6, 15, .5, 20, 17, 11, .5, 6, 9.5, 5.5, 60, 20)}
# shortest L with 1, 2, 3 and 4 blocks, longest L, longest L in high grade
LENGTHS = {
    'SSEB6': (25, 70, 85, _, 100, _), 'SSEB8': (40, 70, 85, 115, 130, 265), 'SSEB10': (35, 75, 115, 155, 275, 355),
    'SSEB13': (45, 95, 145, 170, 470, 720), 'SSEB16': (70, 110, 190, 230, 670, _), 'SSEB20': (100, 160, 220, 280, 700, _),
    'SSEBS8': (40, 55, 85, 100, 130, _), 'SSEBS10': (35, 75, 95, 135, 275, _), 'SSEBS13': (45, 95, 120, 145, 470, _),
    'SSEBS16': (70, 110, 150, 190, 670, _),
    'SSEBM8': (40, 70, 85, 115, 130, _), 'SSEBM10': (35, 95, 115, 155, 275, _), 'SSEBM13': (45, 120, 145, 170, 470, _),
    'SSEBM16': (70, 150, 190, 230, 670, _), 'SSEBM20': (100, 160, 220, 280, 700, _)}
MASS = {'SSEB': (.004, .01, .02, .04, .06, .12), 'SSEBS': (.008, .015, .025, .05), 'SSEBM': (.015, .03, .05, .09, .17)}
RAIL_MASS = {6: .13, 8: .19, 10: .31, 13: .61, 16: 1.02, 20: 1.65}
CUT = ('10', '13', '16')
TYPES = """SSEB SSEBV SSEBZ SSE2B SSE2BV SSE2BZ SSEBL SSEBLV SSEBLZ SSE2BL SSE2BLV SSE2BLZ SSEBS SSEBSZ SSE2BS SSE2BSZ SSEBSL SSEBSLZ SSE2BSL SSE2BSLZ
SSEBM SSEBMZ SSE2BM SSE2BMZ SSEBML SSEBMLZ SSE2BML SSE2BMLZ""".split()


def block_of(row):
    return row.rstrip('0123456789')


def height_of(row):
    return row[len(block_of(row)):]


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
            assert p['axis'] == 'Z' and p['operation'] == 'cut' and z + at(p['height']) >= max(zs) - 1e-9 and len(p['targets']) == 1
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
    def test_dimension_tables(self):
        self.assertEqual({k: tuple(r[c] for c in COLUMNS) for k, r in cat.SIZES.items()}, PRINTED)
        self.assertEqual({k: (r['L_min'], r['L_min2'], cat.OPTIONS[k]['L_min3'], cat.OPTIONS[k]['L_min4'], r['L_max'], r['L_max_high'])
                          for k, r in cat.SIZES.items()}, LENGTHS)
        for block, masses in MASS.items():
            rows = [r for r in cat.SIZES.values() if r['block'] == block]
            self.assertEqual(tuple(r['block_kg'] for r in rows), masses)
            self.assertEqual([r['rail_kgm'] for r in rows], [RAIL_MASS[r['H']] for r in rows])
        self.assertEqual({k for k, r in cat.SIZES.items() if r['mx'] == 'yes'}, {'SSEB10', 'SSEB13', 'SSEB16', 'SSEB20', 'SSEBS10', 'SSEBS13', 'SSEBS16'})

    def test_types(self):
        self.assertEqual(sorted(cat.TYPES), sorted(TYPES))
        for name, t in cat.TYPES.items():
            self.assertEqual((t['blocks'], t['length'] == 'configurable', t['grade']),
                             (2 if '2' in name else 1, 'L' in name, {'V': 'precision', 'Z': 'standard'}.get(name[-1], 'high')), name)
            self.assertEqual({'S': 'SSEBS', 'M': 'SSEBM'}.get(name.replace('2', '')[4:5], 'SSEB'), t['block'], name)
            for column in ('high_grade', 'selectable', 'configurable'):
                near = cat.TYPES[t[column]]
                self.assertEqual((near['block'], near['blocks']), (t['block'], t['blocks']), (name, column))

    def test_the_printed_letters_fit_together(self):
        for k, r in cat.SIZES.items():
            self.assertAlmostEqual(r['W'], r['W1'] + 2 * r['W2'], msg=k)
            self.assertLess(r['H'] - r['K'], r['H1'], k)                 # the block reaches below the top of the rail
            if r['S_depth']:
                self.assertLess(r['H1'], r['H'] - r['S_depth'], k)       # a blind thread ends above the rail
            else:
                self.assertLess(r['W1'] / 2, (r['B'] - float(r['S'][1:])) / 2, k)      # a through thread passes beside it
            self.assertLess(r['B'] + float(r['S'][1:]), r['W'] - 2 * r['Cb'], k)
            self.assertLess((r['C'] or 0) + float(r['S'][1:]), r['L2'], k)

    def test_every_printed_limit_is_a_selectable_length(self):
        for k, limits in LENGTHS.items():
            for length in filter(None, limits):
                self.assertIsNotNone(cat.holes_of(block_of(k), height_of(k), length), (k, length))

    def test_alterations(self):
        threads = {'6': 'M2.6', '8': 'M3', '10': 'M4', '13': 'M4', '16': 'M5', '20': 'M6'}
        cuts = {'10': (2.5, 5, 35), '13': (5, 5, 45), '16': (10, 5, None)}
        for k, o in cat.OPTIONS.items():
            self.assertEqual((o['MC'], o['cut'], o['N'], o['no_cut_L']), (threads[height_of(k)], *cuts.get(height_of(k), (None,) * 3)), k)
            if o['cut']:
                self.assertEqual(cat.SIZES[k]['G'] - o['cut'], o['N'], k)       # N follows from G and L Cut
        self.assertEqual({b: cat.alterations(b) for b in cat.BLOCKS}, {'SSEB': ['MC', 'RLC', 'LLC', 'B3', 'B4', 'WC'],
                         'SSEBS': ['MC', 'RLC', 'LLC', 'B3', 'B4'], 'SSEBM': ['MC', 'RLC', 'LLC', 'B3', 'B4']})

    def test_hole_table_is_gapless_and_matches_the_pitch(self):
        """p.608: one more hole every F mm, from the first full pitch on."""
        for h in ('6', '8', '10', '13', '16', '20'):
            size, rows = cat.SIZES['SSEB' + h], [r for r in cat.HOLES if str(r['H']) == h]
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

    def test_the_scaled_cap_sizes_follow_from_the_measured_lines(self):
        """The smallest result over every printed letter of the end and side views in that direction (one scale), rounded down to 0.1 mm."""
        drawn = {}
        with (GEN.dir / 'data/drawing.csv').open(newline='') as f:
            for r in csv.DictReader(f):
                drawn.setdefault(r['block'], {})[r['letter']] = Fraction(r['points'])
        for k, size in cat.SIZES.items():
            lines = drawn[size['block']]
            for name, letters in (('cap_width', ('W', 'W1', 'W2', 'B')), ('cap_step', ('H', 'K', 'H1', 'h'))):
                smallest = min(lines[name] / lines[x] * Fraction(str(size[x])) for x in letters)
                self.assertEqual(cat.SCALED[k][name], math.floor(smallest * 10) / 10, (k, name))
            self.assertLess(size['W1'], cat.SCALED[k]['cap_width'], k)
            self.assertLess(cat.SCALED[k]['cap_width'], size['W'], k)
            self.assertEqual(cat.SCALED[k]['status'], 'derived')
        for block, h13 in (('SSEB', 'SSEB13'), ('SSEBS', 'SSEBS13'), ('SSEBM', 'SSEBM13')):          # the views are the H13 size at one scale
            scales = [float(v) / float(cat.SIZES[h13][x]) for x, v in drawn[block].items() if x in cat.SIZES[h13]]
            self.assertLess(max(scales) / min(scales), 1.003, block)


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for code in VALID:
            with self.subTest(code=code):
                rows = results(code, build(values(code)))
                self.assertEqual([n for n, ok in rows.items() if not ok], [])
                self.assertEqual(sum(ok == GAP for ok in rows.values()), 2 + 4 * GEN.parse(code).blocks)

    def test_the_sample_codes_build_every_size_and_type(self):
        parts = [GEN.parse(c) for c in VALID]
        self.assertEqual({(p.row, p.blocks) for p in parts if p.blocks < 3}, {(k, n) for k in PRINTED for n in (1, 2)})
        self.assertEqual({p.part_type for p in parts}, set(cat.TYPES))
        self.assertEqual({p.row for p in parts if p.tapped}, set(PRINTED))
        self.assertEqual({(p.row, p.alteration) for p in parts if p.alteration in ('LLC', 'RLC')},
                         {(k, a) for k in PRINTED if height_of(k) in CUT for a in ('LLC', 'RLC')})
        self.assertEqual({(p.row, p.blocks) for p in parts if p.blocks > 2}, {(k, n) for k, l in LENGTHS.items() for n in (3, 4) if l[n - 1]})
        self.assertLess(len(VALID), 160)

    def test_swapped_letters_fail(self):
        """Every size built with two printed letters exchanged fails, unless the page prints the same number for both."""
        pairs = [('cap_length', 'body_length'), ('asm_height', 'block_k'), ('bore_d', 'cb_d'), ('mount_b', 'mount_c'), ('pitch', 'end_distance'),
                 ('cb_depth', 'rail_height'), ('mount_d', 'mount_depth'), ('rail_width', 'rail_height'), ('mount_depth', 'cb_depth'),
                 ('tap_d', 'bore_d'), ('block_edge', 'rail_edge'), ('cap_length', 'block_width'), ('mount_b', 'block_width')]
        for k, limits in LENGTHS.items():
            for code in (f'{block_of(k)}{height_of(k)}-{limits[0]}', f'{block_of(k)}{height_of(k)}-{limits[0]}-MC'):
                env = values(code)
                for a, b in pairs:
                    tapped = code.endswith('MC')
                    if env[a] == env[b] or ('tap_d' in (a, b)) != tapped or {'cb_d', 'cb_depth'} & {a, b} and tapped:
                        continue
                    if 'mount_c' in (a, b) and not PRINTED[k][3]:
                        continue                                          # one row of threads: there is no C
                    with self.subTest(code=code, letters=(a, b)):
                        self.assertTrue(failing(code, build(values(code, **{a: env[b], b: env[a]}))))

    def test_every_dimension_is_checked(self):
        """Each printed dimension, moved by 0.05 mm alone, fails a row, on every size."""
        for k, limits in LENGTHS.items():
            code = f'{k}-{limits[0]}'
            env = values(code)
            for name in ('asm_height', 'block_width', 'cap_length', 'body_length', 'block_k', 'block_edge', 'mount_b', 'mount_c', 'mount_d', 'mount_depth',
                         'rail_width', 'rail_height', 'rail_edge', 'bore_d', 'cb_d', 'cb_depth', 'pitch', 'end_distance', 'rail_length'):
                if name == 'mount_c' and not PRINTED[k][3] or name == 'mount_depth' and not PRINTED[k][5]:
                    continue
                with self.subTest(code=code, dimension=name):
                    self.assertTrue(failing(code, build(values(code, **{name: env[name] + .05}))))
            tapped = code + '-MC'
            self.assertTrue(failing(tapped, build(values(tapped, tap_d=values(tapped)['tap_d'] + .05))), k)

    def test_scaled_cap_sizes_are_shown_and_never_passed(self):
        rows = results('SSEBM13-95', build(values('SSEBM13-95', cap_width=20, cap_step=1)))
        scaled = {n: ok for n, ok in rows.items() if 'end cap' in n and ('width' in n or 'below the block top' in n)}
        self.assertEqual(set(scaled.values()), {GAP})
        self.assertEqual(len(scaled), 4)
        self.assertEqual([n for n, ok in rows.items() if not ok], [])

    def test_a_cap_as_wide_as_the_wide_block_is_not_what_the_design_draws(self):
        for k in PRINTED:
            if block_of(k) == 'SSEBM':
                env = values(f'{k}-{LENGTHS[k][0]}')
                self.assertLess(env['cap_width'], env['mount_b'], k)              # the threads of the flanges stay beside the caps
        bad = failing('SSEBM13-95', build(values('SSEBM13-95', cap_width=39)))
        self.assertEqual(bad, {'block 1 end cap at its start stays inside W and K', 'block 1 end cap at its end stays inside W and K'})

    def test_blind_and_through_threads_are_told_apart(self):
        self.assertEqual({n for n in failing('SSEBM13-95', build(values('SSEBM13-95', mount_depth=9))) if 'goes through' not in n}, set())
        self.assertEqual(len(failing('SSEBM13-95', build(values('SSEBM13-95', mount_depth=9)))), 4)
        self.assertEqual(len(failing('SSEB13-95', build(values('SSEB13-95', mount_depth=11)))), 4)

    def test_threads_of_another_block_fail(self):
        """Four threads on a short block and two on a standard block."""
        self.assertIn('block 1 number of mounting threads', failing('SSEBS13-95', build(values('SSEBS13-95', mount_rows=2, second_rows=1, mount_c=6))))
        self.assertIn('block 1 number of mounting threads', failing('SSEB13-95', build(values('SSEB13-95', mount_rows=1, second_rows=0))))

    def test_a_mirror_image_of_a_cut_rail_fails(self):
        for code, other in (('SSEB10-55-LLC', 'SSEB10-55-RLC'), ('SSE2BS16-110-RLC', 'SSE2BS16-110-LLC'), ('SSEBM13-70-LLC', 'SSEBM13-70-RLC')):
            bodies = build(values(code))
            self.assertEqual(failing(code, bodies), set())
            self.assertEqual({'G at the LLC end (x = 0)', 'G at the RLC end'}, {n for n in failing(code, mirrored(bodies, 'x')) if n.startswith('G ')})
            self.assertEqual(failing(other, mirrored(bodies, 'x')), set())
        self.assertEqual((GEN.parse('SSEB10-55-LLC').end_left, GEN.parse('SSEB10-55-LLC').end_right), (5, 7.5))

    def test_upside_down_fails(self):
        bad = failing('SSEB13-95', mirrored(build(values('SSEB13-95')), 'z'))
        self.assertIn('rail hole 1, h from the top face', bad)
        self.assertIn('Ca rail bottom edges, reference side (+Y), leg upright', bad)
        self.assertIn('block 1 Cb top edges, product ID side (-Y), leg upright', bad)

    def test_a_block_moved_to_one_side_names_the_side(self):
        bodies = build(values('SSEB13-95'))
        for name, body in bodies.items():
            if name != 'Rail':
                body.section = [(y + .1, z) for y, z in body.section]
                body.bores = [(x, y + .1, *rest) for x, y, *rest in body.bores]
        self.assertEqual(failing('SSEB13-95', bodies), {'block 1 W2, reference side (+Y)', 'block 1 W2, product ID side (-Y)'})

    def test_one_missing_or_displaced_feature_fails(self):
        def bad(code, edit):
            bodies = build(values(code))
            edit(bodies)
            return failing(code, bodies)
        self.assertTrue(bad('SSEB13-95', lambda b: b['Block 1'].bores.pop(3)))
        self.assertTrue(bad('SSEB13-95', lambda b: b['Rail'].bores.pop()))
        self.assertTrue(bad('SSE2B13-120', lambda b: b.pop('End cap 2 end')))
        self.assertTrue(bad('SSEB6-40', lambda b: b['Block 1'].bores.append((25, 4, 1, 4.5, 5.25))))
        self.assertTrue(bad('SSEB13-95-MC', lambda b: b['Rail'].bores.__setitem__(0, (*b['Rail'].bores[0][:3], 1.0, 4.0))))    # a blind rail thread

    def test_blocks_fit_on_the_shortest_printed_rail(self):
        for k, limits in LENGTHS.items():
            for blocks, length in enumerate(limits[:4], 1):
                if length:
                    used = blocks * cat.SIZES[k]['L1'] + (blocks - 1) * cat.BLOCK_GAP
                    self.assertLessEqual(used, length, (k, blocks))
                    if height_of(k) in CUT and blocks < 3 and length != cat.OPTIONS[k]['no_cut_L']:
                        self.assertLessEqual(used, length - cat.OPTIONS[k]['cut'], (k, blocks))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        """Every complete example of pp.608, 611, 615 and 619, but for the plated ones and SSEBS10-120-B3."""
        for code in ('SSEB10-275', 'SSEBL10L-70', 'SSEBL10G-70', 'SSEB16-430-RLC', 'SSEB10-255-B3', 'SSEB16-670-B4', 'SSE2BS10-275', 'SSE2BS10L-175',
                     'SSE2BS10G-175', 'SSE2BSL16-450-MC', 'SSEBS16-190-B4', 'SSEBM10-275', 'SSEBM10L-75', 'SSEBM10G-75', 'SSE2BM16-430-MC',
                     'SSEBM10-275-B3', 'SSEBML13-275-B4', 'SSEBL10L-270', 'SSEBL10G-270'):
            self.assertEqual(self.same(code), (code, None))
        self.assertIsNone(self.same('SSEBS10-120-B3')[0])
        self.assertEqual(self.same('SSEBSL10-120-B3'), ('SSEBSL10-120-B3', None))

    def test_one_spelling_per_part(self):
        for code in ('sseb10-275', 'SSEB-10-275', 'SSEB 10-275'):
            self.assertEqual(self.same(code), ('SSEB10-275', None))

    def test_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 25)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_the_code_a_refusal_names_is_a_real_one(self):
        for k, limits in LENGTHS.items():
            block, h = block_of(k), height_of(k)
            for length in range(limits[0], (limits[-1] or limits[-2]) + 1):
                for typ in (block, block + 'L'):
                    accepted, message = python(f'{typ}{h}-{length}')
                    if not accepted and '; order ' in message:
                        self.assertIsNotNone(python(message.split('; order ')[1])[0], message)
                    elif not accepted:                                      # no such rail in either length type: below the p.608 table, or beyond it
                        self.assertTrue(k == 'SSEB6' and length < 41 or length > limits[4], message)
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            for named in re.findall(r'(?:; order |without it: |did you mean |plating: |steel: )(SSE[^ ?]*-[^ ?]*)', line):
                self.assertEqual(self.same(named), (named, None), line)

    def test_every_type_and_size_at_the_ends_of_its_range(self):
        for typ, kind in cat.TYPES.items():
            for k, limits in LENGTHS.items():
                if block_of(k) != kind['block']:
                    continue
                h, cut, high_grade = height_of(k), kind['length'] == 'configurable', kind['grade'] == 'high'
                low, high = limits[kind['blocks'] - 1], limits[4]
                if limits[5] and high_grade and not cut:
                    high = limits[5]
                inside = max(low + 1, 41) if cut else low + PRINTED[k][16]
                for length, ok in ((low - 1, False), (inside, True), (high - (cut and h != '6'), True), (high + 1, False), (high + PRINTED[k][16], False)):
                    accepted = self.same(f'{typ}{h}-{length}')[0]
                    self.assertEqual(accepted is not None, ok and (h != '6' or high_grade), (typ, h, length))

    def test_the_long_high_grade_rails(self):
        """p.614: H 8 145 to 265, H 10 295 to 355, H 13 495 to 720, in high grade; not on the short and wide blocks."""
        for h, first, last, pitch in (('8', 145, 265, 15), ('10', 295, 355, 20), ('13', 495, 720, 25)):
            for length in range(first, last + 1, pitch):
                for typ in ('SSEB', 'SSE2B'):
                    self.assertIsNotNone(self.same(f'{typ}{h}-{length}')[0])
                for typ in ('SSEBV', 'SSEBZ', 'SSE2BZ', 'SSEBL', 'SSEBS', 'SSEBM'):
                    self.assertIsNone(self.same(f'{typ}{h}-{length}')[0], (typ, h, length))
            self.assertIn(f'; order SSEB{h}-{first}', python(f'SSEBL{h}-{first}')[1])

    def test_the_two_readers_agree_on_the_shape(self):
        for k, limits in LENGTHS.items():
            block, h = block_of(k), height_of(k)
            for typ in (block, block + 'L', block.replace('SSE', 'SSE2')):
                lengths = {n for r in cat.HOLES if str(r['H']) == h for n in (r['l_min'], r['l_max'])} if typ.endswith('L') else set()
                lengths |= set(range(limits[0], limits[4] + 1, PRINTED[k][16])) | set(range(limits[0], limits[4] + 1, 37))
                for length in sorted(lengths):
                    code = f'{typ}{h}-{length}'
                    if not self.same(code)[0]:
                        continue
                    part, given = GEN.parse(code), READER.parse(code)[0]
                    p = given['parameters']
                    self.assertEqual((given['configuration'], p['rail_length'], p['hole_count'], p['end_distance'], p['block_count']),
                                     (part.row, part.rail_length, part.holes, part.end_left, part.blocks), code)
                    self.assertAlmostEqual(part.end_left + part.end_right + (part.holes - 1) * part.size['F'], part.rail_length)

    def test_grade_v_and_the_lubrication_unit_are_refused_with_their_reason(self):
        for typ in ('SSEBSV', 'SSE2BSLV', 'SSEBMV', 'SSE2BMLV'):
            message = self.same(f'{typ}13-120')[1]
            self.assertIn('the precision grade V is printed for the standard blocks only', message)
            self.assertIn(f"; order {typ.replace('V', '')}13-120", message)
        self.assertIn('; without it: SSEB8-55', self.same('SSEB-MX8-55')[1])
        self.assertIsNone(READER.parse('SSEB-MX8-55')[0])
        self.assertIn('are not offered with the lubrication unit MX', self.same('SSEB-MX13L-95')[1])

    def test_the_lubrication_unit_keeps_the_printed_sizes(self):
        for typ in TYPES:
            for k, limits in LENGTHS.items():
                if block_of(k) != cat.TYPES[typ]['block']:
                    continue
                blocks = 1 if typ.startswith('SSEB') else 2
                code = f'{typ}-MX{height_of(k)}-{limits[blocks - 1]}'
                offered = block_of(k) != 'SSEBM' and int(height_of(k)) >= 10 and python(code.replace('-MX', ''))[0] is not None
                self.assertEqual(python(code)[0], solidcraft(code)[0], code)
                self.assertEqual(python(code)[1] is None, offered, code)
                if offered:
                    plain, unit = GEN.parse(code.replace('-MX', '')), GEN.parse(code)
                    self.assertEqual((unit.row, unit.rail_length, unit.holes, unit.blocks), (plain.row, plain.rail_length, plain.holes, plain.blocks), code)
                    self.assertEqual(READER.parse(code)[0]['parameters']['mx_code'], 'MX', code)

    def test_the_misprinted_type_is_not_read_as_a_part(self):
        self.assertIn('in the place of SSEBV', self.same('SE2BL10-75')[1])
        self.assertEqual(self.same('SSEBV10-75'), ('SSEBV10-75', None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(614)
        kinds = [*cat.TYPES, *cat.TYPES, *cat.NOT_MODELED, 'sseb', 'SSEBN', 'SSEBSV', 'SSEBMLV']
        for _ in range(1200):
            code = (rng.choice(kinds) + rng.choice(['', '', '-', ' ', '-MX', '-MX', 'MX', '-MX-', '--']) + rng.choice(['6', '8', '10', '13', '16', '20', '9', '010'])
                    + rng.choice(['', '', '', 'L', 'G', 'X', '-L']) + rng.choice(['-', '-', '-', '-', '', '--', '.'])
                    + rng.choice(['40', '70', '75', '85', '95', '120', '215', '220', '275', '270', '075', '75.5', '7.', '1234567', '0'])
                    + rng.choice(['', '', '', '-MC', '-LLC', '-RLC', '-B3', '-B4', '-WC', '-XX', 'MC', '-', '-MC-LLC']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-BLSVZ0.7M') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_misplaced_hyphen_is_answered_with_the_real_code(self):
        for code, meant in (('SSEB-L10-56', 'SSEBL10-56'), ('SSEB-S10-55', 'SSEBS10-55'), ('SSEB10275', 'SSEB10-275'), ('SSEB10-275MC', 'SSEB10-275-MC')):
            self.assertEqual(self.same(code), (None, f'{code}: did you mean {meant}?'))

    def test_a_double_hyphen_is_not_read_as_a_part(self):
        self.assertIsNone(python('SSEB--10-275')[0])
        self.assertEqual(solidcraft('SSEB--10-275'), (None, 'no template'))

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('SSEB10-275', 'SSE2BSL16-450-MC', 'SSEBM10-275-B3'):
            self.assertEqual(registry.find(code).id, ID)
        self.assertEqual(registry.find('SSELB10-275').id, 'misumi.sselb.miniature-guide')


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('sseb-miniature-guide').items():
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
        self.assertEqual(COMMANDS[-1], {'command': 'config.activate', 'params': {'row': 'SSEB10'}})
        self.assertNotIn('g', [c['params']['name'] for c in COMMANDS if c['command'] == 'parameters.add'])
        for code in ('SSEBLZ20-699', 'SSEBLZ20699MC', 'SSE2BMLZ-MX20699MCMCMC', 'SSEB13-721', 'SSEB13-720'):
            READER.parse(code)
            self.assertLess(READER.operations, 50_000, code)

    def test_a_design_reads_back_as_its_code(self):
        for code in ('SSEB10L-75', 'SSE2BML16-333', 'SSEBS10-55-LLC'):
            reply = READER.parse(code)[0]
            back = READER.call('fields', reply['configuration'], reply['parameters'])
            again = back['part_type'] + back['height_code'] + '-' + back['length_code']
            self.assertEqual(again + ('-' + back['alt'] if back['alt'] else ''), code)

    def test_every_data_row_is_cited(self):
        for path in (GEN.dir / 'data').glob('*.csv'):
            with path.open(newline='') as f:
                for row in csv.DictReader(f):
                    self.assertTrue(row['source'] and row['page'] and row['status'], (path.name, row))


if __name__ == '__main__':
    unittest.main()
