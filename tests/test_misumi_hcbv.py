"""MISUMI panel brackets: the printed values, the check (swapped letters, exchanged legs, wrong end), the three recipes and their code readers."""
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

ID = 'misumi.hcbv.panel-bracket'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGNS = ['hcbv-' + d for d in cat.DESIGNS]
PLANES = {'XY': ([0, 0, 0], [1, 0, 0], [0, 1, 0]), 'YZ': ([0, 0, 0], [0, 1, 0], [0, 0, 1])}

# Typed from 2019 US p.2899: T, S, A, B.
STEEL = {'HCBV5': (2.3, 10, 30, 18), 'HCBV6': (3.2, 10, 40, 25), 'HCBV8': (3.2, 15, 50, 35), 'HCBV8-45': (3.2, 17.5, 50, 35),
         'SHCBV5': (2, 10, 30, 18), 'SHCBV6': (3, 10, 40, 25), 'SHCBV8': (3, 15, 50, 35), 'SHCBV8-45': (3, 17.5, 50, 35)}
# Typed from 2019 US p.2900: S.
FIXED = {'HCBA6': 10, 'HCBA6S': 12, 'HCBA8': 15, 'HCBAB6': 10, 'HCBAB6S': 12, 'HCBAB8': 15}
LONG = {'HCBAL6': 10, 'HCBAL6S': 12, 'HCBAL8': 15}
SAMPLES = [*STEEL, *FIXED, 'HCBAL6-1000', 'HCBAL6S-120-CTW45', 'HCBAL8-700-MH', 'HCBAL6-50', 'HCBAL6-50-CTW45', 'HCBAL6S-50-MH']


def commands(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def circle(a, b, c):
    """Center and radius of the circle through three points of a sketch."""
    square = lambda p: p[0] * p[0] + p[1] * p[1]
    det = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    x = (square(a) * (b[1] - c[1]) + square(b) * (c[1] - a[1]) + square(c) * (a[1] - b[1])) / det
    y = (square(a) * (c[0] - b[0]) + square(b) * (a[0] - c[0]) + square(c) * (b[0] - a[0])) / det
    return [x, y], math.dist(a, (x, y))


def solids(code, change=None):
    """The active sketches and solids of the recipe with the row and the parameters the reader gives for `code`, every number worked out."""
    design, message = rhai_reader.read(GEN.dir, code)
    assert design, message
    recipe, reply = commands(design), READERS[design].parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in recipe if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    row = next(c['params']['values'] for c in recipe if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k[6:]: v for k, v in row.items() if k.startswith('param:')})
    values.update({k: v for k, v in reply['parameters'].items() if k in values})
    numbers = {k: float(v) for k, v in values.items()}
    numbers.update(change or {})
    off = {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}
    for command in recipe:
        for rule in command['params']['rules'] if command['command'] == 'config.rule' else ():
            condition, wanted = rule['condition'], True
            if condition['type'] == 'not':
                condition, wanted = condition['condition'], False
            assert condition['operator'] == 'le'
            if (numbers[condition['parameter']] <= float(condition['expression'])) == wanted and rule['effect']['value']:
                off.add(rule['effect']['feature'])

    def at(v):
        if isinstance(v, list):
            return [at(x) for x in v]
        return float(eval(v, {'__builtins__': {}}, numbers)) if isinstance(v, str) else float(v)

    sketches, out = {}, []
    for command in recipe:
        name, p = command['command'], command['params']
        if name == 'sketch.create':
            plane = p['plane']
            origin, u, v = PLANES[plane] if isinstance(plane, str) else (at(plane['origin']), plane['x_dir'], plane['y_dir'])
            normal = cross(u, v)
            origin = [o + at(p.get('offset', 0)) * n for o, n in zip(origin, normal)]
            current = sketches[p['name']] = {'origin': origin, 'u': u, 'v': v, 'normal': normal, 'pieces': []}
        elif name == 'sketch.line':
            points = [at(q) for q in p['points']]
            current['pieces'] += [('line', a, b) for a, b in zip(points, points[1:] + (points[:1] if p.get('closed') else []))]
        elif name == 'sketch.arc.three_point':
            current['pieces'].append(('arc', at(p['start']), at(p['end']), at(p['through'])))
        elif name.startswith('solid.') and p['name'] not in off:
            kind = {'name': p['name'], 'cut': p['operation'] == 'cut'}
            if name == 'solid.extrude':
                out.append({**kind, 'sketch': sketches[p['sketch']], 'length': at(p['distance'])})
            else:
                out.append({**kind, 'base': at(p['base']), 'radius': at(p['diameter']) / 2, 'length': at(p['height']), 'axis': 'XYZ'.index(p['axis'])})
    return out, numbers


