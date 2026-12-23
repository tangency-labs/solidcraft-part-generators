"""MISUMI 8-45 extruded brackets: the printed values, the check (sides, hands, mirror images), the recipes and the two code readers."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from runtime.check import label
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.hblts845.extruded-bracket')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
MADE = ['HBLTSW8', 'HBLDSWT8-45', 'HBLTS845-6L', 'HBLTS845-6R', 'NBLTD8-45', 'HBLTD8-45', 'HBLUD8-45']


def built(code):
    """model.faces and the body box of the recipe's features for `code`: whole faces of each feature, not trimmed by the later ones."""
    design = GEN.parse(code).design
    recipe = json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']
    reply = READERS[design].parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in recipe if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in recipe if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    off = {k.removeprefix('suppress:') for k, v in row['values'].items() if k.startswith('suppress:') and v}
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items() if k.startswith('param:')})
    names = {}
    for k, v in values.items():
        try:
            names[k] = float(v)
        except ValueError:
            pass

    def at(v):
        if isinstance(v, list):
            return [at(x) for x in v]
        return float(eval(v, {'__builtins__': {}}, dict(names))) if isinstance(v, str) else float(v)

    faces, box, sketch = [], [[math.inf] * 3, [-math.inf] * 3], {}

    def grow(point):
        for i in range(3):
            box[0][i], box[1][i] = min(box[0][i], point[i]), max(box[1][i], point[i])

    def flat(normal, centroid):
        faces.append({'plane_normal': normal, 'centroid': centroid})

    def round_face(radius, origin, axis, height=0):
        faces.append({'cylinder': {'radius': radius, 'origin': origin, 'axis': axis},
                      'centroid': [origin[i] + height / 2 * axis[i] for i in range(3)]})

    for command in recipe:
        name, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if name == 'sketch.create':
            sketch = {'x': at(p.get('offset', '0')), 'lines': [], 'arcs': []}
        elif name == 'sketch.line':
            points = [at(q) for q in p['points']]
            sketch['lines'] += list(zip(points, points[1:] + (points[:1] if p.get('closed') else [])))
        elif name == 'sketch.arc.three_point':
            sketch['arcs'].append([at(p[k]) for k in ('start', 'through', 'end')])
        elif name == 'solid.extrude':
            x, length = sketch['x'], at(p['distance'])
            for (a, b), (c, d) in sketch['lines']:
                size = math.hypot(c - a, d - b)
                flat([0, (d - b) / size, (a - c) / size], [x + length / 2, (a + c) / 2, (b + d) / 2])
                if p.get('operation') != 'cut':
                    for px in (x, x + length):
                        grow([px, a, b])
            for (ax, ay), (bx, by), (cx, cy) in sketch['arcs']:
                det = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
                sq = lambda u, v: u * u + v * v
                ox = (sq(ax, ay) * (by - cy) + sq(bx, by) * (cy - ay) + sq(cx, cy) * (ay - by)) / det
                oy = (sq(ax, ay) * (cx - bx) + sq(bx, by) * (ax - cx) + sq(cx, cy) * (bx - ax)) / det
                round_face(math.hypot(ax - ox, ay - oy), [x, ox, oy], [1, 0, 0])
        elif name == 'solid.cylinder':
            axis = {'X': [1, 0, 0], 'Y': [0, 1, 0], 'Z': [0, 0, 1]}[p['axis']]
            base = at(p['base'])
            round_face(at(p['diameter']) / 2, list(base), axis, at(p['height']))
            for end in (0, at(p['height'])):
                flat(list(axis), [base[i] + end * axis[i] for i in range(3)])
        elif name == 'solid.box':
            low = at(p['corner'])
            high = [low[i] + at(p[k]) for i, k in enumerate(('length', 'width', 'height'))]
            mid = [(a + b) / 2 for a, b in zip(low, high)]
            for i in range(3):
                for side in (low, high):
                    flat([int(j == i) for j in range(3)], [side[i] if j == i else mid[j] for j in range(3)])
            if p['operation'] != 'cut':
                grow(low)
                grow(high)
    return {'bodies': [{'closed': True, 'bbox': {'min': box[0], 'max': box[1]}, 'volume_mm3': 1.0}]}, faces


def failed(code, change=None, measured=None):
    measurement, faces = built(measured or code)
    if change:
        change(measurement, faces)
    return [r[1] for r in checker.evaluate(GEN.parse(code), measurement, faces).rows if label(r[0]) == 'FAIL']


def mirror_x(measurement, faces):
    box = measurement['bodies'][0]['bbox']
    box['min'][0], box['max'][0] = -box['max'][0], -box['min'][0]
    for f in faces:
        for point in [f['centroid']] + ([f['cylinder']['origin']] if 'cylinder' in f else []):
            point[0] = -point[0]


