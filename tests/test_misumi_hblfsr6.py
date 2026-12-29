"""MISUMI 6 series nut-fixing bracket: the printed values, the check (sides, legs, slots, tabs, threads), the recipe and the code reader."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from runtime.check import label
from tests import rhai_reader, thread_picks

GEN = next(g for g in registry.generators() if g.id == 'misumi.hblfsr6.tabbed-bracket')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGN = 'hblfsr6-nut-fixing-bracket'
ROW = cat.NUT_FIXING['HBLFSR6']
SCALED = cat.NUT_FIXING_SCALED['HBLFSR6']
CODES = [line.code for line in GEN.codes() if line.valid]


def recipe_of(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def built(code):
    """The body box, model.faces and model.threads of the recipe's features for `code`: whole faces of each feature, not trimmed by the later ones."""
    design = GEN.parse(code).design
    recipe = recipe_of(design)
    reply = READERS[design].parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in recipe if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in recipe if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    off = {k.removeprefix('suppress:') for k, v in row['values'].items() if k.startswith('suppress:') and v}
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items() if k.startswith('param:')})
    if reply['parameters'].get('cover') == '0':
        off |= {'CoverBoreMinus', 'CoverBorePlus', 'CoverThreadMinus', 'CoverThreadPlus'}
    names, threads = {}, []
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
        faces.append({'surface_type': 'plane', 'plane_normal': normal, 'centroid': centroid})

    def round_face(radius, origin, axis, height=0):
        faces.append({'cylinder': {'radius': radius, 'origin': origin, 'axis': axis},
                      'centroid': [origin[i] + height / 2 * axis[i] for i in range(3)]})

    for command in recipe:
        name, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if name == 'sketch.create':
            sketch = {'x': at(p.get('offset', '0')), 'lines': []}
        elif name == 'sketch.line':
            points = [at(q) for q in p['points']]
            sketch['lines'] += list(zip(points, points[1:] + (points[:1] if p.get('closed') else [])))
        elif name == 'solid.extrude':
            x, length = sketch['x'], at(p['distance'])
            for (a, b), (c, d) in sketch['lines']:
                size = math.hypot(c - a, d - b)
                flat([0, (d - b) / size, (a - c) / size], [x + length / 2, (a + c) / 2, (b + d) / 2])
                if p.get('operation') != 'cut':
                    for px in (x, x + length):
                        grow([px, a, b])
            if p.get('operation') != 'cut':
                corners = [a for a, _ in sketch['lines']]
                for px in (x, x + length):
                    flat([1, 0, 0], [px] + [sum(q[i] for q in corners) / len(corners) for i in (0, 1)])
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
        elif name == 'solid.thread':
            # as SolidCraft replies: start and end along the thread's own axis, from the side it starts on
            sign, wall = (1 if p['from'][0] > 0 else -1), names['rib']
            threads.append({'designation': p['designation'], 'axis': [-sign, 0, 0], 'axis_point': [sign * names['width'] / 2, names['cover_at'], names['cover_at']],
                            'start': 0, 'end': wall})
    return {'bodies': [{'closed': True, 'bbox': {'min': box[0], 'max': box[1]}, 'volume_mm3': 1.0}]}, faces, threads


def rows_of(code, change=None, measured=None):
    seen = built(measured or code)
    if change:
        change(*seen)
    return checker.evaluate(GEN.parse(code), *seen).rows


def failed(code, change=None, measured=None):
    return [r[1] for r in rows_of(code, change, measured) if label(r[0]) == 'FAIL']


def vectors(faces, threads):
    for f in faces:
        yield f['centroid']
        yield from ([f['cylinder']['origin'], f['cylinder']['axis']] if 'cylinder' in f else [f['plane_normal']])
    for t in threads:
        yield from (t['axis'], t['axis_point'])


def swap_legs(measurement, faces, threads):
    """The foot and the upright change places: the mirror image in the plane between them."""
    box = measurement['bodies'][0]['bbox']
    for v in [box['min'], box['max'], *vectors(faces, threads)]:
        v[1], v[2] = v[2], v[1]


def mirror_x(measurement, faces, threads):
    box = measurement['bodies'][0]['bbox']
    box['min'][0], box['max'][0] = -box['max'][0], -box['min'][0]
    for v in vectors(faces, threads):
        v[0] = -v[0]