def built(code, change=None):
    """inspect.measure and model.faces of that recipe. Every cut starts 1 mm outside its plate and ends 1 mm behind it (tested below), so the
    middle of a cut wall is the middle of the plate thickness and a cut leaves no floor."""
    parts, _ = solids(code, change)
    faces, low, high = [], [math.inf] * 3, [-math.inf] * 3
    for part in parts:
        if 'sketch' not in part:
            axis = [int(i == part['axis']) for i in range(3)]
            faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': part['radius'], 'origin': list(part['base']), 'axis': axis}})
            continue
        s, length = part['sketch'], part['length']
        space = lambda q, d: [s['origin'][i] + q[0] * s['u'][i] + q[1] * s['v'][i] + d * s['normal'][i] for i in range(3)]
        for piece in s['pieces']:
            a, b = piece[1], piece[2]
            if piece[0] == 'arc':
                center, radius = circle(a, piece[3], b)
                faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': radius, 'origin': space(center, 0), 'axis': list(s['normal'])}})
                continue
            normal = cross([y - x for x, y in zip(space(a, 0), space(b, 0))], s['normal'])
            size = math.hypot(*normal)
            face = {'surface_type': 'plane', 'plane_normal': [n / size for n in normal],
                    'centroid': space([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], length / 2)}
            if not part['cut']:
                for q in (space(a, 0), space(b, 0), space(a, length), space(b, length)):
                    low, high = [min(x, y) for x, y in zip(low, q)], [max(x, y) for x, y in zip(high, q)]
            elif any(c < l + 1e-9 or c > h - 1e-9 for c, l, h in zip(face['centroid'], low, high)):
                continue                                                         # a side of the cutting tool that lies in the air
            faces.append(face)
        if not part['cut']:
            middle = [(max(q[i] for p in s['pieces'] for q in p[1:3]) + min(q[i] for p in s['pieces'] for q in p[1:3])) / 2 for i in (0, 1)]
            faces += [{'surface_type': 'plane', 'plane_normal': list(s['normal']), 'centroid': space(middle, d)} for d in (0, length)]
    return {'bodies': [{'closed': True, 'bbox': {'min': low, 'max': high}}]}, faces


def verdicts(code, measured=None):
    return checker.evaluate(GEN.parse(code), *(measured or built(code))).rows


def failed(code, measured=None):
    return [r[1] for r in verdicts(code, measured) if label(r[0]) == 'FAIL']