def swap_y_z(measurement, faces):
    box = measurement['bodies'][0]['bbox']
    for end in ('min', 'max'):
        box[end][1], box[end][2] = box[end][2], box[end][1]
    for f in faces:
        for vector in [f['centroid']] + ([f['cylinder']['origin'], f['cylinder']['axis']] if 'cylinder' in f else [f['plane_normal']]):
            vector[1], vector[2] = vector[2], vector[1]


class Printed(unittest.TestCase):
    def test_outlines_and_holes_as_printed(self):
        """2019 US p.2820 and p.2821: leg, thickness, width, hole, distance from the corner."""
        for code, want in {'HBLTSW8': (85, 9, 30, 9, 45), 'HBLTS845-6L': (51, 9, 35, 6.6, 41), 'HBLTS845-6R': (51, 9, 35, 6.6, 41),
                           'NBLTD8-45': (51, 9, 75, 9, 41), 'HBLTD8-45': (51, 9, 75, 9, 41),
                           'HBLUD8-45': (80, 14, 75, 9, 70)}.items():
            row = cat.FLANGE[code]
            self.assertEqual(tuple(row[k] for k in ('leg', 'leg_t', 'width', 'hole_d', 'at_1')), want, code)
            self.assertEqual((row['boss_at'], row['core_d']), (12, 4.2), code)
        self.assertEqual(cat.FLANGE['HBLTSW8']['at_2'], 85 - 10)
        row = cat.TRIANGLE['HBLDSWT8-45']
        self.assertEqual(tuple(row[k] for k in ('leg', 'leg_t', 'width', 'at_1', 'at_2', 'cb_floor', 'tab_w', 'tab_h', 'tab_len', 'r_in', 'r_out')),
                         (90, 9, 39, 22.5, 67.5, 5, 10, 2, 5.5, 1, 6))

    def test_table_values_as_printed(self):
        """The part tables of p.2820 and p.2821 (their text layer joins a row into one string, so they are typed here): mass, screw, count, load."""
        self.assertEqual({k: (r['mass_g'], r['screw'], r['screw_qty'], r['nut'], r['load_n'] or '') for k, r in cat.TYPES.items()}, {
            'HBLTSW8': (113, 'CBM8-20', 4, 'HNTT8-8', 3087), 'HBLDSWT8-45': (235, 'CBM8-15', 4, 'HNTT8-8', 3087),
            'HBLTS845-6L': (78, 'CBM8-20 and CBM8-15', 1, 'HNTT8-6 and HNTT6-6', ''),
            'HBLTS845-6R': (78, 'CBM8-20 and CBM8-15', 1, 'HNTT8-6 and HNTT6-6', ''),
            'NBLTD8-45': (163, 'CBM8-20', 4, 'HNTT8-8', 2940), 'HBLTD8-45': (163, 'CBM8-20', 4, 'HNTT8-8', 2940),
            'HBLUD8-45': (387, 'CBM8-25', 4, 'HNTT8-8', 3920)})

    def test_hands(self):
        """10 mm from the +X face for 6L, from the -X face for 6R; the foot hole stays in the middle."""
        for code, x in (('HBLTS845-6L', 17.5 - 10), ('HBLTS845-6R', 10 - 17.5)):
            self.assertEqual((cat.FLANGE[code]['up_x1'], cat.FLANGE[code]['foot_x1']), (x, 0), code)