class Printed(unittest.TestCase):
    def test_sizes_as_printed(self):
        """2019 US p.2736, HBLFSR6: isometric, side view and back view."""
        self.assertEqual({k: ROW[k] for k in ('width', 'leg_y', 'leg_z', 'foot_t', 'cover_at')},
                         {'width': 20, 'leg_y': 28, 'leg_z': 28, 'foot_t': 4.5, 'cover_at': 12})
        self.assertEqual([ROW[k] for k in ('foot_in', 'foot_mid', 'foot_out')], [11.7, 15, 22.3])
        self.assertEqual([ROW[k] for k in ('slot_w', 'tab_w', 'tab_h')], [6.2, 8, 4])

    def test_table_values(self):
        t = cat.TYPES['HBLFSR6']
        self.assertEqual((t['mass_g'], t['screw'], t['screw_qty'], t['nut'], t['nut_qty'], t['load_n']), (15, 'CBM6-12', 2, 'HNTT6-6', 2, 1176))

    def test_scaled_sizes_leave_a_sound_part(self):
        """The slots end inside the legs, the tabs and the relief stay on the mounting face, and the relief leaves most of the wall."""
        s = SCALED
        self.assertLess(s['up_out'] + ROW['slot_w'] / 2, ROW['leg_z'] - 2)
        self.assertLess(ROW['foot_out'] + s['foot_slot_w'] / 2, ROW['leg_y'] - 2)
        self.assertTrue(s['rel_a'] < s['up_tab_base'] < s['up_in'] <= s['up_end_a'] < s['up_end_b'] < s['rel_b'] < ROW['leg_z'])
        self.assertLess(s['foot_end_b'], ROW['leg_y'])
        self.assertLess(s['rel_d'], s['up_t'] / 4)
        self.assertLess(s['rel_w'], ROW['width'])


class Check(unittest.TestCase):
    def test_every_code_passes(self):
        for code in CODES:
            self.assertEqual(failed(code), [], code)

    def test_swapped_legs_fail(self):
        for code in CODES:
            self.assertIn('foot thickness: pocket floor at the printed height', failed(code, swap_legs), code)

    def test_swapped_letters_fail(self):
        """Two printed lengths exchanged in the checker's data must fail on the bracket."""
        given = dict(ROW)
        for a, b in (('foot_t', 'tab_h'), ('foot_t', 'slot_w'), ('slot_w', 'tab_w'), ('foot_in', 'foot_out'), ('foot_in', 'foot_mid'),
                     ('foot_mid', 'foot_out'), ('foot_in', 'cover_at'), ('width', 'leg_y'), ('width', 'leg_z')):
            try:
                ROW[a], ROW[b] = given[b], given[a]
                self.assertTrue(failed('HBLFSR6-C'), (a, b))
            finally:
                ROW.update(given)

    def test_the_bracket_has_no_hand(self):
        for code in CODES:
            self.assertEqual(failed(code, mirror_x), [], code)

    def test_foot_turned_around_fails(self):
        """The round slot end is toward the tip and the long tab toward the corner; the foot mirrored front to back is another part."""
        def around(measurement, faces, threads):
            for f in faces:
                point = f['cylinder']['origin'] if 'cylinder' in f else f['centroid']
                if point[2] < ROW['foot_t']:
                    point[1] = ROW['leg_y'] - point[1]
        names = failed('HBLFSR6', around)
        self.assertIn('foot: axis of the round slot end, from the back of the upright', names)
        self.assertIn('foot: tab face toward the tip, from the back of the upright', names)

    def test_moved_slot_end_fails(self):
        def moved(measurement, faces, threads):
            for f in faces:
                if 'cylinder' in f and f['cylinder']['axis'][2]:
                    f['cylinder']['origin'][1] = 23.0
        self.assertEqual(failed('HBLFSR6', moved), ['foot: axis of the round slot end, from the back of the upright'])

    def test_wrong_upright_slot_width_fails(self):
        def narrow(measurement, faces, threads):
            for f in faces:
                if 'cylinder' in f and f['cylinder']['axis'][1]:
                    f['cylinder']['radius'] = 2.6
        self.assertEqual(failed('HBLFSR6', narrow), ['upright: diameter of the round slot end'])

    def test_missing_slot_or_extra_hole_fails(self):
        def drop(measurement, faces, threads):
            faces.remove(next(f for f in faces if 'cylinder' in f and f['cylinder']['axis'][1]))

        def more(measurement, faces, threads):
            faces.append({'cylinder': {'radius': 3.1, 'origin': [0.0, 8.0, 0.0], 'axis': [0, 0, 1]}, 'centroid': [0.0, 8.0, 2.0]})
        self.assertIn('upright: round slot ends', failed('HBLFSR6', drop))
        self.assertIn('foot: round slot ends', failed('HBLFSR6', more))

    def test_short_foot_tab_and_missing_upright_tab_fail(self):
        def low(measurement, faces, threads):
            measurement['bodies'][0]['bbox']['min'][2] = -1.0

        def none(measurement, faces, threads):
            measurement['bodies'][0]['bbox']['min'][1] = 0.0
        self.assertEqual(failed('HBLFSR6', low), ['foot: tip of the long tab under the mounting face'])
        self.assertEqual(failed('HBLFSR6', none), ['upright: long tab past the mounting face'])

    def test_tab_face_joined_with_the_slot_end(self):
        """Both lie in one plane, so the modeler may return one face; the slot end without a tab must still fail."""
        def joined(z):
            def change(measurement, faces, threads):
                level = lambda f: 'cylinder' not in f and abs(f['plane_normal'][1]) > 0.9 and abs(f['centroid'][1] - ROW['foot_in']) < 0.01
                faces[:] = [f for f in faces if not level(f)] + [
                    {'surface_type': 'plane', 'plane_normal': [0, 1, 0], 'centroid': [0.0, ROW['foot_in'], z]}]
            return change
        self.assertEqual(failed('HBLFSR6', joined(-0.02)), [])
        self.assertEqual(failed('HBLFSR6', joined(ROW['foot_t'] / 2)), ['foot: tab face toward the tip, from the back of the upright'])

    def test_cover_threads(self):
        self.assertIn('M5 cover threads', failed('HBLFSR6-C', measured='HBLFSR6'))
        self.assertIn('M5 cover threads', failed('HBLFSR6', measured='HBLFSR6-C'))

        def one_side(measurement, faces, threads):
            threads[1] = dict(threads[0])
        self.assertIn('cover thread, +X side, your left', failed('HBLFSR6-C', one_side))

    def test_a_cover_thread_ends_at_the_pocket(self):
        """One blind thread fails on its own side only; a thread through both walls is in neither of them."""
        def short(measurement, faces, threads):
            next(t for t in threads if t['axis_point'][0] > 0)['end'] = 1.0

        def through(measurement, faces, threads):
            for t in threads:
                t['end'] = 2 * abs(t['axis_point'][0])
        self.assertEqual(failed('HBLFSR6-C', short), ['cover thread, +X side, your left: ends at the inner face of its side wall'])
        names = failed('HBLFSR6-C', through)
        for side, _ in checker.SIDES:
            self.assertIn(f'cover thread, {side}', names)
            self.assertIn(f'cover thread, {side}: ends at the inner face of its side wall', names)

    def test_unprinted_sizes_are_gaps(self):
        gaps = [r[1] for r in rows_of('HBLFSR6-C') if label(r[0]) == 'GAP']
        for name in ('foot: slot width', 'upright thickness', 'upright: slot ends and long tab', 'side wall thickness', 'end tabs',
                     'relief behind the upright', 'cover tap drill'):
            self.assertIn(name, gaps)