def moved(code, where):
    """The part of `code` with every point and direction sent through `where`, a mirror or a turn about the origin."""
    measurement, faces = built(code)
    box = measurement['bodies'][0]['bbox']
    ends = [where(box['min']), where(box['max'])]
    box['min'], box['max'] = [min(p) for p in zip(*ends)], [max(p) for p in zip(*ends)]
    for f in faces:
        holder, keys = (f['cylinder'], ('origin', 'axis')) if 'cylinder' in f else (f, ('centroid', 'plane_normal'))
        for key in keys:
            holder[key] = where(holder[key])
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
    def test_steel_sizes(self):
        self.assertEqual({k: tuple(cat.SIZES[k][c] for c in ('plate_t', 'hole_at', 'side_a', 'foot_b')) for k in STEEL}, STEEL)
        for key in STEEL:
            row, five = cat.SIZES[key], key.endswith('V5')
            self.assertEqual([row[c] for c in ('hole_d', 'hole_side', 'hole_pitch')], [5.5, 7.5, 15] if five else [None] * 3)
            self.assertEqual([row[c] for c in ('slot_w', 'slot_long', 'slot_less')], [None] * 3 if five else [6.6, 5, 20])
            self.assertEqual(row['tap_d'], 5)

    def test_aluminum_sizes(self):
        for keys, want in ((FIXED, dict(plate_t=4, leg_up=25, leg_foot=25, width=35, hole_d=6.6, hole_side=7.5, hole_pitch=20, tap_d=5, tap_side=17.5, tap_up=12)),
                           (LONG, dict(plate_t=4, leg_up=25, leg_foot=25, hole_d=6.6, hole_end=20, tap_d=5, tap_end=12, tap_end_cut=20, tap_up=12, l_min=50, l_max=2000))):
            for key, s in keys.items():
                self.assertEqual({k: cat.SIZES[key][k] for k in want}, want, key)
                self.assertEqual(cat.SIZES[key]['hole_at'], s, key)

    def test_part_numbers(self):
        self.assertEqual(set(cat.TYPES), {*STEEL, *FIXED, *LONG})
        self.assertEqual(set(cat.SIZES), set(cat.TYPES))
        self.assertFalse(set(cat.TYPES) & set(cat.REFUSED))
        self.assertEqual({k for k, t in cat.TYPES.items() if t['set'] == 'yes'}, {*STEEL, *FIXED})

    def test_materials(self):
        for key, kind in cat.TYPES.items():
            want = ('304 stainless steel', 'none printed') if key.startswith('S') else ('low carbon steel', 'bright chromate plating') if key in STEEL else \
                ('6063-T5 aluminum alloy', 'black anodize' if key.startswith('HCBAB') else 'anodize')
            self.assertEqual((kind['material'], kind['surface']), want, key)

    def test_the_volume_agrees_with_the_printed_mass(self):
        """Steel at 7.85 and aluminum at 2.7 g/cm3, holes taken off, bends left sharp: within 9 percent of the printed grams."""
        for key in [k for k in STEEL if k.startswith('H')] + list(FIXED):
            s, steel = cat.SIZES[key], key in STEEL
            w, up, foot = (s['side_a'], s['side_a'], s['foot_b']) if steel else (s['width'], s['leg_up'], s['leg_foot'])
            opening = math.pi * s['hole_d'] ** 2 / 4 if s['hole_d'] else math.pi * s['slot_w'] ** 2 / 4 + s['slot_w'] * s['slot_long']
            volume = s['plate_t'] * (w * (up + foot - s['plate_t']) - 2 * opening - math.pi * 25 / 4)
            self.assertAlmostEqual(volume * (7.85 if steel else 2.7) / 1000 / cat.TYPES[key]['mass_g'], 1, delta=.09, msg=key)


class Recipe(unittest.TestCase):
    def test_every_sketch_is_one_closed_line(self):
        for code in SAMPLES:
            for part in solids(code)[0]:
                pieces = part['sketch']['pieces'] if 'sketch' in part else []
                for one, two in zip(pieces, pieces[1:] + pieces[:1]):
                    self.assertLess(math.dist(one[2], two[1]), 1e-9, (code, part['name']))

    def test_features_of_each_part(self):
        for code, want in {'HCBV5': {'BendInside', 'RoundHoleLeft', 'RoundHoleRight'}, 'HCBV6': {'BendOutside', 'BendInside', 'SlotLeft', 'SlotRight'},
                           'HCBA6': {'RoundHoleLeft', 'RoundHoleRight'}, 'HCBAL6-100': set(), 'HCBAL6-100-CTW45': {'CutFirst', 'CutLast'},
                           'HCBAL6-100-MH': {'PanelHoleMiddle'}}.items():
            names = {p['name'] for p in solids(code)[0]}
            base = {'FootHoleFirst', 'FootHoleLast', 'PanelHoleFirst', 'PanelHoleLast', 'Angle'} if 'HCBAL' in code else {'PanelHole', 'Plate' if 'V' in code else 'Angle'}
            self.assertEqual(names, base | want, code)

    def test_cuts_pass_through_one_leg_only(self):
        for code in SAMPLES:
            parts, n = solids(code)
            for part in parts:
                if 'base' in part:
                    start = part['base'][part['axis']]
                    self.assertEqual((start, start + part['length']), (-1, n['plate_t'] + 1), (code, part['name']))

    def test_the_start_sizes_keep_the_foot_openings_apart(self):
        """The model is built once with every feature before a row is chosen: round holes and slots must not touch."""
        start = {c['params']['name']: c['params']['expression'] for c in commands('hcbv-bent') if c['command'] == 'parameters.add' and c['params']['unit'] == 'mm'}
        n = {k: float(v) for k, v in start.items()}
        reach = (n['side_a'] - n['slot_less']) / 2 - n['slot_w'] / 2
        for x in (n['hole_side'] - n['side_a'] / 2, n['hole_side'] + n['hole_pitch'] - n['side_a'] / 2):
            self.assertLess(abs(x) + n['hole_d'] / 2, reach - 1)

    def test_bend_radii_are_the_scaled_ones(self):
        """Tangent lengths of the two pictures in PDF points (2019 US p.2899) over the printed A, B, slot length and T of the smallest part each picture stands for:
        the smallest result, rounded down to 0.1 mm."""
        wide = {'bend_ro': (2.09 / 26.71 * 40, 1.79 / 11.72 * 25, 1.78 / 4.38 * 5), 'bend_ri': (1.05 / 26.71 * 40, .89 / 11.72 * 25, .90 / 4.38 * 5)}
        five = {'bend_ri': (.48 / 15.75 * 30, .49 / 9.92 * 18, .54 / 1.42 * 2)}
        for key, row in cat.BENDS.items():
            for name, results in (five if key.endswith('V5') else wide).items():
                self.assertEqual(row[name], math.floor(min(results) * 10) / 10, (key, name))
        self.assertIsNone(cat.BENDS['HCBV5']['bend_ro'])