class Check(unittest.TestCase):
    def test_every_made_bracket_passes(self):
        for code in MADE:
            self.assertEqual(failed(code), [], code)

    def test_swapped_hands_fail(self):
        for code, other in (('HBLTS845-6L', 'HBLTS845-6R'), ('HBLTS845-6R', 'HBLTS845-6L')):
            names = failed(code, measured=other)
            self.assertIn('upright hole from the +X side face', names)
            self.assertIn('upright hole from the -X side face', names)

    def test_mirrored_hands_fail(self):
        for code in ('HBLTS845-6L', 'HBLTS845-6R'):
            self.assertIn('upright hole from the +X side face', failed(code, mirror_x))

    def test_holes_of_one_leg_at_the_wrong_places_fail(self):
        def corner_side(measurement, faces):
            for f in faces:
                if 'cylinder' in f and f['cylinder']['axis'] == [0, 0, 1] and f['cylinder']['radius'] == 4.5:
                    f['cylinder']['origin'][1] = 85 - f['cylinder']['origin'][1]
        self.assertTrue(any(n.startswith('foot hole') for n in failed('HBLTSW8', corner_side)))

    def test_a_bore_the_page_does_not_draw_fails(self):
        """One screw hole, counterbore and access bore a screw: the second circle of the front view is the other leg's bore."""
        for name, origin, axis in (('foot', [0, 31.4, 9], [0, 0, 1]), ('upright', [0, 9, 76.4], [0, 1, 0])):
            def extra(measurement, faces):
                faces.append({'cylinder': {'radius': 6.95, 'origin': origin, 'axis': axis}})
            self.assertEqual(failed('HBLDSWT8-45', extra), [f'{name}: no other bore'])

    def test_a_missing_access_bore_fails(self):
        """p.2820 section: a bore through the diagonal on each of the four screw axes."""
        for name, axis in (('foot', 2), ('upright', 1)):
            for i, at in enumerate((22.5, 67.5), 1):
                def drop(measurement, faces):
                    faces[:] = [f for f in faces if not ('cylinder' in f and abs(f['cylinder']['axis'][axis]) > 0.9
                                                         and abs(f['cylinder']['origin'][3 - axis] - at) < 0.01 and f['centroid'][axis] > 9)]
                self.assertEqual(failed('HBLDSWT8-45', drop), [f'{name} access bore of screw hole {i} through the diagonal'])

    def test_a_scaled_size_is_never_compared(self):
        for code in MADE:
            def resized(measurement, faces, code=code):
                part = GEN.parse(code)
                row = cat.TRIANGLE.get(part.key) or cat.FLANGE[part.key]
                printed = {row.get('hole_d', 0) / 2 if part.key in cat.FLANGE else None, row.get('core_d', 0) / 2}
                for f in faces:
                    if 'cylinder' in f and f['cylinder']['radius'] not in printed:
                        f['cylinder']['radius'] += 0.3
            self.assertEqual(failed(code, resized), [], code)
            rows = checker.evaluate(GEN.parse(code), *built(code)).rows
            self.assertTrue([r for r in rows if label(r[0]) == 'GAP' and r[2] == 'not printed'], code)

    def test_tabs_on_the_inner_side_fail(self):
        def inner(measurement, faces):
            measurement['bodies'][0]['bbox']['min'][1:] = [0, 0]
        names = failed('HBLDSWT8-45', inner)
        self.assertIn('foot underside, -Z', names)
        self.assertIn('upright back, -Y', names)

    def test_symmetric_brackets_are_their_own_mirror(self):
        for code in ('NBLTD8-45', 'HBLTD8-45', 'HBLUD8-45', 'HBLDSWT8-45', 'HBLTSW8'):
            self.assertEqual(failed(code, mirror_x), [], code)
            self.assertEqual(failed(code, swap_y_z), [], code)


class Codes(unittest.TestCase):
    REFUSED = {
        'HBLTS845': 'HBLTS845: did you mean HBLTS845-6L or HBLTS845-6R?',
        'HBLTS845-6': 'HBLTS845-6: did you mean HBLTS845-6L or HBLTS845-6R?',
        'HBLTS8456L': 'HBLTS8456L: did you mean HBLTS845-6L?',
        'NBLTD8': 'NBLTD8: did you mean NBLTD8-45?',
        'NBLTD845': 'NBLTD845: did you mean NBLTD8-45?',
        'NBLTD8-SET': 'NBLTD8-SET: did you mean NBLTD8-45-SET?',
        'HBLDSWT8': 'HBLDSWT8: did you mean HBLDSWT8-45?',
        'HBLDSWT8-SET': 'HBLDSWT8-SET: did you mean HBLDSWT8-45-SET?',
        'HBLUD8-45C': 'HBLUD8-45C: did you mean HBLUD8-45-C?',
        'HBLDSWT8-45-C': 'does not list this bracket',
        'NBLTD8-45-C': 'C is not one printed alteration code of NBLTD8-45',
        'NBLTD8-45-SET-C': 'SET-C is not one printed alteration code',
        'HBLTSW8-SET': 'no alteration is printed for HBLTSW8',
        'HBLTD8': 'HBLTD8: did you mean HBLTD8-45?',
        'HBLTD845-C': 'is not an ordering code' if False else 'HBLTD845-C: did you mean HBLTD8-45-C?',
        'HBLTDW8-45-C': 'does not make it',
        'HBLUDW8-45': 'does not make it',
        'HBLTSW8X': 'is not an ordering code',
    }

    def test_refusals_give_the_same_words(self):
        for code, words in self.REFUSED.items():
            with self.assertRaises(ValueError, msg=code) as python:
                GEN.parse(code)
            self.assertIn(words, str(python.exception), code)
            self.assertEqual(rhai_reader.read(GEN.dir, code), (None, str(python.exception)), code)

    def test_valid_codes_read_alike(self):
        for code in [line.code for line in GEN.codes() if line.valid] + ['hblts845-6l', 'HBLUD8-45-SSP']:
            design, message = rhai_reader.read(GEN.dir, code)
            self.assertEqual(design, GEN.parse(code).design, message)
            self.assertEqual(READERS[design].parse(code)[0]['properties']['part_number'], code.upper())


if __name__ == '__main__':
    unittest.main()
