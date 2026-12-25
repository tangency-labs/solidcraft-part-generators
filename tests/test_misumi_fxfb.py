import csv
import importlib.util
import json
import re
import sys
import unittest
from math import acos, pi, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader  # noqa: E402
import thread_picks  # noqa: E402
from runtime import rhai_static  # noqa: E402

GEN = ROOT / 'vendors/misumi/fxfb/cantilever-shaft'
spec = importlib.util.spec_from_file_location('fxfb_src', GEN / 'src/__init__.py', submodule_search_locations=[str(GEN / 'src')])
package = importlib.util.module_from_spec(spec)
sys.modules['fxfb_src'] = package
spec.loader.exec_module(package)
from fxfb_src import catalogue, check  # noqa: E402

READERS = rhai_reader.readers(GEN)
HOLE_NAMES = {(0, 1): 'Up', (0, -1): 'Down', (1, 0): 'Left', (-1, 0): 'Right'}          # by the signs of Y and Z


def offered():
    return [line.split()[0] for line in (GEN / 'codes.txt').read_text().splitlines() if line and line[0] not in '#!']


def rejected():
    return [line.split()[0][1:] for line in (GEN / 'codes.txt').read_text().splitlines() if line.startswith('!')]


def read(code):
    """(design, reply) or (None, message) from the rhai readers."""
    for design, reader in READERS.items():
        found = reader.parse(code)
        if found is not None:
            return (design, found[0]) if found[0] is not None else (None, found[1])
    return None, None


def rows(name):
    with (GEN / 'data' / (name + '.csv')).open(newline='') as stream:
        return {row['key']: row for row in csv.DictReader(stream)}


