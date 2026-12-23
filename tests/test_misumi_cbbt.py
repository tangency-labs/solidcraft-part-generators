"""MISUMI cover screws: the printed values, the scaled ones, the check, the recipe rows and the code readers of the three designs."""
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import tomllib
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from runtime.table import read_csv
from tests import rhai_reader

ID = 'misumi.cbbt.cover-screw'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker, tables = GEN.module('catalogue'), GEN.module('check'), GEN.module('tables')
READERS = rhai_reader.readers(GEN.dir)
SIZES = (3, 4, 5, 6, 8)

# 2019 US p.2400 and p.2401 (2019_US_2400_001.pdf), typed from the page: one value per size M3, M4, M5, M6, M8.
BUTTON = dict(A=(5.5, 7.5, 9.5, 10.5, 14), E=(1.6, 2.2, 2.7, 3.3, 4.4), B=(2, 2.5, 3, 4, 5), C_min=(1.04, 1.3, 1.56, 2.08, 2.6))
PRINTED = {'CBBT': BUTTON, 'FCBBS': BUTTON,
           'FGUT': dict(A=(5.5, 7, 8.5, 10, 13), E=(3, 4, 5, 6, 8), B=(2.5, 3, 4, 5, 6)),
           'FRNCS': dict(A=(12, 16, 20, 24, 30), E=(2.5, 3.5, 4, 5, 6), collar_d=(6, 8, 10, 12, 16)),
           'GUTBG': dict(A=(6, 8, 9, 10, 13), E=(1.3, 1.5, 1.5, 1.5, 1.5), B=(1.5, 2, 3, 3, 4), t_max=(2, 2.5, 3, 4, 5)),
           'GUTBT': dict(A=(5.5, 7, 8.5, 10, 13), E=(2, 2.8, 3.5, 4, 5), B=(2, 2.5, 3, 4, 5), t_max=(1.5, 2.3, 2.7, 3, 3.8))}
SHANK = (2.2, 3, 3.9, 4.5, 6.3)
LISTS = {'CBBT3': '4:8 10 12 15 20', 'CBBT4': '5:10 12 15 20', 'CBBT5': '6:12 15 20 25', 'CBBT6': '8:12 15 20 25', 'CBBT8': '10:12 15 20 25',
         'GUTBG3': '2:5 6 8 10|3.5:6 8 10|4:8 10', 'GUTBG4': '3:6 8 10 12|5:10 12', 'GUTBG5': '3:8 10 12 16|6:12 16',
         'GUTBG6': '4:8 10 12 16 20|8:12 16 20 25', 'GUTBG8': '5:10 12 16 20|10:12 16 20 25',
         'GUTBT3': '2:6 8|3.5:6 8 10 12|4:8 10 12 16', 'GUTBT4': '3:6 8 10 12 16|5:10 12 16 20', 'GUTBT5': '6:12 16 20 25',
         'GUTBT6': '4:12 16|8:12 20 25 30', 'GUTBT8': '5:10 12 16|10:20 30 40'}
RANGES = {'FGUT': ('2-18 4-20', '3-18 6-20', '3-23 8-25', '4-28 8-30', '5-38 8-40'),
          'FRNCS': ('4-16 6-20', '4-16 6-20', '5-20 8-25', '8-20 8-25', '10-20 10-25'),
          'FCBBS': ('5-20 6-25', '5-25 6-30', '5-25 8-30', '8-30 8-35', '10-45 10-50')}
COUNTS = {'CBBT': 21, 'FCBBS': 2117, 'FGUTM': 1626, 'FGUTS': 1626, 'FRNCS': 767, 'GUTBG': 38, 'GUTBT': 35}
SAMPLES = ('CBBT5-20', 'FCBBS8-10-50', 'FGUTM5-10-25', 'FRNCS6-8-20', 'GUTBG5-3-16', 'GUTBT8-10-20')


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[getattr(design, 'name', design)].parse(code)[0]['properties']['part_number'], None


def reply(code):
    """(design, the reader's answer) of the one design that takes the code."""
    found = []
    for name, reader in READERS.items():
        try:
            answer = reader.parse(code)
        except rhai_reader.Refused:
            continue
        if answer and answer[0]:
            found.append((name, answer[0]))
    assert len(found) == 1, (code, found)
    return found[0]