class Check(unittest.TestCase):
    def test_every_code_passes(self):
        for line in GEN.codes():
            if line.valid:
                self.assertEqual(failed(line.code), [], line.code)

    def test_the_other_thickness_fails(self):
        for code in ('HCBV5', 'HCBV6', 'HCBV8', 'HCBV8-45'):
            for one, two in ((code, 'S' + code), ('S' + code, code)):
                self.assertTrue(any(n.startswith('T of') for n in failed(one, built(two))), one)

    def test_neighbors_fail(self):
        """The same outline with another S."""
        for one, two in (('HCBV8', 'HCBV8-45'), ('HCBA6', 'HCBA6S'), ('HCBAB6S', 'HCBAB8'), ('HCBAL6-300', 'HCBAL6S-300'), ('HCBAL8-300', 'HCBAL6S-300')):
            self.assertTrue(failed(one, built(two)), one)
            self.assertTrue(failed(two, built(one)), two)

    def test_every_printed_size_is_checked(self):
        """A part with one parameter 0.1 mm off fails; the scaled bend radii are the only sizes that may differ."""
        for code in ('HCBV5', 'HCBV6', 'SHCBV8-45', 'HCBA6', 'HCBAL6-300', 'HCBAL6-300-CTW45', 'HCBAL6-300-MH'):
            used = {k for k, v in cat.SIZES[cat.parse(code).part_type].items() if v is not None}
            numbers = solids(code)[1]
            for name in numbers:
                if name in ('bend_ro', 'bend_ri'):
                    self.assertEqual(failed(code, built(code, {name: numbers[name] + .1})), [], (code, name))
                elif name == 'length' or name in used and name != ('tap_end' if 'CTW45' in code else 'tap_end_cut'):
                    self.assertTrue(failed(code, built(code, {name: numbers[name] + .1})), (code, name))

    def test_swapped_letters_fail(self):
        for code, pairs in {'HCBV6': [('side_a', 'foot_b'), ('hole_at', 'slot_long')], 'HCBV5': [('hole_side', 'hole_pitch'), ('hole_side', 'hole_at')],
                            'HCBA6': [('hole_side', 'hole_at'), ('tap_side', 'tap_up'), ('hole_pitch', 'hole_side')],
                            'HCBAL6-300': [('hole_end', 'tap_end'), ('hole_at', 'tap_up')]}.items():
            numbers = solids(code)[1]
            for a, b in pairs:
                self.assertTrue(failed(code, built(code, {a: numbers[b], b: numbers[a]})), (code, a, b))

    def test_exchanged_legs_fail(self):
        for code in SAMPLES:
            names = failed(code, moved(code, lambda p: [p[0], p[2], p[1]]))
            self.assertTrue(any(n.startswith('M5 hole') for n in names), code)

    def test_a_part_on_the_wrong_side_fails(self):
        for code in SAMPLES:
            self.assertTrue(failed(code, moved(code, lambda p: [p[0], -p[1], p[2]])), code)
            self.assertTrue(failed(code, moved(code, lambda p: [p[0], p[1], -p[2]])), code)

    def test_brackets_are_the_same_from_both_ends(self):
        for code in (*STEEL, *FIXED):
            self.assertEqual(failed(code, moved(code, lambda p: [-p[0], p[1], p[2]])), [], code)

    def test_a_missing_or_extra_hole_fails(self):
        for code in SAMPLES:
            measurement, faces = built(code)
            at = next(i for i, f in enumerate(faces) if 'cylinder' in f and not f['cylinder']['axis'][0])
            self.assertTrue(failed(code, (measurement, faces[:at] + faces[at + 1:])), code)
            extra = {'surface_type': 'cylinder', 'cylinder': {'radius': 1.7, 'origin': [3.3, 4.4, 5.5], 'axis': [0, 0, 1]}}
            self.assertIn('round faces across both legs: count', failed(code, (measurement, [*faces, extra])), code)

    def test_a_blind_hole_fails(self):
        for code in SAMPLES:
            measurement, faces = built(code)
            for f in [f for f in faces if 'cylinder' in f and not f['cylinder']['axis'][0]]:
                axis = 1 if f['cylinder']['axis'][1] else 2
                spot = list(f['cylinder']['origin'])
                spot[axis] = 1
                if axis == 2 and cat.parse(code).size.get('slot_w'):
                    spot[1] = cat.parse(code).size['hole_at'] + 2.5
                floor = {'surface_type': 'plane', 'plane_normal': [int(i == axis) for i in range(3)], 'centroid': spot}
                self.assertEqual(failed(code, (measurement, [*faces, floor])), [f"holes of the {'upright' if axis == 1 else 'foot'} go through: floors found"], code)

    def test_alterations_are_compared(self):
        """A plain bracket is no answer to CTW45 or MH, nor the other way round, and a bracket cut the wrong way up fails."""
        for one, two in (('HCBAL6-300', 'HCBAL6-300-CTW45'), ('HCBAL6-300', 'HCBAL6-300-MH'), ('HCBAL6-300-MH', 'HCBAL6-300-CTW45')):
            self.assertTrue(failed(one, built(two)), one)
            self.assertTrue(failed(two, built(one)), two)
        measurement, faces = built('HCBAL6-300-CTW45')
        for f in faces:
            n = f.get('plane_normal')
            if n and abs(n[0]) > .1 and abs(n[2]) > .1:
                n[0] *= -1
        names = failed('HCBAL6-300-CTW45', (measurement, faces))
        self.assertTrue(any(n.startswith('CTW45, first end') for n in names) and any(n.startswith('CTW45, last end') for n in names))

    def test_sizes_that_are_not_printed_are_never_a_pass(self):
        for code, words in {'HCBV5': ['bend radii', 'thread'], 'HCBV6': ['bend radii', 'slots across', 'thread'], 'HCBA6': ['thread'], 'HCBAL6-300-CTW45': ['L with CTW45', 'thread']}.items():
            gaps = [r[1] for r in verdicts(code) if label(r[0]) == 'GAP']
            for word in words:
                self.assertTrue(any(g.startswith(word) for g in gaps), (code, word))

    def test_an_empty_measurement_fails(self):
        for code in SAMPLES:
            self.assertTrue(failed(code, ({'bodies': []}, [])), code)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_printed_part_number_with_and_without_the_set(self):
        for typ in (*STEEL, *FIXED):
            for code in (typ, typ + '-SET'):
                self.assertEqual(self.same(code), (code, None))
                self.assertEqual(self.same(code.lower()), (code, None))
                self.assertEqual(registry.find(code).id, ID)

    def test_lengths_and_alterations(self):
        for typ in LONG:
            for length in (50, 51, 1000, 2000):
                for extra in ('', '-CTW45', '-MH'):
                    code = f'{typ}-{length}{extra}'
                    self.assertEqual(self.same(code), (code, None))
                    self.assertEqual(registry.find(code).id, ID)
            for length in (0, 1, 49, 2001, 9999, 10000, '0100'):
                self.assertIsNone(self.same(f'{typ}-{length}')[0])

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreaterEqual(len(lines), 30)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            self.assertEqual(self.same(code), (None, message), code)

    def test_types_without_a_printed_size_are_refused(self):
        for typ, words in {'HCBCV6': 'mounting holes', 'SHCBCV8-45': 'SHCBV8-45 is the bracket', 'HCBR6S': 'foot', 'HCBRB8-45': 'foot', 'HCBA5': 'counterbored',
                           'HCBAB5': 'counterbored', 'HCBAN8': 'countersink'}.items():
            # SHCBCV8-45SET without the hyphen reads as SHCBCV8, which is refused for the same reason
            for code in (typ, typ + '-SET', *([] if typ.endswith('-45') and 'bracket' in words else [typ + 'SET'])):
                got, message = self.same(code)
                self.assertIsNone(got, code)
                self.assertIn(words, message, code)

    def test_the_misprinted_number_names_the_right_one(self):
        for code in ('HCBAL5', 'HCBAL5-1000', 'HCBAL5-500-MH'):
            self.assertIn('did you mean HCBAL6?', self.same(code)[1])

    def test_a_hyphen_that_is_missing_or_moved_names_the_listed_code(self):
        for code, listed in {'HCBV6SET': 'HCBV6-SET', 'HCBV845': 'HCBV8-45', 'HCBV8 45': 'HCBV8-45', 'SHCBV845-SET': 'SHCBV8-45-SET', 'HCBV8-45SET': 'HCBV8-45-SET',
                             'HCBA6SET': 'HCBA6-SET', 'HCBA6SSET': 'HCBA6S-SET'}.items():
            self.assertIn(f': did you mean {listed}?', self.same(code)[1], code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2899)
        kinds = [*cat.TYPES, *cat.REFUSED, 'HCBV7', 'HCB', 'hcbv6', 'HCBV8-4', 'HCBAL', 'HCBAL6-500', 'HCBAL8-1200']
        for _ in range(600):
            code = rng.choice(kinds) + rng.choice(['', '', '-', ' ', '.', '--', '_']) + rng.choice(['', 'SET', 'set', 'MH', 'CTW45', 'MW', '45', '45-SET', '500', '500-MH', '1000-CTW45-MH', 'SET-', '77-', 'SETS' * 5, 'S+T'])
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-SB6 ') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not an ordering code', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        for code in ('HCBV6', 'SHCBV8-45-SET', 'HCBAB6S-SET', 'HCBAL6-500-CTW45'):
            design = rhai_reader.read(GEN.dir, code)[0]
            values = READERS[design].parse(code)[0]['parameters']
            tail = values['tail'] if design == 'hcbv-long' else values['set_code']
            self.assertEqual(values['part_type'] + ('' if tail == 'NONE' else '-' + tail), code)


class Package(unittest.TestCase):
    def test_the_three_designs(self):
        self.assertEqual(sorted(p.name for p in (GEN.dir / 'parametric').iterdir()), sorted(DESIGNS))
        for design in DESIGNS:
            folder = GEN.dir / 'parametric' / design
            manifest = tomllib.loads((folder / 'generator.toml').read_text())
            self.assertEqual(manifest['id'], design)
            self.assertEqual(recipe_static.check(folder), [])
            names = [c['params']['name'] for c in commands(design) if c['command'] == 'parameters.add']
            self.assertNotIn('g', names)
            bodies = {c['params'].get('body_name') for c in commands(design) if c['command'].startswith('solid.')} - {None}
            self.assertEqual(bodies, {'Main'})
            self.assertEqual({c['params']['name'] for c in commands(design) if c['command'] == 'config.row'},
                             {k for k, t in cat.TYPES.items() if 'hcbv-' + t['design'] == design})

    def test_the_brackets_with_fixed_sizes_share_one_reader(self):
        self.assertEqual(*((GEN.dir / 'parametric' / d / 'generator.rhai').read_text() for d in ('hcbv-bent', 'hcbv-angle')))

    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)


if __name__ == '__main__':
    unittest.main()