def recipe(design):
    return json.loads((GEN / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def built(code):
    """What the recipe leaves for a code: the reader's parameters, the configuration row, the rules, then the cylinders and the threads that
    are not suppressed. Returns (faces, measurement, threads) as the checker takes them."""
    design, reply = read(code)
    commands = recipe(design)
    values = {}
    for c in commands:
        p = c['params']
        if c['command'] == 'parameters.add' and p['unit'] != 'text':
            values[p['name']] = float(p['expression'])
        if c['command'] == 'config.row' and p['name'] == reply['configuration']:
            values.update({k.split(':')[1]: float(v) for k, v in p['values'].items()})
    values.update({k: float(v) for k, v in reply['parameters'].items() if k not in ('part_type', 'rest')})
    value = lambda text: float(eval(str(text), {'sqrt': sqrt}, values))
    off = {c['params']['feature'] for c in commands if c['command'] == 'timeline.suppress'}
    for rule in next(c['params']['rules'] for c in commands if c['command'] == 'config.rule'):
        condition = rule['condition']
        inner = condition.get('condition', condition)
        met = values[inner['parameter']] == float(inner['expression'])
        if met != (condition['type'] == 'not'):
            (off.add if rule['effect']['value'] else off.discard)(rule['effect']['feature'])
    flange, solid, holes, bores, made = 0, [], [], [], []        # solid and bores: (from, to, diameter) on the axis; holes beside it
    for c in commands:
        p = c['params']
        if p.get('name') in off:
            continue
        if c['command'] == 'solid.cylinder':
            x, y, z = map(value, p['base'])
            span = (x, x + value(p['height']), value(p['diameter']))
            if p['name'] == 'Flange':
                flange = span
            elif p['operation'] == 'cut':
                (holes if (y, z) != (0, 0) else bores).append((*span, (y, z)))
            else:
                solid.append(span)
        elif c['command'] == 'solid.revolve':
            solid.append((-5, 0, values['apc_d']))
        elif c['command'] == 'solid.thread':
            _, y, z = p['faces'][0]['point']
            length = value(p['length'])
            if 'Tap' in p['name']:                              # a mounting hole or the end hole, by its name
                spans = [s for s in bores + holes if s[3] == (0, 0)] if p['name'].startswith('End') else [s for s in holes if p['name'].startswith(HOLE_NAMES[
                    (s[3][0] > 0) - (s[3][0] < 0), (s[3][1] > 0) - (s[3][1] < 0)])]
                place = spans[0][3]
            else:
                spans, place = [s for s in solid if abs(s[2] - 2 * y) < 1e-9], (0, 0)
            low = min(s[0] for s in spans) if p['from'][0] < 0 else max(s[1] for s in spans) - length
            low = max(low, 0) if p['from'][0] < 0 else low
            made.append({'designation': p['designation'], 'axis': [1, 0, 0], 'axis_point': [0, *place], 'start': low, 'end': low + length})
    height, wide = flange[2], values.get('flats_w')
    plate = check.disk(height)
    if wide:
        r, w = height / 2, wide / 2
        plate -= 2 * (r * r * acos(w / r) - w * sqrt(r * r - w * w))

    def section(x):
        """(solid area, area cut out of it) at x."""
        area = plate if 0 < x < flange[1] else max((check.disk(d) for a, b, d in solid if a < x < b), default=0)
        cut = sum(max(check.disk(d) for a, b, d, at in holes if at == place and a < x < b) for place in {h[3] for h in holes if h[0] < x < h[1]}
                  if 0 < x < flange[1])
        return area, cut + max((check.disk(d) for a, b, d, _ in bores if a < x < b), default=0)

    stations = sorted({round(v, 6) for s in [flange, *solid] for v in s[:2]} | {round(h[0], 6) for h in holes if h[0] > 0} | {round(s[0], 6) for s in bores})
    faces, volume, empty = [], 0, (0, 0)
    for i, x in enumerate(stations):
        left = section((stations[i - 1] + x) / 2) if i else empty
        right = section((x + stations[i + 1]) / 2) if i + 1 < len(stations) else empty
        if i + 1 < len(stations):
            volume += (right[0] - right[1]) * (stations[i + 1] - x)
        # Material ends where the solid part of the section shrinks and starts where it grows; all steps of this part face one way.
        ends = (left[0] - left[1]) - (right[0] - right[1])
        if abs(ends) > 1e-6:
            faces.append({'plane_normal': [1 if ends > 0 else -1, 0, 0], 'centroid': [x, 0, 0], 'area': abs(ends)})
    if values['apc']:                                           # the pilot's end face is C0.5 smaller, and its chamfer is a cone
        d = values['apc_d']
        tip = next(f for f in faces if f['centroid'][0] == -5)
        tip['area'] = check.disk(d - 1)
        volume += pi * .5 / 12 * (d * d + d * (d - 1) + (d - 1) ** 2) - check.disk(d) * .5
    for x, end, d, place in holes:
        faces.append({'surface_type': 'cylinder', 'area': 1, 'cylinder': {'origin': [x, *place], 'axis': [1, 0, 0], 'radius': d / 2}})
    if wide:
        for side in (1, -1):
            faces.append({'plane_normal': [0, side, 0], 'centroid': [flange[1] / 2, side * wide / 2, 0],
                          'area': flange[1] * sqrt(height ** 2 - wide ** 2)})
    box = {'min': [stations[0], -(wide or height) / 2, -height / 2], 'max': [stations[-1], (wide or height) / 2, height / 2]}
    return faces, {'bodies': [{'closed': True, 'volume_mm3': volume, 'bbox': box}]}, made


def failed(part, faces, measurement, threads):
    return [r[1] for r in check.evaluate(part, measurement, faces, threads).rows if r[0] is False]


class Data(unittest.TestCase):
    def test_rows_by_the_page(self):
        columns = ['D', 'D_lower', 'V', 'H', 'T', 'm1', 'd1', 'd2', 'h', 'pitch', 'y_min', 'y_max', 'f_min', 'f_max',
                   'M']
        self.assertEqual([rows('round')['6A'][c] for c in columns],
                         ['6', '-0.012', '8', '32', '10', '4', '6.5', '3.5', '3.5', '23', '12', '60', '5', '100', '3'])
        self.assertEqual([rows('round')['10A'][c] for c in columns],
                         ['10', '-0.014', '13', '40', '10', '5', '8', '4.3', '4.4', '30', '12', '60', '5', '100', '4 5 6'])
        self.assertEqual([rows('round')['22'][c] for c in columns],
                         ['22', '-0.020', '26', '50', '15', '6', '9.5', '5.2', '5.4', '39', '17', '75', '10', '150', '6 8 10 12'])
        self.assertEqual([rows('round')['40'][c] for c in columns],
                         ['40', '-0.025', '44', '80', '15', '10', '14', '8.6', '9', '63', '20', '75', '10', '150', '12 16 20'])
        self.assertEqual([rows('compact')['8'][c] for c in columns],
                         ['8', '-0.014', '10', '28', '10', '4', '6.5', '3.5', '3.5', '19', '12', '60', '5', '100', '4'])
        self.assertEqual(rows('compact')['8']['W'], '15')
        self.assertEqual([rows('compact')['35'][c] for c in columns],
                         ['35', '-0.025', '39', '70', '15', '8', '11', '6.8', '6.5', '55', '17', '75', '10', '150', '8 10 12 16 20'])
        self.assertEqual(rows('compact')['35']['W'], '50')
        self.assertEqual({key: row['apc'] for key, row in rows('apc').items() if key in ('6', '8', '30', '35')}, {'6': '8', '8': '10', '30': '10', '35': '12'})

    def test_every_row_cites_its_page(self):
        for path in sorted((GEN / 'data').glob('*.csv')):
            for key, row in rows(path.stem).items():
                self.assertEqual(row['source'], 'S1', (path.stem, key))
                self.assertIn(row['page'], ('934', '935'), (path.stem, key))

    def test_the_holes_fit_between_boss_and_rim(self):
        for form, sizes in catalogue.SIZES.items():
            for key, r in sizes.items():
                self.assertGreater(r['pitch'] - r['d1'], r['V'], (form, key))
                self.assertLess(r['pitch'] + r['d1'], r['H'], (form, key))
                self.assertGreater(r['y_min'], r['T'], (form, key))


class Codes(unittest.TestCase):
    def test_every_offered_code_in_both_readers(self):
        for code in offered():
            part = catalogue.parse(code)
            design, reply = read(code)
            self.assertEqual((design, part.code), (part.design, code))
            self.assertEqual((reply['properties']['part_number'], reply['configuration']), (part.code, part.no), code)
            params = reply['parameters']
            self.assertEqual((float(params['y_len']), float(params['f_len']), params['apc'] * float(params['apc_d'])), (part.Y, part.F, part.pilot), code)

    def test_every_size_and_type_has_a_code(self):
        parts = [catalogue.parse(code) for code in offered()]
        self.assertEqual({(p.form, p.no) for p in parts}, {(form, no) for form, sizes in catalogue.SIZES.items() for no in sizes})
        self.assertEqual({p.part_type for p in parts}, set(catalogue.TYPES))

    def test_the_catalogs_own_examples(self):
        for code in ('FXFB10-30-F40-M4',):
            self.assertEqual(catalogue.parse(code).code, code)

    def test_refusals_are_the_same_words(self):
        for code in rejected():
            with self.assertRaises(ValueError, msg=code) as caught:
                catalogue.parse(code)
            self.assertEqual(read(code), (None, str(caught.exception)), code)

    def test_the_refusal_names_what_is_wrong(self):
        for code, words in (
                ('FXFB12-20F30-M8', 'did you mean FXFB12-20-F30-M8?'),
                ('FXFB12A-20-F30-M8', 'did you mean FXFB12?'),
                ('SFXFB40-30-F40-M16', 'SFXFB is not offered as No. 40'),
                ('FXFB12-61-F30-M8', 'Y must be 12 to 60 for FXFB12'),
                ('FXFB12-20-F30-M8-WSC', 'the page lists YKC and APC'),
                ('FXFB12-20-F30-M8-YKC-YKC', 'duplicate YKC'),
                ('FXEB6A-20-F30-M3', 'did you mean FXEB6?'),
                ('FXFB12-20-F30-M10', 'takes the end hole M 5, 6 or 8'),
                ('FXFB30-17-F23-M20', 'it would go through')):
            with self.assertRaises(ValueError, msg=code) as caught:
                catalogue.parse(code)
            self.assertIn(words, str(caught.exception), code)
            self.assertEqual(read(code), (None, str(caught.exception)), code)


class Checker(unittest.TestCase):
    CODES = ('FXFB12-20-F30-M8', 'FXEB20-25-F35-M10-APC')

    def test_what_the_recipe_leaves_passes(self):
        for code in offered():
            self.assertEqual(failed(catalogue.parse(code), *built(code)), [], code)

    def test_the_mirror_image_fails(self):
        for code in self.CODES:
            faces, measurement, threads = built(code)
            faces = [f if 'cylinder' in f else {**f, 'plane_normal': [-f['plane_normal'][0], *f['plane_normal'][1:]],
                      'centroid': [-f['centroid'][0], *f['centroid'][1:]]} for f in faces]
            box = measurement['bodies'][0]['bbox']
            box['min'][0], box['max'][0] = -box['max'][0], -box['min'][0]
            threads = [dict(t, start=-t['end'], end=-t['start']) for t in threads]
            self.assertTrue(failed(catalogue.parse(code), faces, measurement, threads), code)

    def test_swapped_letters_fail(self):
        for code in self.CODES:
            made = built(code)
            for a, b in (('Y', 'F'), ('T', 'Y'), ('D', 'V'), ('H', 'pitch'), ('W', 'pitch'), ('d1', 'd2'), ('M', 'm1')):
                part = catalogue.parse(code)
                first, second = getattr(part, a), getattr(part, b)
                if first is None or second is None:                   # no flats on the round flange
                    continue
                self.assertNotEqual(first, second, (code, a, b))
                setattr(part, a, second)
                setattr(part, b, first)
                self.assertTrue(failed(part, *made), (code, a, b))

    def test_a_counterbore_on_the_mount_side_fails(self):
        for code in self.CODES:
            part = catalogue.parse(code)
            faces, measurement, threads = built(code)
            floor = next(f for f in faces if 'plane_normal' in f and abs(f['centroid'][0] - (part.T - part.h)) < 1e-6)
            floor['centroid'], floor['plane_normal'] = [part.h, 0, 0], [-1, 0, 0]
            self.assertTrue(failed(part, faces, measurement, threads), code)

    def test_a_hole_off_its_circle_fails(self):
        for code in self.CODES:
            faces, measurement, threads = built(code)
            hole = next(f for f in faces if 'cylinder' in f)
            hole['cylinder']['origin'][2] += .1
            self.assertTrue(failed(catalogue.parse(code), faces, measurement, threads), code)

    def test_a_missing_or_extra_thread_fails(self):
        for code in self.CODES:
            part = catalogue.parse(code)
            faces, measurement, threads = built(code)
            self.assertIn('threads, and no other', failed(part, faces, measurement, threads[1:]), code)
            self.assertIn('threads, and no other', failed(part, faces, measurement, threads + threads[:1]), code)


class Recipe(unittest.TestCase):
    def test_rows_hold_every_size(self):
        for design in catalogue.DESIGNS:
            commands = recipe(design)
            self.assertEqual([c['params']['name'] for c in commands if c['command'] == 'config.row'], list(catalogue.SIZES[catalogue.DESIGNS[design]]), design)
            self.assertEqual(commands[-1], {'command': 'config.activate', 'params': {'row': '50'}}, design)

    def test_holes_have_the_tap_drill_and_thread_of_their_size(self):
        for design in catalogue.DESIGNS:
            made = {c['params']['name']: c['params'] for c in recipe(design) if c['command'] in ('solid.cylinder', 'solid.thread')}
            holes = [name for name in made if name.startswith('EndBore')]
            self.assertEqual(len(holes), len(catalogue.TAP_DRILL), design)
            for name in holes:
                m = int(re.search(r'\d+$', name)[0])
                self.assertEqual((made[name]['diameter'], made[name.replace('Bore', 'Tap')]['designation']), (catalogue.TAP_DRILL[m], f'M{m}'),
                                 (design, name))


class ReaderDepth(unittest.TestCase):
    def test_readers_stay_under_solidcrafts_expression_depth(self):
        for path in GEN.glob('parametric/*/generator.rhai'):
            self.assertEqual([x for x in rhai_static.nesting(path.read_text()) if x[1] >= x[2]], [], path.parent.name)


class ThreadPicks(unittest.TestCase):
    def test_every_thread_is_picked_on_its_own_wall(self):
        for design in READERS:
            self.assertEqual(thread_picks.check_picks(self, recipe(design), design), {'round': 29, 'compact': 19}[catalogue.DESIGNS[design]])


if __name__ == '__main__':
    unittest.main()