def recipe(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def row_values(design):
    return {c['params']['name']: {k.removeprefix('param:'): float(v) for k, v in c['params']['values'].items()}
            for c in recipe(design) if c['command'] == 'config.row'}


def screw(code, mirror=False, **changes):
    """What SolidCraft measures on the recipe's own sketches, with the row and the parameters the reader gives for `code`.

    `changes` replaces recipe parameters. Returns (inspect.measure, model.faces, model.edges)."""
    design, answer = reply(code)
    commands = recipe(design)
    texts = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
    texts.update(row_values(design)[answer['configuration']])
    texts.update({k: v for k, v in answer['parameters'].items() if not isinstance(v, str)})
    texts.update(changes)
    values = {}
    for name, text in texts.items():                      # in the order they are declared, so an expression finds what it needs
        if name not in ('part_type', 'size_code', 'first_code', 'second_code'):
            values[name] = float(text) if not isinstance(text, str) else eval(text, {'__builtins__': {}, 'sqrt': math.sqrt}, values)
    value = lambda v: eval(v, {'__builtins__': {}, 'sqrt': math.sqrt}, values) if isinstance(v, str) else float(v)
    sketches, now = {}, None
    for c in commands:
        if c['command'] == 'sketch.create':
            now = c['params']['name']
        if c['command'] == 'sketch.line':
            sketches[now] = [tuple(map(value, p)) for p in c['params']['points']]
    outline = [p for p in sketches['ScrewProfile'] if p[1] > 0]
    outline = outline[outline.index(max(outline)):] + outline[:outline.index(max(outline))]        # any start; only the points count
    points = set(outline)
    if values['relieved'] == 1:
        x1, r1 = sketches['ReliefSection'][1]
        x2, r2 = sketches['ReliefSection'][2]
        foot = values.get('seat_r', 0)
        points.discard((0.0, values['thread_d'] / 2))
        points |= {(x1, r1 + foot), (x1 + foot, r1), (x2, r2), (x2, values['thread_d'] / 2)}
        shank_radii = [r1, values['thread_d'] / 2]
    else:
        shank_radii = [values['thread_d'] / 2]
    sign = -1 if mirror else 1
    widest = max(r for _, r in points)
    xs = [sign * x for x, _ in points]
    body = {'closed': True, 'bbox': {'min': [min(xs), -widest, -widest], 'max': [max(xs), widest, widest]}}
    edges = [{'start': [sign * x, r, 0], 'mid': [sign * x, -r, 0], 'end': [sign * x, r, 0]} for x, r in sorted(points)]
    faces = [{'cylinder': {'radius': r, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}} for r in [*shank_radii, widest]]
    if 'socket_af' in values:
        top, depth, half = -values['head_h'], values['socket_depth'], values['socket_af'] / 2
        for i in range(6):
            n = [0, math.cos(i * math.pi / 3), math.sin(i * math.pi / 3)]
            faces.append({'surface_type': 'plane', 'plane_normal': n, 'centroid': [sign * (top + depth / 2), half * n[1], half * n[2]]})
        faces.append({'surface_type': 'plane', 'plane_normal': [-1, 0, 0], 'centroid': [sign * (top + depth), 0, 0]})
    return {'bodies': [body]}, faces, edges


def failed(code, part=None, **changes):
    rows = checker.evaluate(part or GEN.parse(code), *screw(code, **changes))
    return {r[1] for r in rows.rows if not r[0]}


class Printed(unittest.TestCase):
    def test_heads(self):
        for family, columns in PRINTED.items():
            for i, m in enumerate(SIZES):
                row = cat.HEADS[f'{family}{m}']
                self.assertEqual((row['family'], row['M'], row['d']), (family, m, SHANK[i]))
                for name in ('A', 'E', 'B', 'C_min', 't_max', 'collar_d'):
                    self.assertEqual(row[name] or None, columns[name][i] if name in columns else None, f'{family}{m} {name}')
                self.assertEqual(row['E_kind'], 'max' if columns is BUTTON else 'nominal')
        self.assertEqual(len(cat.HEADS), 30)

    def test_lengths_and_ranges(self):
        self.assertEqual(cat.LISTS, {k: {e.split(':')[0]: e.split(':')[1].split() for e in v.split('|')} for k, v in LISTS.items()})
        want = {f'{f}{m}': tuple(int(n) for n in re.findall(r'\d+', v[i])) for f, v in RANGES.items() for i, m in enumerate(SIZES)}
        self.assertEqual({k: tuple(r[c] for c in tables.RANGE) for k, r in cat.RANGES.items()}, want)

    def test_drawing_labels(self):
        self.assertEqual(cat.DRAWING, {'d_upper': 0, 'd_lower': -.3, 'seat_r': .3, 'collar_h': 2})

    def test_the_number_of_codes_the_readme_states(self):
        counts = {}
        for typ, kind in cat.TYPES.items():
            if kind['style'] == 'range':
                n = sum(cat.offered(typ, str(m), str(t), str(l)) for m in SIZES for t in range(60) for l in range(60))
            else:
                n = sum(len(v) for m in SIZES for v in cat.LISTS[f'{typ}{m}'].values())
            counts[typ] = n
        self.assertEqual(counts, COUNTS)
        text = (GEN.dir / 'README.md').read_text()
        self.assertIn(f'{sum(counts.values()):,}', text)
        for n in counts.values():
            self.assertIn(f'{n:,}', text)

    def test_scaled_values_are_the_smallest_result_rounded_down(self):
        """The distances of data/figures.csv against every printed length of the head in the same direction."""
        figures = {}
        for r in read_csv(GEN.dir / 'data/figures.csv'):
            figures.setdefault(r['figure'], {})[r['feature']] = float(r['points'])
        for key, row in cat.SCALED.items():
            family, head = row['family'], cat.HEADS[key]
            feature = 'dome_top' if family in ('CBBT', 'FCBBS') else 'socket_depth'
            sources = ('CBBT', 'FCBBS') if feature == 'dome_top' else (family,)
            results = [figures[f][feature] / figures[f][k] * head[k] for f in sources for k in figures[f] if k != feature]
            self.assertEqual(row['dome_top_d' if feature == 'dome_top' else feature], math.floor(10 * min(results) + 1e-9) / 10, key)
        self.assertEqual({r['family'] for r in cat.SCALED.values()}, {'CBBT', 'FCBBS', 'FGUT', 'GUTBG'})      # GUTBT prints its depth

    def test_the_sockets_fit(self):
        """The hexagon ends inside the shank or the head, and the flat top of a button head is wider than the hexagon."""
        for design in ('button-cover-screw', 'socket-cover-screw'):
            for key, v in row_values(design).items():
                corners = 2 * v['socket_af'] / math.sqrt(3)
                if v['socket_depth'] >= v['head_h']:
                    self.assertLess(corners, v['shank_d'] - .3, key)
                self.assertLess(corners, v.get('dome_top_d', v['head_d']), key)


class Shape(unittest.TestCase):
    def test_recipe_rows_are_the_printed_values(self):
        seen = set()
        for design, types in tables.DESIGNS.items():
            for key, got in row_values(design).items():
                family, m = key[:-1], int(key[-1])
                i, p = SIZES.index(m), PRINTED[key[:-1]]
                want = dict(thread_d=m, shank_d=SHANK[i], head_d=p['A'][i], head_h=p['E'][i])
                if family == 'FRNCS':
                    want['collar_d'] = p['collar_d'][i]
                else:
                    depth = p.get('C_min') or (p['t_max'] if family == 'GUTBT' else None)
                    want.update(socket_af=p['B'][i], socket_depth=depth[i] if depth else cat.SCALED[key]['socket_depth'])
                if family in ('CBBT', 'FCBBS'):
                    want['dome_top_d'] = cat.SCALED[key]['dome_top_d']
                self.assertEqual(got, want, key)
                seen.add(key)
        self.assertEqual(seen, set(cat.HEADS))

    def test_the_labels_of_the_drawing_are_in_the_recipe(self):
        for design in READERS:
            values = {c['params']['name']: c['params']['expression'] for c in recipe(design) if c['command'] == 'parameters.add'}
            self.assertEqual(values.get('collar_h'), '2' if design.startswith('knurled') else None)
            self.assertEqual(values.get('seat_r'), None if design.startswith('knurled') else '0.3')

    def test_the_relief_is_off_only_when_the_thread_reaches_the_head(self):
        for code, neck, relieved in (('FGUTM5-23-25', 2, 1), ('FGUTM5-10-10', 1, 0), ('FRNCS6-8-8', 1, 0), ('CBBT8-12', 2, 1)):
            values = reply(code)[1]['parameters']
            self.assertEqual((values['neck'], values['relieved']), (neck, relieved), code)
        for design in READERS:
            rules = next(c['params']['rules'] for c in recipe(design) if c['command'] == 'config.rule')
            self.assertEqual([(r['condition'].get('expression', 'not 1'), r['effect']['feature'], r['effect']['value']) for r in rules],
                             [('1', 'Relief', False), ('not 1', 'Relief', True)])

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), set())

    def test_every_size_row_is_built_by_a_sample_code(self):
        self.assertEqual({GEN.parse(l.code).key for l in GEN.codes() if l.valid}, set(cat.HEADS))

    def test_a_mirrored_screw_fails(self):
        for code in SAMPLES:
            bad = failed(code, mirror=True)
            self.assertIn('L from the seat to the tip', bad, code)
            self.assertIn('M thread, at the tip (x)', bad, code)

    def test_a_wrong_or_swapped_dimension_fails(self):
        for code in SAMPLES:
            part = GEN.parse(code)
            t, l = part.thread_length, part.length
            d = part.d_limits[1]
            for name, changes in {
                    'the thread at the head': dict(neck=t),                                    # the shank as long as the thread
                    'E and A swapped': dict(head_h=part.A, head_d=part.E),
                    'M and d swapped': dict(thread_d=d, shank_d=part.size),
                    'L with the head in it': dict(length=l - part.E - part.collar_h, neck=l - part.E - part.collar_h - t),
                    'd too thin': dict(shank_d=d - .32), 'd too thick': dict(shank_d=d + .02),
                    'A': dict(head_d=part.A + .02), 'E': dict(head_h=part.E + .02), 'neck': dict(neck=part.neck + .02)}.items():
                if name == 'the thread at the head' and part.neck == t:
                    continue
                with self.subTest(code=code, wrong=name):
                    self.assertTrue(failed(code, **changes))

    def test_a_shank_on_its_printed_limit_passes_with_measured_noise(self):
        for code in ('GUTBG3-3.5-6', 'GUTBT3-3.5-6', 'FGUTS6-28-30'):
            d = GEN.parse(code).d_limits[1]
            self.assertNotIn('d shank diameter', failed(code, shank_d=d + 4e-7), code)
            self.assertIn('d shank diameter', failed(code, shank_d=d + 1e-4), code)

    def test_a_shank_as_thick_as_the_thread_fails(self):
        for code in SAMPLES:
            self.assertIn('d relieved shank, from the head to the thread (x)', failed(code, relieved=0), code)
        self.assertIn('no relieved shank: the thread reaches the head (x)', failed('FGUTM5-10-10', relieved=1, neck=1))

    def test_the_socket(self):
        """C is a minimum and t a maximum; t ends at the flat floor of GUTBT, and beyond it at GUTBG."""
        floor = 'hex socket opens at the head\'s top face and has a flat floor'
        self.assertEqual(failed('CBBT5-20', socket_depth=1.5), {'C hexagon depth at least the printed minimum'})
        self.assertEqual(failed('CBBT5-20', socket_depth=1.7), set())
        self.assertEqual(failed('GUTBT8-10-20', socket_depth=3.9), {'t hexagon depth at most the printed maximum'})
        self.assertEqual(failed('GUTBG5-3-16', socket_depth=3), {'t ends beyond the flat floor of the hexagon'})      # t read as the flat depth
        self.assertEqual(failed('FGUTM5-10-25', socket_depth=5.2), {'hexagon ends inside the head'})
        self.assertIn(floor, failed('GUTBG5-3-16', socket_depth=0))
        self.assertEqual(len([n for n in failed('GUTBT8-10-20', socket_af=4.9) if n.startswith('B across flats')]), 6)
        measure, faces, edges = screw('GUTBT8-10-20')
        moved = [dict(f, centroid=[f['centroid'][0] + 25, *f['centroid'][1:]]) if 'centroid' in f else f for f in faces]
        self.assertIn(floor, {r[1] for r in checker.evaluate(GEN.parse('GUTBT8-10-20'), measure, moved, edges).rows if not r[0]})     # at the tip
        without = [f for f in faces if 'cylinder' in f]
        self.assertIn('hex socket flats', {r[1] for r in checker.evaluate(GEN.parse('GUTBT8-10-20'), measure, without, edges).rows if not r[0]})

    def test_the_seat_round_and_the_collar(self):
        self.assertIn('r seat round, radial', failed('CBBT5-20', seat_r=.2))
        self.assertIn('d relieved shank, from the head to the thread (x)', failed('GUTBG5-3-16', seat_r=0))
        self.assertIn('d2 collar, 2 mm high, ending at the seat (x)', failed('FRNCS6-8-20', collar_h=1))
        self.assertIn('d2 collar, 2 mm high, ending at the seat (x)', failed('FRNCS6-8-20', collar_d=11.9))
        self.assertTrue(failed('FRNCS6-8-20', head_h=3))                                    # E1 read as the height with the collar

    def test_the_button_head_is_curved_on_its_outer_side(self):
        for key, v in row_values('button-cover-screw').items():
            a, top, height = v['head_d'] / 2, v['dome_top_d'] / 2, v['head_h']
            center = (a * a - top * top - height * height) / (2 * (a - top))
            radius = a - center
            self.assertAlmostEqual(math.hypot(height, top - center), radius, 9, key)
            self.assertGreaterEqual(top, center, key)                                       # the arc never passes the top face
            self.assertGreater(radius, height, key)
        self.assertIn('the head narrows to its top face', failed('CBBT5-20', dome_top_d=9.5 - 1e-3))


    def test_only_plane_faces_count_as_flats(self):
        measure, faces, edges = screw('GUTBT8-10-20')
        curved = [dict(f, surface_type='cone') if 'plane_normal' in f else f for f in faces]
        rows = checker.evaluate(GEN.parse('GUTBT8-10-20'), measure, curved, edges).rows
        self.assertIn('hex socket flats', {r[1] for r in rows if not r[0]})

    def test_scaled_values_are_listed_as_never_checked(self):
        depth, top = 'depth of the hexagon to its flat floor', 'diameter of the flat top of the button head'
        for code, want in zip(SAMPLES, ({top}, {top}, {depth}, set(), {depth}, set())):
            rows = checker.evaluate(GEN.parse(code), *screw(code)).rows
            self.assertEqual({r[1] for r in rows if r[0] == checker.GAP and r[1] in (depth, top)}, want, code)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def refused(self, code, message):
        self.assertEqual(self.same(code), (None, message))

    def test_printed_examples(self):
        for code in ('CBBT5-20', 'FRNCS6-8-20', 'GUTBG5-3-16', 'GUTBT8-10-20'):
            self.assertEqual(self.same(code), (code, None))

    def test_one_spelling_per_part(self):
        for code in ('cbbt5-20', 'CBBT-5-20', 'CBBT 5-20'):
            self.assertEqual(self.same(code), ('CBBT5-20', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 30)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.refused(code, message)

    def test_every_listed_length_and_no_other(self):
        for typ in ('CBBT', 'GUTBG', 'GUTBT'):
            for m in SIZES:
                lists = {e.split(':')[0]: e.split(':')[1].split() for e in LISTS[f'{typ}{m}'].split('|')}
                for t in (('',) if typ == 'CBBT' else ('2', '3', '3.5', '4', '5', '6', '8', '10')):
                    for l in ('4', '5', '6', '8', '10', '12', '15', '16', '20', '25', '30', '40'):
                        listed = l in (next(iter(lists.values())) if typ == 'CBBT' else lists.get(t, []))
                        code = f'{typ}{m}-{t}-{l}' if t else f'{typ}{m}-{l}'
                        self.assertEqual(self.same(code)[0], code if listed else None, code)

    def test_the_ends_of_every_range(self):
        for typ in ('FCBBS', 'FGUTM', 'FGUTS', 'FRNCS'):
            for i, m in enumerate(SIZES):
                t0, t1, l0, l1 = map(int, re.findall(r'\d+', RANGES[typ[:4] if typ.startswith('FGUT') else typ][i]))
                for t, l in ((t0, l1), (t1, l1), (max(t0, l0), max(t0, l0)), (t0 - 1, l1), (t1 + 1, l1), (t0, l0 - 1), (t0, l1 + 1), (t1, t1 - 1)):
                    code = f'{typ}{m}-{t}-{l}'
                    self.assertEqual(self.same(code)[0], code if t0 <= t <= t1 and l0 <= l <= l1 and t <= l else None, code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2400)
        lengths = ['2', '3', '3.5', '3.50', '4', '5', '6', '8', '10', '12', '16', '18', '20', '25', '30', '0', '05', '5.', '.5', '1234567']
        for _ in range(900):
            code = (rng.choice([*cat.TYPES, 'cbbt', 'FGUT']) + rng.choice(['', '', '', '-', ' ', '--']) + rng.choice(['3', '4', '5', '6', '8', '7', '10', '05'])
                    + rng.choice(['-', '-', '-', '', '--']) + rng.choice(lengths) + rng.choice(['', '-', '-', '-']) + rng.choice(['', *lengths, '10-5']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-BS0.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in SAMPLES:
            self.assertEqual(registry.find(code).id, ID)
        self.assertEqual(registry.find('CB3-12').id, 'misumi.cb.cap-screw')


class Package(unittest.TestCase):
    def test_design_ids_carry_the_family(self):
        for design in tables.DESIGNS:
            data = tomllib.loads((GEN.dir / f'parametric/{design}/generator.toml').read_text())
            self.assertEqual(data['id'], f'cbbt-{design}')

    def test_the_check_asks_for_the_body_of_the_recipes(self):
        for design in tables.DESIGNS:
            names = {c['params']['body_name'] for c in recipe(design) if 'body_name' in c['params']}
            self.assertEqual(names, {checker.BODY}, design)
        asked = []
        def measured(design, commands, out, name):
            asked.extend(c['params']['body'] for c in commands if 'body' in c['params'])
            raise StopIteration
        with mock.patch.object(checker, 'run_measure', measured), self.assertRaises(StopIteration):
            checker.check(GEN.parse('CBBT5-20'), 'part.sc', 'out')
        self.assertEqual(asked, ['Screw', 'Screw'])

    def test_tables_follow_the_data(self):
        for design in READERS:
            for name, rows in tables.tables(design).items():
                with (GEN.dir / f'parametric/{design}/tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipes_and_readers_are_sound(self):
        texts = set()
        for design in READERS:
            folder = GEN.dir / 'parametric' / design
            self.assertEqual(recipe_static.check(folder), [])
            names = [c['params']['name'] for c in recipe(design) if c['command'] == 'parameters.add']
            self.assertNotIn('g', names)
            self.assertLess(len(names), 64)
            texts.add((folder / 'generator.rhai').read_text())
        self.assertEqual(len(texts), 1, 'the three designs share one reader text')

    def test_a_design_reads_back_as_its_code(self):
        """fields() gives the values resolve() stored, so an edited part keeps its code."""
        for code in SAMPLES:
            design, answer = reply(code)
            again = READERS[design].call('fields', answer['configuration'], answer['parameters'])
            text = f"{again['part_type']}{again['size_code']}-{again['first_code']}" + (f"-{again['second_code']}" if again['second_code'] else '')
            self.assertEqual(text, code)

    def test_the_part_text_names_the_code_and_the_page(self):
        for code in SAMPLES:
            text = reply(code)[1]['properties']['description']
            page = '2401' if code.startswith('GUTB') else '2400'
            self.assertTrue(text.startswith(f'MISUMI {code} '), text)
            self.assertIn(f'2019 US catalog p.{page}. ', text)


if __name__ == '__main__':
    unittest.main()