class Recipe(unittest.TestCase):
    def test_cover_threads_run_one_wall_each(self):
        """The two cover bores share one axis: SolidCraft runs a `full` thread along both when nothing stands between them."""
        threads = [c['params'] for c in recipe_of(DESIGN) if c['command'] == 'solid.thread']
        self.assertEqual([(t['extent'], t.get('length')) for t in threads], [('length', 'rib')] * 2)

    def test_thread_picks(self):
        self.assertEqual(thread_picks.check_picks(self, recipe_of(DESIGN), DESIGN), 2)

    def test_the_recipe_is_built_on_the_values_of_its_active_row(self):
        commands = recipe_of(DESIGN)
        given = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
        row = commands[-1]['params']['row']
        values = next(c['params']['values'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == row)
        for name, value in values.items():
            self.assertEqual(given[name.removeprefix('param:')], value, name)


class Codes(unittest.TestCase):
    REFUSED = {
        'HBLFSR6C': 'HBLFSR6C: did you mean HBLFSR6-C?',
        'HBLFSR6SET': 'HBLFSR6SET: did you mean HBLFSR6-SET?',
        'HBLFSR6-X': 'X is not one printed alteration code of HBLFSR6',
        'HBLFSR6-C-SET': 'C-SET is not one printed alteration code of HBLFSR6',
        'HBLFSR6-5': '5 is not one printed alteration code of HBLFSR6',
        'HBLFSR6X': 'is not an ordering code',
        'HBLFSNK6': 'hollows behind both legs',
        'HBLFSNK6-C': 'hollows behind both legs',
        'HBLFSNE6': 'hollows behind both legs',
        'HBLFSNE6-SEC': 'hollows behind both legs',
        'HBLFSH6': 'no thickness for its upright and side walls',
        'HABL6': 'a set of a joint plate, a joint bracket and a screw',
    }

    def test_refusals_give_the_same_words(self):
        for code, words in self.REFUSED.items():
            with self.assertRaises(ValueError, msg=code) as python:
                GEN.parse(code)
            self.assertIn(words, str(python.exception), code)
            self.assertEqual(rhai_reader.read(GEN.dir, code), (None, str(python.exception)), code)

    def test_brackets_of_other_pages_are_refused(self):
        for code in ('HBLFS6', 'HBLFSR5', 'HBLFSN6', 'HBLFSSW6', 'HBLFSNT6'):
            with self.assertRaises(ValueError, msg=code):
                GEN.parse(code)

    def test_every_printed_code_reads_alike(self):
        for code in ['HBLFSR6'] + [f'HBLFSR6-{alt}' for alt in ('C', 'SET', 'SST', 'SEU', 'SSU', 'SEP', 'SSP', 'SEC')] + ['hblfsr6-c']:
            part, (design, message) = GEN.parse(code), rhai_reader.read(GEN.dir, code)
            self.assertEqual(design, part.design, message)
            reply = READERS[design].parse(code)[0]
            self.assertEqual((reply['properties']['part_number'], reply['configuration']), (code.upper(), part.row))
            self.assertEqual(reply['parameters']['cover'], '1' if part.alteration == 'C' else '0', code)


if __name__ == '__main__':
    unittest.main()
